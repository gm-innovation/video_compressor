/* --------------------------------------------------- AO VIVO do admin: ligar, parar e "gravando a bordo"
   Dono (26/11/2026): "eu devo poder ligar e parar a câmera também" e "só preciso no monitoramento saber
   se está sendo gravado a bordo, não preciso ver as imagens".

   COMO LIGA (2.A, escolhido por ele): o admin abre a MESMA sessão que o cliente abre. Ele é a plateia —
   enquanto esta janela estiver aberta a sessão vive (`batimento`); fechando a janela (ou a aba), a câmera
   PARA. A regra de ouro continua: sem plateia o bordo não transmite. Nada de "ligar" que fica no ar sem
   ninguém olhando — e a Auditoria registra QUAL admin ligou.

   PARAR: se a sessão é deste admin, encerra ela (a câmera para porque ninguém está assistindo). Se a
   câmera está no ar por causa de OUTRO (cliente assistindo), o "parar" usa o desligamento na mão da
   operação (`/api/cameras/desligar`) — o mesmo stand-by que já existe no cartão da câmera.

   O SELO "gravando a bordo" vem do que o BORDO conta (`estado.gravando` + `gravando_medido`). Sem
   medida a tela escreve "não medido" — nunca um zero com cara de saúde. */

const SESSAO_AO_VIVO = {};        // camera_id -> id da transmissão que ESTE admin abriu
let tiqueAoVivo = null;           // o "estou aqui" (é o que mantém a sessão viva)
let tiqueDaGrade = null;          // releitura do estado (repinta SÓ quando muda de verdade)

function seloDaGravacao(c) {
  const e = c.estado || {};
  if (!Number(e.gravando_medido || 0)) return 'gravando a bordo: não medido';
  return Number(e.gravando || 0) ? 'gravando a bordo' : 'sem gravação a bordo';
}

function encerrarSessoesDoAdmin() {
  const ids = Object.values(SESSAO_AO_VIVO);
  for (const cam of Object.keys(SESSAO_AO_VIVO)) delete SESSAO_AO_VIVO[cam];
  for (const tid of ids) {
    try {
      const bolo = new Blob([JSON.stringify({ pendente: true })], { type: 'application/json' });
      const url = '/api/transmissao/' + tid + '/encerrar';
      if (!(navigator.sendBeacon && navigator.sendBeacon(url, bolo))) {
        fetch(url, { method: 'POST', body: '{"pendente":true}', keepalive: true,
                     headers: { 'Content-Type': 'application/json' } });
      }
    } catch (e) { /* sem beacon: a varredura do lado terra encerra depois do prazo */ }
  }
}

function fecharAoVivo() {
  const caixa = document.getElementById('ao-vivo');
  encerrarSessoesDoAdmin();                      /* fechou a janela: a câmera que EU liguei para */
  if (tiqueAoVivo) { clearInterval(tiqueAoVivo); tiqueAoVivo = null; }
  if (tiqueDaGrade) { clearInterval(tiqueDaGrade); tiqueDaGrade = null; }
  if (!caixa) return;
  for (const v of Array.from(caixa.querySelectorAll('video'))) {
    if (v.dataset.admId) { try { window.Video.parar(v.dataset.admId); } catch (e) { /* sem player */ } }
  }
  caixa.remove();
}

async function ligarCameraNoAdmin(camId, botao, pintar) {
  if (botao) { botao.disabled = true; botao.textContent = 'ligando…'; }
  const r = await api('/api/transmissao/iniciar', { method: 'POST',
    body: JSON.stringify({ camera_id: camId }) });
  if (!r.ok) {
    if (botao) { botao.disabled = false; botao.textContent = '▶ ligar'; }
    mostrarRecado('não deu para ligar esta câmera: ' + ((r.corpo && r.corpo.erro) || 'sem resposta do servidor'), true);
    return;
  }
  const t = (r.corpo || {}).transmissao || {};
  if (t.id) SESSAO_AO_VIVO[camId] = t.id;
  mostrarRecado('câmera pedida à máquina de captura: a imagem sobe em alguns segundos ' +
                '(a câmera para quando você fechar esta janela)', false);
  if (botao) botao.textContent = 'aguardando o bordo…';
  if (pintar) pintar();
}

async function pararCameraNoAdmin(camId, botao, pintar) {
  if (botao) { botao.disabled = true; botao.textContent = 'parando…'; }
  const tid = SESSAO_AO_VIVO[camId];
  if (tid) {
    delete SESSAO_AO_VIVO[camId];
    await api('/api/transmissao/' + tid + '/encerrar', { method: 'POST', body: '{}' });
    mostrarRecado('câmera parada: a sua sessão foi encerrada', false);
    if (pintar) pintar();
    return;
  }
  /* No ar por causa de outro: o desligamento na mão da operação (o cliente que está assistindo é
     interrompido — é a decisão de quem opera). */
  const r = await api('/api/cameras/desligar', { method: 'POST', body: JSON.stringify({ camera_id: camId }) });
  mostrarRecado(r.ok ? 'câmera desligada na mão: o bordo vai parar a transmissão'
                     : 'não deu para desligar: ' + ((r.corpo && r.corpo.erro) || 'sem resposta do servidor'),
                !r.ok);
  if (pintar) pintar();
}

/* O VÍDEO AO VIVO no admin: o MESMO player do cliente, com empresa → embarcação → câmeras e, agora, o
   ligar/parar e o selo de gravação em cada janela.
   O SELETOR DENTRO DA JANELA (plano único, 25/11/2026 — dono: "como escolho quais câmeras e de quais
   empresas ou embarcações quero acompanhar?"): empresa → embarcação → câmeras (uma caixa por câmera). */
function abrirAoVivo(frota, embInicial) {
  if (document.getElementById('ao-vivo')) { fecharAoVivo(); return; }
  const empresas = [];
  for (const l of frota) if (!empresas.includes(l.empresa)) empresas.push(l.empresa);
  const linhaInicial = frota.find((l) => embInicial && l.emb.id === embInicial.id) || frota[0] || {};
  const idInicial = (linhaInicial.emb || {}).id || '';

  const caixa = document.createElement('div'); caixa.id = 'ao-vivo';
  const topo = document.createElement('div'); topo.className = 'ao-vivo-topo';
  const titulo = document.createElement('strong'); titulo.id = 'av-titulo'; titulo.textContent = 'Ao vivo';
  const dica = document.createElement('span'); dica.className = 'nota';
  dica.textContent = 'aqui você liga e para a câmera — você é a plateia: fechando esta janela, '
    + 'as câmeras que você ligou param';
  const bFechar = document.createElement('button'); bFechar.className = 'pil';
  bFechar.textContent = 'Fechar'; bFechar.onclick = fecharAoVivo;
  topo.append(titulo, dica, bFechar);
  caixa.appendChild(topo);

  const escolha = document.createElement('div'); escolha.className = 'ao-vivo-escolha';
  const selE = document.createElement('select'); selE.id = 'av-empresa';
  empresas.forEach((nome) => selE.appendChild(Object.assign(document.createElement('option'),
    { value: nome, textContent: nome, selected: nome === linhaInicial.empresa })));
  const selB = document.createElement('select'); selB.id = 'av-emb';
  const camsBox = document.createElement('span'); camsBox.id = 'av-cameras'; camsBox.className = 'nota';
  escolha.append(Object.assign(document.createElement('label'), { textContent: 'Empresa' }), selE,
                 Object.assign(document.createElement('label'), { textContent: 'Embarcação' }), selB);
  caixa.appendChild(escolha);
  const linhaDeCams = document.createElement('div'); linhaDeCams.className = 'ao-vivo-escolha';
  linhaDeCams.appendChild(camsBox);
  caixa.appendChild(linhaDeCams);

  const grade = document.createElement('div'); grade.className = 'grade-adm';
  caixa.appendChild(grade);
  document.body.appendChild(caixa);

  const embsDaEmpresa = () => frota.filter((l) => l.empresa === selE.value);
  const embEscolhida = () => (embsDaEmpresa().find((l) => l.emb.id === selB.value) || embsDaEmpresa()[0] || {}).emb;
  let marcadas = null;                      /* quais câmeras estão marcadas (sobrevive ao repintar) */

  function pintaGrade(cams) {
    for (const v of Array.from(grade.querySelectorAll('video'))) {
      if (v.dataset.admId) { try { window.Video.parar(v.dataset.admId); } catch (e) { /* sem player */ } }
    }
    limpar(grade);
    const emb = embEscolhida() || {};
    const gravando = cams.filter((c) => Number((c.estado || {}).gravando || 0)
      && Number((c.estado || {}).gravando_medido || 0)).length;
    titulo.textContent = 'Ao vivo — ' + (emb.nome || emb.id || '') + '  (' + cams.filter((c) => c.no_ar).length
      + ' de ' + cams.length + ' no ar · gravando a bordo: ' + gravando + ')';
    if (!cams.length) {
      const p = document.createElement('p'); p.className = 'nota';
      p.textContent = 'nenhuma câmera marcada — marque acima as que quer acompanhar';
      grade.appendChild(p); return;
    }
    for (const c of cams) {
      const jan = document.createElement('div'); jan.className = 'janela-adm'; jan.dataset.cam = c.id;
      // o TIPO vai no rótulo: radar de óleo e FLIR são o que o observador (Petrobras/IBAMA) vê
      const tipo = (c.tipo && c.tipo !== 'camera') ? '  · ' + String(c.tipo).toUpperCase() : '';
      const v = document.createElement('video');
      v.muted = true; v.autoplay = true; v.playsInline = true;
      const rot = document.createElement('div'); rot.className = 'rotulo-adm';
      rot.textContent = (c.rotulo || c.id) + tipo + (c.no_ar ? '' : '  · fora do ar');
      const selo = document.createElement('div');
      selo.className = 'nota selo-gravacao' + (Number((c.estado || {}).gravando || 0) ? ' no-ar' : '');
      selo.textContent = seloDaGravacao(c);
      const acoes = document.createElement('div'); acoes.className = 'acoes-da-janela';
      const repintar = () => pintaGrade(camerasMarcadas((embEscolhida() || {}).cameras || []));
      // A SESSÃO DESTE ADMIN CONTA: se ele já pediu e o bordo ainda não abriu o fluxo, o botão tem de
      // continuar sendo "parar" — senão um repintar da releitura oferece "ligar" de novo e abre uma
      // SEGUNDA sessão para a mesma câmera (achado na prova de tela de 26/11/2026).
      const nossa = !!SESSAO_AO_VIVO[c.id];
      if (c.no_ar || nossa) {
        acoes.appendChild(botao('■ parar', 'mini', () => pararCameraNoAdmin(c.id, acoes.firstChild, repintar)));
        jan.append(v, rot, acoes, selo);
        grade.appendChild(jan);
        if (c.no_ar) {
          const id = 'admin-' + c.id;
          v.dataset.admId = id;
          try { window.Video.ligar(id, c.id, v); } catch (e) { /* sem player: fica o rótulo */ }
        } else {
          const espera = document.createElement('div'); espera.className = 'rotulo-adm';
          espera.textContent = 'aguardando o bordo ligar a câmera — você já pediu '
            + '(a câmera para quando você fechar esta janela)';
          jan.insertBefore(espera, acoes);
        }
      } else {
        // sem plateia o bordo não transmite — e agora QUEM liga é você, aqui (2.A).
        const nota = document.createElement('div'); nota.className = 'rotulo-adm';
        nota.textContent = 'sem imagem: o bordo só transmite com alguém assistindo';
        acoes.appendChild(botao('▶ ligar', 'mini', () => ligarCameraNoAdmin(c.id, acoes.firstChild, repintar)));
        jan.append(rot, nota, acoes, selo);
        grade.appendChild(jan);
      }
    }
  }

  function camerasMarcadas(cams) {
    if (!marcadas) return cams;
    return cams.filter((c) => marcadas.has(c.id));
  }

  function pintaCameras() {
    const emb = embEscolhida() || {};
    const cams = emb.cameras || [];
    limpar(camsBox);
    if (!cams.length) {
      camsBox.textContent = 'esta embarcação não tem câmera cadastrada ainda';
      pintaGrade([]);
      return;
    }
    if (!marcadas) marcadas = new Set(cams.map((c) => c.id));
    const caixas = [];
    for (const c of cams) {
      const l = document.createElement('label'); l.className = 'av-cam';
      const k = document.createElement('input'); k.type = 'checkbox'; k.checked = marcadas.has(c.id);
      k.dataset.cam = c.id;
      l.appendChild(k);
      l.appendChild(document.createTextNode(' ' + c.rotulo
        + (c.no_ar ? ' (no ar)' : ' (fora do ar)')
        + (Number((c.estado || {}).gravando_medido || 0)
            ? (Number((c.estado || {}).gravando || 0) ? ' · gravando a bordo' : '')
            : ' · gravação não medida')));
      camsBox.appendChild(l);
      caixas.push(k);
    }
    const pintar = () => {
      for (const k of caixas) { if (k.checked) marcadas.add(k.dataset.cam); else marcadas.delete(k.dataset.cam); }
      pintaGrade(camerasMarcadas(cams));
    };
    for (const k of caixas) k.onchange = pintar;
    pintaGrade(camerasMarcadas(cams));
  }

  /* A releitura: o bordo leva alguns segundos para ligar a câmera. Em vez de remontar a janela inteira
     (o que derrubaria o vídeo e as suas marcações), só repinta quando a ASSINATURA das câmeras muda. */
  function assinatura(cams) {
    return cams.map((c) => [c.id, c.no_ar ? 1 : 0, (c.estado || {}).gravando || 0,
                            (c.estado || {}).gravando_medido || 0].join(':')).join('|');
  }
  async function relerGrade() {
    if (!document.getElementById('ao-vivo')) return;
    const r = await api('/api/empresas');
    if (!r.ok) return;
    const novo = [];
    const corpo = r.corpo || {};
    for (const e of (corpo.empresas || [])) for (const b of (e.embarcacoes || [])) novo.push({ empresa: e.nome, emb: b });
    for (const b of (corpo.embarcacoes_sem_empresa || [])) novo.push({ empresa: 'sem empresa', emb: b });
    const cams = (embEscolhida() || {}).cameras || [];
    const antes = assinatura(cams);
    frota.length = 0;
    for (const l of novo) frota.push(l);
    const agora = assinatura((embEscolhida() || {}).cameras || []);
    if (agora !== antes) pintaGrade(camerasMarcadas((embEscolhida() || {}).cameras || []));
  }
  /* marca a saída sem clique (fechou a aba/desligou o computador): o `/encerrar` por sessão, na saída */
  window.addEventListener('pagehide', encerrarSessoesDoAdmin);

  function pintaEmbarques() {
    const lista = embsDaEmpresa();
    const anterior = selB.value;
    limpar(selB);
    for (const l of lista) selB.appendChild(Object.assign(document.createElement('option'),
      { value: l.emb.id, textContent: (l.emb.nome || l.emb.id) }));
    selB.value = lista.some((l) => l.emb.id === anterior) ? anterior : ((lista[0] || {}).emb || {}).id || '';
    marcadas = null;                        /* trocou de embarcação: as marcações são dela */
    pintaCameras();
  }

  selE.onchange = pintaEmbarques;
  selB.onchange = pintaCameras;
  if (idInicial) { const l = frota.find((x) => x.emb.id === idInicial); if (l) selE.value = l.empresa; }
  pintaEmbarques();
  tiqueAoVivo = setInterval(() => {
    for (const cam of Object.keys(SESSAO_AO_VIVO)) {
      api('/api/transmissao/' + SESSAO_AO_VIVO[cam] + '/batimento', { method: 'POST', body: '{}' })
        .catch(() => { /* volta no próximo */ });
    }
  }, 10000);
  tiqueDaGrade = setInterval(relerGrade, 5000);
}
