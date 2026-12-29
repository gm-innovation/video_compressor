/* Admin do projeto e do sistema: acompanhamento (§6) + administracao (clientes, embarcacoes,
   cameras, usuarios, analises, auditoria, saude). Le e escreve tudo pela API do produto. */
const A = { usuario: null, resumo: null, clientes: [], usuarios: [], verificarCredencial: false, sistema: null, cameras: [], embarcacoes: [], licencas: [], tela: 'frota', timer: null, timerFrota: null, chaveRevelada: null, marca: null, radarForm: null, radarAviso: null, prontidao: null, config: null, empresaId: null, embarcacaoId: null, arvore: null, hd: null, teto: {}, mudancaNova: false, frota: null, frotaEscopo: { empresa: '', embarcacao: '' } };
const $ = (id) => document.getElementById(id);
const limpar = (el) => { while (el.firstChild) el.removeChild(el.firstChild); };
const esc = (s) => String(s === null || s === undefined ? '' : s);

/* LISTA FECHADA de qualidade de envio — UMA fonte so (dono, 26/11/2026). E' o espelho de
   `VALORES_DE_ALVO` em `ground/api.py`: o servidor RECUSA valor fora dela, entao as duas listas tem
   de andar juntas — o teste `tests/test-lista-de-alvos-igual-ao-servidor.py` compara as duas.
   Ordem: do MAIOR para o MENOR (3,0 / 2,5 / 2,0 Mbps entraram nesta rodada). */
const ALVOS_DE_ENVIO = ['3000', '2500', '2000', '1500', '1200', '1000', '800', '500', '300'];
const ALVOS_DE_ENVIO_K = ALVOS_DE_ENVIO.map((v) => v + 'k');

/* --------------------------------------------------- captura nesta maquina (dono, 16/11/2026)
   "deve liberar as funcoes de captura, nao mudar para o app de captura": quando o aplicativo libera
   as funcoes de captura (menu "Servidor local"), ele avisa por aqui o endereco do servidor LOCAL e
   SO' as rotas de captura passam a falar com ele — dispositivos desta maquina, ingestao (comprimir,
   publicar, ao vivo) e envios. Cadastro, usuarios, clientes e cameras continuam no lado terra, que e'
   quem guarda o cadastro; por isso a tela do Admin segue logada e completa. */
const BASE_CAPTURA = (() => {
  try { return (window.lecsorApp && window.lecsorApp.enderecoDaCaptura && window.lecsorApp.enderecoDaCaptura()) || ''; }
  catch (e) { return ''; }
})();
const ROTAS_CAPTURA = /^\/api\/(dispositivos|envios|ingestao|ingestoes|compressao|compressoes|medicoes|trecho|captura|embarcacoes|publicacao)(\/|$)/;
const ehRotaDeCaptura = (rota) => ROTAS_CAPTURA.test(String(rota));
const urlDeCaptura = (rota) => (BASE_CAPTURA && ehRotaDeCaptura(rota) ? BASE_CAPTURA + rota : rota);

async function api(rota, opcoes) {
  const alvo = urlDeCaptura(rota);
  // outra origem (o servidor local desta maquina): sem cookie — quem autoriza a captura ali e' o
  // proprio IP da maquina (a API chama isso de `local`), nunca a sessao do lado terra.
  const credenciais = alvo === rota ? 'same-origin' : 'omit';
  const r = await fetch(alvo, Object.assign({ credentials: credenciais, headers: { 'Content-Type': 'application/json' } }, opcoes));
  const texto = await r.text();
  let corpo = null;
  try { corpo = texto ? JSON.parse(texto) : null; } catch (e) { corpo = { bruto: texto }; }
  return { ok: r.ok, status: r.status, corpo };
}

/// Mesmo roteamento do `api()`, para as chamadas que a tela faz com fetch cru (upload/progresso).
function fetchCaptura(rota, opcoes) {
  const alvo = urlDeCaptura(rota);
  const o = Object.assign({ credentials: alvo === rota ? 'same-origin' : 'omit' }, opcoes || {});
  return fetch(alvo, o);
}

/* --------------------------------------------------------- entrada */
/* Primeiro acesso: instalacao nova nao tem usuario nenhum, entao o login normal nunca funcionaria.
   A tela troca para o formulario que cria o administrador desta maquina (a API so aceita isso da
   propria maquina e enquanto nao existir usuario). */
async function conferirPrimeiroAcesso() {
  const r = await api('/api/primeiro-acesso');
  if (r.ok && r.corpo && r.corpo.precisa) {
    $('entrada').classList.add('oculto');
    $('primeiro').classList.remove('oculto');
    if (r.corpo.local === false) {
      const e = $('primeiro-erro');
      e.textContent = 'esta lista só pode ser criada na própria máquina do servidor (' + (r.corpo.maquina || 'servidor') + ')';
      e.classList.remove('oculto');
    }
    $('p-nome').focus();
    return true;
  }
  return false;
}

async function primeiroAcesso(ev) {
  ev.preventDefault();
  const erro = (t) => { const e = $('primeiro-erro'); e.textContent = t; e.classList.remove('oculto'); };
  if ($('p-senha').value !== $('p-senha2').value) return erro('as duas senhas não são iguais');
  const d = await api('/api/primeiro-acesso', { method: 'POST', body: JSON.stringify({
    nome: $('p-nome').value, email: $('p-email').value, senha: $('p-senha').value }) });
  if (!d.ok) return erro((d.corpo && d.corpo.erro) || 'não foi possível criar o primeiro acesso');
  await abrir();
}

async function entrar(ev) {
  ev.preventDefault();
  const d = await api('/api/entrar', { method: 'POST', body: JSON.stringify({ email: $('email').value, senha: $('senha').value }) });
  if (!d.ok) { const e = $('entrada-erro'); e.textContent = (d.corpo && d.corpo.erro) || 'não foi possível entrar'; e.classList.remove('oculto'); return; }
  if (d.corpo.papel === 'cliente') { const e = $('entrada-erro'); e.textContent = 'esta conta é de cliente: use a tela do cliente (/app)'; e.classList.remove('oculto'); return; }
  if (d.corpo.papel === 'tecnico') { const e = $('entrada-erro'); e.textContent = 'esta conta é de técnico de captura: use a tela "Enviar vídeo" (/ — bancada)'; e.classList.remove('oculto'); return; }
  await abrir();
}

async function abrir() {
  const eu = await api('/api/eu');
  // Cliente e tecnico NAO tem console aqui: vao para a tela do proprio papel (o app unico ja manda
  // cada um para a sua — ver `entrada/entrada.js`). Papel que nao entra no console nao deve ver a
  // tela de "primeiro acesso", que convida a cadastrar administrador.
  if (!eu.corpo || !eu.corpo.autenticado) return conferirPrimeiroAcesso();
  if (eu.corpo.papel === 'cliente') { window.location.replace('/app'); return; }
  if (eu.corpo.papel === 'tecnico') { window.location.replace('/'); return; }
  A.usuario = eu.corpo;
  $('entrada').classList.add('oculto'); $('sistema').classList.remove('oculto');
  $('conta-email').textContent = eu.corpo.email;
  $('conta-papel').textContent = eu.corpo.papel === 'admin' ? 'Administrador do sistema' : 'Operação';
  $('iniciais').textContent = (eu.corpo.nome.split(/\s+/).filter((p) => p.length > 2).slice(0, 2).map((p) => p[0]).join('') || 'LC').toUpperCase();
  await atualizar();
  // Nao redesenhar por cima do que o usuario esta digitando: era isso que apagava o formulario de
  // envio (link + rotulo) e parecia que o app "voltava ao estado anterior".
  // 17/12/2026 (068): o relogio passou de 15 s para 10 s — a MESMA cadencia do retrato do bordo
  // ("monitoramento não está em tempo real": o painel tem de acompanhar a maquina de perto, dono).
  if (!A.timer) A.timer = setInterval(() => { if (!digitandoNaTela()) atualizarDoRelogio(); }, 10000);
  /* O PAINEL DE SAUDE AO VIVO (dono, 10/12/2026: "preciso que essas informacoes sejam atualizadas
     automaticamente"). A tela Empresas e' de FORMULARIO (TELAS_DE_FORMULARIO) — o timer NAO a repinta,
     para nao apagar o que o admin digita (por isso o painel congelava ate' alguem apertar "Atualizar").
     Aqui o refresco e' CIRURGICO e no ritmo do bordo: troca SO' o no' do painel (`.saude-emb[data-emb]`),
     nunca o cartao. 17/12/2026 (068): era 60 s e virou 10 s — o retrato agora sobe de 10 em 10 s. */
  if (!A.timerSaude) A.timerSaude = setInterval(() => { atualizarPainelDeSaude().catch(() => {}); }, 10000);
}

function digitandoNaTela() {
  const a = document.activeElement;
  return !!(a && a.closest && a.closest('#tela') && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName));
}

/* Telas em que o usuario esta' TRABALHANDO (formulario): se a tela for reconstruida no meio, o que ele
   digitou/escolheu se perde. O auto-refresh de 10 s NAO repinta estas telas — ele so' AVISA
   (dono, 26/11/2026: "eu estou fazendo algo e do nada a pagina 'pisca' e eu perco o que estou fazendo").
   Quem repinta e' o usuario, pelo botao "Atualizar" (ou trocando de tela). */
const TELAS_DE_FORMULARIO = { empresas: 1, envios: 1, usuarios: 1, licencas: 1,
  medicoes: 1, decisoes: 1, evidencias: 1, documentos: 1 };

/* Le tudo que as telas mostram, SEM desenhar. Separado de `atualizar()` porque o cartao da camera
   recarrega SO' ele depois de uma acao: o resto da tela do usuario fica exatamente como estava. */
async function atualizarDados() {
  statusAtualizar('atualizando\u2026');
  try { const rc = await fetch('/api/cameras/detalhe'); if (rc.ok) A.camerasInterno = await rc.json(); } catch (e) {}
  /* SSIM por fluxo: o número é medido no PC de captura (a máquina que tem a fonte crua) e chega
     aqui pelo anúncio autenticado do bordo. Sem esta leitura a tela ficava sem medicao nenhuma —
     era o "ainda não tenho medição de SSIM" do dono. */
  try {
    const rq = await fetch('/api/qualidade');
    const jq = rq.ok ? await rq.json() : {};
    const mapa = {};
    for (const f of (jq.fluxos || [])) mapa[f.fluxo_id] = Object.assign({ piso_aceito: jq.piso_aceito }, f);
    A.qualidadeFluxos = mapa;
  } catch (e) { A.qualidadeFluxos = A.qualidadeFluxos || {}; }
  /* O que o PC de captura DECLARA do envio (entrada, saída, corte, alvo, resolução) e a última
     tentativa de anúncio, aceita ou recusada. É o lado "declarado" do comparativo: sem isto esta
     tela só tinha o que o lado terra mede, e o dono não tinha com o que comparar. */
  try {
    const rd = await fetch('/api/declarado');
    const jd = rd.ok ? await rd.json() : {};
    const mapa = {};
    for (const f of (jd.declarado || [])) mapa[f.fluxo_id] = f;
    A.declaradoFluxos = mapa;
    A.declaradoSemFluxos = jd.sem_declaracao || [];
  } catch (e) { A.declaradoFluxos = A.declaradoFluxos || {}; A.declaradoSemFluxos = A.declaradoSemFluxos || []; }
  const rs = await api('/api/resumo'); if (rs.ok) A.resumo = rs.corpo;
  const em = await api('/api/embarcacoes'); A.embarcacoes = (em.corpo && em.corpo.embarcacoes) || [];
  const cm = await api('/api/cameras'); A.cameras = (cm.corpo && cm.corpo.cameras) || [];
  /* STAND-BY do PC de captura (dono, 19/11/2026): o sinal chega pelo split o tempo todo e nos so'
     transmitimos quando o cliente ativa. Esta leitura diz, por camera, se ela esta' PRONTA (dispositivo
     existe e nada o ocupa), NO AR, AUSENTE (cabo/USB fora) ou EM USO — sem abrir camera nenhuma. */
  try {
    const rp = await fetch('/api/cameras/prontidao');
    const jp = rp.ok ? await rp.json() : {};
    const mapa = {};
    for (const c of (jp.cameras || [])) mapa[c.id] = c;
    A.prontidao = { maquina_de_captura: !!jp.maquina_de_captura, cameras: mapa, dispositivos: jp.dispositivos || [] };
  } catch (e) { A.prontidao = A.prontidao || null; }
  if (A.usuario && A.usuario.papel === 'admin') {
    const cl = await api('/api/clientes'); A.clientes = (cl.corpo && cl.corpo.clientes) || [];
    const us = await api('/api/usuarios' + (A.verificarCredencial ? '?credencial=1' : ''));
    A.usuarios = (us.corpo && us.corpo.usuarios) || [];
    const si = await api('/api/sistema'); if (si.ok) A.sistema = si.corpo.sistema;
    // LICENCAS do PC de captura (dono, 19/11/2026): a chave que se digita no app de captura.
    const lc = await api('/api/licencas'); A.licencas = (lc.corpo && lc.corpo.licencas) || [];
  } else {
    const cl = await api('/api/clientes'); A.clientes = (cl.corpo && cl.corpo.clientes) || [];
  }
}

/* AÇÃO DO USUÁRIO (salvar, publicar, cadastrar): pode repintar — ele acabou de pedir. Só não repinta
   quando o que a tela mostra não mudou (antes isto desenhava a cada 15 s por causa de campos que
   mudam sozinhos — `gerado_em` do resumo, `uptime_s` do sistema — e a tela era limpa no meio da
   leitura do operador). */
async function atualizar() {
  /* O MONITORAMENTO (055) nao passa pelo `desenhar()`: ele atualiza so' o que mudou (ver
     `atualizarFrota`), para o topo nao se mexer e a tela nao "piscar" a cada rodada. */
  if (A.tela === 'frota' && A.frota) return atualizarFrota(true);
  await atualizarDados();
  const marca = assinaturaTelas();
  if (marca === A.marca) { statusAtualizar('sem mudan\u00e7as desde ' + agora()); return; }
  A.marca = marca; A.mudancaNova = false;
  desenhar();
  statusAtualizar('atualizado ' + agora());
}

/* O AUTO-REFRESH (o timer de 15 s): NUNCA repinta a tela em que o usu\u00e1rio est\u00e1 trabalhando. Chegou
   coisa nova? S\u00f3 avisa — quem repinta \u00e9 ele, pelo bot\u00e3o "Atualizar". */
async function atualizarDoRelogio() {
  /* Idem: no Monitoramento o relogio atualiza so' o que mudou, sem remontar a tela. */
  if (A.tela === 'frota' && A.frota) return atualizarFrota(false);
  await atualizarDados();
  const marca = assinaturaTelas();
  if (marca === A.marca) { statusAtualizar('sem mudan\u00e7as desde ' + agora()); return; }
  if (TELAS_DE_FORMULARIO[A.tela]) {
    A.mudancaNova = true;
    statusAtualizar('h\u00e1 mudan\u00e7a nova \u2014 clique em Atualizar');
    return;
  }
  A.marca = marca;
  desenhar();
  statusAtualizar('atualizado ' + agora());
}

/* Feedback do botao "Atualizar": antes ele repintava so quando algo mudava e nao dizia nada, e quem
   clicava com os mesmos dados nao via reacao nenhuma ("o botao esta surdo, mudo ou cego"). */
// ERRO NA TELA NUNCA VIRA JSON CRU (073 D5/RN-11 — dono, 22/12/2026: "erro de autenticação nunca vaza como
// JSON cru na tela: mensagem humana e caminho claro"). 401/403 ganham o caminho (entrar de novo); o resto
// mostra o motivo que o servidor escreveu (erro/motivo/dica), sem despejar o corpo.
function motivoDoErro(r) {
  const c = (r && r.corpo) || {};
  const nuncaEntrou = (r && r.status === 401) || String(c.erro || '') === 'entre no sistema';
  if (nuncaEntrou) {
    return 'a sessão desta máquina não está ativa — clique em "entrar" para se identificar de novo';
  }
  if (r && r.status === 403) return String(c.erro || 'seu usuário não pode fazer isto');
  return String(c.erro || c.motivo || c.dica || 'não consegui concluir agora');
}

function statusAtualizar(t) { const e = $('status-atualizar'); if (e) e.textContent = t; }
function agora() { const d = new Date(); const p = (n) => String(n).padStart(2, '0'); return p(d.getHours()) + ':' + p(d.getMinutes()) + ':' + p(d.getSeconds()); }

/* Impressao digital do que as telas realmente mostram. Campos que mudam sozinhos (relogio do
   resumo, uptime, idade das medidas) ficam de fora: sozinhos nao justificam repintar. */
const RUIDO_TELA = { gerado_em: 1, uptime_s: 1, idade_s: 1, atualizado_em: 1, lido_em: 1, agora: 1,
  /* Campos que mudam SOZINHOS e nao sao "novidade" para o operador (plano 26/11/2026): o uso da
     licenca, a hora da ultima varredura e o carimbo dos dispositivos. Sem isto a assinatura mudava a
     cada leitura e o timer achava que havia mudanca nova toda vez. */
  ultimo_uso_em: 1, ultimo_em: 1, quando: 1, ultima_varredura: 1, primeira_em: 1 };
function assinaturaTelas() {
  try {
    return JSON.stringify([A.resumo, A.embarcacoes, A.cameras, A.clientes, A.usuarios, A.sistema, A.camerasInterno,
      A.prontidao, A.licencas],
      (k, v) => (RUIDO_TELA[k] ? undefined : v));
  } catch (e) { return 'erro:' + Math.random(); }
}

/* --------------------------------------------------------- utilidades de tela */
function tabela(colunas, linhas, vazio) {
  const rolagem = document.createElement('div'); rolagem.className = 'rolagem';
  const t = document.createElement('table'); t.className = 'tabela';
  const th = document.createElement('thead'); const tr = document.createElement('tr');
  for (const c of colunas) { const e = document.createElement('th'); e.textContent = c.rotulo; tr.appendChild(e); }
  th.appendChild(tr); t.appendChild(th);
  const tb = document.createElement('tbody');
  if (!linhas.length) {
    const tr2 = document.createElement('tr'); const td = document.createElement('td');
    td.colSpan = colunas.length; td.textContent = vazio; td.style.color = 'var(--texto2)'; tr2.appendChild(td); tb.appendChild(tr2);
  }
  for (const l of linhas) {
    const tr2 = document.createElement('tr');
    for (const c of colunas) {
      const td = document.createElement('td');
      const v = c.valor ? c.valor(l) : l[c.campo];
      if (v instanceof Node) td.appendChild(v); else td.textContent = esc(v);
      tr2.appendChild(td);
    }
    tb.appendChild(tr2);
  }
  t.appendChild(tb); rolagem.appendChild(t); return rolagem;
}

function cartao(rot, val, nota) {
  const d = document.createElement('div'); d.className = 'cartao-dado';
  const r = document.createElement('div'); r.className = 'rot'; r.textContent = rot;
  const v = document.createElement('div'); v.className = 'val'; v.textContent = val;
  const n = document.createElement('div'); n.className = 'nota'; n.textContent = nota || '';
  d.appendChild(r); d.appendChild(v); d.appendChild(n); return d;
}

function campo(pai, id, rotulo, valor) {
  const d = document.createElement('div');
  const l = document.createElement('label'); l.textContent = rotulo; l.setAttribute('for', id);
  const i = document.createElement('input'); i.id = id; i.value = valor || '';
  d.appendChild(l); d.appendChild(i); pai.appendChild(d); return i;
}

function botao(texto, classe, aoClicar) {
  const b = document.createElement('button'); b.className = 'acao ' + (classe || ''); b.textContent = texto;
  b.onclick = aoClicar; return b;
}

/* O recado precisa sobreviver ao re-render da tela (a escrita atualiza os dados e redesenha):
   por isso ele e inserido DEPOIS do redesenho, no topo da area da tela. */
function mostrarRecado(texto, erro, senha) {
  const tela = $('tela');
  /* Dedupe (dono 22/12/2026): o mesmo recado nao se empilha a cada clique/redesenho. */
  for (const antigo of tela.querySelectorAll('.recado')) {
    if (antigo.textContent === texto) return;
  }
  const d = recado(texto, erro);
  tela.insertBefore(d, tela.firstChild);
  if (senha) {
    const s = document.createElement('div'); s.className = 'senha-once';
    s.textContent = 'senha inicial (aparece uma única vez): ' + senha;
    d.insertAdjacentElement('afterend', s);
  }
}

/* O AVISO FLUTUANTE (rodada 052). O `mostrarRecado` escreve no TOPO da tela — e na tela de usuários o admin
   está LÁ EMBAIXO, na tabela, quando clica em "redefinir senha": a resposta nascia fora da vista e, pior, o
   redesenho do `atualizar()` a apagava. O dono, 10/12/2026: "estou clicando em redefinir senha e nao consigo,
   nada acontece" — o POST respondia 200 e a senha nova sumia sem ninguém ver. Este aviso fica FIXO no canto,
   acima de tudo, e só sai quando o admin fechar. */
function avisoFlutuante(texto, erro, senha) {
  const antigo = document.querySelector('.aviso-flutuante');
  if (antigo) antigo.remove();
  const d = document.createElement('div');
  d.className = 'aviso-flutuante ' + (erro ? 'ruim' : 'ok');
  const p = document.createElement('div'); p.className = 'aviso-texto'; p.textContent = texto;
  d.appendChild(p);
  if (senha) {
    const s = document.createElement('div'); s.className = 'senha-once';
    s.appendChild(document.createTextNode('senha (aparece uma única vez): '));
    const c = document.createElement('code'); c.textContent = senha; s.appendChild(c);
    const bt = botao('copiar', 'mini', async () => {
      try { await navigator.clipboard.writeText(senha); bt.textContent = 'copiado'; }
      catch (e) { bt.textContent = 'selecione e copie'; }
    });
    s.appendChild(bt);
    d.appendChild(s);
  }
  d.appendChild(botao('fechar', 'mini', () => d.remove()));
  document.body.appendChild(d);
  return d;
}

function recado(texto, erro) {
  const d = document.createElement('div'); d.className = 'recado ' + (erro ? 'ruim' : 'ok'); d.textContent = texto;
  return d;
}

const SUBS = {
  frota: ['Monitoramento da frota', 'Cada embarcação numa linha, com o pior estado primeiro: CPU, memória, disco e rede do computador de captura (o retrato que ele manda sozinho), quando ele falou por último — se está sendo gravado a bordo e o VÍDEO ao vivo, para acompanhar, ligar e parar a câmera (fechando a janela, o que você ligou para).'],
  empresas: ['Empresas e configuração', 'Uma área só: o cliente na raiz, as embarcações vinculadas a ele e, em cada embarcação, as câmeras que a varredura achou — com nome, ligar/desligar, ativar e a qualidade de envio. A chave da licença nasce na embarcação.'],
  painel: ['Painel do projeto', 'Fases, medições, decisões e estado do link, tudo lido do banco.'],
  fases: ['Fases do projeto', 'Cada fase só fecha com evidência anexada.'],
  medicoes: ['Medições', 'Medição sem valor + fonte + data + hardware/versão + comando é recusada pelo banco.'],
  decisoes: ['Decisões (ADR)', 'O registro vive no sistema, não em arquivo paralelo.'],
  evidencias: ['Evidências', 'Arquivo que sustenta o fechamento de uma fase.'],
  documentos: ['Documentos do projeto', 'O PDF é gerado pelo próprio sistema a partir do documento vigente.'],
  clientes: ['Clientes', 'Empresas (armadores) atendidas pelo sistema.'],
  embarcacoes: ['Embarcações', 'Cada embarcação pertence a um cliente.'],
  cameras: ['Câmeras', 'Câmera do produto aponta para um fluxo publicado; nunca guarda credencial de câmera.'],
  tempo: ['Tempo real', 'Como está a compressão, a velocidade de envio e a banda consumida e economizada, atualizando a cada 2 segundos.'],
  producao: ['Produção', 'Cards por embarcação e câmera: enviando/parado, média de compressão, banda utilizada e economizada, horas de streaming e disponibilidade — com filtro de período.'],
  usuarios: ['Usuários', 'Só o administrador cadastra, escolhendo o PAPEL (ele define onde a pessoa enxerga) e, no papel cliente, a EMPRESA. A coluna "Onde enxerga" diz se o acesso é TOTAL (todas as empresas), por EMPRESA (todas as embarcações dela) ou por EMBARCAÇÃO (só as marcadas) — clicar na linha abre o escopo e as embarcações da empresa.'],
  analises: ['Análises de vídeo', 'Contagem e eventos sobem de bordo (Fase 5) — sem agente a bordo a tela fica vazia.'],
  auditoria: ['Auditoria', 'Quem viu qual câmera, quando — e o que foi negado.'],
  trilha: ['Trilha de auditoria', 'Os eventos de transmissão e gravação, empresa → embarcação, com os alertas ativos (chain quebrada, lacuna de tempo, evento órfão) em cor e som, e o reparo da cadeia — lido do próprio banco, atualizando a cada 5 s.'],
  marcas: ['Marcas e zonas', 'A linha de contagem e as zonas de risco que o agente de bordo usa, desenhadas aqui.'],
  envios: ['Enviar vídeo', 'Escolhe a fonte (arquivo, link ou câmera desta máquina) e a qualidade por câmera: o sistema codifica, publica em SRT e mede o corte de banda.'],
  saude: ['Saúde do sistema', 'Estado da API, do lado terra e das contagens do banco.'],
  saude_bordo: ['Saúde do bordo', 'O computador de captura reporta sozinho: CPU, memória, disco (e o anel do HD do radar), ffmpeg, captura viva, mediamtx, erros. Semáforo com o limiar e o que fazer.'],
  licencas: ['Licenças do PC de captura', 'A chave que se digita no app de captura: ela liga aquela máquina à empresa e à embarcação. Vale por tempo ou sem prazo, e quantos PCs usam a mesma licença é ajustável.']
};

/* --------------------------------------------------------- telas */
function envioEmAndamento() {
  /* Ha' algo escolhido/digitado na tela de envio que o redesenho apagaria? */
  /* Idem na area unica: se o operador esta' DIGITANDO o nome de uma camera, o redesenho do timer
     devolveria o nome antigo no meio da digitacao (0.12.0). */
  if (A.tela === 'empresas') {
    const foco = document.activeElement;
    return !!(foco && foco.classList && foco.classList.contains('nome-camera'));
  }
  if (A.tela !== 'envios') return false;
  const arq = document.getElementById('env-arquivo');
  if (arq && arq.files && arq.files.length) return true;
  for (const id of ['env-rotulo', 'env-url']) {
    const e = document.getElementById(id);
    if (e && (e.value || '').trim()) return true;
  }
  return false;
}

/* O que o usuário estava vendo, para devolver depois do redesenho: a rolagem da área e o campo em foco
   (com a posição do cursor). Sem isto um redesenho no meio do trabalho "pisca" e joga o usuário para o
   topo da tela (dono, 26/11/2026). A chave do campo vem do dono mais próximo com marcador estável
   (`[data-cam]`/`[data-emb]`) — sem isso, dez cartões com `[data-papel="tipo"]` apontariam para o 1º. */
function chaveDoCampo(a, tela) {
  const partes = [];
  let no = a;
  while (no && no !== tela && no.dataset) {
    if (no.dataset.cam) partes.unshift('[data-cam="' + no.dataset.cam + '"]');
    else if (no.dataset.emb) partes.unshift('[data-emb="' + no.dataset.emb + '"]');
    no = no.parentElement;
  }
  if (a.id) partes.push('#' + a.id);
  else if (a.dataset && a.dataset.papel) partes.push('[data-papel="' + a.dataset.papel + '"]');
  else if (a.className && String(a.className).trim()) partes.push('.' + String(a.className).trim().split(/\s+/)[0]);
  else return '';
  return partes.join(' ');
}

function guardarOLhar(tela) {
  const m = { topo: tela.scrollTop || 0, foco: '', inicio: null, fim: null };
  const a = document.activeElement;
  if (a && a !== document.body && tela.contains(a)) {
    m.foco = chaveDoCampo(a, tela);
    try { m.inicio = a.selectionStart; m.fim = a.selectionEnd; } catch (e) {}
  }
  return m;
}

function devolverOLhar(tela, m) {
  if (!m) return;
  tela.scrollTop = m.topo;
  if (!m.foco) return;
  let alvo = null;
  try { alvo = tela.querySelector(m.foco); } catch (e) { alvo = null; }
  if (!alvo || !alvo.focus) return;
  alvo.focus();
  if (m.inicio !== null && m.inicio !== undefined && alvo.setSelectionRange) {
    try { alvo.setSelectionRange(m.inicio, m.fim); } catch (e) {}
  }
}

function desenhar(forcado) {
  /* NAO repinta a tela de envio enquanto o operador esta' preenchendo: o redesenho recria os campos e
     o que ele digitou/escolheu se perde (medido 18/11/2026: o rotulo digitado sumia e o "Comprimir e
     medir" respondia "escolha o arquivo de video" com o arquivo ja' escolhido). As listas continuam
     se atualizando sozinhas pelo timer delas. Trocar de tela pelo menu manda `forcado` e passa. */
  if (!forcado && envioEmAndamento()) { statusAtualizar('segurando a tela: você está preenchendo o envio'); return; }
  const [titulo, sub] = SUBS[A.tela] || SUBS.painel;
  $('titulo-tela').textContent = titulo; $('sub-tela').textContent = sub;
  const tela = $('tela');
  // O redesenho continua recriando a tela, mas o que o usuario estava vendo volta (rolagem e foco).
  const olhar = guardarOLhar(tela);
  limpar(tela);
  if (timerEnvios) { clearInterval(timerEnvios); timerEnvios = null; }
  if (timerTempo) { clearInterval(timerTempo); timerTempo = null; }
  if (timerProducao) { clearInterval(timerProducao); timerProducao = null; }
  /* Menu e despacho são a MESMA lista (dono, 25/11/2026: nada de tela sem função): as telas antigas
     (clientes/embarcacoes/cameras/producao/tempo/analises/marcas) saíram — o que elas faziam vive
     dentro de "Empresas e configuração" e do "Monitoramento (frota)". */
  const despacho = { empresas: telaEmpresas, frota: telaFrota,
    painel: telaPainel, fases: telaFases, medicoes: telaMedicoes, decisoes: telaDecisoes,
    evidencias: telaEvidencias, documentos: telaDocumentos,
    licencas: telaLicencas, usuarios: telaUsuarios, auditoria: telaAuditoria, trilha: telaTrilha,
    envios: telaEnvios,
    saude_bordo: telaSaudeDoBordo, saude: telaSaude };
  const construida = (despacho[A.tela] || telaPainel)(tela);
  // Telas que buscam dados são assíncronas: a olhada só volta depois que os cartões existem na tela.
  if (construida && typeof construida.then === 'function') construida.then(() => devolverOLhar(tela, olhar));
  else devolverOLhar(tela, olhar);
}

function telaPainel(t) {
  const d = A.resumo || {};
  const fases = d.fases || [];
  const cartoes = document.createElement('div'); cartoes.className = 'cartoes';
  cartoes.appendChild(cartao('Fases concluídas', `${fases.filter((f) => f.status === 'concluida').length}/${fases.length}`, 'só fecha com evidência'));
  cartoes.appendChild(cartao('Em andamento', fases.filter((f) => f.status === 'em andamento').length, 'fases ativas'));
  cartoes.appendChild(cartao('Medições', (d.medicoes || []).length, 'com fonte e comando'));
  cartoes.appendChild(cartao('Decisões', (d.decisoes || []).length, 'registro do sistema'));
  cartoes.appendChild(cartao('Câmeras no ar', `${A.cameras.filter((c) => c.no_ar).length}/${A.cameras.length}`, 'estado do lado terra'));
  cartoes.appendChild(cartao('Eventos de análise', (d.eventos || []).length, 'Fase 5'));
  t.appendChild(cartoes);
  t.appendChild(tabela([{ rotulo: 'Fase', campo: 'nome' }, { rotulo: 'Prio', campo: 'prioridade' },
    { rotulo: 'Status', campo: 'status' }, { rotulo: 'Critério de aceite', campo: 'criterio_aceite' },
    { rotulo: 'Evidência', campo: 'evidencia' }], fases, 'nenhuma fase cadastrada'));
}

function telaFases(t) {
  const d = A.resumo || {};
  t.appendChild(tabela([{ rotulo: '#', campo: 'numero' }, { rotulo: 'Fase', campo: 'nome' }, { rotulo: 'Prioridade', campo: 'prioridade' },
    { rotulo: 'Status', campo: 'status' }, { rotulo: 'Critério de aceite', campo: 'criterio_aceite' }], d.fases || [], 'nenhuma fase'));
}

function telaMedicoes(t) {
  const caixa = document.createElement('div'); caixa.className = 'caixa-form';
  const h = document.createElement('h2'); h.textContent = 'Registrar medição'; caixa.appendChild(h);
  const linha = document.createElement('div'); linha.className = 'linha-form'; caixa.appendChild(linha);
  const v = campo(linha, 'm-valor', 'Valor', '');
  const f = campo(linha, 'm-fonte', 'Fonte', '');
  const dt_ = campo(linha, 'm-data', 'Data', new Date().toISOString().slice(0, 10));
  const hw = campo(linha, 'm-hw', 'Hardware/versão', 'bancada');
  const cmd = campo(linha, 'm-comando', 'Comando', '');
  const onde = document.createElement('div'); caixa.appendChild(onde);
  caixa.appendChild(botao('Gravar medição', 'marca', async () => {
    const r = await api('/api/medicoes', { method: 'POST', body: JSON.stringify({ valor: v.value, fonte: f.value, data: dt_.value,
      hardware_versao: hw.value, comando: cmd.value, fase_id: 'fase-1a' }) });
    await atualizar();
    mostrarRecado(r.ok ? 'medição gravada (id ' + r.corpo.id + ')' : 'recusada: ' + motivoDoErro(r), !r.ok);
  }));
  t.appendChild(caixa);
  t.appendChild(tabela([{ rotulo: 'Valor', campo: 'valor' }, { rotulo: 'Fonte', campo: 'fonte' }, { rotulo: 'Data', campo: 'data' },
    { rotulo: 'Hardware/versão', campo: 'hardware_versao' }, { rotulo: 'Comando', campo: 'comando' }], (A.resumo || {}).medicoes || []));
}

function telaDecisoes(t) {
  const caixa = document.createElement('div'); caixa.className = 'caixa-form';
  const h = document.createElement('h2'); h.textContent = 'Registrar decisão (ADR)'; caixa.appendChild(h);
  const linha = document.createElement('div'); linha.className = 'linha-form'; caixa.appendChild(linha);
  const ti = campo(linha, 'd-titulo', 'Título', '');
  const da = campo(linha, 'd-data', 'Data', new Date().toISOString().slice(0, 10));
  const tx = campo(linha, 'd-texto', 'Decisão', '');
  const onde = document.createElement('div'); caixa.appendChild(onde);
  caixa.appendChild(botao('Registrar decisão', 'marca', async () => {
    const r = await api('/api/decisoes', { method: 'POST', body: JSON.stringify({ titulo: ti.value, data: da.value, texto: tx.value }) });
    await atualizar();
    mostrarRecado(r.ok ? 'decisão registrada (id ' + r.corpo.id + ')' : 'recusada: ' + motivoDoErro(r), !r.ok);
  }));
  t.appendChild(caixa);
  t.appendChild(tabela([{ rotulo: 'Data', campo: 'data' }, { rotulo: 'Título', campo: 'titulo' },
    { rotulo: 'Decisão', campo: 'texto' }, { rotulo: 'Autor', campo: 'autor' }], (A.resumo || {}).decisoes || [], 'nenhuma decisão registrada'));
}

function telaEvidencias(t) {
  t.appendChild(tabela([{ rotulo: 'Fase', campo: 'fase_id' }, { rotulo: 'Caminho', campo: 'caminho' },
    { rotulo: 'Descrição', campo: 'descricao' }, { rotulo: 'Data', campo: 'data' }], (A.resumo || {}).evidencias || []));
}

function telaDocumentos(t) {
  t.appendChild(tabela([{ rotulo: 'Documento', campo: 'titulo' }, { rotulo: 'Versão', campo: 'versao' },
    { rotulo: 'Status', campo: 'status' }, { rotulo: 'Atualizado', campo: 'atualizado_em' },
    { rotulo: 'PDF', valor: (l) => { const a = document.createElement('a'); a.href = '/api/relatorios/' + l.slug + '.pdf';
      a.target = '_blank'; a.rel = 'noopener'; a.textContent = 'exportar PDF'; return a; } }], (A.resumo || {}).documentos || []));
}

function telaClientes(t) {
  if (A.usuario.papel === 'admin') {
    const caixa = document.createElement('div'); caixa.className = 'caixa-form';
    caixa.appendChild(Object.assign(document.createElement('h2'), { textContent: 'Novo cliente (armador)' }));
    const linha = document.createElement('div'); linha.className = 'linha-form'; caixa.appendChild(linha);
    const id = campo(linha, 'c-id', 'Identificador (ex.: armador-x)', '');
    const nome = campo(linha, 'c-nome', 'Nome', '');
    const onde = document.createElement('div'); caixa.appendChild(onde);
    caixa.appendChild(botao('Cadastrar cliente', 'marca', async () => {
      const r = await api('/api/clientes', { method: 'POST', body: JSON.stringify({ id: id.value.trim(), nome: nome.value }) });
      await atualizar();
      mostrarRecado(r.ok ? 'cliente cadastrado: ' + r.corpo.id : 'recusado: ' + motivoDoErro(r), !r.ok);
    }));
    t.appendChild(caixa);
  }
  /* O ENDERECO que vai junto com o acesso do cliente (plano, Fase 1 P1): quem recebe o login recebe o
     link da tela — o cliente so' abre o endereco, sem manual e sem instalar nada. */
  const endCliente = document.createElement('p'); endCliente.className = 'nota'; endCliente.id = 'end-cliente';
  const urlCliente = location.origin + '/app/';
  endCliente.appendChild(Object.assign(document.createElement('b'),
    { textContent: 'Endereço da tela do cliente (manda junto com o acesso — não instala nada): ' }));
  endCliente.appendChild(Object.assign(document.createElement('code'), { textContent: urlCliente }));
  endCliente.appendChild(document.createTextNode(' '));
  endCliente.appendChild(botao('copiar endereço', 'mini', async () => {
    try { await navigator.clipboard.writeText(urlCliente); mostrarRecado('endereço copiado: ' + urlCliente, false); }
    catch (e) { mostrarRecado('não consegui copiar — selecione o endereço e copie na mão', true); }
  }));
  t.appendChild(endCliente);
  t.appendChild(tabela([{ rotulo: 'Cliente', campo: 'nome' }, { rotulo: 'Identificador', campo: 'id' },
    { rotulo: 'Embarcações', campo: 'embarcacoes' }, { rotulo: 'Usuários', campo: 'usuarios' },
    { rotulo: 'Ativo', valor: (l) => (l.ativo ? 'sim' : 'não') }], A.clientes, 'nenhum cliente cadastrado'));
}

function telaEmbarcacoes(t) {
  if (A.usuario.papel === 'admin') {
    const caixa = document.createElement('div'); caixa.className = 'caixa-form';
    caixa.appendChild(Object.assign(document.createElement('h2'), { textContent: 'Nova embarcação' }));
    const linha = document.createElement('div'); linha.className = 'linha-form'; caixa.appendChild(linha);
    const id = campo(linha, 'e-id', 'Identificador (ex.: psv-01)', '');
    const cli = campo(linha, 'e-cliente', 'Cliente (identificador)', '');
    const nome = campo(linha, 'e-nome', 'Nome da embarcação', '');
    const imo = campo(linha, 'e-imo', 'IMO', '');
    const onde = document.createElement('div'); caixa.appendChild(onde);
    caixa.appendChild(botao('Cadastrar embarcação', 'marca', async () => {
      const r = await api('/api/embarcacoes', { method: 'POST', body: JSON.stringify({ id: id.value.trim(), cliente_id: cli.value.trim(), nome: nome.value, imo: imo.value }) });
      await atualizar();
      mostrarRecado(r.ok ? 'embarcação cadastrada: ' + r.corpo.id : 'recusado: ' + motivoDoErro(r), !r.ok);
    }));
    t.appendChild(caixa);
  }
  t.appendChild(tabela([{ rotulo: 'Embarcação', campo: 'nome' }, { rotulo: 'Identificador', campo: 'id' },
    { rotulo: 'Cliente', campo: 'cliente_id' }, { rotulo: 'IMO', campo: 'imo' }, { rotulo: 'Estado', campo: 'estado' }],
    A.embarcacoes, 'nenhuma embarcação'));
}

/* ------------------------------------------- LICENÇAS DO PC DE CAPTURA (dono, 19/11/2026)
   "quero apenas instalar o app no computador de captura, inserir a chave da licença e assim fazer a
   conexão com a empresa e embarcação cadastradas, e a licença pode ser configurável por tempo ou
   indeterminado". Aqui o admin gera a chave de UMA embarcação, vê e copia de novo (pedido do dono),
   muda o prazo e o número de PCs (ajustável) e revoga. O computador de captura só digita a chave. */
function telaLicencas(t) {
  const nota = document.createElement('p'); nota.className = 'nota';
  nota.appendChild(Object.assign(document.createElement('b'), { textContent: 'Como funciona: ' }));
  nota.appendChild(document.createTextNode('no computador de captura, abra o app e digite a chave — '
    + 'ele passa a capturar as câmeras daquela embarcação, sem gerar instalador próprio. A licença vale '
    + 'por tempo (com data) ou sem prazo (indeterminada). Quantos PCs podem usar a mesma licença é '
    + 'ajustável. Sem internet por dias o bordo continua funcionando normalmente: o corte é só por '
    + 'vencimento ou revogação.'));
  t.appendChild(nota);

  // A CHAVE e' do admin (dono, 19/11/2026): quem nao e' admin nao gera, nao ve' e nao copia — a rota
  // tambem recusa, esta tela so' nao mente para o operador.
  if (A.usuario.papel !== 'admin') {
    t.appendChild(recado('Somente o administrador do sistema gera e vê as licenças do PC de captura.', true));
    return;
  }

  {
    const caixa = document.createElement('div'); caixa.className = 'caixa-form';
    caixa.appendChild(Object.assign(document.createElement('h2'), { textContent: 'Nova licença' }));
    const linha = document.createElement('div'); linha.className = 'linha-form'; caixa.appendChild(linha);

    const dEmb = document.createElement('div');
    const lEmb = document.createElement('label'); lEmb.textContent = 'Embarcação';
    const sel = document.createElement('select');
    for (const e of A.embarcacoes) {
      const o = document.createElement('option'); o.value = e.id;
      o.textContent = (e.nome || e.id) + ' — ' + e.id; sel.appendChild(o);
    }
    dEmb.appendChild(lEmb); dEmb.appendChild(sel); linha.appendChild(dEmb);

    const dTipo = document.createElement('div');
    const lTipo = document.createElement('label'); lTipo.textContent = 'Validade';
    const tipo = document.createElement('select');
    for (const [v, txt] of [['indeterminada', 'sem prazo (indeterminada)'], ['ate', 'até uma data']]) {
      const o = document.createElement('option'); o.value = v; o.textContent = txt; tipo.appendChild(o);
    }
    dTipo.appendChild(lTipo); dTipo.appendChild(tipo); linha.appendChild(dTipo);

    const dData = document.createElement('div');
    const lData = document.createElement('label'); lData.textContent = 'Vence em';
    const data = document.createElement('input'); data.type = 'date'; data.disabled = true;
    dData.appendChild(lData); dData.appendChild(data); linha.appendChild(dData);
    tipo.addEventListener('change', () => { data.disabled = tipo.value !== 'ate'; });

    const maquinas = campo(linha, 'lic-maquinas', 'PCs com esta licença (registro, sem limite)', '1');
    maquinas.type = 'number'; maquinas.min = '1';

    caixa.appendChild(botao('Gerar chave', 'marca', async () => {
      const corpo = { embarcacao_id: sel.value, validade_tipo: tipo.value,
        validade_em: tipo.value === 'ate' ? data.value : '', maquinas_max: Number(maquinas.value || 1) };
      const r = await api('/api/licencas', { method: 'POST', body: JSON.stringify(corpo) });
      await atualizar();
      if (r.ok) mostrarRecado('licença criada para ' + r.corpo.embarcacao_id + ' — chave: ' + r.corpo.chave
        + ' (digite esta chave no computador de captura)', false);
      else mostrarRecado('recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), true);
    }));
    t.appendChild(caixa);
  }

  if (!A.licencas.length) {
    const vazio = document.createElement('p'); vazio.className = 'nota';
    vazio.textContent = 'Nenhuma licença gerada ainda. O computador de captura só entra no sistema depois de digitar uma chave daqui.';
    t.appendChild(vazio);
    return;
  }
  for (const l of A.licencas) t.appendChild(cartaoLicenca(l));
}

function cartaoLicenca(l) {
  const caixa = document.createElement('div'); caixa.className = 'caixa-form';
  const h = document.createElement('h2');
  h.textContent = (l.embarcacao_nome || l.embarcacao_id) + (l.cliente_nome ? ' · ' + l.cliente_nome : '')
    + ' — ' + l.embarcacao_id;
  caixa.appendChild(h);

  const linha = document.createElement('div'); linha.className = 'linha-form';
  const codigo = document.createElement('code');
  codigo.textContent = l.chave; codigo.style.cssText = 'font-size:15px;letter-spacing:1px;user-select:all';
  linha.appendChild(codigo);
  linha.appendChild(botao('copiar chave', 'mini', async () => {
    try { await navigator.clipboard.writeText(l.chave); mostrarRecado('chave copiada: ' + l.chave, false); }
    catch (e) { mostrarRecado('não consegui copiar — selecione a chave e copie na mão', true); }
  }));
  caixa.appendChild(linha);

  const ficha = document.createElement('p'); ficha.className = 'nota';
  ficha.textContent = 'Validade: ' + (l.validade_tipo === 'ate' ? 'até ' + l.validade_em : 'indeterminada (sem prazo)')
    + ' · estado: ' + (l.texto || l.estado) + ' · PCs com esta licença: ' + l.maquinas_em_uso + ' (sem limite)'
    + (l.maquinas_usadas.length ? ' (' + l.maquinas_usadas.map((m) => m.maquina).join(', ') + ')' : '')
    + (l.ultimo_uso_em ? ' · último uso em ' + l.ultimo_uso_em : ' · ainda não foi usada')
    + (l.criada_por ? ' · criada por ' + l.criada_por : '');
  caixa.appendChild(ficha);

  const acoes = document.createElement('div'); acoes.className = 'linha-form';
  acoes.appendChild(botao('prazo e PCs (registro)', 'mini', () => editarLicenca(caixa, l)));
  if (l.status === 'revogada') acoes.appendChild(botao('reativar', 'mini', () => agirLicenca('reativar', l, {})));
  else acoes.appendChild(botao('revogar', 'mini', () => agirLicenca('revogar', l, { motivo: 'revogada pelo admin' })));
  acoes.appendChild(botao('gerar outra chave', 'mini', () => agirLicenca('reemitir', l, {})));
  // 075 D15/RN-37 (dono, 29/12/2026): *"incluir rotação do token da bancada, porque quem baixa o
  // instalador leva essa credencial"*. O token de ingestão desta embarcação é SUBSTITUÍDO — o que
  // viajou dentro do instalador para de valer, e as duas pontas retomam o novo pela chave.
  acoes.appendChild(botao('rotacionar token de ingestão', 'mini', async () => {
    if (!confirm('Rotacionar o token de ingestão desta embarcação?\n\nO token antigo para de valer — quem '
      + 'baixou o instalador levava essa credencial. O PC de captura e o lado terra retomam o novo pela ' +
      'chave no próximo boot ou na próxima entrega.')) return;
    await agirLicenca('rotacionar_token', l, {});
  }));
  caixa.appendChild(acoes);
  return caixa;
}

async function agirLicenca(acao, l, corpo) {
  const r = await api('/api/licencas/' + l.id + '/' + acao, { method: 'POST', body: JSON.stringify(corpo || {}) });
  await atualizar();
  const nova = (r.corpo && r.corpo.chave) ? (' — chave nova: ' + r.corpo.chave) : '';
  mostrarRecado(acao + ': ' + (r.ok ? 'ok' + nova : ((r.corpo && r.corpo.erro) || motivoDoErro(r))), !r.ok);
}

function editarLicenca(caixa, l) {
  const antigo = caixa.querySelector('.form-licenca'); if (antigo) antigo.remove();
  const f = document.createElement('div'); f.className = 'form-licenca';
  const linha = document.createElement('div'); linha.className = 'linha-form'; f.appendChild(linha);
  const tipo = document.createElement('select');
  for (const [v, txt] of [['indeterminada', 'sem prazo (indeterminada)'], ['ate', 'até uma data']]) {
    const o = document.createElement('option'); o.value = v; o.textContent = txt;
    if ((l.validade_tipo || 'indeterminada') === v) o.selected = true; tipo.appendChild(o);
  }
  linha.appendChild(tipo);
  const data = document.createElement('input'); data.type = 'date'; data.value = l.validade_em || '';
  data.disabled = tipo.value !== 'ate'; linha.appendChild(data);
  tipo.addEventListener('change', () => { data.disabled = tipo.value !== 'ate'; });
  const n = document.createElement('input'); n.type = 'number'; n.min = '1'; n.value = String(l.maquinas_max || 1);
  n.title = 'registro de quantos PCs usam esta licença (nao limita)'; linha.appendChild(n);
  f.appendChild(botao('salvar', 'mini', async () => {
    const r = await api('/api/licencas/' + l.id + '/atualizar', { method: 'POST',
      body: JSON.stringify({ validade_tipo: tipo.value, validade_em: data.value, maquinas_max: Number(n.value || 1) }) });
    await atualizar();
    mostrarRecado(r.ok ? 'licença atualizada (prazo: ' + tipo.value + ' ' + data.value + '; PCs no registro: ' + n.value + ')'
      : 'recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), !r.ok);
  }));
  caixa.appendChild(f);
}

function telaCameras(t) {
  const fmt = (v, casas) => (v === null || v === undefined) ? '—'
    : Number(v).toLocaleString('pt-BR', { maximumFractionDigits: casas === undefined ? 2 : casas });
  if (A.usuario.papel === 'admin' || A.usuario.papel === 'operador') {
    const caixa = document.createElement('div'); caixa.className = 'caixa-form';
    caixa.appendChild(Object.assign(document.createElement('h2'), { textContent: 'Câmera: onde ela está e por onde entra' }));
    const aviso = document.createElement('div'); aviso.className = 'nota';
    /* D1 do dono (25/11/2026): "não vamos poder inserir nem o ip no admin, o cadastro das câmeras ip
       terão que ser no app de captura". Aqui NÃO há mais campo de IP: o endereço da câmera de rede é
       cadastrado no painel do bordo, e a senha vive no arquivo de segredo daquela máquina. O lado
       terra nunca recebe nem o IP nem a senha. */
    aviso.textContent = 'O endereço (IP) de uma câmera de rede é cadastrado NO PC DE CAPTURA, no painel ' +
      'do bordo — nunca aqui: nem o IP nem a senha sobem para o lado terra. As câmeras de HDMI/USB ' +
      'aparecem sozinhas pela varredura.';
    caixa.appendChild(aviso);
    /* O cadastro desta máquina sobe sozinho no lado terra (ao cadastrar e ao subir o servidor local).
       Este botão existe para o caso da câmera que já estava cadastrada antes disso: sem ele a linha
       fica só no banco local e o app do cliente não mostra nada ("cadastrei cam-01 e não aparece"). */
    const caixaPub = document.createElement('div'); caixaPub.className = 'caixa-form'; caixaPub.id = 'cam-publicacao';
    caixa.appendChild(caixaPub);
    /* Este quadro é o que faltava quando o dono perguntou "por que minha câmera não aparece?":
       o anúncio do cadastro ao lado terra falhava SÓ no arquivo de log repasse-<fluxo>.log. Aqui a
       tela mostra, por câmera, se o cadastro está publicado no lado terra e, quando não está, o motivo. */
    const puxarPublicacao = async () => {
      const r = await api('/api/publicacao');
      const p = (r.ok && r.corpo) || {}; const an = p.anuncio || {};
      caixaPub.innerHTML = '';
      caixaPub.appendChild(Object.assign(document.createElement('h2'),
        { textContent: 'No lado terra — é isso que o cliente e o "Tempo real" mostram' }));
      const nota = document.createElement('div'); nota.className = 'nota';
      /* No proprio lado terra nao existe "publicar": o cadastro local JA' e' o que as telas leem.
         Sem esta linha a tela acusava TODA camera como nao publicada, com motivo falso (medido na VPS). */
      nota.textContent = an.sou_o_lado_terra
        ? 'esta máquina é o lado terra: o cadastro daqui é o que a tela do cliente e o "Tempo real" já leem'
        : (an.de_pe
          ? 'anúncio de pé: lado terra ' + (an.lado_terra || '?') + ' · embarcação ' + (an.embarcacao || '—')
          : 'anúncio NÃO está de pé — falta ' + ((an.faltando || []).join(', ') || 'o ambiente do pacote')
            + '. Sem ele o cadastro da câmera não sai desta máquina e ela não aparece na tela do cliente.');
      caixaPub.appendChild(nota);
      const linhasPub = (p.cameras || []).map((c) => ({
        rotulo: c.rotulo || c.fluxo_id, publicado: c.publicado ? 'publicado' : 'não',
        motivo: c.motivo || '—', quando: c.em ? String(c.em).replace('T', ' ') : '—',
      }));
      caixaPub.appendChild(tabela([{ rotulo: 'Câmera', campo: 'rotulo' },
        { rotulo: 'No lado terra', campo: 'publicado' }, { rotulo: 'Motivo', campo: 'motivo' },
        { rotulo: 'Última tentativa', campo: 'quando' }], linhasPub, 'nenhuma câmera cadastrada'));
      caixaPub.appendChild(botao('Publicar agora (todas as câmeras)', 'mini', async () => {
        const rr = await api('/api/publicacao', { method: 'POST', body: JSON.stringify({}) });
        const pp = (rr.corpo || {});
        mostrarRecado(rr.ok ? 'publicado no lado terra: ' + (pp.publicadas ?? 0) + '/' + (pp.total ?? 0)
          : 'não publiquei: ' + JSON.stringify((pp.anuncio && pp.anuncio.faltando) || pp), !rr.ok);
        await puxarPublicacao();
      }));
    };
    puxarPublicacao();
    /* A DIVERGENCIA DE ID (074/F5 — dono, 28/12/2026): *"mostrar a linha NOMEADA como divergencia na
       grade do terra, sem sessao e sem timer"*. Quando o terra pede uma camera que o bordo NAO tem (a
       grade antiga pedia cam-01/cam-02 de uma maquina que publica outros IDs), a linha aparece com o NOME
       e o motivo — nao some, e nada de sessao nem de contador: e' so' a declaracao do bordo. */
    const caixaDiv = document.createElement('div'); caixaDiv.className = 'caixa-form'; caixaDiv.id = 'cam-divergencia';
    caixa.appendChild(caixaDiv);
    (async () => {
      const rs = await api('/api/saude-do-bordo');
      caixaDiv.innerHTML = '';
      const linhas = [];
      for (const e of ((rs.ok && rs.corpo && rs.corpo.embarcacoes) || [])) {
        for (const d of (((e.atual || {}).divergencias_de_id) || [])) {
          if (!d || !d.camera) continue;
          linhas.push({ camera: d.camera, embarcacao: e.nome || e.embarcacao_id || '—',
            divergencia: 'DIVERGENCIA DE ID', motivo: d.motivo || 'camera inexistente neste bordo',
            desde: d.em ? String(d.em).replace('T', ' ') : '—' });
        }
      }
      if (!linhas.length) return;
      caixaDiv.appendChild(Object.assign(document.createElement('h2'),
        { textContent: 'Divergência de ID — o bordo não tem esta câmera' }));
      const nota = document.createElement('div'); nota.className = 'nota';
      nota.textContent = 'a linha abaixo é o que o computador de captura DECLAROU: ele pede uma câmera ' +
        'que não existe nesta máquina. Sem sessão e sem timer — a linha só nomeia a divergência; ' +
        'para sumir, alinhe os IDs das duas pontas (o cadastro da câmera).';
      caixaDiv.appendChild(nota);
      /* A tabela e' montada a mao porque CADA LINHA leva `data-divergencia-id` com o NOME da camera que o
         terra pediu (e' a "linha NOMEADA" do dono) — e o corpo nao tem sessao nem timer. */
      const colunas = ['Câmera pedida pelo terra', 'Embarcação', 'Motivo declarado', 'Desde'];
      const tab = document.createElement('table');
      const thead = document.createElement('thead'); const trh = document.createElement('tr');
      for (const c of colunas) trh.appendChild(Object.assign(document.createElement('th'), { textContent: c }));
      thead.appendChild(trh); tab.appendChild(thead);
      const tb = document.createElement('tbody');
      for (const l of linhas) {
        const tr = document.createElement('tr'); tr.setAttribute('data-divergencia-id', l.camera);
        for (const v of [l.camera, l.embarcacao, l.divergencia + ': ' + l.motivo, l.desde]) {
          tr.appendChild(Object.assign(document.createElement('td'), { textContent: v }));
        }
        tb.appendChild(tr);
      }
      tab.appendChild(tb); caixaDiv.appendChild(tab);
    })();
    t.appendChild(caixa);
  }
  const interno = (A.camerasInterno && A.camerasInterno.cameras) || [];
  const porId = {};
  for (const c of interno) porId[c.id] = c;
  /* O admin vê TODAS as câmeras (inclusive as desativadas — senão não teria como religar); o
     cliente só vê as ativas, e nesse caso cai na lista dele. A tela diz a situação de cada uma. */
  const vivo = {};
  for (const c of (A.cameras || [])) vivo[c.id] = c;
  const linhas = interno.length
    ? interno.map((c) => Object.assign({}, c, { viva: vivo[c.id] || null }))
    : (A.cameras || []).map((c) => Object.assign({}, porId[c.id] || {}, { viva: c, id: c.id, rotulo: c.rotulo }));
  const situacao = (l) => (!l.ativo ? 'desativada' : (l.viva && l.viva.no_ar ? 'no ar' : 'fora do ar'));
  /* A medição de qualidade do fluxo ao vivo é feita na máquina que TEM a fonte crua (o PC de
     captura) e chega aqui pelo anúncio autenticado do bordo: a tela mostra o último número com a
     idade, porque SSIM sem "medida quando" não diz se o ajuste medido ainda é o que está no ar. */
  const qualDe = (l) => (A.qualidadeFluxos || {})[l.fluxo_id || l.id] || null;
  const horaCurta = (iso) => (iso ? String(iso).replace('T', ' ').slice(11, 19) : '—');
  /* O que a máquina de captura declarou do envio que está no ar — e, quando não declarou, o que ela
     TENTOU (declaração recusada mostra o motivo em vez de sumir na tela). */
  const declaradoDe = (l) => (A.declaradoFluxos || {})[l.fluxo_id || l.id] || null;
  const textoDeclarado = (l) => {
    const d = declaradoDe(l);
    if (!d) {
      const sem = (A.declaradoSemFluxos || []).find((x) => x.fluxo_id === (l.fluxo_id || l.id));
      const t = sem && sem.ultima_tentativa;
      if (t && !t.aceito) return 'NAO declarado · tentou ' + horaCurta(t.em) + ' e foi recusada (' + (t.motivo || 'sem motivo') + ')';
      if (t) return 'NAO declarado · ultimo anuncio ' + horaCurta(t.em) + ' chegou sem os numeros';
      return 'NAO declarado (o PC de captura nao informou)';
    }
    return fmt(d.bitrate_saida_kbps) + ' kbps declarado'
      + (d.bitrate_entrada_kbps ? ' de ' + fmt(d.bitrate_entrada_kbps) + ' kbps' : '')
      + (d.corte_pct === null || d.corte_pct === undefined ? '' : ' · corte ' + fmt(d.corte_pct) + '%')
      + (d.resolucao ? ' · ' + d.resolucao : '') + (d.fps ? ' · ' + fmt(d.fps, 0) + ' fps' : '')
      + (d.estado ? ' · ' + d.estado : '') + ' · declarado ' + horaCurta(d.declarado_em);
  };
  const textoQualidade = (l) => {
    const q = qualDe(l);
    if (!q) return '— (não medida ainda)';
    const idade = (q.idade_s === null || q.idade_s === undefined) ? ''
      : ' · medida ' + (Math.abs(q.idade_s) < 90 ? Math.round(Math.abs(q.idade_s)) + ' s atrás'
        : Math.round(Math.abs(q.idade_s) / 60) + ' min atrás');
    return fmt(q.ssim, 4) + (q.passa ? '' : ' ⚠ abaixo do piso ' + fmt(q.piso_aceito, 4))
      + ' · ajuste ' + (q.ajuste || '—') + idade
      + (q.passa === false && q.alvo_sugerido ? ' · sugerido: ' + q.alvo_sugerido : '');
  };
  /* STAND-BY (dono, 19/11/2026): o sinal chega dividido (split) o tempo todo; nosso sistema transmite
     so' quando o cliente ativa. Onde a captura NAO e' desta maquina, a coluna diz isso com todas as
     letras — mostrar "pronta" aqui seria mentira, porque quem ve' o dispositivo e' o PC de bordo. */
  const NOME_STANDBY = { pronta: 'pronta (stand-by)', no_ar: 'no ar', em_uso: 'em uso por outro envio',
    ausente: 'AUSENTE (cabo/USB fora)', sem_dispositivo: 'sem entrada de captura desta maquina',
    por_endereco: 'por endereco (RTSP)' };
  const textoStandBy = (l) => {
    const p = A.prontidao;
    if (!p || !p.maquina_de_captura) return 'a bordo (quem informa e o PC de captura)';
    const c = (p.cameras || {})[l.id];
    if (!c) return '— (a camera nao esta nesta maquina)';
    const nome = NOME_STANDBY[c.estado] || c.estado || '—';
    return nome + (c.dispositivo ? ' · ' + c.dispositivo : '') + (c.motivo ? ' · ' + c.motivo : '');
  };
  t.appendChild(tabela([{ rotulo: 'Câmera', campo: 'rotulo' }, { rotulo: 'Fluxo', campo: 'fluxo_id' },
    { rotulo: 'Situação', valor: situacao },
    { rotulo: 'Stand-by (PC de captura)', valor: textoStandBy },
    { rotulo: 'Endereço (operação)', valor: (l) => { const c = porId[l.id] || {}; return c.ip ? c.ip + ':' + (c.porta || '554') + (c.canal ? ' · canal ' + c.canal : '') : '—'; } },
    { rotulo: 'Como o agente pega', valor: (l) => { const c = porId[l.id] || {}; return c.captura || '—'; } },
    { rotulo: 'Encoder', valor: (l) => { const e = (l.viva && l.viva.encoder) || {}; return [e.codec, e.resolucao, e.fps ? e.fps + ' fps' : '', e.bitrate].filter(Boolean).join(' · '); } },
    { rotulo: 'Qualidade (SSIM)', valor: textoQualidade },
    { rotulo: 'Declarado pelo PC de captura', valor: textoDeclarado },
    { rotulo: 'Qualidade enviada (só desta câmera)', valor: (l) => {
        /* Selecao FECHADA de taxa por camera (dono, 16/11/2026): 1500k/1200k/1000k/800k/500k/300k.
           Escolher aqui vale NO AR: o servidor reabre o envio SÓ desta câmera (~2 s) com a taxa nova.
           Abaixo do piso de qualidade o sistema só AVISA (não recusa) — a decisão é da operação. */
        const c = porId[l.id] || {};
        const caixa = document.createElement('div');
        caixa.style.display = 'flex'; caixa.style.gap = '.4rem'; caixa.style.alignItems = 'center';
        const sel = document.createElement('select');
        sel.className = 'mini';
        sel.title = 'Taxa de envio só desta câmera';
        for (const op of ['', ...ALVOS_DE_ENVIO_K]) {
          sel.appendChild(Object.assign(document.createElement('option'), {
            value: op, textContent: op ? op.replace('k', ' kbps') : 'padrão da tela',
            selected: (c.alvo || '') === op }));
        }
        // um alvo antigo (ex.: 2500k de antes da lista) continua visível, para não parecer "voltou ao padrão"
        if (c.alvo && !['', ...ALVOS_DE_ENVIO_K].includes(c.alvo)) {
          sel.appendChild(Object.assign(document.createElement('option'), { value: c.alvo, textContent: c.alvo + ' (fora da lista)', selected: true }));
        }
        caixa.appendChild(sel);
        const sug = qualDe(l);
        const dica = (sug && sug.passa === false) ? ' · abaixo do piso (⚠ ' + fmt(sug.ssim, 4) + ')' : '';
        caixa.appendChild(botao('aplicar', 'mini', async () => {
          const r = await api('/api/cameras/' + encodeURIComponent(l.id) + '/alvo',
            { method: 'POST', body: JSON.stringify({ alvo: sel.value }) });
          const d = r.corpo || {};
          mostrarRecado(r.ok ? ('qualidade de ' + l.rotulo + ' = ' + (d.alvo || 'padrão da tela')
            + ' — ' + (d.aplicado ? 'aplicada no ar (envio reaberto)' : (d.motivo || '')) + dica)
            : 'recusado: ' + JSON.stringify(d), !r.ok);
          if (r.ok) { A.camerasInterno = null; await atualizar(); }
        }));
        return caixa;
      } },
    { rotulo: 'Espectadores', valor: (l) => ((l.viva && l.viva.leitores) || 0) },
    { rotulo: 'Ação', valor: (l) => {
        const c = porId[l.id] || {};
        const cx = document.createElement('div');
        cx.style.display = 'flex'; cx.style.gap = '.4rem'; cx.style.flexWrap = 'wrap';
        cx.appendChild(botao(l.ativo ? 'desativar' : 'ativar', 'mini', async () => {
          if (l.ativo && !confirm('Desativar "' + l.rotulo + '"? Ela sai da tela do cliente; o histórico fica guardado.')) return;
          const r = await api('/api/cameras/' + encodeURIComponent(l.id) + '/ativo', { method: 'POST', body: JSON.stringify({ ativo: !l.ativo }) });
          mostrarRecado(r.ok ? (l.ativo ? 'câmera desativada — o cliente não vê mais' : 'câmera ativada de novo') : 'recusado: ' + motivoDoErro(r), !r.ok);
          if (r.ok) { A.camerasInterno = null; await atualizar(); }
        }));
        /* Editar EM OPERAÇÃO: muda só o RÓTULO. O endereço (IP/porta/canal) NÃO é editável aqui — o
           dono (25/11/2026): "não vamos poder inserir nem o ip no admin"; o endereço da câmera de rede
           é cadastrado no painel do bordo. */
        cx.appendChild(botao('editar', 'mini', async () => {
          const rot = prompt('Rótulo desta câmera (Enter mantém "' + l.rotulo + '"):', l.rotulo);
          if (rot === null) return;
          const corpo = {};
          if (rot.trim() && rot.trim() !== l.rotulo) corpo.rotulo = rot.trim();
          if (!Object.keys(corpo).length) { mostrarRecado('nada a mudar em ' + l.rotulo, true); return; }
          const r = await api('/api/cameras/' + encodeURIComponent(l.id) + '/editar',
            { method: 'POST', body: JSON.stringify(corpo) });
          const d = r.corpo || {};
          mostrarRecado(r.ok ? ('câmera ' + l.rotulo + ' editada: ' + (d.mudou || []).join(', ')
            + ' — ' + (d.aplicado ? 'fonte reaberta no ar' : (d.motivo || ''))) : 'recusado: ' + JSON.stringify(d), !r.ok);
          if (r.ok) { A.camerasInterno = null; await atualizar(); }
        }));
        /* Remover: a câmera que não é mais usada. Some daqui E da tela do cliente (o lado terra apaga
           o cadastro); os trechos e a auditoria ficam. Exige digitar "remover" para não ser engano. */
        cx.appendChild(botao('remover', 'mini', async () => {
          const conf = prompt('Remover "' + l.rotulo + '" de vez? Ela sai desta lista e da tela do cliente.\n' +
            'Os trechos já gravados e a auditoria continuam. Digite remover para confirmar:');
          if (conf === null) return;
          if (conf.trim().toLowerCase() !== 'remover') { mostrarRecado('remover cancelado (nada foi apagado)', true); return; }
          const r = await api('/api/cameras/' + encodeURIComponent(l.id) + '/remover', { method: 'POST', body: JSON.stringify({}) });
          const d = r.corpo || {};
          mostrarRecado(r.ok ? ('câmera ' + l.rotulo + ' removida — envio parado: ' + (d.envio_parado ? 'sim' : 'não estava no ar')
            + ' · lado terra: ' + (d.lado_terra && d.lado_terra.ok ? 'cadastro apagado' : JSON.stringify((d.lado_terra || {}).motivo || '')))
            : 'recusado: ' + JSON.stringify(d), !r.ok);
          if (r.ok) { A.camerasInterno = null; await atualizar(); }
        }));
        return cx;
      } }], linhas, 'nenhuma câmera cadastrada'));
  /* Comparar a MESMA cena em vários alvos: é assim que "está perdendo qualidade" vira número. A
     fonte precisa estar livre (a medição abre a câmera), então o envio tem que estar parado. */
  const caixaComp = document.createElement('div'); caixaComp.className = 'caixa-form';
  caixaComp.appendChild(Object.assign(document.createElement('h2'),
    { textContent: 'Comparar a mesma cena em 3 alvos (SSIM e nitidez)' }));
  const fluxosComp = document.createElement('select'); fluxosComp.id = 'comp-fluxo';
  for (const l of linhas) {
    fluxosComp.appendChild(Object.assign(document.createElement('option'),
      { value: l.fluxo_id || l.id, textContent: l.rotulo + ' (' + (l.fluxo_id || l.id) + ')' }));
  }
  const linhaComp = document.createElement('div'); linhaComp.className = 'linha-form';
  linhaComp.appendChild(fluxosComp);
  caixaComp.appendChild(linhaComp);
  const saidaComp = document.createElement('div'); saidaComp.className = 'sub'; saidaComp.id = 'comp-saida';
  caixaComp.appendChild(saidaComp);
  caixaComp.appendChild(botao('Comparar 1.500k / 2.500k / 4.000k', 'marca', async () => {
    saidaComp.textContent = 'gravando a mesma cena nos 3 alvos (a fonte precisa estar livre)...';
    const r = await api('/api/qualidade/comparar', { method: 'POST', body: JSON.stringify(
      { fluxo: fluxosComp.value, alvos: ['1500k', '2500k', '4000k'], segundos: 6 }) });
    const d = r.corpo || {};
    if (!r.ok) { saidaComp.textContent = 'não deu: ' + (d.erro || JSON.stringify(d)); return; }
    saidaComp.textContent = 'mesma cena, mesma fonte — clipes em ' + d.pasta + ' (CSV: ' + d.csv + ')';
    const tb = tabela([{ rotulo: 'Alvo', campo: 'alvo' },
      { rotulo: 'SSIM (vs. original sem perda)', valor: (x) => fmt(x.ssim, 4) },
      { rotulo: 'Nitidez (blur — menor é mais nítido)', valor: (x) => fmt(x.nitidez_blur, 4) },
      { rotulo: 'Tamanho', valor: (x) => fmt(x.mb) + ' MB' }], d.alvos || [], 'sem medição');
    caixaComp.appendChild(tb);
  }));
  caixaComp.appendChild(Object.assign(document.createElement('div'), { className: 'sub',
    textContent: 'O alvo escolhido aqui é o que a coluna "Alvo" grava na câmera: o número sozinho ' +
      'não decide por você — abra os clipes, veja a imagem e diga qual ainda serve.' }));
  t.appendChild(caixaComp);
}

function telaTempoReal(t) {
  const topo = document.createElement('div'); topo.className = 'caixa-form';
  topo.appendChild(Object.assign(document.createElement('h2'), { textContent: 'Streaming agora' }));
  const linha = document.createElement('div'); linha.className = 'linha-form'; topo.appendChild(linha);
  const resumo = document.createElement('div'); resumo.className = 'sub'; resumo.id = 'tempo-resumo';
  linha.appendChild(resumo);
  const tabelaBox = document.createElement('div');
  const dizer = (txt) => { resumo.textContent = txt; };
  t.appendChild(topo); t.appendChild(tabelaBox);

  const desenharAgora = (m) => {
    const tot = m.total || {};
    const fmt = (v, casas) => (v === null || v === undefined) ? '—' : Number(v).toLocaleString('pt-BR', { maximumFractionDigits: casas === undefined ? 2 : casas });
    const lk = m.link || {}; const net = m.latencia_internet || {};
    dizer('Atualizado ' + (m.em || '').slice(11, 19) + ' · ' + (tot.fluxos || 0) + ' fluxo(s) no ar · ' +
      'compressão agora: ' + fmt(tot.compressao_pct) + '% · ' +
      'entrada ' + fmt(tot.entrada_mbps, 3) + ' Mbps → saída ' + fmt(tot.saida_mbps, 3) + ' Mbps · ' +
      'economia ' + fmt(tot.economia_mbps, 3) + ' Mbps · enviado ' + fmt(tot.mb_enviados, 2) + ' MB / ' +
      '| internet local: ' + (net.disponivel ? fmt(net.ms_medio, 0) + ' ms (' + net.fonte + ')' : 'sem resposta') + ' · ' +
      'link (SRT): RTT ' + fmt(lk.rtt_ms, 2) + ' ms · capacidade ' + fmt(lk.capacidade_link_mbps, 2) + ' Mbps · ' +
      'atraso do buffer ' + fmt(lk.atraso_buffer_ms, 0) + ' ms · perda ' + fmt(lk.perda_recebida_pct, 2) + '% · ' +
      'qualidade mínima (SSIM): ' + ((tot.qualidade_min_ssim === null || tot.qualidade_min_ssim === undefined)
        ? 'não medida' : Number(tot.qualidade_min_ssim).toLocaleString('pt-BR', { minimumFractionDigits: 4, maximumFractionDigits: 4 }) +
          (tot.qualidade_min_ok ? '' : ' ⚠ abaixo do piso')));
    limpar(tabelaBox);
    const linhas = (m.fluxos || []).map((f) => ({
      fluxo: ((f.camera_rotulo && f.camera_rotulo !== f.fluxo_id)
        ? f.camera_rotulo + ' (' + f.fluxo_id + ')' : f.fluxo_id) +
        (f.sem_cadastro ? ' ⚠ fluxo no ar SEM CADASTRO — cadastre no PC de captura e publique no lado terra' : ''),
      vivo: !!f.vivo,
      comprimindo: f.vivo ? 'sim' : (f.erro ? 'ERRO: ' + f.erro : 'sem sinal'),
      entrada: (f.entrada_mbps === null ? '—' : fmt(f.entrada_mbps, 3) + ' Mbps' +
        ((f.entrada_fonte || '').indexOf('bruto') === 0 ? ' (bruto)' : '')),
      saida: (f.saida_mbps === null ? '—' : fmt(f.saida_mbps, 3) + ' Mbps'),
      compressao: (f.compressao_pct === null ? '—' : fmt(f.compressao_pct) + '%'),
      qualidade: (() => {
        const q = f.qualidade;
        if (!q || q.ssim === null || q.ssim === undefined) return '— (não medida)';
        const ssim = Number(q.ssim).toLocaleString('pt-BR', { minimumFractionDigits: 4, maximumFractionDigits: 4 });
        const piso = Number(q.piso).toLocaleString('pt-BR', { minimumFractionDigits: 4, maximumFractionDigits: 4 });
        return ssim + (q.passa ? ' ✔ (piso ' + piso + ')' : ' ⚠ abaixo do piso ' + piso) +
          (q.idade_s === null || q.idade_s === undefined ? '' : ' · medida ' +
            (q.idade_s < 90 ? Math.round(q.idade_s) + ' s atrás' : Math.round(q.idade_s / 60) + ' min atrás')) +
          ' · ajuste ' + (q.ajuste || '—');
      })(),
      economia: (f.economia_mbps === null ? '—' : fmt(f.economia_mbps, 3) + ' Mbps'),
      agora: (f.mbps_agora === null || f.mbps_agora === undefined ? '—' : fmt(f.mbps_agora, 3) + ' Mbps'),
      enviado: (f.mb_enviados === null || f.mb_enviados === undefined ? '—' : fmt(f.mb_enviados, 2) + ' MB'),
      fps: f.fps_agora === null || f.fps_agora === undefined ? '—' : fmt(f.fps_agora, 1),
      perdidos: f.perdidos === null || f.perdidos === undefined ? '—' : f.perdidos,
      leitores: f.leitores === null || f.leitores === undefined ? '—' : f.leitores,
      no_ar: (f.segundos_no_ar === null || f.segundos_no_ar === undefined ? '—' : Math.round(f.segundos_no_ar) + ' s')
    }));
    tabelaBox.appendChild(tabela([
      { rotulo: 'Fluxo', campo: 'fluxo' },
      { rotulo: 'Enviando', campo: 'comprimindo' },
      { rotulo: 'Entrada (original)', campo: 'entrada' },
      { rotulo: 'Saída (na rede)', campo: 'saida' },
      { rotulo: 'Compressão agora', campo: 'compressao' },
      { rotulo: 'Qualidade do vídeo (SSIM)', campo: 'qualidade' },
      { rotulo: 'Banda economizada', campo: 'economia' },
      { rotulo: 'Taxa agora', campo: 'agora' },
      { rotulo: 'Total enviado', campo: 'enviado' },
      { rotulo: 'fps', campo: 'fps' },
      { rotulo: 'Perdidos', campo: 'perdidos' },
      { rotulo: 'Espectadores', campo: 'leitores' },
      { rotulo: 'No ar há', campo: 'no_ar' },
      { rotulo: 'Câmera', valor: (l) => botao(l.vivo ? 'desligar' : 'ligar', 'mini', async () => {
          // desligar solta o dispositivo de captura (a camera "desliga" sem mexer em cabo);
          // ligar reabre com o ultimo ajuste dela. ONDE A CAPTURA NAO E' DESTA MAQUINA (lado terra) o
          // clique vira ORDEM para o bordo (dono, 19/11/2026): antes o lado terra tentava abrir dshow no
          // Linux e a tela respondia "Unknown input format: 'dshow'" / codigo 234.
          const r = await api('/api/cameras/' + (l.vivo ? 'desligar' : 'ligar'),
                              { method: 'POST', body: JSON.stringify({ camera_id: l.fluxo }) });
          const recado = (r.corpo && r.corpo.recado) || '';
          dizer(r.ok ? (r.corpo && r.corpo.enviado_ao_bordo ? 'ordem enviada ao bordo: '
                        : (l.vivo ? 'câmera desligada: ' : 'câmera ligada: ')) + l.fluxo
                        + (recado ? ' — ' + recado : '')
                     : 'não deu para ' + (l.vivo ? 'desligar' : 'ligar') + ': ' +
                       ((r.corpo && r.corpo.erro) || 'sem resposta'));
          carregar();
        }) },
      { rotulo: 'Qualidade', valor: (l) => botao('medir agora', 'mini', async () => {
          dizer('medindo a qualidade de ' + l.fluxo + ' (8 s, precisa da fonte livre)...');
          const r = await api('/api/qualidade/medir', { method: 'POST', body: JSON.stringify({ fluxo: l.fluxo }) });
          dizer(r.ok
            ? 'qualidade medida em ' + l.fluxo + ': SSIM ' + Number(r.corpo.ssim).toLocaleString('pt-BR', { minimumFractionDigits: 4, maximumFractionDigits: 4 }) + ' (' + r.corpo.segundos + ' s de amostra)'
            : 'não deu para medir: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)));
          carregar();
        }) }
    ], linhas, 'nenhum fluxo no ar agora: publique um vídeo em "Enviar vídeo"'));
  };
  const carregar = async () => {
    const r = await fetch('/api/metricas');
    if (!r.ok) { dizer('sem permissão para ver as métricas'); return; }
    desenharAgora(await r.json());
  };
  carregar();
  if (timerTempo) { clearInterval(timerTempo); timerTempo = null; }
  if (timerProducao) { clearInterval(timerProducao); timerProducao = null; }
  timerTempo = setInterval(() => { if (A.tela === 'tempo') carregar(); }, 2000);
}

/* ============================ A ÁREA DE USUÁRIOS (rodada 051) ============================
   O dono, 10/12/2026, verbatim: "precisamos trabalhar agora na área de usuários, está meio bagunçado,
   não sei qual papel é utilizado para cada tipo de usuário, não consigo diferenciar por empresa,
   embarcação ou total". Três correções, e a REGRA DE PERMISSÃO NÃO MUDA (quem manda continua sendo
   `pode_ver_embarcacao` no servidor):
     1. o PAPEL e a EMPRESA são ESCOLHIDOS (select) — nunca digitados — e os cinco papéis viram cartões
        que dizem onde enxergam, se operam e se configuram;
     2. a tabela ganha a coluna "Onde enxerga", com as três naturezas: TOTAL, EMPRESA e EMBARCAÇÃO;
     3. o escopo abre DENTRO da linha, não num painel no fim da página. */

/* Os cinco papéis, no vocabulário do dono. Fonte: `ground/api.py` (PAPEIS_VE_TUDO, PAPEL_ADMIN,
   PAPEL_CONFIGURA) e `pode_ver_embarcacao` — a legenda descreve o que o servidor JÁ faz. */
const PAPEIS = [
  { valor: 'cliente', rotulo: 'cliente',
    enxerga: 'uma empresa — todas as embarcações dela, ou só as que você marcar',
    opera: 'sim (transmissão e ao vivo)', configura: 'não' },
  { valor: 'operador', rotulo: 'operador',
    enxerga: 'todas as empresas e todas as embarcações',
    opera: 'sim', configura: 'não' },
  { valor: 'admin', rotulo: 'administrador',
    enxerga: 'todas as empresas e todas as embarcações',
    opera: 'sim', configura: 'sim (empresa, embarcação, câmera, usuário)' },
  { valor: 'tecnico', rotulo: 'técnico',
    enxerga: 'a conta do PC de captura (a bordo)',
    opera: 'a bancada ("Enviar vídeo")', configura: 'não' },
  { valor: 'observador', rotulo: 'observador',
    enxerga: 'todas as empresas — só o radar de óleo e a FLIR',
    opera: 'não (somente leitura)', configura: 'não' },
];

function papelInfo(valor) {
  return PAPEIS.find((p) => p.valor === valor) || { valor, rotulo: valor, enxerga: '', opera: '', configura: '' };
}

/* Um `<select>` com rótulo — irmão do `campo()`, que só faz `<input>`. */
function selecao(pai, id, rotulo, opcoes, valor) {
  const d = document.createElement('div');
  const l = document.createElement('label'); l.textContent = rotulo; l.setAttribute('for', id);
  const s = document.createElement('select'); s.id = id;
  for (const o of opcoes) {
    const op = document.createElement('option'); op.value = o.valor; op.textContent = o.rotulo; s.appendChild(op);
  }
  if (valor !== undefined && valor !== null) s.value = valor;
  d.appendChild(l); d.appendChild(s); pai.appendChild(d); return s;
}

/* O TEXTO da coluna "Onde enxerga" — a resposta literal à queixa. Devolve principal + selo + subtítulo. */
function textoDoEscopo(l) {
  const emp = l.empresa_nome || '';
  const total = Number(l.total_da_empresa || 0);
  if (l.escopo === 'todas_as_empresas') {
    return l.papel === 'observador'
      ? { principal: 'Todas as empresas', selo: 'leitura', tom: 'alerta', sub: 'só radar de óleo e FLIR' }
      : { principal: 'Todas as empresas', selo: 'total', tom: 'ok', sub: 'não depende de empresa' };
  }
  if (l.escopo === 'bordo') {
    return { principal: 'PC de captura (bordo)', selo: 'bancada', tom: 'ok', sub: 'a conta que captura' };
  }
  if (!emp) {
    return { principal: '— sem empresa', selo: 'incompleto', tom: 'ruim',
             sub: 'cliente sem empresa não enxerga nada' };
  }
  const n = Number(l.concedidas || 0);
  if (l.escopo === 'todas_as_embarcacoes_da_empresa') {
    return { principal: emp, selo: 'todas as embarcações', tom: 'ok',
             sub: total + (total === 1 ? ' embarcação na empresa' : ' embarcações na empresa') };
  }
  if (l.escopo === 'uma_embarcacao_da_empresa') {
    return { principal: emp, selo: '1 de ' + total, tom: 'alerta', sub: 'uma embarcação marcada' };
  }
  return { principal: emp, selo: n + ' de ' + total, tom: 'alerta', sub: 'algumas embarcações marcadas' };
}

function celulaDoEscopo(l) {
  const t = textoDoEscopo(l);
  const c = document.createElement('div'); c.className = 'escopo-cel';
  const topo = document.createElement('div'); topo.className = 'escopo-topo';
  const forte = document.createElement('b'); forte.textContent = t.principal;
  topo.appendChild(forte);
  topo.appendChild(seloDe(t.tom, t.selo));
  c.appendChild(topo);
  if (t.sub) { const s = document.createElement('div'); s.className = 'escopo-sub'; s.textContent = t.sub; c.appendChild(s); }
  return c;
}

function telaUsuarios(t) {
  if (A.usuario.papel !== 'admin') { t.appendChild(recado('Somente o administrador do sistema vê e cria usuários.', true)); return; }

  /* --- 1. a carteira em três números (Fase 5) ------------------------------------------------ */
  const porPapel = {};
  for (const u of A.usuarios) porPapel[u.papel] = (porPapel[u.papel] || 0) + 1;
  const veemTudo = (porPapel.operador || 0) + (porPapel.admin || 0) + (porPapel.observador || 0);
  const empresasComUsuario = new Set(A.usuarios.map((u) => u.cliente_id).filter(Boolean));
  const numeros = document.createElement('div'); numeros.className = 'numeros';
  const conta = (rot, val, sub) => {
    const c = document.createElement('div'); c.className = 'num-card';
    const r = document.createElement('div'); r.className = 'rot'; r.textContent = rot;
    const v = document.createElement('div'); v.className = 'val'; v.textContent = String(val);
    const s = document.createElement('div'); s.className = 'sub'; s.textContent = sub;
    c.appendChild(r); c.appendChild(v); c.appendChild(s); numeros.appendChild(c);
  };
  conta('Usuários', A.usuarios.length,
    (porPapel.cliente || 0) + ' cliente(s) · ' + ((porPapel.tecnico || 0)) + ' técnico(s)');
  conta('Enxergam tudo', veemTudo, (porPapel.admin || 0) + ' administrador(es) · '
    + (porPapel.operador || 0) + ' operador(es) · ' + (porPapel.observador || 0) + ' observador(es)');
  conta('Empresas com usuário', empresasComUsuario.size,
    A.clientes.filter((c) => empresasComUsuario.has(c.id)).map((c) => c.nome).join(' · ') || 'nenhuma');
  t.appendChild(numeros);

  /* --- 2. o cadastro guiado (Fases 1 e 4) ---------------------------------------------------- */
  const caixa = document.createElement('div'); caixa.className = 'caixa-form';
  caixa.appendChild(Object.assign(document.createElement('h2'), { textContent: 'Novo usuário' }));
  // A frase "não existe cadastro pelo próprio usuário" e' contrato (tests/test-app-unico-por-papel.py):
  // a tela diz isso desde 19/11/2026 e continua dizendo — agora com a escolha do papel e da empresa.
  caixa.appendChild(recado('Quem cadastra usuários é o administrador. Não existe cadastro pelo próprio usuário. '
    + 'Escolha o papel — ele define onde a pessoa enxerga — e, no papel cliente, a empresa.', false));

  const cartoes = document.createElement('div'); cartoes.className = 'papeis';
  const alvos = [];
  for (const p of PAPEIS) {
    const c = document.createElement('button'); c.type = 'button'; c.className = 'papel-card';
    c.dataset.papel = p.valor;
    const n = document.createElement('div'); n.className = 'papel-nome'; n.textContent = p.rotulo;
    const e = document.createElement('div'); e.className = 'papel-linha'; e.textContent = 'enxerga: ' + p.enxerga;
    const o = document.createElement('div'); o.className = 'papel-linha';
    o.textContent = 'opera: ' + p.opera + ' · configura: ' + p.configura;
    c.appendChild(n); c.appendChild(e); c.appendChild(o);
    cartoes.appendChild(c); alvos.push(c);
  }
  caixa.appendChild(cartoes);

  const linha = document.createElement('div'); linha.className = 'linha-form'; caixa.appendChild(linha);
  const email = campo(linha, 'u-email', 'E-mail', '');
  const nome = campo(linha, 'u-nome', 'Nome', '');
  const papel = selecao(linha, 'u-papel', 'Papel', PAPEIS.map((p) => ({ valor: p.valor, rotulo: p.rotulo })), 'cliente');
  const empresa = selecao(linha, 'u-empresa', 'Empresa (papel cliente)',
    [{ valor: '', rotulo: '— escolha a empresa —' }]
      .concat(A.clientes.map((c) => ({ valor: c.id, rotulo: c.nome }))), '');

  const resumo = document.createElement('div'); resumo.className = 'papel-resumo';
  caixa.appendChild(resumo);
  const pintarPapel = () => {
    const p = papelInfo(papel.value);
    for (const c of alvos) c.classList.toggle('ativo', c.dataset.papel === papel.value);
    resumo.textContent = p.rotulo + ' — enxerga ' + p.enxerga + '; opera ' + p.opera + '; configura ' + p.configura + '.';
    // a EMPRESA só existe para o papel cliente: quem vê tudo não pertence a empresa nenhuma
    empresa.parentElement.style.display = (papel.value === 'cliente') ? '' : 'none';
    if (papel.value !== 'cliente') empresa.value = '';
  };
  papel.onchange = pintarPapel;
  for (const c of alvos) c.onclick = () => { papel.value = c.dataset.papel; pintarPapel(); };
  pintarPapel();

  const acoes = document.createElement('div'); acoes.className = 'linha-acao-simples';
  acoes.appendChild(botao('Criar usuário', 'marca', async () => {
    if (papel.value === 'cliente' && !empresa.value) {
      mostrarRecado('escolha a EMPRESA: um cliente sem empresa não enxerga nada.', true); return;
    }
    const r = await api('/api/usuarios', { method: 'POST', body: JSON.stringify({
      email: email.value.trim(), nome: nome.value, papel: papel.value,
      cliente_id: papel.value === 'cliente' ? empresa.value : null }) });
    await atualizar();
    if (r.ok) {
      const ruim = r.corpo.supabase && r.corpo.supabase !== 'ok' && r.corpo.supabase !== 'atualizado';
      avisoFlutuante('Usuário criado: ' + r.corpo.email + ' (' + papelInfo(papel.value).rotulo + ')'
        + (ruim ? ' — MAS a credencial não subiu para o Supabase (' + r.corpo.supabase
                  + '): use "redefinir senha" quando a rede voltar.' : ''), !!ruim, r.corpo.senha_inicial);
    } else avisoFlutuante('recusado: ' + motivoDoErro(r), true);
  }));
  // A credencial do login é a do Supabase: quem não tem lá não entra, mesmo com senha local.
  acoes.appendChild(botao('verificar credenciais no Supabase', 'mini', async () => {
    const r = await api('/api/usuarios?credencial=1');
    if (r.ok && r.corpo) { A.usuarios = r.corpo.usuarios || A.usuarios; A.verificarCredencial = true; }
    else mostrarRecado('não deu para verificar agora: ' + JSON.stringify(r.corpo || {}), true);
    atualizar();
  }));
  caixa.appendChild(acoes);
  t.appendChild(caixa);

  /* --- 3. a tabela com a coluna "Onde enxerga" (Fases 2, 3 e 5) ------------------------------ */
  const filtros = document.createElement('div'); filtros.className = 'filtros-usuarios';
  const fEmp = selecao(filtros, 'us-filtro-empresa', 'Empresa',
    [{ valor: '', rotulo: 'todas as empresas' },
     { valor: '__total', rotulo: 'quem enxerga tudo' }]
      .concat(A.clientes.map((c) => ({ valor: c.id, rotulo: c.nome }))), '');
  const fPapel = selecao(filtros, 'us-filtro-papel', 'Papel',
    [{ valor: '', rotulo: 'todos os papéis' }]
      .concat(PAPEIS.map((p) => ({ valor: p.valor, rotulo: p.rotulo }))), '');
  t.appendChild(filtros);
  const alvoTabela = document.createElement('div');
  t.appendChild(alvoTabela);
  fEmp.onchange = () => montarTabelaUsuarios(alvoTabela);
  fPapel.onchange = () => montarTabelaUsuarios(alvoTabela);
  montarTabelaUsuarios(alvoTabela);
}

/* A TABELA. Construída à mão (e não pelo `tabela()`) porque cada linha abre um DETALHE logo abaixo dela:
   é o escopo no lugar de quem lê, não num painel no fim da página (medido: o painel antigo nascia em
   y=711 enquanto a tabela terminava em 710). */
function montarTabelaUsuarios(alvo) {
  alvo.innerHTML = '';
  const fEmp = document.getElementById('us-filtro-empresa');
  const fPapel = document.getElementById('us-filtro-papel');
  const emp = fEmp ? fEmp.value : '';
  const pap = fPapel ? fPapel.value : '';
  const linhas = A.usuarios.filter((l) => {
    if (pap && l.papel !== pap) return false;
    if (!emp) return true;
    if (emp === '__total') return l.escopo === 'todas_as_empresas' || l.escopo === 'bordo';
    return l.cliente_id === emp;
  });

  const verCredencial = A.usuarios.some((l) => l.supabase !== null && l.supabase !== undefined);
  const colunas = ['E-mail', 'Nome', 'Papel', 'Onde enxerga', 'Ativo'];
  if (verCredencial) colunas.push('Credencial');
  colunas.push('Sessões', 'Ação');

  const rolagem = document.createElement('div'); rolagem.className = 'rolagem';
  const tab = document.createElement('table'); tab.className = 'tabela tabela-usuarios';
  const thead = document.createElement('thead'); const trh = document.createElement('tr');
  for (const c of colunas) {
    const th = document.createElement('th'); th.textContent = c;
    if (c === 'Ação') th.className = 'col-acao';
    trh.appendChild(th);
  }
  thead.appendChild(trh); tab.appendChild(thead);
  const tbody = document.createElement('tbody');

  if (!linhas.length) {
    const tr = document.createElement('tr'); const td = document.createElement('td');
    td.colSpan = colunas.length; td.textContent = 'nenhum usuário com esse filtro';
    td.style.color = 'var(--texto2)'; tr.appendChild(td); tbody.appendChild(tr);
  }

  for (const l of linhas) {
    const tr = document.createElement('tr');
    tr.className = 'usuario'; tr.dataset.uid = l.id; tr.dataset.papel = l.papel;
    tr.dataset.empresa = l.cliente_id || '';
    tr.title = 'clique para ver e editar o escopo de acesso';

    const tdEmail = document.createElement('td'); const b = document.createElement('b');
    b.textContent = l.email; tdEmail.appendChild(b); tr.appendChild(tdEmail);
    const tdNome = document.createElement('td'); tdNome.textContent = l.nome || ''; tr.appendChild(tdNome);
    const tdPapel = document.createElement('td');
    const pp = document.createElement('span'); pp.className = 'papel-tag'; pp.textContent = papelInfo(l.papel).rotulo;
    tdPapel.appendChild(pp); tr.appendChild(tdPapel);
    const tdEsc = document.createElement('td'); tdEsc.appendChild(celulaDoEscopo(l)); tr.appendChild(tdEsc);
    const tdAtivo = document.createElement('td');
    tdAtivo.appendChild(seloDe(l.ativo ? 'ok' : 'ruim', l.ativo ? 'sim' : 'não')); tr.appendChild(tdAtivo);
    if (verCredencial) {
      const tdCred = document.createElement('td');
      if (l.supabase === true) tdCred.appendChild(seloDe('ok', 'ok'));
      else if (l.supabase === false) tdCred.appendChild(seloDe('ruim', 'não entra'));
      else tdCred.textContent = '—';
      tr.appendChild(tdCred);
    }
    const tdSes = document.createElement('td'); tdSes.textContent = String(l.sessoes || 0); tr.appendChild(tdSes);
    const tdAcao = document.createElement('td'); tdAcao.className = 'col-acao';
    const c = document.createElement('span'); c.className = 'acoes-linha';
    c.appendChild(botao(l.ativo ? 'desativar' : 'ativar', 'mini', async () => {
      const r = await api('/api/usuarios/' + encodeURIComponent(l.id) + '/ativo',
        { method: 'POST', body: JSON.stringify({ ativo: !l.ativo }) });
      await atualizar();
      if (!r.ok) avisoFlutuante('não deu para ' + (l.ativo ? 'desativar' : 'ativar') + ' ' + l.email + ': '
        + motivoDoErro(r), true);
      else avisoFlutuante((l.ativo ? 'Usuário DESATIVADO' : 'Usuário ATIVADO') + ': ' + l.email
        + (l.ativo ? ' — a sessão dele cai na hora.' : ' — já pode entrar.'), false);
    }));
    c.appendChild(botao('redefinir senha', 'mini', async () => {
      const r = await api('/api/usuarios/' + encodeURIComponent(l.id) + '/senha',
        { method: 'POST', body: JSON.stringify({}) });
      await atualizar();                       /* PRIMEIRO o redesenho (ele limpa o topo da tela)... */
      if (!r.ok) { avisoFlutuante('não deu para redefinir a senha de ' + l.email + ': '
        + motivoDoErro(r), true); return; }
      const ruim = String(r.corpo.supabase || '').startsWith('falhou') || r.corpo.supabase === 'sem_chave_servico';
      avisoFlutuante(ruim
        ? 'Senha nova de ' + r.corpo.email + ' criada, MAS ela não subiu para o Supabase ('
          + r.corpo.supabase + '): nesta rede o login deste usuário pode falhar.'
        : 'Senha nova de ' + r.corpo.email + ' — anote agora: ela aparece uma única vez.',
        ruim, r.corpo.senha_nova);
    }));
    tdAcao.appendChild(c); tr.appendChild(tdAcao);

    tr.addEventListener('click', (ev) => {
      if (ev.target.closest('button,a,input,select,textarea')) return;
      abrirDetalheDoUsuario(l, tr, colunas.length);
    });
    tbody.appendChild(tr);
  }
  tab.appendChild(tbody); rolagem.appendChild(tab); alvo.appendChild(rolagem);
}

/* O DETALHE na própria linha. Para o cliente: as embarcações da empresa com caixas (nada marcado = todas,
   a regra de 19/11/2026, escrita aqui). Para o observador: o que ele vê, sem caixa nenhuma. Para os que
   enxergam tudo: a frase que explica — em vez de um botão que promete o que não entrega. */
async function abrirDetalheDoUsuario(u, tr, ncolunas) {
  const ja = tr.nextElementSibling;
  if (ja && ja.classList.contains('linha-detalhe') && ja.dataset.uid === u.id) {
    ja.remove(); tr.classList.remove('aberta'); return;
  }
  const antigo = document.querySelector('tr.linha-detalhe');
  if (antigo) {
    const trAntigo = antigo.previousElementSibling;
    antigo.remove();
    if (trAntigo) trAntigo.classList.remove('aberta');
  }
  const d = document.createElement('tr'); d.className = 'linha-detalhe'; d.dataset.uid = u.id;
  const td = document.createElement('td'); td.colSpan = ncolunas; d.appendChild(td);
  tr.insertAdjacentElement('afterend', d); tr.classList.add('aberta');
  td.textContent = 'lendo o escopo…';

  const t = textoDoEscopo(u);
  const cx = document.createElement('div'); cx.className = 'detalhe-escopo';
  const cab = document.createElement('div'); cab.className = 'detalhe-cab';
  cab.textContent = 'Escopo de acesso — ' + u.email + ' (' + papelInfo(u.papel).rotulo + ')';
  cx.appendChild(cab);

  if (u.papel !== 'cliente' || u.escopo === 'todas_as_empresas' || u.escopo === 'bordo') {
    td.innerHTML = '';
    if (u.papel === 'observador') {
      cx.appendChild(recado('O observador vê todas as embarcações de TODAS as empresas e é SOMENTE LEITURA: '
        + 'só o radar de óleo e a FLIR, e não configura, não cadastra e não opera. Não recebe vínculo por '
        + 'embarcação — por isso não há caixa para marcar.', false));
    } else if (u.papel === 'tecnico') {
      cx.appendChild(recado('A conta do PC de captura (a bordo): ela captura e envia o vídeo na bancada '
        + '("Enviar vídeo") e não entra no admin. Escopo por embarcação é só do papel cliente.', false));
    } else {
      cx.appendChild(recado('Este papel enxerga TODAS as empresas e todas as embarcações (' + t.selo
        + '). O escopo por embarcação só vale para o papel cliente — aqui não há o que marcar.', false));
    }
    td.appendChild(cx); return;
  }

  const r = await api('/api/usuarios/' + encodeURIComponent(u.id) + '/embarcacoes');
  td.innerHTML = '';
  if (!r.ok) {
    cx.appendChild(recado('não deu para ler o escopo: ' + JSON.stringify(r.corpo || {}), true));
    td.appendChild(cx); return;
  }
  const dados = r.corpo || {};
  const lista = dados.embarcacoes || [];
  if (!dados.empresa_nome && u.empresa_nome) dados.empresa_nome = u.empresa_nome;
  cx.appendChild(Object.assign(document.createElement('div'), {
    className: 'detalhe-empresa',
    textContent: 'Empresa: ' + (u.empresa_nome || dados.empresa_nome || '(sem empresa)')
      + ' · ' + lista.length + (lista.length === 1 ? ' embarcação cadastrada' : ' embarcações cadastradas') }));

  const todas = document.createElement('label'); todas.className = 'ck-todas';
  const ck0 = document.createElement('input'); ck0.type = 'checkbox'; ck0.id = 'us-todas-' + u.id;
  ck0.checked = !lista.some((e) => e.concedida);
  todas.appendChild(ck0);
  todas.appendChild(document.createTextNode(' todas as embarcações desta empresa (nenhuma marcada = todas)'));
  cx.appendChild(todas);

  const grade = document.createElement('div'); grade.className = 'grade-emb-ck';
  const caixas = [];
  for (const e of lista) {
    const lab = document.createElement('label'); lab.className = 'ck-emb';
    const ck = document.createElement('input'); ck.type = 'checkbox';
    ck.checked = !!e.concedida && !ck0.checked;
    ck.disabled = ck0.checked;
    ck.dataset.emb = e.id; ck.id = 'us-emb-' + u.id + '-' + e.id;
    lab.appendChild(ck);
    lab.appendChild(document.createTextNode(' ' + e.nome));
    lab.appendChild(Object.assign(document.createElement('span'), { className: 'ck-id', textContent: ' ' + e.id }));
    grade.appendChild(lab); caixas.push(ck);
  }
  cx.appendChild(grade);
  ck0.onchange = () => {
    for (const k of caixas) { k.disabled = ck0.checked; if (ck0.checked) k.checked = false; }
  };
  cx.appendChild(notaDe('Marcar nenhuma = todas as embarcações da empresa (o padrão). Uma ou algumas = só elas. '
    + 'A empresa nunca muda por aqui: o vínculo não amplia empresa.'));

  const acoes = document.createElement('div'); acoes.className = 'linha-acao-simples';
  acoes.appendChild(botao('Salvar escopo', 'marca', async () => {
    const ids = caixas.filter((k) => k.checked).map((k) => k.dataset.emb);
    const s = await api('/api/usuarios/' + encodeURIComponent(u.id) + '/embarcacoes',
      { method: 'POST', body: JSON.stringify({ embarcacao_ids: ids }) });
    if (!s.ok) { avisoFlutuante('não deu para salvar o escopo: ' + JSON.stringify(s.corpo), true); return; }
    await atualizar();
    avisoFlutuante('Escopo de ' + u.email + ' salvo: ' + (s.corpo.vinculos
      ? s.corpo.vinculos + ' embarcação(ões) concedida(s)'
      : 'sem vínculo — ele vê todas as embarcações da própria empresa'), false);
  }));
  cx.appendChild(acoes);
  td.appendChild(cx);
}

function telaAnalises(t) {
  const d = A.resumo || {};
  const agentes = d.agentes || [];
  const cart = document.createElement('div'); cart.className = 'cartoes';
  cart.appendChild(cartao('Agentes a bordo', agentes.length, 'um por câmera analisada'));
  cart.appendChild(cartao('No ar agora', agentes.filter((a) => a.estado === 'no ar').length, 'estado do agente'));
  cart.appendChild(cartao('Quadros analisados', agentes.reduce((s, a) => s + (a.quadros || 0), 0), 'soma dos agentes'));
  cart.appendChild(cartao('Quadros por segundo', agentes.length ? (agentes.reduce((s, a) => s + (a.fps || 0), 0) / agentes.length).toFixed(1) : '0', 'média por câmera'));
  cart.appendChild(cartao('Eventos', (d.eventos || []).length, 'últimos 60'));
  t.appendChild(cart);
  t.appendChild(tabela([{ rotulo: 'Câmera', campo: 'camera_id' }, { rotulo: 'Agente', campo: 'nome' },
    { rotulo: 'Modelo', campo: 'modelo' }, { rotulo: 'Estado', campo: 'estado' },
    { rotulo: 'Quadros/s', campo: 'fps' }, { rotulo: 'Quadros', campo: 'quadros' },
    { rotulo: 'Erros', campo: 'erros' }, { rotulo: 'Última mensagem', campo: 'ultimo_visto' }],
    agentes, 'nenhum agente a bordo: o módulo de análise (Fase 5) ainda não está publicado na embarcação'));
  t.appendChild(tabela([{ rotulo: 'Câmera', campo: 'camera_id' }, { rotulo: 'Entrou', campo: 'entrou' },
    { rotulo: 'Saiu', campo: 'saiu' }, { rotulo: 'Pico', campo: 'pico' },
    { rotulo: 'Janela (fim)', campo: 'janela_fim' }, { rotulo: 'Fonte', campo: 'fonte' }],
    d.contagens || [], 'sem contagem registrada'));
  t.appendChild(tabela([{ rotulo: 'Câmera', campo: 'camera_id' }, { rotulo: 'Tipo', campo: 'tipo' },
    { rotulo: 'Início', campo: 'inicio' }, { rotulo: 'Confiança', campo: 'confianca' },
    { rotulo: 'Metadados', campo: 'metadados' }],
    d.eventos || [], 'sem evento registrado'));
}

/* Marcas e zonas: o operador desenha a linha de contagem e a zona de risco; o agente de bordo
   le daqui ao iniciar. Tudo em fracao do quadro (0..1) — nada de endereco nem credencial. */
function telaMarcas(t) {
  if (!(A.usuario.papel === 'admin' || A.usuario.papel === 'operador')) {
    t.appendChild(recado('Só a operação e o administrador desenham as marcas.', true)); return;
  }
  const caixa = document.createElement('div'); caixa.className = 'caixa-form';
  caixa.appendChild(Object.assign(document.createElement('h2'), { textContent: 'Linha de contagem e zona de risco' }));
  const seletor = document.createElement('div'); seletor.className = 'linha-form'; caixa.appendChild(seletor);
  const sel = document.createElement('select'); sel.id = 'mk-camera';
  for (const c of A.cameras) { const o = document.createElement('option'); o.value = c.id; o.textContent = c.rotulo; sel.appendChild(o); }
  const rotSel = document.createElement('div'); rotSel.appendChild(Object.assign(document.createElement('label'), { textContent: 'Câmera' }));
  rotSel.appendChild(sel); seletor.appendChild(rotSel);

  const linha = document.createElement('div'); linha.className = 'linha-form'; caixa.appendChild(linha);
  const vazios = { 'mk-ax': '0.4', 'mk-ay': '0', 'mk-bx': '0.4', 'mk-by': '1', 'mk-znome': 'área de risco', 'mk-zx': '0.1', 'mk-zy': '0.6', 'mk-zl': '0.8', 'mk-za': '0.3', 'mk-zs': '2' };
  const campos = {};
  for (const [id, rot, valor] of [['mk-ax', 'linha A x', vazios['mk-ax']], ['mk-ay', 'linha A y', vazios['mk-ay']],
                                  ['mk-bx', 'linha B x', vazios['mk-bx']], ['mk-by', 'linha B y', vazios['mk-by']],
                                  ['mk-znome', 'zona (nome)', vazios['mk-znome']], ['mk-zx', 'zona x', vazios['mk-zx']],
                                  ['mk-zy', 'zona y', vazios['mk-zy']], ['mk-zl', 'zona largura', vazios['mk-zl']],
                                  ['mk-za', 'zona altura', vazios['mk-za']], ['mk-zs', 'zona segundos', vazios['mk-zs']]]) {
    campos[id] = campo(linha, id, rot, valor);
  }
  const vista = document.createElement('div'); vista.id = 'mk-vista';
  vista.style.cssText = 'position:relative;width:100%;max-width:520px;aspect-ratio:16/9;background:#0b1220;border:1px solid var(--borda2);border-radius:10px;margin:12px 0';
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 100 56.25'); svg.setAttribute('width', '100%'); svg.setAttribute('height', '100%');
  svg.id = 'mk-svg'; vista.appendChild(svg); caixa.appendChild(vista);
  const onde = document.createElement('div'); caixa.appendChild(onde);

  const desenharVista = () => {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    const num = (id) => parseFloat(String(campos[id].value).replace(',', '.'));
    const mk = (tag, attrs) => { const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
      for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
    const wz = (id) => { const z = A.marcasAbertas || {}; const cz = (z.zonas || [])[0] || {}; return cz; };
    const linhaAberta = (A.marcasAbertas || {}).linha;
    const l = [Number.isFinite(num('mk-ax')) ? num('mk-ax') : (linhaAberta ? linhaAberta.a[0] : 0.4),
               Number.isFinite(num('mk-ay')) ? num('mk-ay') : (linhaAberta ? linhaAberta.a[1] : 0),
               Number.isFinite(num('mk-bx')) ? num('mk-bx') : (linhaAberta ? linhaAberta.b[0] : 0.4),
               Number.isFinite(num('mk-by')) ? num('mk-by') : (linhaAberta ? linhaAberta.b[1] : 1)];
    svg.appendChild(mk('line', { x1: l[0] * 100, y1: l[1] * 56.25, x2: l[2] * 100, y2: l[3] * 56.25,
                                 stroke: '#38bdf8', 'stroke-width': 0.8, 'stroke-dasharray': '2 1.5' }));
    const z = [num('mk-zx'), num('mk-zy'), num('mk-zl'), num('mk-za')];
    if (z.every(Number.isFinite)) svg.appendChild(mk('rect', { x: z[0] * 100, y: z[1] * 56.25, width: z[2] * 100,
      height: z[3] * 56.25, fill: 'rgba(56,189,248,.18)', stroke: '#38bdf8', 'stroke-width': 0.4 }));
  };

  const carregar = async () => {
    const r = await api('/api/analytics/marcas?camera_id=' + encodeURIComponent(sel.value));
    A.marcasAbertas = (r.ok && r.corpo) ? r.corpo : { linha: null, zonas: [] };
    const l = A.marcasAbertas.linha;
    if (l) { campos['mk-ax'].value = l.a[0]; campos['mk-ay'].value = l.a[1]; campos['mk-bx'].value = l.b[0]; campos['mk-by'].value = l.b[1]; }
    const z = (A.marcasAbertas.zonas || [])[0];
    if (z) { campos['mk-znome'].value = z.nome; campos['mk-zx'].value = z.x; campos['mk-zy'].value = z.y;
             campos['mk-zl'].value = z.l; campos['mk-za'].value = z.a; campos['mk-zs'].value = z.segundos; }
    desenharVista();
  };
  sel.addEventListener('change', carregar);
  for (const k in campos) campos[k].addEventListener('input', desenharVista);

  const botoes = document.createElement('div'); botoes.style.display = 'flex'; botoes.style.gap = '8px';
  botoes.appendChild(botao('Salvar marcas', 'marca', async () => {
    const num = (id) => parseFloat(String(campos[id].value).replace(',', '.'));
    const corpo = { camera_id: sel.value, linha: { a: [num('mk-ax'), num('mk-ay')], b: [num('mk-bx'), num('mk-by')] },
      zonas: [{ nome: campos['mk-znome'].value, x: num('mk-zx'), y: num('mk-zy'), l: num('mk-zl'),
                a: num('mk-za'), segundos: num('mk-zs') }] };
    const r = await api('/api/analytics/marcas', { method: 'POST', body: JSON.stringify(corpo) });
    await carregar();
    mostrarRecado(r.ok ? `marcas gravadas em ${sel.value} (o agente lê ao iniciar)` : 'recusado: ' + motivoDoErro(r), !r.ok);
  }));
  botoes.appendChild(botao('Limpar marca', '', async () => {
    const r = await api('/api/analytics/marcas', { method: 'POST', body: JSON.stringify({ camera_id: sel.value, linha: null, zonas: [] }) });
    await carregar();
    mostrarRecado(r.ok ? 'marca removida' : 'recusado: ' + motivoDoErro(r), !r.ok);
  }));
  caixa.appendChild(botoes);
  t.appendChild(caixa);
  caixa.appendChild(onde);
  carregar();
}

/* Envio de video de teste (Fase 5/7): arquivo do computador ou link http(s).
   O encode roda no servidor (ffmpeg libx264 -> SRT no mediamtx); a tela so mostra
   o que a API mede: bitrate de entrada, bitrate de saida, corte, fps e tempo no ar. */
let timerEnvios = null;
let timerTempo = null;
let timerProducao = null;
const mbps = (k) => (k === null || k === undefined || k === '' ? '—' : (k / 1000).toLocaleString('pt-BR', { maximumFractionDigits: 2 }) + ' Mbps');
const numOu = (v, u) => (v === null || v === undefined || v === '' ? '—' : (Math.round(v * 10) / 10).toLocaleString('pt-BR') + ' ' + (u || ''));

function telaProducao(t) {
  const topo = document.createElement('div'); topo.className = 'caixa-form';
  topo.appendChild(Object.assign(document.createElement('h2'), { textContent: 'Produção: embarcação, câmera e os números do período' }));
  const linha = document.createElement('div'); linha.className = 'linha-form'; topo.appendChild(linha);
  const selDias = document.createElement('select'); selDias.id = 'prod-dias';
  for (const d of [1, 7, 15, 30, 90]) selDias.appendChild(Object.assign(document.createElement('option'), { value: String(d), textContent: 'últimos ' + d + ' dia(s)', selected: d === 30 }));
  const rot1 = document.createElement('div'); rot1.className = 'campo'; rot1.appendChild(Object.assign(document.createElement('label'), { textContent: 'Período' })); rot1.appendChild(selDias);
  const selEmb = document.createElement('select'); selEmb.id = 'prod-embarcacao';
  selEmb.appendChild(Object.assign(document.createElement('option'), { value: '', textContent: 'todas as embarcações' }));
  const rot2 = document.createElement('div'); rot2.className = 'campo'; rot2.appendChild(Object.assign(document.createElement('label'), { textContent: 'Embarcação' })); rot2.appendChild(selEmb);
  const selCam = document.createElement('select'); selCam.id = 'prod-camera';
  selCam.appendChild(Object.assign(document.createElement('option'), { value: '', textContent: 'todas as câmeras' }));
  const rot3 = document.createElement('div'); rot3.className = 'campo';
  rot3.appendChild(Object.assign(document.createElement('label'), { textContent: 'Câmera' })); rot3.appendChild(selCam);
  const rot4 = document.createElement('div'); rot4.className = 'campo';
  rot4.appendChild(Object.assign(document.createElement('label'), { textContent: 'Mostrar' }));
  const selEnv = document.createElement('select'); selEnv.id = 'prod-so-enviando';
  for (const [v, r] of [['0', 'todas'], ['1', 'só as que estão enviando']]) {
    selEnv.appendChild(Object.assign(document.createElement('option'), { value: v, textContent: r }));
  }
  rot4.appendChild(selEnv);
  linha.appendChild(rot1); linha.appendChild(rot2); linha.appendChild(rot3); linha.appendChild(rot4);
  const resumo = document.createElement('div'); resumo.className = 'sub'; resumo.id = 'prod-resumo';
  topo.appendChild(resumo);
  const grade = document.createElement('div'); grade.className = 'grade-cartoes'; grade.id = 'prod-cartoes';
  t.appendChild(topo); t.appendChild(grade);

  // Nuvem: os mesmos números vistos do lado do Supabase. O navegador não tem chave nenhuma — quem lê
  // é o servidor em terra, pela rota /api/supabase.
  const nuvem = document.createElement('div'); nuvem.className = 'caixa-form'; nuvem.id = 'prod-nuvem';
  nuvem.appendChild(Object.assign(document.createElement('h2'),
    { textContent: 'Supabase: produção e disponibilidade gravadas na nuvem' }));
  const nuvemSub = document.createElement('div'); nuvemSub.className = 'sub'; nuvemSub.id = 'nuvem-resumo';
  const nuvemTab = document.createElement('div'); nuvemTab.id = 'nuvem-tabela';
  nuvem.appendChild(nuvemSub); nuvem.appendChild(nuvemTab);
  t.appendChild(nuvem);
  const dizerResumo = (txt) => { resumo.textContent = txt; };
  const fmt = (v, casas) => (v === null || v === undefined) ? '—' : Number(v).toLocaleString('pt-BR', { maximumFractionDigits: casas === undefined ? 2 : casas });

  const cartao = (c) => {
    const el = document.createElement('div'); el.className = 'cartao';
    const cab = document.createElement('div'); cab.className = 'cartao-cab';
    cab.innerHTML = '<strong>' + c.embarcacao + '</strong><span class="tag ' + (c.estado === 'enviando' ? 'ok' : 'off') + '">' + c.estado + '</span>';
    el.appendChild(cab);
    const cam = document.createElement('div'); cam.className = 'cartao-camera';
    cam.textContent = '📷 ' + c.camera + (c.sem_historico ? ' · enviando agora (sem minuto fechado ainda)' : '');
    el.appendChild(cam);
    const itens = [
      ['Média de compressão', c.compressao_medio_pct === null ? '—' : fmt(c.compressao_medio_pct) + '%'],
      ['Qualidade do vídeo (SSIM)', (c.qualidade && c.qualidade.ssim !== null && c.qualidade.ssim !== undefined)
        ? fmt(c.qualidade.ssim, 4) + (c.qualidade.passa ? '' : ' ⚠ abaixo do piso ' + fmt(c.qualidade.piso, 4)) +
          (c.qualidade.idade_s === null || c.qualidade.idade_s === undefined ? ''
            : ' · medida ' + (c.qualidade.idade_s < 90 ? Math.round(c.qualidade.idade_s) + ' s atrás' : Math.round(c.qualidade.idade_s / 60) + ' min atrás')) +
          ' · ajuste ' + (c.qualidade.ajuste || '—')
        : '— (não medida ainda)'],
      ['Banda utilizada', (c.banda_utilizada_mbps === null ? '—' : fmt(c.banda_utilizada_mbps, 3) + ' Mbps')],
      ['Banda economizada', (c.banda_economizada_mbps === null ? '—' : fmt(c.banda_economizada_mbps, 3) + ' Mbps'
        + (c.entrada_mbps ? ' (entrada ' + fmt(c.entrada_mbps, 3) + ' Mbps' +
            ((c.entrada_fonte || '').indexOf('bruto') === 0 ? ', bruto teórico da captura' : '') + ')' : ''))],
      ['Horas de streaming', fmt(c.horas_streaming) + ' h'],
      ['Disponibilidade', (c.disponibilidade_pct === null || c.disponibilidade_pct === undefined)
        ? '—' : fmt(c.disponibilidade_pct, 2) + '% (' + fmt(c.minutos_no_ar, 0) + ' de ' + fmt(A.prodJanelaMin, 0) + ' min)'],
      ['Enviado no período', fmt(c.mb_enviados) + ' MB']
    ];
    const ul = document.createElement('div'); ul.className = 'cartao-numeros';
    for (const [k, v] of itens) {
      const l = document.createElement('div'); l.innerHTML = '<span>' + k + '</span><b>' + v + '</b>';
      ul.appendChild(l);
    }
    el.appendChild(ul);
    return el;
  };

  const puxar = async (forcar) => {
    const q = '?dias=' + encodeURIComponent(selDias.value) +
      (selEmb.value ? '&embarcacao=' + encodeURIComponent(selEmb.value) : '') +
      (selCam.value ? '&camera=' + encodeURIComponent(selCam.value) : '') +
      (selEnv.value === '1' ? '&so_enviando=1' : '');
    const r = await fetch('/api/producao' + q);
    if (!r.ok) { dizerResumo('sem permissão para ver a produção'); return; }
    const d = await r.json();
    /* Nada mudou no período pedido? Não remonta os cartões nem os seletores (antes a tela de
       produção era limpa e repintada a cada 30 s, mesmo sem novidade nenhuma). */
    const marcaProd = JSON.stringify(d, (k, v) => ((k === 'agora' || k === 'gerado_em' || k === 'lido_em'
      || k === 'atualizado_em' || k === 'idade_s' || k === 'em') ? undefined : v));
    if (!forcar && marcaProd === A.prodMarca) return;
    A.prodMarca = marcaProd;
    if (selEmb.options.length <= 1 && (d.embarcacoes || []).length) {
      for (const e of d.embarcacoes) selEmb.appendChild(Object.assign(document.createElement('option'), { value: e.id, textContent: e.nome || e.id }));
    }
    const tr = (d.tempo_real && d.tempo_real.total) || {};
    A.prodJanelaMin = d.janela_efetiva_min || 0;
    const antes = selCam.value;
    selCam.innerHTML = '';
    selCam.appendChild(Object.assign(document.createElement('option'), { value: '', textContent: 'todas as câmeras' }));
    for (const [idc, nomec] of (d.cameras || [])) {
      selCam.appendChild(Object.assign(document.createElement('option'), { value: idc, textContent: nomec }));
    }
    if (antes) selCam.value = antes;
    const horas = (d.janela_efetiva_min || 0) / 60;
    dizerResumo('janela pedida: ' + d.dias + ' dia(s) · o sistema já roda ' + fmt(horas, 1) + ' h (desde ' + (d.desde || '').replace('T', ' ') +
      ') — a disponibilidade usa esse período, não os ' + d.dias + ' dias cheios · ' +
      (d.so_enviando ? 'mostrando só as que estão enviando · ' : '') +
      (d.camera ? 'câmera "' + (d.cards[0] ? d.cards[0].camera : d.camera) + '" · ' : '') +
      (d.total.cards || 0) + ' câmera(s)' + (d.total.enviando ? ' (' + d.total.enviando + ' enviando)' : '') + ' · ' + fmt(d.total.horas_streaming) + ' h no ar · ' +
      'economia somada ' + fmt(d.total.banda_economizada_mbps, 3) + ' Mbps · ' +
      'agora: ' + (tr.enviando || 0) + ' enviando de ' + (tr.fluxos || 0) + ' no ar · ' +
      'qualidade mínima (SSIM): ' + ((d.total.qualidade_min_ssim === null || d.total.qualidade_min_ssim === undefined)
        ? 'não medida' : fmt(d.total.qualidade_min_ssim, 4) + (d.total.qualidade_min_ok ? '' : ' ⚠ abaixo do piso')));
    limpar(grade);
    const lista = (d.cards || []).slice().sort((a, b) => a.embarcacao.localeCompare(b.embarcacao) || a.camera.localeCompare(b.camera));
    if (!lista.length) {
      grade.appendChild(Object.assign(document.createElement('div'), { className: 'nota', textContent: 'sem histórico no período: o sistema fecha o histórico minuto a minuto enquanto há envio no ar' }));
    }
    for (const c of lista) grade.appendChild(cartao(c));
    puxarNuvem();
  };

  const puxarNuvem = async () => {
    try {
      const r = await fetch('/api/supabase');
      const d = await r.json();
      if (!r.ok) { nuvemSub.textContent = d.erro || 'sem permissão para ver os dados do Supabase'; nuvemTab.innerHTML = ''; return; }
      if (!d.configurado) { nuvemSub.textContent = 'servidor sem Supabase configurado (' + (d.erro || 'sem URL/chave') + ')'; nuvemTab.innerHTML = ''; return; }
      if (d.erro) { nuvemSub.textContent = 'a nuvem respondeu com erro: ' + d.erro; nuvemTab.innerHTML = ''; return; }
      const p = d.producao || [], porFluxo = {};
      for (const x of (d.disponibilidade || [])) porFluxo[x.fluxo_id] = x;
      nuvemSub.textContent = p.length + ' fluxo(s) na nuvem · lido ' + (d.em || '').replace('T', ' ');
      nuvemTab.innerHTML = '';
      nuvemTab.appendChild(tabela(
        ['Fluxo', 'Embarcação', 'Câmera', 'Compressão média', 'Banda utilizada', 'Enviado', 'Horas', 'Disponibilidade', 'Último minuto'],
        p.map((x) => {
          const dd = porFluxo[x.fluxo_id] || {};
          return [x.fluxo_id, x.embarcacao || '—', x.camera || '—',
            (x.compressao_medio_pct === null || x.compressao_medio_pct === undefined) ? '—' : fmt(x.compressao_medio_pct) + '%',
            (x.banda_utilizada_mbps === null || x.banda_utilizada_mbps === undefined) ? '—' : fmt(x.banda_utilizada_mbps, 3) + ' Mbps',
            fmt(x.mb_enviados) + ' MB', fmt(x.horas_streaming) + ' h',
            (dd.disponibilidade_pct === null || dd.disponibilidade_pct === undefined) ? '—' : fmt(dd.disponibilidade_pct, 2) + '%',
            (x.ultimo_minuto || '—').replace('T', ' ').replace('+00:00', ' UTC')];
        }),
        'nenhum minuto gravado no Supabase ainda'));
    } catch (e) { nuvemSub.textContent = 'não consegui falar com o servidor: ' + e.message; }
  };
  selDias.addEventListener('change', puxar);
  selEmb.addEventListener('change', puxar);
  selCam.addEventListener('change', puxar);
  selEnv.addEventListener('change', puxar);
  puxar(true);   /* primeira pintura da tela de produção: sempre desenha */
  if (timerProducao) { clearInterval(timerProducao); timerProducao = null; }
  timerProducao = setInterval(() => { if (A.tela === 'producao') puxar(); }, 30000);
}


function telaEnvios(t) {
  if (!(A.usuario.papel === 'admin' || A.usuario.papel === 'operador')) {
    t.appendChild(recado('Só a operação e o administrador enviam vídeo de teste.', true)); return;
  }
  const guardado = A.envioForm || {};

  // O REDESENHO PERIODICO RECRIA OS CAMPOS. Se o operador esta' digitando quando a tela se redesenha,
  // o campo nasce de novo, perde o foco e o resto do texto vai para lugar nenhum — era o "o app volta
  // ao estado anterior". Aqui o foco e o cursor VOLTAM para o mesmo campo depois do redesenho.
  const focoAntes = (() => {
    const a = document.activeElement;
    if (!a || !a.id || (a.tagName !== 'INPUT' && a.tagName !== 'TEXTAREA')) return null;
    try { return { id: a.id, ini: a.selectionStart, fim: a.selectionEnd }; } catch (e) { return { id: a.id }; }
  })();

  const ehOperador = A.usuario.papel === 'operador';

  /* PEDIDOS DOS CLIENTES: SO' A OPERACAO ve' e cancela (dono, 18/11/2026: "nao vejo motivo pra
     'Transmissoes pedidas pelos clientes' existir no admin, esse tipo de informacao e' irrelevante pra
     mim, precisa estar apenas no canal do cliente"). O admin nao ve' esta lista; o cliente ja' tem a
     dele (pedir/ver a transmissao) em app/app.js. Quem cancela o pedido de outra pessoa e' a operacao. */
  let caixaPedidos = null, listaPedidos = null;
  if (ehOperador) {
    caixaPedidos = document.createElement('div'); caixaPedidos.className = 'caixa-form'; caixaPedidos.id = 'env-pedidos';
    caixaPedidos.appendChild(Object.assign(document.createElement('h2'),
      { textContent: 'Transmissões pedidas pelos clientes' }));
    listaPedidos = document.createElement('div'); caixaPedidos.appendChild(listaPedidos);
    caixaPedidos.appendChild(botao('atualizar lista', 'mini', () => carregarPedidos()));
    t.appendChild(caixaPedidos);
  }

  /* TETO DO PRODUTO + TRILHA DAS GRAVACOES: caixa propria — vale para o admin e para a operacao. */
  const caixaOps = document.createElement('div'); caixaOps.className = 'caixa-form'; caixaOps.id = 'env-operacao';
  t.appendChild(caixaOps);

  /* TETO DO PRODUTO (plano, Fase 3 P2): o maximo que QUALQUER cliente pode escolher. So' o
     administrador mexe; o cliente ve a lista dele ja' cortada por este numero. */
  const linhaTeto = document.createElement('p'); linhaTeto.className = 'nota'; linhaTeto.id = 'env-teto';
  if (A.usuario.papel === 'admin') {
    linhaTeto.appendChild(Object.assign(document.createElement('b'),
      { textContent: 'Teto do produto (o máximo que qualquer cliente pode escolher): ' }));
    const selTeto = document.createElement('select'); selTeto.className = 'mini'; selTeto.id = 'teto-produto';
    const OPCOES = [['0', 'sem teto'], ['300', '5 min'], ['900', '15 min'], ['1800', '30 min'],
                    ['3600', '60 min'], ['7200', '120 min']];
    for (const [v, r] of OPCOES) {
      selTeto.appendChild(Object.assign(document.createElement('option'), { value: v, textContent: r }));
    }
    linhaTeto.appendChild(selTeto);
    linhaTeto.appendChild(document.createTextNode(' '));
    linhaTeto.appendChild(botao('gravar teto', 'mini', async () => {
      const rr = await api('/api/transmissao/teto',
                           { method: 'POST', body: JSON.stringify({ tempo_maximo_s: selTeto.value }) });
      const dd = rr.corpo || {};
      mostrarRecado(rr.ok
        ? ('teto do produto = ' + (dd.teto_do_produto_s ? (dd.teto_do_produto_s / 60) + ' min' : 'sem teto'))
        : ('recusado: ' + JSON.stringify(dd)), !rr.ok);
      carregarPedidos();
    }));
  } else {
    linhaTeto.textContent = 'só o administrador define o teto do produto.';
  }
  caixaOps.appendChild(linhaTeto);

  /* TRILHA DAS GRAVACOES (dono, 18/11/2026): a VPS guarda o arquivo so' ate' o cliente baixar e sair
     — o que FICA e' esta trilha: quem gravou, quanto tinha, se baixou e quando o arquivo foi apagado. */
  const tituloGrav = document.createElement('p'); tituloGrav.className = 'nota'; tituloGrav.id = 'env-grav-titulo';
  tituloGrav.textContent = 'Gravações (o arquivo só fica na VPS até o cliente baixar e sair da tela; '
    + 'o histórico fica):';
  caixaOps.appendChild(tituloGrav);
  const listaGravacoes = document.createElement('div'); listaGravacoes.id = 'env-gravacoes';
  caixaOps.appendChild(listaGravacoes);

  function restanteEmTexto(seg) {
    const s = Math.max(0, parseInt(seg || 0, 10));
    return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
  }

  function tamanhoEmMB(bytes) { return (Math.max(0, bytes || 0) / 1048576).toFixed(1) + ' MB'; }

  function horaCurta(carimbo) { return carimbo ? (carimbo + '').replace('T', ' ').slice(0, 19) : '—'; }

  async function carregarPedidos() {
    if (listaPedidos) listaPedidos.textContent = 'procurando os pedidos abertos...';
    const r = await api('/api/transmissao/pedidos');
    const d = r.corpo || {};
    if (listaPedidos) limpar(listaPedidos);
    limpar(listaGravacoes);
    if (!r.ok) {
      // o admin NAO tem a lista de pedidos (so' a operacao tem): a falha aparece junto das gravacoes.
      const aviso = recado('não consegui ler os pedidos/gravações: ' + JSON.stringify(d), true);
      (listaPedidos || listaGravacoes).appendChild(aviso);
      return;
    }
    const selTeto = document.getElementById('teto-produto');
    if (selTeto) selTeto.value = String(d.teto_do_produto_s || 0);
    listaGravacoes.appendChild(tabela([
      { rotulo: 'Começou', valor: (l) => horaCurta(l.comecou_em) },
      { rotulo: 'Embarcação', valor: (l) => l.embarcacao_nome || l.embarcacao_id },
      { rotulo: 'Câmera', valor: (l) => l.camera_id },
      { rotulo: 'Quem gravou', valor: (l) => l.usuario_email },
      { rotulo: 'Tamanho', valor: (l) => tamanhoEmMB(l.bytes)
          + (l.segundos ? ' · ' + restanteEmTexto(l.segundos) : '') },
      { rotulo: 'Baixou', valor: (l) => (l.baixada_em ? 'sim — ' + horaCurta(l.baixada_em) : 'não') },
      { rotulo: 'Arquivo', valor: (l) => (l.no_disco
          ? (l.baixar_ate ? 'no disco · o cliente tem até ' + horaCurta(l.baixar_ate) : 'no disco')
          : (l.apagada_em ? 'apagado em ' + horaCurta(l.apagada_em) : 'ainda não pronto')) },
    ], (d.gravacoes || []), 'nenhuma gravação ainda'));

    if (listaPedidos) listaPedidos.appendChild(tabela([
      { rotulo: 'Embarcação', valor: (l) => l.embarcacao_nome || l.embarcacao_id },
      { rotulo: 'Câmera', valor: (l) => l.camera_rotulo || l.camera_id },
      { rotulo: 'Quem pediu', valor: (l) => l.usuario_email },
      { rotulo: 'Tempo', valor: (l) => Math.round((l.segundos_max || 0) / 60) + ' min' },
      { rotulo: 'Estado', valor: (l) => (l.estado === 'no_ar' ? 'no ar' : 'pedido enviado')
          + (l.gravando ? ' · gravando' : '') },
      { rotulo: 'Restante', valor: (l) => restanteEmTexto(l.segundos_restantes) },
      { rotulo: 'Cancelar', valor: (l) => botao('cancelar pedido', 'mini', async () => {
          const rr = await api('/api/transmissao/' + encodeURIComponent(l.id) + '/cancelar',
                               { method: 'POST', body: '{}' });
          const dd = rr.corpo || {};
          mostrarRecado(rr.ok
            ? (dd.cancelada
                ? ('pedido cancelado' + (dd.camera_mandada_parar
                    ? ' — o bordo foi mandado parar' : ' — outro cliente continua vendo'))
                : ('nada a cancelar: ' + (dd.motivo || '')))
            : ('recusado: ' + JSON.stringify(dd)), !rr.ok);
          carregarPedidos();
        }) }], (d.pedidos || []), 'nenhum pedido aberto agora'));
  }
  carregarPedidos();

  /* O QUE FICA NA TELA DO ADMIN (dono, 18/11/2026: "por que esses testes de video estao na minha tela?
     isso nao e' necessario e ainda da' o aspecto de baguncado"): transmissao ao vivo, teto do produto e a
     trilha das gravacoes. O caminho de bancada (comprimir, medir, publicar) fica so' com a OPERACAO. */
  const LISTA_ALVO = ['', ...ALVOS_DE_ENVIO_K];

  const caixa = document.createElement('div'); caixa.className = 'caixa-form';
  caixa.appendChild(Object.assign(document.createElement('h2'),
    { textContent: ehOperador ? 'Teste de vídeo (bancada): comprimir, medir e publicar + transmissão ao vivo'
                              : 'Transmitir ao vivo (contínuo)' }));

  // Para onde vão os fluxos DESTA máquina (PC de captura -> lado terra). Endereço de serviço interno:
  // a API só entrega para a operação, e o navegador do cliente nunca recebe este dado.
  const linhaDestino = document.createElement('p'); linhaDestino.className = 'nota'; linhaDestino.id = 'env-destino';
  linhaDestino.textContent = 'procurando para onde vão os vídeos desta máquina...';
  caixa.appendChild(linhaDestino);
  fetchCaptura('/api/envios/destino').then((r) => r.json()).then((d) => {
    linhaDestino.textContent = d && d.repassa
      ? `Os vídeos desta máquina sobem, já comprimidos, para ${d.destino}.`
      : 'Nada sai desta máquina: o repasse para o lado terra não está configurado (config.json: destinoSrt).';
  }).catch((e) => { linhaDestino.textContent = 'não consegui falar com o servidor: ' + e.message; });

  /* A "Qualidade por câmera (lista fechada)" SAIU da tela (dono, 18/11/2026). A banda do que esta' no ar
     agora e' escolhida na propria transmissao ao vivo, abaixo — uma escolha, num lugar so'. */

  const linha1 = document.createElement('div'); linha1.className = 'linha-form'; caixa.appendChild(linha1);
  const rm = document.createElement('div'); rm.appendChild(Object.assign(document.createElement('label'), { textContent: 'De onde vem o vídeo' }));
  const modo = document.createElement('select'); modo.id = 'env-modo';
  const MODOS = [['arquivo', 'arquivo do computador'], ['url', 'link (http ou YouTube)'],
                 ['camera', 'câmera ligada nesta máquina (ao vivo)'],
                 ['sintetica', 'teste sintético (sem câmera nenhuma)'],
                 ['radar', 'radar da embarcação (sinal .drq ou pela rede)']];
  // bancada (arquivo/link) so' aparece para a OPERACAO: a tela do admin e' transmissao ao vivo.
  for (const [v, r] of MODOS.filter(([vv]) => ehOperador || (vv !== 'arquivo' && vv !== 'url'))) {
    const o = document.createElement('option'); o.value = v; o.textContent = r; modo.appendChild(o);
  }
  rm.appendChild(modo); linha1.appendChild(rm);
  const ra = document.createElement('div'); ra.appendChild(Object.assign(document.createElement('label'), { textContent: 'Arquivo de vídeo' }));
  const arquivo = document.createElement('input'); arquivo.type = 'file'; arquivo.accept = 'video/*'; arquivo.id = 'env-arquivo';
  ra.appendChild(arquivo); linha1.appendChild(ra);
  const url = campo(linha1, 'env-url', 'Link do vídeo', '');
  const rv = document.createElement('div');
  rv.appendChild(Object.assign(document.createElement('label'), { textContent: 'Webcam / dispositivo' }));
  const dispositivo = document.createElement('select'); dispositivo.id = 'env-dispositivo';
  const avisoDisp = document.createElement('div'); avisoDisp.id = 'env-dispositivo-aviso';
  avisoDisp.className = 'nota'; avisoDisp.style.display = 'none';
  rv.appendChild(dispositivo); rv.appendChild(avisoDisp); linha1.appendChild(rv);
  const rs = document.createElement('div');
  rs.appendChild(Object.assign(document.createElement('label'), { textContent: 'Segundos a capturar' }));
  const segundos = document.createElement('input'); segundos.type = 'number'; segundos.min = '3'; segundos.max = '120';
  segundos.value = '10'; segundos.id = 'env-segundos'; rs.appendChild(segundos); linha1.appendChild(rs);

  const linha2 = document.createElement('div'); linha2.className = 'linha-form'; caixa.appendChild(linha2);
  const rotulo = campo(linha2, 'env-rotulo', 'Rótulo na tela', '');
  /* QUALIDADE (dono, 18/11/2026: "diferente dos testes de video, nao consigo escolher a qualidade do
     video, continua com a caixa de selecao antiga, sem a selecao de 1500 a 300 kbps"). Fonte VIVA escolhe
     BANDA na lista fechada (a mesma do radar e do alvo por camera); arquivo/link (bancada) continuam
     escolhendo CRF — ali "qualidade" e' compressao, nao banda. */
  const rq = document.createElement('div');
  const rotuloQualidade = Object.assign(document.createElement('label'), { textContent: 'Qualidade (banda do vídeo)' });
  rq.appendChild(rotuloQualidade);
  const qualidade = document.createElement('select'); qualidade.id = 'env-qualidade';
  const QUALIDADE_CRF = [['auto', 'automático — maior compressão sem perder qualidade (recomendado)'],
                         ['crf26', 'melhor imagem (comprime menos)'], ['crf30', 'equilibrado'],
                         ['crf34', 'máxima compressão (imagem mais simples)']];
  const ehVivo = () => (modo.value === 'camera' || modo.value === 'sintetica' || modo.value === 'radar');
  const preencherQualidade = () => {
    const querido = qualidade.value;
    qualidade.innerHTML = '';
    const lista = ehVivo() ? LISTA_ALVO.map((v) => [v, v ? v.replace('k', ' kbps') : 'padrão da tela'])
                           : QUALIDADE_CRF;
    for (const [v, r] of lista) {
      const o = document.createElement('option'); o.value = v; o.textContent = r; qualidade.appendChild(o);
    }
    qualidade.value = lista.some(([v]) => v === querido) ? querido : (ehVivo() ? '' : 'auto');
    rotuloQualidade.textContent = ehVivo() ? 'Qualidade (banda do vídeo)' : 'Qualidade (quanto comprimir)';
  };
  rq.appendChild(qualidade); linha2.appendChild(rq);
  const rf = document.createElement('div'); rf.appendChild(Object.assign(document.createElement('label'), { textContent: 'Quadros por segundo' }));
  const fps = document.createElement('select'); fps.id = 'env-fps';
  for (const [v, r] of [['30', '30 (padrão)'], ['25', '25'], ['60', '60 (gasta mais banda)']]) {
    const o = document.createElement('option'); o.value = v; o.textContent = r; fps.appendChild(o);
  }
  rf.appendChild(fps); linha2.appendChild(rf);
  const rr = document.createElement('div'); rr.appendChild(Object.assign(document.createElement('label'), { textContent: 'Áudio' }));
  const audio = document.createElement('select'); audio.id = 'env-audio';
  for (const [v, r] of [['0', 'sem áudio'], ['1', 'manter (48 kbps)']]) {
    const o = document.createElement('option'); o.value = v; o.textContent = r; audio.appendChild(o);
  }
  rr.appendChild(audio); linha2.appendChild(rr);
  const cy = document.createElement('div'); cy.appendChild(Object.assign(document.createElement('label'), { textContent: 'Repetir em laço ao publicar' }));
  const repetir = document.createElement('select'); repetir.id = 'env-repetir';
  for (const [v, r] of [['1', 'sim (parece ao vivo)'], ['0', 'não']]) {
    const o = document.createElement('option'); o.value = v; o.textContent = r; repetir.appendChild(o);
  }
  cy.appendChild(repetir); linha2.appendChild(cy);

  const linha3 = document.createElement('div'); linha3.className = 'linha-form'; caixa.appendChild(linha3);
  const btnComprimir = botao('1) Comprimir e medir', 'principal', () => {});
  btnComprimir.id = 'env-comprimir';

  // ---- RADAR da embarcação (Fase 6, 17/11/2026) ------------------------------------------------
  // Cada embarcação pode ter o SEU radar (fonte, modo de imagem e taxa), como o alvo por câmera:
  // a escolha fica GRAVADA na embarcação e passa a ser o padrão dos próximos envios dela.
  const linhaRadar = document.createElement('div'); linhaRadar.className = 'linha-form';
  linhaRadar.id = 'env-radar'; caixa.appendChild(linhaRadar);
  const rEmb = document.createElement('div');
  rEmb.appendChild(Object.assign(document.createElement('label'), { textContent: 'Embarcação do radar' }));
  const radarEmbarcacao = document.createElement('select'); radarEmbarcacao.id = 'env-radar-embarcacao';
  rEmb.appendChild(radarEmbarcacao); linhaRadar.appendChild(rEmb);
  const radarFonte = campo(linhaRadar, 'env-radar-fonte', 'Fonte do sinal (.drq ou tcp://host:porta)', '');
  const rModo = document.createElement('div');
  rModo.appendChild(Object.assign(document.createElement('label'), { textContent: 'Imagem do radar' }));
  const radarModo = document.createElement('select'); radarModo.id = 'env-radar-modo';
  for (const [v, r] of [['ppi', 'PPI (imagem de radar)'], ['cru', 'cru (radiais desdobrados)']]) {
    const o = document.createElement('option'); o.value = v; o.textContent = r; radarModo.appendChild(o);
  }
  rModo.appendChild(radarModo); linhaRadar.appendChild(rModo);
  const rTaxa = document.createElement('div');
  rTaxa.appendChild(Object.assign(document.createElement('label'), { textContent: 'Taxa do radar' }));
  const radarTaxa = document.createElement('select'); radarTaxa.id = 'env-radar-taxa';
  for (const [v, r] of [['30fps', '30 imagens por segundo'], ['volta', '1 imagem por volta']]) {
    const o = document.createElement('option'); o.value = v; o.textContent = r; radarTaxa.appendChild(o);
  }
  rTaxa.appendChild(radarTaxa); linhaRadar.appendChild(rTaxa);
  const rAlvoRadar = document.createElement('div');
  rAlvoRadar.appendChild(Object.assign(document.createElement('label'), { textContent: 'Alvo do radar (banda)' }));
  const radarAlvo = document.createElement('select'); radarAlvo.id = 'env-radar-alvo';
  for (const v of ALVOS_DE_ENVIO_K) {
    const o = document.createElement('option'); o.value = v; o.textContent = v; radarAlvo.appendChild(o);
  }
  rAlvoRadar.appendChild(radarAlvo); linhaRadar.appendChild(rAlvoRadar);
  const rGravar = document.createElement('div');
  const btnGravarRadar = botao('Gravar na embarcação', '', () => {});
  const radarAviso = document.createElement('div'); radarAviso.className = 'nota'; radarAviso.id = 'env-radar-aviso';
  rGravar.appendChild(btnGravarRadar); rGravar.appendChild(radarAviso); linhaRadar.appendChild(rGravar);
  // O recado fica guardado junto com o formulario: a tela se redesenha sozinha e o cartao novo tem de
  // mostrar de novo o que o operador acabou de ver ("gravado"/"recusado") em vez de apagar com uma leitura.
  const mostrarAvisoRadar = (texto, acao) => {
    radarAviso.textContent = texto;
    A.radarAviso = { texto: texto, em: Date.now(), acao: !!acao };
  };
  const avisoDoOperadorRecente = () =>
    !!(A.radarAviso && A.radarAviso.acao && (Date.now() - A.radarAviso.em) < 10000);
  if (A.radarAviso) radarAviso.textContent = A.radarAviso.texto;

  let radarAcao = 0;                     // numero da acao do operador (leitura velha nao apaga recado novo)
  const lerRadarDaEmbarcacao = async () => {
    // CORRIDA REAL (17/11/2026, vista na prova de tela): a leitura inicial do radar podia chegar DEPOIS do
    // operador gravar/errar e sobrescrever o aviso dele ("gravado"/"recusado" virava "ainda nao tem radar
    // gravado"). Cada leitura tira um numero e so' escreve se NINGUEM agiu no meio.
    const meu = radarAcao;
    try {
      const q = radarEmbarcacao.value ? ('?embarcacao_id=' + encodeURIComponent(radarEmbarcacao.value)) : '';
      const r = await fetchCaptura('/api/embarcacoes/radar' + q);
      const j = await r.json();
      if (radarAcao !== meu) return;      // o operador agiu enquanto isto voltava: nao apago o recado dele
      if (!r.ok) { radarAviso.textContent = j.erro || ('erro ' + r.status); return; }
      // REDESENHO NO MEIO DA DIGITACAO (17/11/2026): o que o operador JA' escolheu/digitou no radar nao
      // pode sumir quando a tela se redesenha sozinha — o que esta' na tela (A.radarForm) vence o gravado.
      const guardado = A.radarForm;
      if (radarEmbarcacao.dataset.preenchido !== '1') {
        radarEmbarcacao.innerHTML = '';
        for (const e of (j.embarcacoes || [])) {
          const o = document.createElement('option'); o.value = e.id; o.textContent = e.nome || e.id;
          radarEmbarcacao.appendChild(o);
        }
        radarEmbarcacao.dataset.preenchido = '1';
        if (j.radar && j.radar.embarcacao_id) radarEmbarcacao.value = j.radar.embarcacao_id;
      }
      if (guardado && guardado.embarcacao_id) radarEmbarcacao.value = guardado.embarcacao_id;
      const cfg = j.radar || {};
      radarFonte.value = guardado ? guardado.fonte : (cfg.fonte || '');
      radarModo.value = guardado ? guardado.modo : (cfg.modo || 'ppi');
      radarTaxa.value = guardado ? guardado.taxa : (cfg.taxa || '30fps');
      radarAlvo.value = guardado ? guardado.alvo : (cfg.alvo || '1500k');
      const aviso = cfg.fonte
        ? ('gravado nesta embarcação: ' + cfg.modo + ' / ' + cfg.taxa + (cfg.alvo ? ' / ' + cfg.alvo : ''))
        : 'esta embarcação ainda não tem radar gravado';
      // nao apago o recado do operador com uma leitura que chegou depois da acao dele
      if (!avisoDoOperadorRecente()) mostrarAvisoRadar(aviso, false);
    } catch (e) {
      radarAviso.textContent = 'não consegui ler a config do radar (' + e.message + ')';
    }
  };
  btnGravarRadar.onclick = async () => {
    radarAcao += 1;                      // marca a acao: leitura que voltar atrasada nao apaga este recado
    guardarRadarNaTela();                // o que foi gravado tambem fica guardado na tela (redesenho nao perde)
    const corpo = { embarcacao_id: radarEmbarcacao.value, fonte: radarFonte.value.trim(),
      modo: radarModo.value, taxa: radarTaxa.value, alvo: radarAlvo.value };
    const r = await fetchCaptura('/api/embarcacoes/radar', { method: 'POST',
      headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) });
    const j = await r.json();
    mostrarAvisoRadar(r.ok
      ? ('gravado: ' + j.radar.modo + ' / ' + j.radar.taxa + (j.radar.alvo ? ' / ' + j.radar.alvo : ''))
      : ('recusado: ' + (j.erro || r.status) + (j.modos ? ' · opções: ' + j.modos.join(', ') : '')), true);
  };
  const guardarRadarNaTela = () => {
    A.radarForm = { embarcacao_id: radarEmbarcacao.value, fonte: radarFonte.value,
                    modo: radarModo.value, taxa: radarTaxa.value, alvo: radarAlvo.value };
  };
  for (const el of [radarFonte, radarModo, radarTaxa, radarAlvo]) {
    el.addEventListener('input', guardarRadarNaTela);
    el.addEventListener('change', guardarRadarNaTela);
  }
  // O que o operador ja' tinha digitado/gravado volta JUNTO com a linha (na hora, sem esperar o servidor):
  // entre a montagem e a leitura que volta da rede havia uma janela em que os campos ficavam vazios — e um
  // clique nessa janela gravava "informe a fonte do radar" (corrida vista na prova de tela, 17/11/2026).
  if (A.radarForm) {
    radarFonte.value = A.radarForm.fonte || '';
    radarModo.value = A.radarForm.modo || 'ppi';
    radarTaxa.value = A.radarForm.taxa || '30fps';
    radarAlvo.value = A.radarForm.alvo || '1500k';
  }
  radarEmbarcacao.onchange = () => { A.radarForm = null; lerRadarDaEmbarcacao(); };
  lerRadarDaEmbarcacao();

  linha3.appendChild(btnComprimir);
  const btnPublicar = botao('2) Publicar no ar (a última compressão)', '', () => {});
  if (ehOperador) linha3.appendChild(btnPublicar);   // publicar a compressão é bancada (só a operação)
  const progresso = document.createElement('div'); progresso.className = 'sub'; progresso.id = 'env-progresso';
  linha3.appendChild(progresso);
  const dizer = (txt) => { A.envioProgresso = txt; progresso.textContent = txt; };
  if (A.envioProgresso) progresso.textContent = A.envioProgresso;
  t.appendChild(caixa);

  const legenda = document.createElement('div'); legenda.className = 'sub';
  legenda.textContent = 'Fonte viva (webcam do notebook ou teste sintético) transmite CONTINUAMENTE, igual à operação: ' +
    'a imagem é a real da câmera e o envio só para quando você clicar em "parar". ' +
    'Arquivo e link continuam com o caminho de comprimir, medir e publicar. ' +
    'Entrada = tamanho do seu vídeo original · Saída = tamanho depois de comprimir · ' +
    'Compressão = quanta banda foi economizada · Tempo = quanto a compressão levou · Qualidade = semelhança com o ' +
    'original (1,000 = idêntico) · No ar = desde quando o vídeo comprimido está publicado.' +
        ' · PISO: compressão de pelo menos 73% e qualidade de pelo menos 0,9733 nominal, com margem de 0,002 ' +
    '(aceita 0,9713: 0,9720 numa compressão de 78% entra) — abaixo disso a linha fica com ✗.';
  if (ehOperador) t.appendChild(legenda);   // a legenda de medições (CRF, SSIM, pisos) é da bancada

  const guardar = () => { A.envioForm = { modo: modo.value, url: url.value, rotulo: rotulo.value,
    qualidade: qualidade.value, fps: fps.value, audio: audio.value, repetir: repetir.value,
    dispositivo: dispositivo.value, segundos: segundos.value }; };
  for (const el of [modo, url, rotulo, qualidade, fps, audio, repetir, dispositivo, segundos]) {
    el.addEventListener('input', guardar); el.addEventListener('change', guardar);
  }
  if (guardado.modo) {
    modo.value = guardado.modo; url.value = guardado.url || ''; rotulo.value = guardado.rotulo || '';
    qualidade.value = guardado.qualidade || 'auto'; fps.value = guardado.fps || '30';
    audio.value = guardado.audio || '0'; repetir.value = guardado.repetir || '1';
    if (guardado.segundos) segundos.value = guardado.segundos;
  }
  if (focoAntes) {   // devolve o foco/cursor: o redesenho nao pode interromper quem esta' digitando
    const alvo = document.getElementById(focoAntes.id);
    if (alvo && typeof alvo.focus === 'function') {
      alvo.focus();
      if (focoAntes.ini !== undefined) { try { alvo.setSelectionRange(focoAntes.ini, focoAntes.fim); } catch (e) { /* select */ } }
    }
  }
  let semCamera = false;                 // nenhuma camera nesta maquina (nunca finge uma)
  const preencherDispositivos = async (tentativa = 0) => {
    if (dispositivo.dataset.pronto) return;
    const MOTIVO = 'Câmera ligada NESTA máquina aparece com o Servidor local no ar e base http://127.0.0.1:8765 '
      + '— o menu do aplicativo tem "Testar câmeras desta máquina".';
    let r = null;
    try {
      r = await fetchCaptura('/api/dispositivos');
    } catch (e) {
      // O SERVIDOR LOCAL PODE ESTAR SUBINDO (python + banco + ffmpeg levam alguns segundos) ou ter caído.
      // Antes isto deixava a caixa VAZIA e calada — era o "não está reconhecendo câmeras" (18/11/2026).
      if (tentativa < 6) { setTimeout(() => preencherDispositivos(tentativa + 1), 1500); return; }
      dispositivo.innerHTML = '';
      const o = document.createElement('option');
      o.value = ''; o.textContent = '— lista de câmeras indisponível —'; o.disabled = true;
      dispositivo.appendChild(o);
      semCamera = true;
      avisoDisp.style.display = '';
      avisoDisp.textContent = 'não consegui falar com o servidor que lista as câmeras (' + e.message + '). ' + MOTIVO;
      btnComprimir.disabled = (modo.value === 'camera');
      return;                      // sem `pronto`: quando o servidor subir, a próxima troca de modo tenta de novo
    }
    if (!r.ok) {
      // Antes voltava calada: com o endereco apontado para o lado terra e sem sessao a API responde
      // erro, a lista ficava vazia e nada dizia o motivo (foi o "nao acha as cameras" no cliente).
      let erro = '';
      try { erro = ((await r.json()) || {}).erro || ''; } catch (e) {}
      dispositivo.innerHTML = '';
      const o = document.createElement('option');
      o.value = ''; o.textContent = '\u2014 lista de c\u00e2meras indispon\u00edvel \u2014'; o.disabled = true;
      dispositivo.appendChild(o);
      semCamera = true;
      avisoDisp.style.display = '';
      avisoDisp.textContent = 'a API em uso (' + location.origin + ') respondeu HTTP ' + r.status +
        (erro ? ' (' + erro + ')' : '') + '. C\u00e2mera ligada NESTA m\u00e1quina aparece com o Servidor local no ar e ' +
        'base http://127.0.0.1:8765 \u2014 o menu do aplicativo tem "Testar c\u00e2meras desta m\u00e1quina".';
      btnComprimir.disabled = (modo.value === 'camera');
      dispositivo.dataset.pronto = '1';
      return;
    }
    const d = await r.json();
    // `dispositivos` traz o seletor unico (@device_pnp_...) de cada camera: e' o que permite
    // DUAS cameras de mesmo nome existirem ao mesmo tempo (antes as duas viravam a mesma e a
    // segunda era recusada como ja cadastrada). `video` (nomes) fica como reserva.
    const cams = (d.dispositivos && d.dispositivos.length)
      ? d.dispositivos.map((x) => ({ valor: x.seletor || x.video, rotulo: x.rotulo || x.video }))
      : (d.video || []).map((v) => ({ valor: v, rotulo: v }));
    dispositivo.innerHTML = '';
    semCamera = !cams.length;
    if (semCamera) {
      const o = document.createElement('option');
      o.value = ''; o.textContent = '— nenhuma câmera nesta máquina —'; o.disabled = true;
      dispositivo.appendChild(o);
      avisoDisp.style.display = '';
      // quando não há câmera nenhuma, a causa mais comum é ffmpeg ausente: dizer isso, e não só "vazio"
      const ff = (d.ffmpeg || {}).ffmpeg || {};
      const sobreFfmpeg = /^nenhum/.test(ff.origem || '')
        ? 'o app não achou o ffmpeg (nem embutido, nem no PATH da máquina): sem ele nenhuma câmera é listada. '
        : '';
      avisoDisp.textContent = sobreFfmpeg + ((d.pedido_de === 'outra_maquina')
        ? 'esta tela est\u00e1 em ' + location.origin + ' e a lista vem de "' + (d.maquina || 'outra máquina') + '" (lado terra): câmera ligada NESTA máquina só ' +
          'aparece com o Servidor local no ar e base http://127.0.0.1:8765. ' + (d.motivo || '')
        : (d.motivo || d.erro || 'nenhuma câmera encontrada nesta máquina'));
      btnComprimir.disabled = (modo.value === 'camera');
      dispositivo.dataset.pronto = '1';
      return;
    }
    avisoDisp.style.display = 'none';
    for (const v of cams) {
      const o = document.createElement('option'); o.value = v.valor; o.textContent = v.rotulo; dispositivo.appendChild(o);
    }
    btnComprimir.disabled = false;
    dispositivo.dataset.pronto = '1';
  };
  const trocarModo = () => {
    const ehArquivo = modo.value === 'arquivo';
    const ehLink = modo.value === 'url';
    const ehViva = modo.value === 'camera' || modo.value === 'sintetica' || modo.value === 'radar';
    const ehRadar = modo.value === 'radar';
    arquivo.parentElement.style.display = ehArquivo ? '' : 'none';
    url.parentElement.style.display = ehLink ? '' : 'none';
    rv.style.display = modo.value === 'camera' ? '' : 'none';
    linhaRadar.style.display = ehRadar ? '' : 'none';
    rs.style.display = 'none';            // fonte viva: envio CONTÍNUO, sem tempo determinado
    cy.style.display = ehViva ? 'none' : '';   // transmissão contínua não repete em laço
    // a lista de qualidade muda com o modo: fonte viva escolhe BANDA (1500k...300k), bancada escolhe CRF
    preencherQualidade();
    // streaming não tem "comprimir e medir" nem "publicar depois": é ao vivo, direto
    btnComprimir.textContent = ehRadar ? 'Transmitir o radar ao vivo' : (ehViva ? 'Transmitir ao vivo (contínuo)' : '1) Comprimir e medir');
    btnComprimir.disabled = (modo.value === 'camera' && semCamera);
    btnPublicar.style.display = ehViva ? 'none' : '';
    if (modo.value === 'camera') preencherDispositivos();
  };
  modo.onchange = () => { trocarModo(); guardar(); };
  trocarModo();
  // O guardado volta DEPOIS do primeiro desenho: a lista de qualidade muda com o modo (banda no vivo,
  // CRF na bancada) e um valor salvo so' pode ser reposto quando as opcoes certas ja' estao na tela.
  if (LISTA_ALVO.includes(guardado.qualidade || '') && ehVivo()) qualidade.value = guardado.qualidade;

  const lista = document.createElement('div'); lista.id = 'env-compressoes'; if (ehOperador) t.appendChild(lista);
  let ultimos = [];

  /* NO AR AGORA (tela do ADMIN): a bancada sai, mas o envio contínuo que o próprio admin ligou precisa
     de um botão de PARAR — sem isto o "Transmitir ao vivo" não teria como ser encerrado. */
  const caixaNoAr = document.createElement('div'); caixaNoAr.className = 'caixa-form'; caixaNoAr.id = 'env-no-ar';
  caixaNoAr.appendChild(Object.assign(document.createElement('h2'), { textContent: 'No ar agora' }));
  const listaNoAr = document.createElement('div'); caixaNoAr.appendChild(listaNoAr);
  if (!ehOperador) t.appendChild(caixaNoAr);

  const montarTabela = (linhas, ingestoes) => {
    const porFluxo = {};
    for (const g of ingestoes || []) {
      const atual = porFluxo[g.fluxo_id];
      if (!atual) porFluxo[g.fluxo_id] = g;
      else if ((atual.estado !== 'no ar' || atual.estado === 'encerrado') && g.estado === 'no ar') porFluxo[g.fluxo_id] = g;
      else if (g.id > atual.id && atual.estado !== 'no ar') porFluxo[g.fluxo_id] = g;
    }
    return tabela([
      { rotulo: '#', campo: 'id' },
      { rotulo: 'Rótulo', campo: 'rotulo' },
      { rotulo: 'Entrada (original)', valor: (l) => (l.mb_entrada === null ? '—' : l.mb_entrada + ' MB') +
          (l.bitrate_entrada_kbps ? ' · ' + Math.round(l.bitrate_entrada_kbps) + ' kbps' : '') },
      { rotulo: 'Saída (comprimido)', valor: (l) => (l.mb_saida === null ? '—' : l.mb_saida + ' MB') +
          (l.bitrate_saida_kbps ? ' · ' + Math.round(l.bitrate_saida_kbps) + ' kbps' : '') },
      { rotulo: 'Compressão', valor: (l) => (l.compressao_pct === null || l.compressao_pct === undefined) ? '—'
          : (l.compressao_pct > 0 ? '↓ ' : '↑ ') + Math.abs(l.compressao_pct).toLocaleString('pt-BR', { maximumFractionDigits: 1 }) + '%' +
            (l.passa_pisos === 1 || l.passa_pisos === true ? ' ✓' : (l.passa_pisos === 0 || l.passa_pisos === false ? ' ✗ (abaixo do piso)' : '')) },
      { rotulo: 'Tempo da compressão', valor: (l) => (l.segundos_encode === null || l.segundos_encode === undefined) ? '—'
          : l.segundos_encode.toLocaleString('pt-BR', { maximumFractionDigits: 1 }) + ' s' +
            (l.velocidade_x ? ' (' + l.velocidade_x + '× o tempo real)' : '') },
      { rotulo: 'Qualidade', valor: (l) => (l.ssim === null || l.ssim === undefined) ? '—' : Number(l.ssim).toFixed(4).replace('.', ',') },
      { rotulo: 'fps', valor: (l) => (l.fps || '—') + (l.crf ? ' · CRF ' + l.crf : '') },
      { rotulo: 'No ar', valor: (l) => {
          if (!l.publicado) return '—';
          const g = l.fluxo_id ? porFluxo[l.fluxo_id] : null;
          if (!g) return 'publicado';
          return (g.duracao_s ? Math.round(g.duracao_s) + ' s' : 'publicado') +
                 (g.fps ? ' · ' + numOu(g.fps) + ' fps' : '') + (g.estado ? ' · ' + g.estado : '');
        } },
      { rotulo: 'Ações', valor: (l) => {
          const cx = document.createElement('div'); cx.className = 'linha-acoes';
          if (l.existe) {
            const a = document.createElement('a'); a.className = 'botao'; a.href = l.baixar;
            a.textContent = 'baixar'; a.setAttribute('download', ''); cx.appendChild(a);
          }
          if (!l.publicado) cx.appendChild(botao('publicar', '', () => publicar(l.id)));
          else cx.appendChild(botao('parar', '', () => pararFluxo(l)));
          cx.appendChild(botao('remover', '', () => remover(l.id)));
          return cx;
        } }
    ], linhas, 'Nenhuma compressão ainda: escolha o vídeo e clique em "Comprimir e medir".');
  };

  const pararIngestao = async (id) => {
    await fetchCaptura('/api/ingestao/parar', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: id, remover: false }) });
    carregar();
  };
  const tabelaNoAr = (ing) => tabela([
    { rotulo: 'Rótulo', valor: (l) => l.rotulo || l.fluxo_id },
    { rotulo: 'Fluxo', valor: (l) => l.fluxo_id },
    { rotulo: 'Desde', valor: (l) => horaCurta(l.criado_em) },
    { rotulo: 'Banda', valor: (l) => (l.bitrate_alvo || '—') + (l.fps ? ' · ' + numOu(l.fps) + ' fps' : '') },
    { rotulo: 'Estado', valor: (l) => (l.estado === 'no_ar' ? 'no ar' : (l.estado || '—')) },
    { rotulo: 'Parar', valor: (l) => botao('parar', 'mini', () => pararIngestao(l.id)) },
  ], (ing || []).filter((l) => l.estado === 'no_ar' || l.estado === 'iniciando'), 'nada no ar agora');

  const carregar = async () => {
    const ri = await fetchCaptura('/api/ingestoes');
    const ing = ri.ok ? ((await ri.json()).ingestoes || []) : [];
    if (!ehOperador) {
      limpar(listaNoAr);
      if (!ri.ok) { listaNoAr.appendChild(recado('não consegui ler os envios desta máquina.', true)); return; }
      listaNoAr.appendChild(tabelaNoAr(ing));
      return;
    }
    const r = await fetchCaptura('/api/compressoes');
    if (!r.ok) { limpar(lista); lista.appendChild(recado('Sem permissão para ver as compressões.', true)); return; }
    const d = await r.json();
    ultimos = d.compressoes || [];
    limpar(lista);
    // Se a montagem da tabela falhar (um campo inesperado numa linha), a tela diz o motivo em vez de
    // ficar sem tabela nenhuma — o operador precisa ver que algo deu errado, nao uma area vazia.
    try {
      lista.appendChild(montarTabela(ultimos, ing));
    } catch (e) {
      lista.appendChild(recado('não consegui montar a tabela de compressões: ' + (e && e.message ? e.message : e), true));
    }
  };
  const publicar = async (id) => {
    dizer('publicando no ar…');
    const r = await fetchCaptura('/api/compressao/publicar', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: id }) });
    const j = await r.json();
    dizer(r.status === 201 ? ('no ar como "' + j.fluxo_id + '"') : ('falhou: ' + (j.erro || r.status)));
    if (r.status === 201) A.ultimaCompressao = id;
    carregar();
  };
  const pararFluxo = async (l) => {
    const ri = await fetchCaptura('/api/ingestoes');
    const ing = ri.ok ? ((await ri.json()).ingestoes || []) : [];
    const g = ing.filter((x) => x.fluxo_id === l.fluxo_id).pop();
    if (!g) { dizer('não achei o fluxo para parar'); return; }
    await fetchCaptura('/api/ingestao/parar', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: g.id, remover: false }) });
    dizer('parei "' + l.fluxo_id + '"');
    carregar();
  };
  const remover = async (id) => {
    await fetchCaptura('/api/compressao/remover', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: id }) });
    carregar();
  };
  const resumo = (j) => 'comprimido: ' + j.entrada.mb + ' MB → ' + j.comprimido.mb + ' MB · ' +
    (j.corte_pct > 0 ? '↓ ' : '↑ ') + Math.abs(j.corte_pct) + '% · qualidade ' + (j.ssim === null ? '—' : j.ssim) +
    ' · ' + j.tempo_encode_s + ' s' + (j.crf ? ' · CRF ' + j.crf : '') +
    (j.passa_pisos ? ' · PISO ✓ (≥73% e ≥0,9713 · nominal 0,9733)' : ' · ATENÇÃO — ' + (j.aviso_pisos || 'abaixo do piso')) +
    '. Agora clique em "Publicar no ar".';

  btnComprimir.onclick = () => {
    const r = (rotulo.value || '').trim(), b = qualidade.value, qf = fps.value, aud = audio.value;
    if (modo.value === 'radar') {
      // RADAR (Fase 3/5/6): a fonte do sinal (.drq ou tcp://host:porta), o modo de imagem e a taxa vêm
      // da tela (o que ficou gravado na embarcação já aparece preenchido); o servidor desenha e sobe
      // pela MESMA cadeia da câmera.
      const emb = radarEmbarcacao.value;
      dizer('ligando o radar ao vivo… (envio contínuo: só para quando você mandar)');
      fetchCaptura('/api/ingestao/ao-vivo', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tipo: 'radar', fonte: radarFonte.value.trim(), modo: radarModo.value,
          taxa: radarTaxa.value, bitrate: radarAlvo.value, embarcacao_id: emb,
          rotulo: r || ('Radar de ' + emb) }) })
        .then(async (x) => ({ s: x.status, j: await x.json() }))
        .then(({ s, j }) => {
          if (s !== 201) { dizer('não deu para transmitir o radar: ' + (j.erro || s)); return; }
          dizer('NO AR: "' + (j.rotulo || 'radar') + '" (' + radarModo.value + '/' + radarTaxa.value +
            ', alvo ' + j.alvo + '). Acompanhe em Tempo real e Produção; para parar, use "parar" na linha abaixo.');
          carregar();
        });
      return;
    }
    if (modo.value === 'camera' || modo.value === 'sintetica') {
      const tipo = modo.value;
      const nomeFonte = tipo === 'camera' ? ((dispositivo.options[dispositivo.selectedIndex] || {}).textContent || 'webcam do notebook') : 'teste sintético';
      dizer('ligando o envio contínuo de ' + nomeFonte + '… (sem tempo determinado: só para quando você mandar)');
      fetchCaptura('/api/ingestao/ao-vivo', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tipo: tipo, dispositivo: dispositivo.value, fps: Number(qf) || 30,
          bitrate: (qualidade.value || 'auto'),          // banda escolhida na tela (1500k...300k)
          rotulo: r || nomeFonte }) })
        .then(async (x) => ({ s: x.status, j: await x.json() }))
        .then(({ s, j }) => {
          if (s !== 201) { dizer('falhou ao transmitir: ' + (j.erro || s)); return; }
          dizer('NO AR: "' + (j.rotulo || nomeFonte) + '" enviando sem parar (alvo ' + j.alvo + '). ' +
            'Acompanhe em Tempo real e Produção; para parar, use "parar" na linha abaixo.');
          carregar();
        });
      return;
    }
    if (modo.value === 'arquivo') {
      const f = arquivo.files && arquivo.files[0];
      if (!f) { dizer('escolha o arquivo de vídeo'); return; }
      const q = new URLSearchParams({ nome: f.name, qualidade: b, fps: qf, audio: aud });
      const x = new XMLHttpRequest();
      x.open('POST', urlDeCaptura('/api/ingestao/comprimir') + '?' + q.toString());
      x.upload.onprogress = (e) => { if (e.lengthComputable) dizer('enviando o original… ' + Math.round(e.loaded / e.total * 100) + '%'); };
      x.onload = () => {
        let j = {}; try { j = JSON.parse(x.responseText); } catch (e) {}
        if (x.status !== 201) { dizer('falhou: ' + (j.erro || x.status)); return; }
        A.ultimaCompressao = j.id;
        dizer(resumo(j));
        carregar();
      };
      dizer('comprimindo ' + f.name + '… (a busca da melhor compressão leva alguns segundos)');
      x.send(f);
    } else {
      const u = (url.value || '').trim();
      if (!/^https?:\/\//.test(u)) { dizer('cole um link http(s) válido'); return; }
      dizer('baixando e comprimindo o link…');
      fetchCaptura('/api/ingestao/comprimir', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: u, rotulo: r, qualidade: b, fps: qf, audio: aud }) })
        .then(async (x) => ({ s: x.status, j: await x.json() }))
        .then(({ s, j }) => {
          if (s !== 201) { dizer('falhou: ' + (j.erro || s)); return; }
          A.ultimaCompressao = j.id;
          dizer(resumo(j));
          carregar();
        });
    }
  };
  btnPublicar.onclick = () => {
    const id = A.ultimaCompressao || (ultimos[0] || {}).id;
    if (!id) { dizer('comprima um vídeo primeiro'); return; }
    publicar(id);
  };

  carregar();
  if (timerEnvios) { clearInterval(timerEnvios); timerEnvios = null; }
  if (timerTempo) { clearInterval(timerTempo); timerTempo = null; }
  if (timerProducao) { clearInterval(timerProducao); timerProducao = null; }
  timerEnvios = setInterval(() => { if (A.tela === 'envios') carregar(); }, 5000);
}

function telaAuditoria(t) {
  t.appendChild(tabela([{ rotulo: 'Quando', campo: 'em' }, { rotulo: 'Quem', valor: (l) => l.usuario_nome || l.email },
    { rotulo: 'Ação', campo: 'acao' }, { rotulo: 'Alvo', campo: 'alvo' }, { rotulo: 'IP', campo: 'ip' }],
    (A.resumo || {}).auditoria || [], 'sem registro'));
}

function telaSaude(t) {
  if (A.usuario.papel !== 'admin') { t.appendChild(recado('Somente o administrador do sistema vê esta área.', true)); return; }
  const s = A.sistema || {};
  const c = document.createElement('div'); c.className = 'cartoes';
  c.appendChild(cartao('API', s.api || '—', 'versão da API'));
  c.appendChild(cartao('Python', s.python || '—', 'runtime'));
  c.appendChild(cartao('Lado terra', s.mediamtx ? 'ativo' : 'fora', 'mediamtx'));
  c.appendChild(cartao('Chave de análise', s.chave_analytics_configurada ? 'configurada' : 'não configurada', 'agente de bordo (Fase 5)'));
  c.appendChild(cartao('Retenção', String(s.retencao_dias || '—'), 'política de gravação'));
  c.appendChild(cartao('Sessões abertas', (s.contagens && s.contagens.sessoes) || 0, 'usuários logados'));
  c.appendChild(cartao('Uptime', (s.uptime_s || 0) + ' s', 'desde ' + (s.iniciado_em || '—')));
  t.appendChild(c);
  const cont = s.contagens || {};
  t.appendChild(tabela([{ rotulo: 'Tabela', campo: 't' }, { rotulo: 'Linhas', campo: 'n' }],
    Object.keys(cont).map((k) => ({ t: k, n: cont[k] })), 'sem contagem'));
  const d = document.createElement('div'); d.className = 'recado ok';
  d.textContent = 'banco: ' + (s.banco || '—');
  t.appendChild(d);
}


/* --------------------------------------------------- saude do bordo (0.8.0, Fase 5)
   O bordo ENVIA o retrato; terra guarda e classifica. A tela nao sabe regra nenhuma: mostra o estado e o
   "o que fazer" que vieram prontos — e trata o SILENCIO como problema, nunca como "ok". */
const CORES_DE_SAUDE = { ok: '#22c55e', atencao: '#eab308', problema: '#ef4444' };

function seloDeSaude(estado) {
  const s = document.createElement('span');
  s.className = 'pill';
  s.textContent = ({ ok: 'tudo ok', atencao: 'atenção', problema: 'problema' })[estado] || estado;
  s.style.background = (CORES_DE_SAUDE[estado] || '#64748b') + '22';
  s.style.borderColor = CORES_DE_SAUDE[estado] || '#64748b';
  s.style.color = CORES_DE_SAUDE[estado] || '#94a3b8';
  return s;
}

/* ================================================================ FROTA (dashboard do admin)
   Dono (24/11/2026): "preciso de um dashboard também pro admin para monitoramento" e "preciso também
   que os videos sejam transmitidos no admin para eu acompanhar e monitorar". Uma tela só: cada
   embarcação numa linha, com o pior estado primeiro, os QUATRO números que o computador de captura
   manda sozinho (CPU, memória, disco e rede), quando ele falou por último, a camada POR CÂMERA — e o
   vídeo ao vivo, no MESMO player do cliente (`/fronts/video.js`). Aqui não se liga, não se para e não
   se grava: o admin ACOMPANHA (D3 do dono: "só quem visualiza é o cliente"). */
const PESO_DE_SAUDE = { problema: 0, alerta: 1, ok: 2, '': 3 };

function piorEstadoDo(s) {
  const sinais = (s && s.sinais) || [];
  if (sinais.some((x) => x.estado === 'problema')) return 'problema';
  if (sinais.some((x) => x.estado === 'alerta')) return 'alerta';
  if (sinais.length) return 'ok';
  return (s && s.estado) || '';
}

function tomDoNumero(v, atencao, problema) {
  if (v === null || v === undefined || v === '' || !isFinite(Number(v))) return 'neutro';
  const x = Number(v);
  return x >= problema ? 'ruim' : (x >= atencao ? 'atencao' : 'ok');
}

function numeroDaFrota(v, sufixo, casas) {
  if (v === null || v === undefined || v === '') return '—';
  return Number(v).toFixed(casas === undefined ? 1 : casas) + (sufixo || '');
}

/* O DISCO DA GRAVAÇÃO E A REDE, NA LINHA DO CARTÃO (dono, 27/11/2026: "note que não tem disco e nem
   rede"). A régua é o retrato do PC de captura: disco = onde a gravação do radar está (livre de total,
   com a cota escolhida quando existe); rede = o que a máquina movimentou no último intervalo. Nada de
   traço mudo: o que não foi medido diz "não medido". */
function linhaDoDisco(e) {
  /* Duas telas, dois nomes para a MESMA medida: o item do dashboard da frota usa `disco_*` e o cartão da
     embarcação usa `hd_radar_*`. A régua é uma só (o retrato do bordo) — aqui se aceita os dois nomes. */
  const livre = e.disco_livre_gb !== undefined ? e.disco_livre_gb : e.hd_radar_livre_gb;
  const total = e.disco_total_gb !== undefined ? e.disco_total_gb : e.hd_radar_total_gb;
  const pct = e.disco_usado_pct !== undefined ? e.disco_usado_pct : e.hd_radar_usado_pct;
  const nome = (e.disco_nome ? (e.disco_nome + ' ') : '');
  if (livre === null || livre === undefined || total === null || total === undefined) {
    return 'disco do radar: não medido';
  }
  /* 029/2 (dono, 08/12/2026: "cota de gravação continua duplicada"): a cota ESCOLHIDA não se repete
     aqui — ela é o campo "cota de gravação" no cartão do HD. Nesta linha fica só o MEDIDO (o disco). */
  return 'disco do radar ' + nome + numeroDaFrota(livre) + ' GB livres de ' + numeroDaFrota(total) +
    ' GB' + (pct === null || pct === undefined ? '' : ' (' + numeroDaFrota(pct) + '% usado)');
}

function linhaDaRede(e) {
  const tot = e.rede || {};
  const sub = e.rede_envio_mbps !== undefined ? e.rede_envio_mbps : tot.enviado_mbps;
  const des = e.rede_recebimento_mbps !== undefined ? e.rede_recebimento_mbps : tot.recebido_mbps;
  const motivo = (e.nao_medido || {}).rede || '';
  if ((sub === null || sub === undefined) && (des === null || des === undefined)) {
    return 'rede: não medida' + (motivo ? ' (' + motivo + ')' : '');
  }
  return 'rede ↑' + numeroDaFrota(sub) + ' / ↓' + numeroDaFrota(des) + ' Mbps agora';
}

function tileDaFrota(rot, valor, pe, tom) {
  const d = document.createElement('div');
  d.className = 'frota-num ' + (tom || 'neutro');
  const r = document.createElement('div'); r.className = 'rot'; r.textContent = rot;
  const v = document.createElement('div'); v.className = 'val'; v.textContent = valor;
  const p = document.createElement('div'); p.className = 'pe'; p.textContent = pe || '';
  d.append(r, v, p);
  return d;
}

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
/* ============================================================================ DASHBOARD DO ADMIN
   Padrão Dock Check (plano único 0.20.0, 25/11/2026). Dono: "tanto o dashboard do admin quanto o do
   app de captura continuam horríveis, precisa ser algo mais próximo desse do Dock Check".

   Uma leitura só (`GET /api/frota-resumo`, admin): cabeçalho com a bolinha de saúde que pulsa,
   fileira de KPI com barra, câmeras por embarcação, rosca da distribuição geral, DISPONIBILIDADE
   MEDIDA de 7 dias, diagnóstico de conexões, lista com os selos Crítico/Atenção/Operacional e os
   alertas. O que não foi medido sai como "não medido" — nunca um zero que parece saudável.
   As classes `dash-*` moram em `fronts/dashboard.css` (o mesmo arquivo do painel do bordo). */

function dashTomDoEstado(estado) {
  /* '' (sem retrato nenhum) é problema: silêncio do computador de captura não pode parecer saúde.
     O vocabulário do semáforo é ok / atencao / problema (o campo do dia da disponibilidade é 'alerta'). */
  if (estado === 'ok') return 'ok';
  if (estado === 'atencao' || estado === 'alerta') return 'atencao';
  return 'problema';
}

function dashTextoDoEstado(estado) {
  if (estado === 'ok') return 'Operacional';
  if (estado === 'atencao' || estado === 'alerta') return 'Atenção';
  if (estado === 'problema') return 'Crítico';
  return 'Sem dado';
}

function dashSelo(estado) {
  const s = document.createElement('span');
  const tom = dashTomDoEstado(estado);
  s.className = 'dash-selo ' + (estado ? tom : 'neutro');
  s.textContent = dashTextoDoEstado(estado);
  return s;
}

function dashPonto(estado) {
  const p = document.createElement('span');
  p.className = 'dash-ponto ' + (estado ? dashTomDoEstado(estado) : 'neutro');
  if (!estado) p.style.background = '#64748b';
  return p;
}

function dashQuando(iso) {
  /* "há 12 s" a partir do carimbo ISO do servidor. Sem carimbo, "sem notícia". */
  if (!iso) return 'sem notícia';
  const t = Date.parse(iso);
  if (!isFinite(t)) return 'sem notícia';
  const s = Math.max(0, Math.round((Date.now() - t) / 1000));
  if (s < 60) return 'há ' + s + ' s';
  if (s < 3600) return 'há ' + Math.round(s / 60) + ' min';
  if (s < 86400) return 'há ' + (s / 3600).toFixed(1) + ' h';
  return 'há ' + (s / 86400).toFixed(1) + ' dias';
}

function idadeHumana(s) {
  /* 075 F9/RN-47: a idade em segundos vem DECLARADA pelo servidor (`idade_s`); a tela so' desenha. */
  if (s === null || s === undefined || !isFinite(s)) return 'sem carimbo';
  s = Math.max(0, Math.round(s));
  if (s < 90) return 'há ' + s + ' s';
  if (s < 5400) return 'há ' + Math.round(s / 60) + ' min';
  if (s < 172800) return 'há ' + Math.round(s / 3600) + ' h';
  return 'há ' + Math.round(s / 86400) + ' d';
}

function deQuemEQuando(c) {
  /* A ORIGEM e a IDADE de uma publicacao: quem publicou (o usuario do admin) e quando (o carimbo).
     O dono (29/12/2026): "origem é quem publicou — usuário do admin e máquina, os dois nomeados". */
  const quem = (c && c.origem) ? String(c.origem) : 'origem não registrada';
  const maq = (c && c.maquina) ? (' · ' + String(c.maquina)) : '';
  const quando = (c && c.atualizado_em) ? dashQuando(c.atualizado_em)
    : (c && c.idade_s !== undefined && c.idade_s !== null ? idadeHumana(c.idade_s) : 'sem carimbo');
  return quem + maq + ' ' + quando;
}

function dashKpi(icone, rotulo, valor, nota, pct, tom) {
  /* O cartão de KPI do Dock Check: ícone em círculo, rótulo, número grande e a barra de progresso. */
  const d = document.createElement('div');
  d.className = 'dash-kpi' + (tom === 'problema' ? ' ruim' : '');
  const i = document.createElement('div'); i.className = 'ico'; i.textContent = icone;
  i.style.background = ({ ok: '#0f2a1a', atencao: '#2a2310', problema: '#2a1214' })[tom] || '#0d1420';
  const corpo = document.createElement('div'); corpo.className = 'corpo';
  const r = document.createElement('div'); r.className = 'rot'; r.textContent = rotulo;
  const v = document.createElement('div'); v.className = 'num'; v.textContent = valor;
  corpo.append(r, v);
  if (pct !== null && pct !== undefined && isFinite(Number(pct))) {
    const b = document.createElement('div'); b.className = 'dash-barra';
    const f = document.createElement('i');
    f.style.width = Math.max(0, Math.min(100, Number(pct))) + '%';
    f.style.background = ({ ok: '#22c55e', atencao: '#f59e0b', problema: '#ef4444' })[tom] || '#3b82f6';
    b.appendChild(f); corpo.appendChild(b);
  }
  if (nota) { const n = document.createElement('div'); n.className = 'rot'; n.textContent = nota; corpo.appendChild(n); }
  d.append(i, corpo);
  return d;
}

function dashCard(titulo, de) {
  const c = document.createElement('div'); c.className = 'dash-card';
  const h = document.createElement('h3'); h.textContent = titulo;
  if (de) { const s = document.createElement('span'); s.className = 'de'; s.textContent = de; h.appendChild(s); }
  c.appendChild(h);
  return c;
}

function dashBarraItem(nome, conta, noAr, total) {
  const g = document.createElement('div'); g.className = 'dash-barra-item';
  const n = document.createElement('span'); n.className = 'nome'; n.textContent = nome;
  const c = document.createElement('span'); c.className = 'conta'; c.textContent = conta;
  const t = document.createElement('div'); t.className = 'trilha';
  const verdes = total ? Math.round(100 * noAr / total) : 0;
  const on = document.createElement('i'); on.style.width = verdes + '%'; on.style.background = '#22c55e';
  const off = document.createElement('i'); off.style.width = (total ? (100 - verdes) : 100) + '%';
  off.style.background = total ? '#334155' : '#1b2434';
  t.append(on, off);
  g.append(n, c, t);
  return g;
}

function dashRosca(partes) {
  /* A rosca de "Distribuição Geral": conic-gradient montado das partes reais, com o total no centro. */
  const total = partes.reduce((a, p) => a + Number(p.quantos || 0), 0);
  const caixa = document.createElement('div'); caixa.className = 'dash-rosca';
  const anel = document.createElement('div'); anel.className = 'anel';
  const disco = document.createElement('div');
  disco.style.cssText = 'width:124px;height:124px;border-radius:99px;position:relative';
  let acc = 0;
  const paradas = [];
  for (const p of partes) {
    const q = Number(p.quantos || 0);
    if (!q || !total) continue;
    const de = 100 * acc / total, ate = 100 * (acc + q) / total;
    paradas.push(p.cor + ' ' + de.toFixed(2) + '% ' + ate.toFixed(2) + '%');
    acc += q;
  }
  disco.style.background = paradas.length
    ? ('conic-gradient(' + paradas.join(',') + ')')
    : 'conic-gradient(#1b2434 0% 100%)';
  const miolo = document.createElement('div');
  miolo.style.cssText = 'position:absolute;inset:14px;border-radius:99px;background:var(--painel)';
  const centro = document.createElement('div'); centro.className = 'centro';
  const b = document.createElement('b'); b.textContent = total ? Math.round(100 * (partes[0].quantos || 0) / total) + '%' : '—';
  const s = document.createElement('span'); s.textContent = total ? 'operacionais' : 'sem dado';
  centro.append(b, s);
  disco.append(miolo, centro);
  anel.appendChild(disco);
  const legenda = document.createElement('div'); legenda.className = 'legenda';
  for (const p of partes) {
    const l = document.createElement('span');
    const i = document.createElement('i'); i.style.background = p.cor;
    const q = document.createElement('span'); q.className = 'qtd';
    q.textContent = p.quantos + ' ' + p.rotulo;
    l.append(i, q);
    legenda.appendChild(l);
  }
  if (!total) legenda.appendChild(notaDe('nenhuma embarcação com retrato do bordo'));
  caixa.append(anel, legenda);
  return caixa;
}

function dashConexao(qual, estado, detalhe) {
  const c = document.createElement('div'); c.className = 'dash-conexao';
  c.style.borderLeftColor = ({ ok: '#22c55e', atencao: '#f59e0b', problema: '#ef4444' })[estado] || '#243044';
  const q = document.createElement('div'); q.className = 'qual';
  const pt = document.createElement('span'); pt.className = 'pt';
  pt.style.background = ({ ok: '#22c55e', atencao: '#f59e0b', problema: '#ef4444' })[estado] || '#64748b';
  q.append(pt, document.createTextNode(qual));
  const d = document.createElement('div'); d.className = 'detalhe'; d.textContent = detalhe || '';
  c.append(q, d);
  return c;
}

function dashItemDaEmbarcacao(e, linhas, aoAbrir) {
  const item = document.createElement('div');
  item.className = 'dash-item ' + (e.estado ? dashTomDoEstado(e.estado) : '');
  const nome = document.createElement('div'); nome.className = 'nome';
  nome.textContent = (e.nome || e.id) + '  ' + e.empresa;
  const selo = document.createElement('div'); selo.appendChild(dashSelo(e.estado));
  const emb = document.createElement('div'); emb.className = 'emb';
  emb.textContent = dashQuando(e.em) + (e.maquina ? ' · ' + e.maquina : '')
    + (e.versao_app ? ' · v' + e.versao_app : '');
  const nums = document.createElement('div'); nums.className = 'numeros';
  nums.textContent = 'CPU ' + numeroDaFrota(e.cpu_pct, '%') + ' · memória ' +
    numeroDaFrota(e.memoria_pct, '%') + ' · câmeras no ar ' + e.no_ar + ' de ' + e.cameras;
  /* A TELEMETRIA EVIDENTE (dono, 27/11/2026): o disco da gravação e a rede da máquina entram na linha do
     cartão — antes só havia CPU, memória e "HD do radar" (que saía "—" porque a régua olhava uma variável
     de ambiente que ninguém define). O que o bordo não mediu diz "não medido". */
  const tel = document.createElement('div'); tel.className = 'numeros';
  tel.textContent = linhaDoDisco(e) + ' · ' + linhaDaRede(e);
  if (!e.disco_total_gb) tel.classList.add('nota');
  /* GRAVANDO A BORDO (dono, 26/11/2026): "só preciso no monitoramento saber se está sendo gravado a
     bordo, não preciso ver as imagens". A medida é do BORDO; sem retrato dele a tela diz "não medido" —
     nunca um zero com cara de saúde. */
  const grav = document.createElement('div'); grav.className = 'emb';
  grav.textContent = e.gravacao_medida
    ? (e.gravando_a_bordo ? 'gravando a bordo: ' + e.gravando_a_bordo + ' câmera(s)' : 'gravando a bordo: não')
    : 'gravando a bordo: não medido';
  if (!e.gravacao_medida) grav.classList.add('nota');
  const disp = document.createElement('div'); disp.className = 'emb';
  disp.textContent = 'disponibilidade (7 dias): cobertura ' +
    ((e.disponibilidade || {}).cobertura_pct === undefined ? '—' : (e.disponibilidade.cobertura_pct + '%')) +
    ' dos dias com retrato · ' + ((e.disponibilidade || {}).incidentes === undefined ? '—' : e.disponibilidade.incidentes)
    + ' dia(s) com problema';
  const acoes = document.createElement('div'); acoes.className = 'acoes';
  const alvo = (linhas || []).find((l) => l.emb && l.emb.id === e.id);
  if (alvo) {
    acoes.appendChild(botao('Ver ao vivo (' + e.no_ar + ' no ar)', 'mini', () => abrirAoVivo(linhas, alvo.emb)));
  }
  /* ABRIR A EMBARCAÇÃO (dono, 11/12/2026: o nível 3): desce um nível e mostra o dashboard DESTE bordo. */
  if (aoAbrir) {
    item.classList.add('clique');
    acoes.appendChild(botao('abrir a embarcação →', 'mini', aoAbrir));
  }
  /* A TELEMETRIA POR CÂMERA/ENCODER (dono, 24/11/2026: "informações de telemetria do computador") NA
     GAVETA: o dashboard fica limpo e o número continua a um clique — sem tabela solta e sem duplicar. */
  const individuais = e.individual || [];
  let gaveta = null;
  if (individuais.length) {
    gaveta = document.createElement('details');
    gaveta.className = 'dash-gaveta';
    const resumo = document.createElement('summary');
    resumo.textContent = 'Telemetria por câmera/encoder (' + individuais.length + ')'
      + (e.envios_mortos ? ' · envios mortos: ' + e.envios_mortos : '');
    gaveta.appendChild(resumo);
    gaveta.appendChild(tabela([
      { rotulo: 'Câmera/encoder', valor: (l) => l.rotulo || l.camera_id || 'fluxo' },
      { rotulo: 'Estado', valor: (l) => l.estado || (l.processo ? 'sem processo (' + l.processo + ')' : '—') },
      { rotulo: 'kbps', valor: (l) => (l.kbps === null || l.kbps === undefined ? '—' : Number(l.kbps).toFixed(0)) },
      { rotulo: 'fps', valor: (l) => (l.fps === null || l.fps === undefined ? '—' : Number(l.fps).toFixed(1)) },
      { rotulo: 'CPU', valor: (l) => (l.cpu_pct === null || l.cpu_pct === undefined ? '—' : Number(l.cpu_pct).toFixed(1) + '%') },
      { rotulo: 'Memória', valor: (l) => (l.memoria_mb === null || l.memoria_mb === undefined ? '—' : Number(l.memoria_mb).toFixed(0) + ' MB') },
    ], individuais, 'nenhum fluxo no ar agora'));
  }
  const partes = [nome, selo, emb, nums, tel, grav, disp];
  if (gaveta) partes.push(gaveta);
  partes.push(acoes);
  item.append(...partes);
  return item;
}

/* CARTÃO DE EMPRESA (nível 1 → clica e abre a empresa) e CARTÃO DE CÂMERA (nível 3). */
function dashItemDaEmpresa(e, aoClicar) {
  const item = document.createElement('div');
  item.className = 'dash-item clique' + (e.estado ? ' ' + dashTomDoEstado(e.estado) : '');
  const topo = document.createElement('div'); topo.className = 'linha-emb';
  const nome = document.createElement('span'); nome.className = 'nome'; nome.textContent = e.nome || e.id;
  topo.append(nome, dashSelo(e.estado));
  const nums = document.createElement('div'); nums.className = 'numeros';
  nums.textContent = (e.embarcacoes || 0) + ' embarcação(ões) · ' + (e.no_ar || 0) + ' de ' +
    (e.cameras || 0) + ' câmeras no ar';
  const det = document.createElement('div'); det.className = 'emb';
  det.textContent = (e.ok || 0) + ' ok · ' + (e.atencao || 0) + ' atenção · ' + (e.problema || 0) + ' crítico';
  const abrir = document.createElement('div'); abrir.className = 'abrir'; abrir.textContent = 'abrir a empresa →';
  item.append(topo, nums, det, abrir);
  item.addEventListener('click', () => aoClicar());
  return item;
}
/* O TOM DA CÂMERA (dono, 11/12/2026 — "por que está crítico?"): o `no_ar` sozinho pintava de **Crítico**
   TODA câmera que não estava ao vivo — inclusive a **parada** (ninguém assistindo) e a **desativada**.
   A régua usa o ESTADO que o PRÓPRIO bordo conta (`estado_bordo`): só `erro`/`sem_entrada` são Crítico;
   `parado` e desativada são neutros; e o bordo que não responde é "Atenção" (silêncio não é saúde). */
function tomDaCamera(c) {
  if (c.no_ar) return { tom: 'ok', texto: 'no ar', selo: 'Operacional' };
  if (!c.ativo) return { tom: 'neutro', texto: 'desativada', selo: 'Desativada' };
  const e = c.estado || '';
  if (e === 'erro') return { tom: 'problema', texto: 'erro no bordo', selo: 'Crítico' };
  if (e === 'sem_entrada') return { tom: 'problema', texto: 'sem entrada de vídeo', selo: 'Crítico' };
  if (e === 'parado') return { tom: 'neutro', texto: 'parada (ninguém assistindo)', selo: 'Parada' };
  /* 075 F9 (adendo 16:46, dono): *"câmera de bordo que não reporta mais não pode seguir marcada nem
     aguardando sem declaração de idade e origem"* — o silêncio declara DESDE QUANDO ninguém sabe dela. */
  const carimbo = (c.estado || {}).atualizado_em || '';
  return { tom: 'atencao',
           texto: 'sem retorno do bordo' + (carimbo ? ' (último retrato ' + dashQuando(carimbo) + ')'
                                                    : ' (nunca reportou)'),
           selo: 'Atenção' };
}
function dashItemDaCamera(c) {
  const t = tomDaCamera(c);
  const item = document.createElement('div');
  item.className = 'dash-item ' + t.tom;
  const topo = document.createElement('div'); topo.className = 'linha-emb';
  const nome = document.createElement('span'); nome.className = 'nome'; nome.textContent = c.rotulo || c.id;
  const selo = document.createElement('span'); selo.className = 'dash-selo ' + t.tom;
  selo.textContent = t.selo;
  topo.append(nome, selo);
  const det = document.createElement('div'); det.className = 'emb';
  det.textContent = t.texto + (c.tipo ? ' · ' + c.tipo : '');
  item.append(topo, det);
  return item;
}

/* ================================================================================================
   055 — O MONITORAMENTO (dono, 11/12/2026). O pedido: dash COMPLETO de bater o olho, com cada
   ocorrência marcada por CAUSA (sistema / equipamento / internet do cliente), alertas em tempo real e
   a contagem das auto-correções ("tela preta"). E duas exigências sobre a atualização: o topo NÃO pode
   se mexer e a atualização só pode alterar o que mudou. Por isso a tela é montada UMA vez (esqueleto com
   referências) e cada bloco só é redesenhado quando o dado DAQUELE bloco muda (ver `_bloco`).
   ================================================================================================ */
const CAUSAS = {
  sistema: { rotulo: 'Sistema', icone: '⚙', explica: 'software / serviço LECSOR' },
  equipamento: { rotulo: 'Equipamento', icone: '🖥', explica: 'computador de captura a bordo' },
  internet: { rotulo: 'Internet', icone: '📶', explica: 'enlace do cliente (bordo ↔ terra)' },
};
function causaDe(a) { return (a && CAUSAS[a.causa]) ? a.causa : 'sistema'; }
/* O NOME CURTO de cada sinal de saúde (dono, 11/12/2026 — "qual o alerta?"): o cartão de causa dizia só
   "1 alerta" e não QUAL. Aqui o sinal técnico vira o nome que o operador lê, com o valor e a unidade. */
const SINAL_NOME = {
  cpu_pct: 'CPU', memoria_pct: 'memória', disco_pct: 'disco', mudo_s: 'sem reportar',
  erros_24h: 'erros de envio', ffmpeg: 'ffmpeg', agente: 'agente', mediamtx: 'mediamtx',
  pedidos: 'pedidos do HD',
};
function nomeDoSinal(a) {
  const nome = SINAL_NOME[a && a.sinal] || (a && a.sinal) || 'sinal';
  const v = (a && a.valor !== null && a.valor !== undefined) ? ' ' + Math.round(a.valor) : '';
  return nome + v + ((a && a.unidade) || '');
}
function _texto(el, txt) { if (el && el.textContent !== txt) el.textContent = txt; }
/* Troca o conteúdo de um bloco SÓ quando a assinatura do dado dele muda (o "alterar apenas o que mudou"
   do dono). Sem isto o timer remontaria os 7 blocos a cada rodada — que é a queixa dele.
   O CLIQUE MANUAL fura a assinatura (`A.forcarRedesenho`, dono 17/12/2026: "cliquei várias vezes em
   Atualizar e nada mudava"): o botão tem de dar resposta VISÍVEL mesmo com o dado idêntico. */
function _bloco(container, assinatura, montar) {
  const s = JSON.stringify(assinatura);
  if (!A.forcarRedesenho && container._sig === s) return;
  container._sig = s;
  limpar(container);
  montar(container);
}
/* A IDADE DO RETRATO NA ASSINATURA DO BLOCO (17/12/2026). O cartão escreve "há X s"
   (`dashQuando(e.em)`), mas a assinatura do bloco não carregava o carimbo do retrato: com os NÚMEROS
   repetidos (bordo parado, sem carga), o bloco NÃO era redesenhado e a idade congelava na tela —
   parecia que nada atualizava. O balde de 10 s acompanha a cadência nova do retrato (068). */
function _baldeDaIdade(iso) {
  const t = Date.parse(iso || '');
  if (!isFinite(t)) return 0;
  return Math.floor(Math.max(0, Date.now() - t) / 10000);
}

/* ================================================================================================
   OS TRÊS NÍVEIS DO MONITORAMENTO (dono, 11/12/2026: "o dashboard geral e um para cada empresa e para
   cada embarcação"). O MESMO corpo do servidor responde aos 3 — o recorte é do servidor. `A.frotaEscopo`
   guarda onde estamos: vazio = a frota inteira; {empresa} = uma empresa; {empresa, embarcacao} = um bordo.
   Clicar num cartão DESCE o nível; a trilha (o caminho "Monitoramento › Empresa › Embarcação") sobe.
   ================================================================================================ */
function urlFrota() {
  const e = A.frotaEscopo || {};
  const q = [];
  if (e.empresa) q.push('empresa=' + encodeURIComponent(e.empresa));
  if (e.embarcacao) q.push('embarcacao=' + encodeURIComponent(e.embarcacao));
  return '/api/frota-resumo' + (q.length ? '?' + q.join('&') : '');
}
function irParaFrota(empresa, embarcacao) {
  A.frotaEscopo = { empresa: empresa || '', embarcacao: embarcacao || '' };
  A.tela = 'frota';
  desenhar(true);
}
function linkTrilha(texto, aoClicar) {
  const a = document.createElement('a'); a.className = 'volta'; a.href = '#';
  a.textContent = texto;
  a.addEventListener('click', (ev) => { ev.preventDefault(); aoClicar(); });
  return a;
}

async function telaFrota(t) {
  const r = await api(urlFrota());
  if (!r.ok) { t.appendChild(recado('não consegui ler o dashboard: ' + motivoDoErro(r), true)); return; }
  const d = r.corpo || {};
  const nivel = d.nivel || 'frota';
  const F = { refs: {}, linhas: [], nivel: nivel, escopo: d.escopo || {} };
  A.frota = F;
  for (const e of (d.empresas || [])) F.linhas.push({ empresa: e.nome, emb: e });

  /* --- a trilha: mostra o caminho e deixa subir um nível --- */
  const trilha = document.createElement('div'); trilha.className = 'trilha';
  if (nivel === 'frota') {
    const b = document.createElement('b'); b.textContent = 'Monitoramento (frota)';
    trilha.append(b, document.createTextNode(' · todas as empresas'));
  } else {
    trilha.appendChild(linkTrilha('Monitoramento (frota)', () => irParaFrota('', '')));
    trilha.appendChild(document.createTextNode(' › '));
    if (nivel === 'embarcacao') {
      trilha.appendChild(linkTrilha(F.escopo.empresa_nome || 'empresa',
        () => irParaFrota(F.escopo.empresa_id, '')));
      trilha.appendChild(document.createTextNode(' › '));
      const b = document.createElement('b'); b.textContent = F.escopo.embarcacao_nome || 'embarcação';
      trilha.appendChild(b);
    } else {
      const b = document.createElement('b'); b.textContent = F.escopo.empresa_nome || 'empresa';
      trilha.appendChild(b);
    }
  }
  t.appendChild(trilha);

  /* --- cabeçalho estável (mesma altura sempre): o ponto, o veredito e a linha "quando" --- */
  const topo = document.createElement('div'); topo.className = 'dash-topo';
  const tit = document.createElement('div'); tit.className = 'titulo';
  const ponto = document.createElement('span'); ponto.className = 'dash-ponto';
  const bloco = document.createElement('div');
  const h2 = document.createElement('h2'); h2.textContent = '—';
  const quando = document.createElement('p'); quando.className = 'quando'; quando.textContent = '—';
  bloco.append(h2, quando); tit.append(ponto, bloco);
  const acoes = document.createElement('div'); acoes.className = 'acoes';
  acoes.appendChild(botao('⟳ Atualizar', 'mini', () => atualizarFrota(true)));
  const bMin = botao('Minimizar', 'mini', () => { const m = document.body.classList.toggle('dash-min'); bMin.textContent = m ? 'Expandir' : 'Minimizar'; });
  acoes.appendChild(bMin);
  // Tela cheia DENTRO do topo tambem: com o cabecalho escondido o botao do cabecalho some (Escape sai).
  acoes.appendChild(botao('⛶ tela cheia', 'mini', () => document.body.classList.toggle('tela-cheia')));
  topo.append(tit, acoes); t.appendChild(topo);
  F.refs.ponto = ponto; F.refs.h2 = h2; F.refs.quando = quando;

  /* --- faixa de CAUSAS (sistema / equipamento / internet) — o coração da D3 --- */
  const faixa = document.createElement('div'); faixa.className = 'dash-causas';
  F.refs.causas = {};
  for (const chave of ['sistema', 'equipamento', 'internet']) {
    const c = CAUSAS[chave];
    const box = document.createElement('div'); box.className = 'dash-causa';
    const ic = document.createElement('span'); ic.className = 'ic'; ic.textContent = c.icone;
    const tx = document.createElement('div');
    const rot = document.createElement('div'); rot.className = 'rot'; rot.textContent = c.rotulo + ' — ' + c.explica;
    const num = document.createElement('div'); num.className = 'num'; num.textContent = '...';
    tx.append(rot, num); box.append(ic, tx); faixa.appendChild(box);
    F.refs.causas[chave] = { box, num };
  }
  t.appendChild(faixa);

  /* --- KPI --- */
  const fila = document.createElement('div'); fila.className = 'dash-fila'; t.appendChild(fila); F.refs.kpis = fila;

  if (nivel === 'embarcacao') {
    /* --- NÍVEL 3 (embarcação): as câmeras do bordo + as auto-correções dele --- */
    const grade = document.createElement('div'); grade.className = 'dash-grade';
    const cardCam = dashCard('Câmeras', 'no ar / total deste bordo');
    const cams = document.createElement('div'); cams.className = 'grade-cam'; cardCam.appendChild(cams);
    const cardAuto = dashCard('Auto-correções ("tela preta")', 'desta embarcação');
    const auto = document.createElement('div'); cardAuto.appendChild(auto);
    grade.append(cardCam, cardAuto); t.appendChild(grade);
    F.refs.cams = cams; F.refs.auto = auto;
  } else {
    /* --- NÍVEL 1 e 2 (frota / empresa): câmeras por embarcação + distribuição --- */
    const grade = document.createElement('div'); grade.className = 'dash-grade';
    const cardCam = dashCard('Câmeras por embarcação', 'no ar / total');
    const barras = document.createElement('div'); barras.className = 'dash-barras'; cardCam.appendChild(barras);
    const cardDist = dashCard(nivel === 'empresa' ? 'Distribuição da empresa' : 'Distribuição geral',
      'pelo último retrato de cada bordo');
    const dist = document.createElement('div'); cardDist.appendChild(dist);
    grade.append(cardCam, cardDist); t.appendChild(grade);
    F.refs.barras = barras; F.refs.dist = dist;

    /* --- disponibilidade (7 dias) — só no nível da frota --- */
    if (nivel === 'frota') {
      const cardDisp = dashCard('Disponibilidade (7 dias)', 'medida pelo retrato que o bordo mandou (nada estimado)');
      const disp = document.createElement('div'); cardDisp.appendChild(disp);
      cardDisp.appendChild(notaDe('Cada retrato é classificado pelo mesmo semáforo do painel. Cobertura = dias com pelo menos um retrato ÷ 7; incidente = dia com retrato classificado como problema (o silêncio do bordo conta como problema).'));
      t.appendChild(cardDisp); F.refs.disp = disp;
    }

    /* --- AS AUTO-CORREÇÕES (a "tela preta") — dono, 11/12/2026 --- */
    const cardAuto = dashCard('Auto-correções ("tela preta")',
      nivel === 'empresa' ? 'desta empresa (quedas de envio medidas no terra)' : 'quando a imagem caiu e o sistema corrigiu sozinho');
    const auto = document.createElement('div'); cardAuto.appendChild(auto); t.appendChild(cardAuto); F.refs.auto = auto;
  }

  /* --- diagnóstico de conexões (frota e embarcação) --- */
  if (nivel !== 'empresa') {
    const cardConc = dashCard('Diagnóstico de conexões', 'o terra nunca abre conexão para o bordo');
    const diag = document.createElement('div'); diag.className = 'dash-diag'; cardConc.appendChild(diag);
    t.appendChild(cardConc); F.refs.diag = diag;
  }

  /* --- a lista + os alertas (o "de baixo" muda de nome por nível) --- */
  const grade2 = document.createElement('div'); grade2.className = 'dash-grade dash-detalhe';
  const cardAl = dashCard('Alertas', 'o que fazer está em cada linha'); cardAl.className += ' dash-alertas';
  const alertas = document.createElement('div'); alertas.className = 'dash-lista'; cardAl.appendChild(alertas);
  F.refs.alertas = alertas; F.refs.alertasTitulo = cardAl.querySelector('h3');
  if (nivel === 'embarcacao') {
    grade2.className += ' dash-um'; grade2.append(cardAl);
  } else {
    const rotuloDeBaixo = nivel === 'frota' ? 'Empresas' : 'Embarcações';
    const cardBaixo = dashCard(rotuloDeBaixo, nivel === 'frota'
      ? 'pior estado primeiro — clique para abrir a empresa'
      : 'pior estado primeiro — clique para abrir a embarcação');
    const baixo = document.createElement('div'); baixo.className = 'dash-lista'; cardBaixo.appendChild(baixo);
    grade2.append(cardBaixo, cardAl);
    F.refs.baixo = baixo; F.refs.baixoTitulo = cardBaixo.querySelector('h3');
  }
  t.appendChild(grade2);

  aplicarFrota(F, d);
}

/* Atualiza o monitoramento: SÓ o que mudou (o topo fica parado).
   O CLIQUE MANUAL (dono, 17/12/2026) tem de dar resposta VISÍVEL sempre: redesenha o corpo mesmo com o
   dado idêntico e, quando não veio novidade, DIZ desde quando — o botão nunca fica mudo. */
async function atualizarFrota(manual) {
  if (!A.frota || A.tela !== 'frota') return;
  const r = await api(urlFrota());
  if (!r.ok) { statusAtualizar('não consegui ler o dashboard'); return; }
  const d = r.corpo || {};
  const assinatura = assinaturaDoCorpo(d);
  const novidade = assinatura !== A.frotaAssinatura;
  A.frotaAssinatura = assinatura;
  A.forcarRedesenho = !!manual;
  aplicarFrota(A.frota, d);
  A.forcarRedesenho = false;
  statusAtualizar(novidade ? 'atualizado ' + agora()
    : 'sem novidade desde ' + horaDe((d.conexoes || {}).ultimo_retrato_em));
}
/* "Veio dado novo?" — o corpo do painel em uma linha. Fica de fora só o relógio (muda sozinho e não é
   notícia); o carimbo do último retrato CONTA: é exatamente a notícia que o operador espera. */
function assinaturaDoCorpo(d) {
  return JSON.stringify({
    kpis: d.kpis || {},
    embs: (d.embarcacoes || []).map((e) => [e.id, e.estado, e.cpu_pct, e.memoria_pct, e.no_ar, e.cameras,
      e.gravando_a_bordo, e.gravacao_medida, e.versao_app, (e.saude || {}).em]),
    alertas: (d.alertas || []).map((a) => [a.id, a.estado, a.em, a.sinal]),
    retrato: (d.conexoes || {}).ultimo_retrato_em || '',
    video: (d.conexoes || {}).ultima_ingestao_em || '',
  });
}
/* A HORA CHEIA (HH:MM:SS) do carimbo do servidor — o "sem novidade desde HH:MM:SS" pedido pelo dono.
   Sem carimbo, a hora de agora (a resposta ao clique não pode ser vazia). */
function horaDe(iso) {
  const d = new Date(iso || '');
  if (isNaN(d.getTime())) return agora();
  const p = (n) => String(n).padStart(2, '0');
  return p(d.getHours()) + ':' + p(d.getMinutes()) + ':' + p(d.getSeconds());
}

function aplicarFrota(F, d) {
  const k = d.kpis || {};
  const embs = d.embarcacoes || [];
  const alertas = d.alertas || [];
  const pior = alertas.some((a) => a.estado === 'problema') || embs.some((e) => e.estado === 'problema')
    ? 'problema' : (alertas.length || embs.some((e) => e.estado === 'alerta') ? 'alerta'
      : (embs.length && !embs.some((e) => !e.estado) ? 'ok' : ''));
  const nivel = F.nivel || 'frota';
  const alvo = nivel === 'frota' ? 'Frota'
    : (nivel === 'empresa' ? (F.escopo.empresa_nome || 'Empresa')
      : (F.escopo.embarcacao_nome || 'Embarcação'));
  F.refs.ponto.className = 'dash-ponto ' + (pior || '');
  _texto(F.refs.h2, pior === 'problema' ? alvo + ' com problema'
    : (pior === 'alerta' ? alvo + ' em atenção'
      : (pior === 'ok' ? alvo + ' operacional' : alvo + ' sem dado do bordo')));
  _texto(F.refs.quando, 'atualizado ' + dashQuando(d.agora) + ' · auto-refresh 10 s · o bordo reportou '
    + dashQuando((d.conexoes || {}).ultimo_retrato_em) + ' · idade por embarcação no cartão');

  /* faixa de causas: conta os alertas por causa E DIZ QUAL (dono, 11/12/2026 — "qual o alerta?") */
  for (const chave of ['sistema', 'equipamento', 'internet']) {
    const ref = F.refs.causas[chave];
    if (!ref) continue;
    const doTipo = alertas.filter((a) => causaDe(a) === chave);
    const n = doTipo.length;
    const nomes = doTipo.map(nomeDoSinal).slice(0, 3).join(', ');
    _texto(ref.num, n === 0 ? '0 — nada a corrigir'
      : (n + ' alerta' + (n > 1 ? 's' : '') + (nomes ? ' · ' + nomes : '')));
    ref.box.classList.toggle('ruim', n > 0);
  }

  /* KPI — no nível da embarcação os números são do BORDO (CPU/mem/disco/gravando) */
  const pct = (v) => (v === null || v === undefined ? '—' : String(Math.round(v)));
  const tom = (v, a, b) => (v === null || v === undefined ? 'neutro' : (v >= b ? 'problema' : (v >= a ? 'atencao' : 'ok')));
  if (nivel === 'embarcacao') {
    const e = embs[0] || {};
    _bloco(F.refs.kpis, [e.id, e.cpu_pct, e.memoria_pct, e.disco_usado_pct, e.no_ar, e.cameras, e.gravando_a_bordo, e.gravacao_medida, pior], (c) => {
      c.appendChild(dashKpi('🎥', 'Câmeras no ar', (e.no_ar || 0) + ' / ' + (e.cameras || 0), 'deste bordo',
        e.cameras ? 100 * (e.no_ar || 0) / e.cameras : 0, (e.cameras && e.no_ar === e.cameras) ? 'ok' : 'atencao'));
      c.appendChild(dashKpi('🖥', 'CPU do bordo', pct(e.cpu_pct), e.cpu_pct == null ? 'não medido' : '%', e.cpu_pct, tom(e.cpu_pct, 75, 90)));
      c.appendChild(dashKpi('💾', 'Memória', pct(e.memoria_pct), e.memoria_pct == null ? 'não medido' : '%', e.memoria_pct, tom(e.memoria_pct, 75, 90)));
      c.appendChild(dashKpi('🗄', 'Disco (gravação)', pct(e.disco_usado_pct), e.disco_usado_pct == null ? 'não medido'
        : (e.disco_livre_gb != null ? (Math.round(e.disco_livre_gb) + ' GB livre') : '%'), e.disco_usado_pct, tom(e.disco_usado_pct, 75, 90)));
      c.appendChild(dashKpi(e.gravacao_medida ? '🔴' : '⚪', 'Gravando a bordo',
        e.gravacao_medida ? ((e.gravando_a_bordo || 0) + ' / ' + (e.cameras || 0)) : '—',
        e.gravacao_medida ? 'câmeras' : 'não medido',
        e.gravacao_medida && e.cameras ? 100 * (e.gravando_a_bordo || 0) / e.cameras : null,
        e.gravacao_medida ? ((e.gravando_a_bordo || 0) > 0 ? 'ok' : 'atencao') : 'neutro'));
    });
  } else {
    _bloco(F.refs.kpis, k, (c) => {
      c.appendChild(dashKpi('⚓', 'Embarcações', String(k.embarcacoes || 0),
        (k.ok || 0) + ' ok · ' + (k.atencao || 0) + ' atenção · ' + (k.problema || 0) + ' crítico', null, pior));
      c.appendChild(dashKpi('🎥', 'Câmeras no ar', (k.cameras_no_ar || 0) + ' / ' + (k.cameras || 0),
        'das câmeras cadastradas', k.cameras ? 100 * (k.cameras_no_ar || 0) / k.cameras : 0,
        k.cameras && k.cameras_no_ar === k.cameras ? 'ok' : 'atencao'));
      c.appendChild(dashKpi('🖥', 'Computadores de captura', (k.bordo_reportando || 0) + ' / ' + (k.embarcacoes || 0),
        'com retrato recebido', k.embarcacoes ? 100 * (k.bordo_reportando || 0) / k.embarcacoes : 0,
        (k.bordo_reportando || 0) === (k.embarcacoes || 0) ? 'ok' : 'problema'));
      c.appendChild(dashKpi('📡', 'Fluxos no mediamtx', String(k.fluxos_no_ar || 0), 'prontos no lado terra', null, 'neutro'));
      c.appendChild(dashKpi((k.alertas ? '⛔' : '✅'), 'Alertas', String(k.alertas || 0),
        'sinais fora do limiar', null, k.alertas ? 'problema' : 'ok'));
    });
  }

  /* câmeras por embarcação (níveis frota/empresa) */
  if (F.refs.barras) _bloco(F.refs.barras, embs.map((e) => [e.id, e.no_ar, e.cameras]), (c) => {
    if (embs.length) for (const e of embs) c.appendChild(dashBarraItem(e.nome, e.no_ar + ' / ' + e.cameras, e.no_ar, e.cameras));
    else c.appendChild(notaDe('nenhuma embarcação cadastrada ainda'));
  });

  /* distribuição (níveis frota/empresa) */
  if (F.refs.dist) _bloco(F.refs.dist, [k.ok, k.atencao, k.problema], (c) => c.appendChild(dashRosca([
    { rotulo: 'ok', quantos: k.ok || 0, cor: '#22c55e' },
    { rotulo: 'em atenção', quantos: k.atencao || 0, cor: '#f59e0b' },
    { rotulo: 'crítico', quantos: k.problema || 0, cor: '#ef4444' }])));

  /* disponibilidade 7 dias */
  const somas = { retratos: 0, problema: 0, alerta: 0, ok: 0 };
  const porDia = [];
  for (const e of embs) for (const dia of ((e.disponibilidade || {}).dias || [])) {
    let alvo = porDia.find((x) => x.dia === dia.dia);
    if (!alvo) { alvo = { dia: dia.dia, retratos: 0, problema: 0, alerta: 0, ok: 0 }; porDia.push(alvo); }
    for (const campo of ['retratos', 'problema', 'alerta', 'ok']) { alvo[campo] += Number(dia[campo] || 0); somas[campo] += Number(dia[campo] || 0); }
  }
  porDia.sort((a, b) => (a.dia < b.dia ? -1 : 1));
  if (F.refs.disp) _bloco(F.refs.disp, [embs.map((e) => (e.disponibilidade || {}).retratos), porDia], (c) => {
    c.appendChild(metricasDaDisponibilidade(embs, porDia, somas));
    c.appendChild(barrasDosDias(porDia));
  });

  /* diagnóstico de conexões */
  const cx = d.conexoes || {};
  const idadeRetrato = cx.ultimo_retrato_em ? (Date.now() - Date.parse(cx.ultimo_retrato_em)) / 1000 : null;
  if (F.refs.diag) _bloco(F.refs.diag, cx, (c) => {
    c.appendChild(dashConexao('Bordo → terra (retrato)', idadeRetrato === null ? 'problema'
      : (idadeRetrato < 60 ? 'ok' : (idadeRetrato < 180 ? 'atencao' : 'problema')),
      'último retrato ' + dashQuando(cx.ultimo_retrato_em)));
    c.appendChild(dashConexao('Bordo → terra (vídeo)', (cx.fluxos_no_ar || 0) > 0 ? 'ok' : 'atencao',
      (cx.fluxos_no_ar || 0) + ' fluxo(s) no ar · última ingestão ' + dashQuando(cx.ultima_ingestao_em)));
    c.appendChild(dashConexao('Terra → bordo', 'ok', 'sem porta aberta no bordo: o terra só responde o que o bordo pergunta'));
    c.appendChild(dashConexao(nivel === 'embarcacao' ? 'Câmeras deste bordo' : 'Câmeras (todas as embarcações)',
      k.cameras && k.cameras_no_ar === k.cameras ? 'ok' : 'atencao',
      (k.cameras_no_ar || 0) + ' de ' + (k.cameras || 0) + ' no ar'));
  });

  /* auto-correções (a "tela preta") */
  const ac = d.auto_correcoes || {};
  _bloco(F.refs.auto, ac, (c) => {
    const box = document.createElement('div'); box.className = 'numeros';
    const mk = (rot, val, sub) => { const n = document.createElement('div'); n.className = 'num-card';
      const r = document.createElement('div'); r.className = 'rot'; r.textContent = rot;
      const v = document.createElement('div'); v.className = 'val'; v.textContent = val;
      const s = document.createElement('div'); s.className = 'sub'; s.textContent = sub;
      n.append(r, v, s); return n; };
    box.appendChild(mk('Hoje', ac.medido ? String(ac.hoje || 0) : '—', ac.medido ? 'corrigidas hoje' : 'não medido'));
    box.appendChild(mk('7 dias', ac.medido ? String(ac.corrigidas || 0) : '—', 'corrigidas sozinho'));
    box.appendChild(mk('Caiu', ac.medido ? String(ac.caiu || 0) : '—',
      ac.medido ? (ac.pct === null ? 'sem eventos' : ac.pct + '% corrigidas') : 'sem telemetria'));
    c.appendChild(box);
    c.appendChild(notaDe(ac.medido
      ? (ac.escopo === 'envio'
        ? 'Neste recorte a prova é a queda do ENVIO medida no lado terra (ingestoes): "caiu" = um envio desta câmera terminou em erro; "corrigidas" = a câmera voltou ao ar sozinha depois. A telemetria de reinício do bordo é do conjunto.'
        : 'O sistema reinicia o encode que cai e reabre a câmera que "dorme" mandando quadro preto. A contagem vem da telemetria do bordo (medicoes).')
      : 'Sem telemetria de auto-correção no período — a tela não inventa zero.'));
  });

  /* embarcações + alertas */
  F._dados = d;
  const empresas = d.empresas || [];
  const cameras = d.cameras || [];
  F.refs.alertasTitulo.innerHTML = 'Alertas (' + alertas.length + ') <span class="de">com a causa em cada linha</span>';
  _bloco(F.refs.alertas, [alertas.length, alertas.slice(0, 12).map((a) => [a.embarcacao, a.sinal, a.estado, a.valor, causaDe(a)])], (c) => {
    if (alertas.length) {
      for (const a of alertas.slice(0, 12)) {
        const item = document.createElement('div');
        item.className = 'dash-item ' + (a.estado === 'problema' ? 'problema' : 'alerta');
        const nome = document.createElement('div'); nome.className = 'nome';
        nome.textContent = (a.embarcacao || '') + ' · ' + (a.sinal || '');
        const selo = document.createElement('div'); selo.appendChild(dashSelo(a.estado));
        const det = document.createElement('div'); det.className = 'numeros';
        det.textContent = (a.valor === null || a.valor === undefined ? 'não medido' : (a.valor + (a.unidade ? ' ' + a.unidade : '')))
          + (a.o_que_fazer ? ' — ' + a.o_que_fazer : '');
        const emb = document.createElement('div'); emb.className = 'emb';
        const causa = CAUSAS[causaDe(a)];
        emb.textContent = 'causa: ' + causa.rotulo + ' · ' + (a.empresa || '') + ' · ' + dashQuando(a.em);
        item.append(nome, selo, det, emb); c.appendChild(item);
      }
    } else {
      const vazio = document.createElement('div'); vazio.className = 'dash-vazio';
      vazio.textContent = 'Nenhum alerta ativo — todos os sinais medidos estão dentro do limiar.';
      c.appendChild(vazio);
    }
  });
  /* a lista do nível e a grade de câmeras do bordo */
  if (nivel === 'frota') {
    if (F.refs.baixoTitulo) F.refs.baixoTitulo.innerHTML = 'Empresas (' + empresas.length +
      ') <span class="de">pior estado primeiro — clique para abrir a empresa</span>';
    if (F.refs.baixo) _bloco(F.refs.baixo, [empresas.map((e) => [e.id, e.estado, e.embarcacoes, e.no_ar, e.cameras, e.problema, e.atencao])], (c) => {
      if (!empresas.length) { c.appendChild(notaDe('nenhuma empresa cadastrada ainda')); return; }
      for (const e of empresas) c.appendChild(dashItemDaEmpresa(e, () => irParaFrota(e.id, '')));
    });
  } else if (nivel === 'empresa') {
    if (F.refs.baixoTitulo) F.refs.baixoTitulo.innerHTML = 'Embarcações (' + embs.length +
      ') <span class="de">pior estado primeiro — clique para abrir a embarcação</span>';
    if (F.refs.baixo) _bloco(F.refs.baixo, embs.map((e) => [e.id, e.estado, e.cpu_pct, e.memoria_pct, e.no_ar, e.cameras, e.gravando_a_bordo, e.versao_app, _baldeDaIdade(e.em)]), (c) => {
      if (embs.length) for (const e of embs) c.appendChild(dashItemDaEmbarcacao(e, F.linhas, () => irParaFrota(F.escopo.empresa_id, e.id)));
      else c.appendChild(notaDe('nenhuma embarcação cadastrada ainda'));
    });
  } else if (F.refs.cams) {
    _bloco(F.refs.cams, cameras.map((c) => [c.id, c.no_ar, c.ativo]), (c) => {
      if (cameras.length) for (const cam of cameras) c.appendChild(dashItemDaCamera(cam));
      else c.appendChild(notaDe('nenhuma câmera cadastrada neste bordo'));
    });
  }
}

function metricasDaDisponibilidade(embs, porDia, somas) {
  const box = document.createElement('div'); box.className = 'dash-metricas';
  const dias = porDia.length || 7;
  const cobertura = dias ? Math.round(100 * porDia.filter((x) => x.retratos > 0).length / dias) : 0;
  const incidentes = porDia.filter((x) => x.problema > 0).length;
  for (const [rot, val] of [['Cobertura', cobertura + '%'], ['Incidentes', String(incidentes)],
                            ['Retratos', String(somas.retratos)], ['Bordos', String(embs.length)]]) {
    const m = document.createElement('div'); m.className = 'dash-metrica';
    const b = document.createElement('b'); b.textContent = val;
    const s = document.createElement('span'); s.textContent = rot;
    m.append(b, s); box.appendChild(m);
  }
  return box;
}

function barrasDosDias(porDia) {
  const caixa = document.createElement('div'); caixa.className = 'dash-dias';
  const max = porDia.reduce((a, x) => Math.max(a, Number(x.retratos || 0)), 0) || 1;
  if (!porDia.length) { caixa.appendChild(notaDe('nenhum retrato do bordo nos últimos 7 dias')); return caixa; }
  for (const dia of porDia) {
    const d = document.createElement('div'); d.className = 'dia';
    const torre = document.createElement('div'); torre.className = 'torre';
    const b = document.createElement('i');
    const altura = Math.max(3, Math.round(52 * Number(dia.retratos || 0) / max));
    b.style.height = altura + 'px';
    b.style.background = dia.problema ? '#ef4444' : (dia.alerta ? '#f59e0b' : (dia.retratos ? '#22c55e' : '#334155'));
    d.title = dia.dia + ' · ' + dia.retratos + ' retrato(s) — ' + dia.problema + ' problema, ' +
      dia.alerta + ' atenção, ' + dia.ok + ' ok';
    torre.appendChild(b);
    const rot = document.createElement('b'); rot.textContent = dia.dia.slice(8, 10) + '/' + dia.dia.slice(5, 7);
    const qtd = document.createElement('span'); qtd.className = 'qtd'; qtd.textContent = String(dia.retratos || 0);
    d.append(torre, rot, qtd);
    caixa.appendChild(d);
  }
  return caixa;
}

async function telaSaudeDoBordo(t) {
  const r = await api('/api/saude-do-bordo');
  if (!r.ok) { t.appendChild(recado('não consegui ler a saúde do bordo: ' + motivoDoErro(r), true)); return; }
  const lista = (r.corpo && r.corpo.embarcacoes) || [];
  if (!lista.length) { t.appendChild(recado('nenhuma embarcação cadastrada ainda', true)); return; }
  lista.forEach((e) => {
    const atual = e.atual || {};
    const caixa = document.createElement('div'); caixa.className = 'caixa-form';
    const h = document.createElement('h2');
    h.appendChild(document.createTextNode((e.nome || e.embarcacao_id) + '  '));
    h.appendChild(seloDeSaude(atual.estado || 'problema'));
    caixa.appendChild(h);
    const sub = document.createElement('p'); sub.className = 'sub';
    sub.textContent = atual.recebido_em
      ? ('último retrato: ' + atual.recebido_em + (atual.maquina ? ' · máquina ' + atual.maquina : '')
         + (atual.versao_app ? ' · versão ' + atual.versao_app : ''))
      : 'este computador de captura nunca reportou';
    caixa.appendChild(sub);
    /* 074/RN-02: o ACERVO ABANDONADO aparece no ADMIN, com tamanho e caminho — nada e' movido nem
       apagado sem decisao declarada e registrada. O dado vem no retrato que o bordo manda. */
    const acervoAb = (((atual.retrato || {}).gravacao) || {}).acervo_abandonado || {};
    if (acervoAb.existe) {
      const avAb = document.createElement('p'); avAb.className = 'nota';
      avAb.setAttribute('data-acervo-abandonado', 'sim');
      avAb.style.color = '#eab308';
      avAb.textContent = 'acervo abandonado — ' + (acervoAb.gb || 0) + ' GB em ' + (acervoAb.arquivos || 0) +
        ' arquivo(s) fora da pasta de gravação: ' +
        (acervoAb.pastas || []).map((p) => p.caminho + ' (' + p.gb + ' GB)').join(' · ') +
        ' — nada foi movido nem apagado: a decisão é do dono';
      caixa.appendChild(avAb);
    }
    /* 074/F5: a DIVERGENCIA DE ID no painel da saude — a linha NOMEADA do id que o terra pede e o bordo
       nao tem, sem sessao e sem timer (a decisao do dono em 28/12/2026). */
    const divs = atual.divergencias_de_id || [];
    if (divs.length) {
      const pDiv = document.createElement('p'); pDiv.className = 'nota';
      pDiv.setAttribute('data-divergencia-id', 'sim'); pDiv.style.color = '#eab308';
      pDiv.textContent = 'divergência de ID (o terra pede uma câmera que este bordo não tem): ' +
        divs.map((d) => d.camera + ' (' + (d.motivo || 'sem motivo') + ')').join(' · ') +
        ' — sem sessão e sem timer: alinhe o cadastro das duas pontas';
      caixa.appendChild(pDiv);
    }
    caixa.appendChild(tabela([{ rotulo: 'Sinal', campo: 'sinal' },
      { rotulo: 'Estado', valor: (l) => seloDeSaude(l.estado) },
      { rotulo: 'Valor', campo: 'valor' }, { rotulo: 'Limiar', campo: 'limiar' },
      { rotulo: 'O que fazer', campo: 'o_que_fazer' }], atual.sinais || [], 'sem sinais'));
    caixa.appendChild(botao('Atualizar agora', 'mini', () => { desenhar(true); }));
    t.appendChild(caixa);
  });
}

/* ==================================== A ÁREA ÚNICA (0.12.0): EMPRESA → EMBARCAÇÃO → CÂMERAS
   Pedido do dono (23/11/2026): "preciso poder configurar cada cliente/embarcação/câmeras de forma
   unificada e simples... hoje eu tenho muitas páginas: clientes/embarcações/câmeras/licenças/produção/
   tempo real/enviar vídeos/usuários/configurações do bordo, tudo isso poderia ser uma área só, de
   configuração por cliente e de embarcações pra baixo tudo vinculado ao cliente"; "tempo real,
   produção e câmeras é a mesma coisa, não precisa dividir"; "as câmeras não aparecem do lado do admin
   ... e não consigo configurar e ligar as câmeras". Ou seja: o cliente na raiz, a embarcação abaixo e
   as câmeras (as achadas pela varredura inclusive) em CARTÃO — cada uma com ligar/desligar,
   ativar/desativar, nome que desce ao bordo e qualidade de envio. As telas antigas continuam
   alcançáveis pelo grupo "Avançado" do menu, para nenhum link salvo quebrar. */
function seloDe(tom, texto) {
  const s = document.createElement('span');
  s.className = 'pill';
  s.textContent = texto;
  const cor = ({ ok: '#22c55e', alerta: '#eab308', ruim: '#ef4444' })[tom] || '#64748b';
  s.style.background = cor + '22'; s.style.borderColor = cor; s.style.color = cor;
  return s;
}

function notaDe(texto) { const p = document.createElement('p'); p.className = 'nota'; p.textContent = texto; return p; }

/* EDITAR O CADASTRO no lugar (dono, 25/11/2026: "não vejo onde editar as câmeras, embarcações e
   clientes"). O formulário abre DENTRO do próprio cartão, com os valores atuais. D3: o IDENTIFICADOR é
   renomeável (não só o nome); D4: só o admin — o backend recusa o resto. */
/* 070: o terra e' escolhido da LISTA (nao texto livre). Pendente aparece como pendente. */
function rotuloDoTerra(t) {
  if (!t) return 'endereço pendente';
  const end = t.endereco ? t.endereco : 'endereço pendente';
  return t.nome + ' (' + t.tipo + ', ' + end + ')';
}
function opcoesDeTerra(valorAtual, permitirHerdar) {
  const ops = [];
  if (permitirHerdar) ops.push({ valor: '', rotulo: 'herdar da empresa' });
  for (const t of ((A.arvore && A.arvore.terras) || [])) ops.push({ valor: t.id, rotulo: rotuloDoTerra(t) });
  if (valorAtual && !ops.some((o) => o.valor === valorAtual)) ops.push({ valor: valorAtual, rotulo: valorAtual });
  return ops;
}
function campoDeSelecao(pai, id, rotulo, opcoes, valor) {
  const d = document.createElement('div');
  const l = document.createElement('label'); l.textContent = rotulo; l.setAttribute('for', id);
  const sel = document.createElement('select'); sel.id = id;
  for (const o of opcoes) {
    const op = document.createElement('option'); op.value = o.valor; op.textContent = o.rotulo;
    if (o.valor === (valor || '')) op.selected = true;
    sel.appendChild(op);
  }
  d.appendChild(l); d.appendChild(sel); pai.appendChild(d); return sel;
}

function formularioDeEdicao(caixa, campos, aoSalvar) {
  const antigo = caixa.querySelector('.form-edicao'); if (antigo) { antigo.remove(); return null; }
  const f = document.createElement('div'); f.className = 'form-edicao';
  const linha = document.createElement('div'); linha.className = 'linha-form'; f.appendChild(linha);
  const entradas = {};
  for (const c of campos) {
    if (c.tipo === 'imagem') { entradas[c.chave] = campoDeImagem(f, c); continue; }
    if (c.tipo === 'selecao') {
      entradas[c.chave] = campoDeSelecao(linha, 'ed-' + c.chave, c.rotulo, c.opcoes || [], c.valor || '');
      continue;
    }
    const inp = campo(linha, 'ed-' + c.chave + '-' + Math.random().toString(36).slice(2, 7), c.rotulo, c.valor || '');
    if (c.max) inp.maxLength = c.max;
    if (c.dica) inp.title = c.dica;
    entradas[c.chave] = inp;
  }
  const acoes = document.createElement('div'); acoes.className = 'linha-form';
  acoes.appendChild(botao('salvar', 'marca', async () => {
    const corpo = {};
    for (const c of campos) if (c.tipo !== 'imagem') corpo[c.chave] = entradas[c.chave].value.trim();
    /* A IMAGEM (foto/logo, rodada 048) sobe ANTES do texto: se ela for recusada, o texto nao e' salvo e
       o recado diz o que houve — nada fica salvo pela metade. */
    for (const c of campos) {
      if (c.tipo !== 'imagem') continue;
      const arq = entradas[c.chave].files && entradas[c.chave].files[0];
      if (!arq) continue;
      const ri = await enviarImagem(c.rota, arq);
      if (!ri.ok) {
        mostrarRecado('imagem recusada (nada foi salvo): '
          + ((ri.corpo && ri.corpo.erro) || JSON.stringify(ri.corpo)), true);
        return;
      }
      mostrarRecado('imagem salva (' + ri.corpo.bytes + ' bytes, ' + ri.corpo.tipo + ')');
    }
    await aoSalvar(corpo, f);
  }));
  acoes.appendChild(botao('cancelar', 'mini', () => f.remove()));
  f.appendChild(acoes);
  /* O FORMULARIO NASCE LOGO ABAIXO DO TITULO DO BLOCO (rodada 048, dono 10/12/2026: "os campos de
     edicao aparecem na parte inferior, mas devem aparecer no topo do bloco"). O titulo e' o primeiro
     `h2` do bloco; sem ele, o formulario e' o primeiro filho. Antes ele era o ULTIMO filho
     (`caixa.appendChild`), medido na sonda: 12o de 12 no cartao da embarcacao. */
  const titulo = caixa.querySelector('h2');
  if (titulo) titulo.insertAdjacentElement('afterend', f); else caixa.prepend(f);
  return f;
}

/* O ENVIO CRU DA IMAGEM (rodada 048): o corpo e' o PROPRIO arquivo, sem multipart — o mesmo caminho
   do video (`_corpo_bruto` no servidor). Sem arquivo = corpo vazio = tira a imagem. */
async function enviarImagem(rota, arquivo) {
  const r = await fetchCaptura(rota, { method: 'POST',
    headers: { 'Content-Type': 'application/octet-stream' }, body: arquivo || '' });
  const texto = await r.text();
  let corpo = null; try { corpo = texto ? JSON.parse(texto) : null; } catch (e) { corpo = { bruto: texto }; }
  return { ok: r.ok, status: r.status, corpo };
}

/* O CAMPO DE IMAGEM do formulario (rodada 048, dono 10/12/2026: "quero poder inserir a foto da
   embarcacao" e "quero inserir a logo da empresa no card da empresa"). O arquivo escolhido sobe no
   "salvar" do formulario; "tirar a foto" apaga na hora. A previa troca assim que o arquivo e' escolhido. */
function campoDeImagem(pai, c) {
  const d = document.createElement('div'); d.className = 'campo-imagem';
  const l = document.createElement('label'); l.textContent = c.rotulo; d.appendChild(l);
  const previa = document.createElement('img'); previa.className = 'previa-imagem'; previa.alt = c.rotulo;
  previa.src = c.rota + '?v=' + encodeURIComponent(c.marca || '');
  if (!c.tem) previa.style.display = 'none';
  d.appendChild(previa);
  const inp = document.createElement('input'); inp.type = 'file';
  inp.accept = 'image/jpeg,image/png,image/webp';
  inp.onchange = () => {
    const a = inp.files && inp.files[0];
    if (a) { previa.src = URL.createObjectURL(a); previa.style.display = ''; }
  };
  d.appendChild(inp);
  if (c.tem) {
    d.appendChild(botao('tirar a imagem', 'mini', async () => {
      if (!window.confirm('Tirar a imagem agora? Some para o cliente na hora.')) return;
      const r = await enviarImagem(c.rota, null);
      if (r.ok) { await atualizar(); mostrarRecado('imagem tirada'); }
      else mostrarRecado('nao consegui tirar: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), true);
    }));
  }
  pai.appendChild(d);
  return inp;
}

async function telaEmpresas(t) {
  const r = await api('/api/empresas');
  if (!r.ok) { t.appendChild(recado('não consegui ler a área do cliente: ' + motivoDoErro(r), true)); return; }
  A.arvore = r.corpo || { empresas: [], embarcacoes_sem_empresa: [] };
  const empresas = A.arvore.empresas || [];
  const escolhida = empresas.find((e) => e.id === A.empresaId);
  if (escolhida) {
    /* A TELA DA EMBARCACAO (rodada 049): o cartao compacto abre a tela DESTA embarcacao — o mesmo
       padrao da tela da empresa. A embarcacao tem de ser DESTA empresa (senao cai de volta na empresa). */
    const escolhidaEmb = (escolhida.embarcacoes || []).find((e) => e.id === A.embarcacaoId);
    if (escolhidaEmb) { areaDaEmbarcacao(t, escolhida, escolhidaEmb); return; }
    await areaDaEmpresa(t, escolhida); return;
  }
  areaDasEmpresas(t, empresas, A.arvore.embarcacoes_sem_empresa || []);
}

/* A TELA DA EMBARCACAO (rodada 049 — dono, 10/12/2026: "para acessar o restante tem que clicar nele e
   abrir a tela"). Tudo o que saiu do cartao vive AQUI, e o corpo e' o MESMO (`cartaoCompletoDaEmbarcacao`
   — o antigo cartao, movido, nao reescrito): o editar (com a foto), o HD do radar, a licenca, a
   varredura e a grade de cameras. O "← voltar" devolve para a empresa. */
function areaDaEmbarcacao(t, empresa, emb) {
  const barra = document.createElement('div'); barra.className = 'linha-form';
  barra.appendChild(botao('← voltar para ' + empresa.nome, 'mini', () => { A.embarcacaoId = null; desenhar(true); }));
  t.appendChild(barra);
  t.appendChild(cartaoCompletoDaEmbarcacao(emb));
}

function areaDasEmpresas(t, empresas, semEmpresa) {
  t.appendChild(Object.assign(document.createElement('h2'), { textContent: 'Empresas (clientes)' }));
  if (A.usuario.papel === 'admin') {
    const caixa = document.createElement('div'); caixa.className = 'caixa-form';
    const linha = document.createElement('div'); linha.className = 'linha-form'; caixa.appendChild(linha);
    const id = campo(linha, 'em-id', 'Identificador (ex.: petrobras)', '');
    const nome = campo(linha, 'em-nome', 'Nome da empresa', '');
    /* O endereco do lado terra da EMPRESA (rodada 045): o padrao das embarcacoes dela. Vazio = o da
       instalacao. Pode ser definido agora ou depois, no "editar". */
    const terra = campoDeSelecao(linha, 'em-terra', 'Lado terra padrão (lista)', opcoesDeTerra('', true), '');
    caixa.appendChild(botao('Cadastrar empresa', 'marca', async () => {
      const r = await api('/api/clientes', { method: 'POST', body: JSON.stringify({ id: id.value.trim(), nome: nome.value, terra_id: terra.value }) });
      if (r.ok) { A.empresaId = id.value.trim(); A.embarcacaoId = null; }
      await atualizar();
      mostrarRecado(r.ok ? 'empresa cadastrada: ' + r.corpo.id : 'recusado: ' + motivoDoErro(r), !r.ok);
    }));
    t.appendChild(caixa);
  }
  if (!empresas.length) {
    t.appendChild(recado('Nenhuma empresa cadastrada ainda. Comece criando a empresa — depois a '
      + 'embarcação vinculada, a chave na embarcação e as câmeras que a varredura encontrar.', true));
  }
  /* OS CARTOES EM COLUNA (rodada 048, dono 10/12/2026: "quero os cards em coluna, em linha ocupa muito
     espaco sem necessidade"): um GRID de colunas de ~330 px no lugar do cartao de 1188 px de largura,
     que deixava os botoes "Abrir/editar" esticados por meia tela. */
  if (A.usuario.papel === 'admin') {
    const caixaTerras = document.createElement('div'); caixaTerras.className = 'caixa-form';
    caixaTerras.appendChild(Object.assign(document.createElement('h2'), { textContent: 'Lados terra (lista)' }));
    for (const t of ((A.arvore && A.arvore.terras) || [])) {
      caixaTerras.appendChild(notaDe(rotuloDoTerra(t) + ' — estado: ' + t.estado + ' · caminho: ' + (t.caminho || 'pendente')));
    }
    const linhaT = document.createElement('div'); linhaT.className = 'linha-form'; caixaTerras.appendChild(linhaT);
    const nomeT = campo(linhaT, 'terra-nome', 'Nome do terra (ex.: Servidor do cliente B)', '');
    const tipoT = campoDeSelecao(linhaT, 'terra-tipo', 'Tipo', [{ valor: 'fisico', rotulo: 'servidor físico do cliente' }, { valor: 'vps', rotulo: 'VPS nossa' }], 'fisico');
    const endT = campo(linhaT, 'terra-endereco', 'Endereço alcançável (vazio = endereço pendente)', '');
    const portaT = campoDeSelecao(linhaT, 'terra-porta', 'Porta liberada pelo cliente?', [{ valor: '', rotulo: 'não' }, { valor: '1', rotulo: 'sim — caminho direto preferencial' }], '');
    caixaTerras.appendChild(botao('Cadastrar terra', 'marca', async () => {
      const r = await api('/api/terras', { method: 'POST', body: JSON.stringify({ nome: nomeT.value, tipo: tipoT.value, endereco: endT.value.trim(), porta_liberada: !!portaT.value }) });
      await atualizar();
      mostrarRecado(r.ok ? ('terra cadastrado: ' + r.corpo.terra.nome + ' — credencial (guarde, aparece uma vez): ' + r.corpo.terra.credencial)
        : 'recusado: ' + motivoDoErro(r), !r.ok);
    }));
    t.appendChild(caixaTerras);
  }
  const cartes = document.createElement('div'); cartes.className = 'cartes cartes-empresas';
  for (const e of empresas) {
    const caixa = document.createElement('div'); caixa.className = 'cartao-empresa';
    /* A LOGO DA EMPRESA no cartao (rodada 048, dono 10/12/2026: "quero inserir a logo da empresa no
       card da empresa"). O `?v=` e' a HORA da troca: sem ele o navegador guardaria a logo velha. */
    if (e.tem_logo) {
      const logo = document.createElement('img'); logo.className = 'logo-empresa';
      logo.alt = 'logo de ' + e.nome;
      logo.src = '/api/clientes/' + encodeURIComponent(e.id) + '/logo?v=' + encodeURIComponent(e.logo_em || '');
      caixa.appendChild(logo);
    }
    caixa.appendChild(Object.assign(document.createElement('h2'), { textContent: e.nome + ' — ' + e.id }));
    caixa.appendChild(notaDe(e.resumo.embarcacoes + ' embarcação(ões) · ' + e.resumo.cameras + ' câmera(s) · '
      + e.resumo.no_ar + ' no ar'
      + (e.resumo.achadas_pela_varredura ? ' · ' + e.resumo.achadas_pela_varredura + ' achada(s) pela varredura' : '')));
    /* O ENDERECO DO LADO TERRA DA EMPRESA (rodada 045, dono 09/12/2026): "preciso poder definir se o
       endereco vai ser por embarcacao ou por empresa". E' o PADRAO das embarcacoes dela — a que tiver o
       proprio endereco vence. Vazio = o da instalacao (a nossa VPS). */
    const terraEmp = ((A.arvore && A.arvore.terras) || []).find((x) => x.id === e.terra_id);
    caixa.appendChild(notaDe('Lado terra da empresa: ' + rotuloDoTerra(terraEmp)
      + ' — vale para as embarcações que não têm o próprio.'));
    const acoes = document.createElement('div'); acoes.className = 'linha-form';
    acoes.appendChild(botao('Abrir', 'marca', () => { A.empresaId = e.id; A.embarcacaoId = null; desenhar(true); }));
    if (A.usuario.papel === 'admin') {
      acoes.appendChild(botao('editar', 'mini', () => formularioDeEdicao(caixa, [
        { chave: 'nome', rotulo: 'Nome da empresa', valor: e.nome, max: 120 },
        { chave: 'id_novo', rotulo: 'Identificador (renomeável)', valor: e.id, max: 64,
          dica: 'D3: o identificador é renomeável — a troca é transacional nos vínculos' },
        { chave: 'terra_id', tipo: 'selecao', rotulo: 'Lado terra padrão (lista)', valor: e.terra_id || '', opcoes: opcoesDeTerra(e.terra_id, true) },
        { chave: 'logo', tipo: 'imagem', rotulo: 'Logo da empresa',
          rota: '/api/clientes/' + encodeURIComponent(e.id) + '/logo',
          tem: !!e.tem_logo, marca: e.logo_em || '' },
      ], async (corpo) => {
        const r = await api('/api/clientes/' + encodeURIComponent(e.id) + '/editar',
                            { method: 'POST', body: JSON.stringify(corpo) });
        if (r.ok && r.corpo && r.corpo.id) { A.empresaId = r.corpo.id; A.embarcacaoId = null; }
        await atualizar();
        mostrarRecado(r.ok ? ('empresa atualizada: ' + ((r.corpo && r.corpo.id) || e.id) +
          (((r.corpo || {}).mudou || []).length ? ' (' + r.corpo.mudou.join(', ') + ')' : ' (nada a mudar)'))
          : 'recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), !r.ok);
      })));
    }
    caixa.appendChild(acoes);
    cartes.appendChild(caixa);
  }
  if (empresas.length) t.appendChild(cartes);
  if (semEmpresa.length) {
    const caixa = document.createElement('div'); caixa.className = 'caixa-form';
    caixa.appendChild(Object.assign(document.createElement('h2'), { textContent: 'Embarcações sem empresa' }));
    caixa.appendChild(notaDe('Estas embarcações não estão vinculadas a nenhuma empresa — elas não '
      + 'aparecem na área de nenhum cliente. (É o caso típico da bancada de testes.)'));
    caixa.appendChild(tabela([{ rotulo: 'Embarcação', campo: 'nome' }, { rotulo: 'Identificador', campo: 'id' },
      { rotulo: 'Câmeras', valor: (l) => String((l.resumo || {}).cameras || 0) }], semEmpresa, 'nenhuma'));
    t.appendChild(caixa);
  }
}

async function areaDaEmpresa(t, empresa) {
  const barra = document.createElement('div'); barra.className = 'linha-form';
  barra.appendChild(botao('← todas as empresas', 'mini', () => { A.empresaId = null; A.embarcacaoId = null; desenhar(true); }));
  if (A.usuario.papel === 'admin') {
    barra.appendChild(botao('editar empresa', 'mini', () => formularioDeEdicao(t, [
      { chave: 'nome', rotulo: 'Nome da empresa', valor: empresa.nome, max: 120 },
      { chave: 'id_novo', rotulo: 'Identificador (renomeável)', valor: empresa.id, max: 64 },
      { chave: 'terra_id', tipo: 'selecao', rotulo: 'Lado terra padrão (lista)', valor: empresa.terra_id || '', opcoes: opcoesDeTerra(empresa.terra_id, true) },
      { chave: 'logo', tipo: 'imagem', rotulo: 'Logo da empresa',
        rota: '/api/clientes/' + encodeURIComponent(empresa.id) + '/logo',
        tem: !!empresa.tem_logo, marca: empresa.logo_em || '' },
    ], async (corpo) => {
      const r = await api('/api/clientes/' + encodeURIComponent(empresa.id) + '/editar',
                          { method: 'POST', body: JSON.stringify(corpo) });
      if (r.ok && r.corpo && r.corpo.id) { A.empresaId = r.corpo.id; A.embarcacaoId = null; }
      await atualizar();
      mostrarRecado(r.ok ? ('empresa atualizada: ' + ((r.corpo && r.corpo.id) || empresa.id))
        : 'recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), !r.ok);
    })));
  }
  t.appendChild(barra);
  t.appendChild(Object.assign(document.createElement('h2'), { textContent: empresa.nome + ' — ' + empresa.id }));
  t.appendChild(notaDe(empresa.resumo.embarcacoes + ' embarcação(ões) · ' + empresa.resumo.cameras
    + ' câmera(s) · ' + empresa.resumo.no_ar + ' no ar'));

  if (A.usuario.papel === 'admin') {
    const caixa = document.createElement('div'); caixa.className = 'caixa-form';
    caixa.appendChild(Object.assign(document.createElement('h2'), { textContent: 'Nova embarcação nesta empresa' }));
    const linha = document.createElement('div'); linha.className = 'linha-form'; caixa.appendChild(linha);
    const id = campo(linha, 'eb-id', 'Identificador (ex.: psv-01)', '');
    const nome = campo(linha, 'eb-nome', 'Nome da embarcação', '');
    const imo = campo(linha, 'eb-imo', 'IMO (opcional)', '');
    /* O ENDERECO DO LADO TERRA (dono, 07/12/2026 — rodada 030): a nossa VPS, um servidor ou um NAS do
       cliente. Vazio = o endereco que a instalacao ja usa. E' ele que a CHAVE leva para o bordo (D3). */
    const terra = campoDeSelecao(linha, 'eb-terra', 'Lado terra (lista)', opcoesDeTerra('', true), '');
    caixa.appendChild(botao('Cadastrar embarcação', 'marca', async () => {
      const r = await api('/api/embarcacoes', { method: 'POST',
        body: JSON.stringify({ id: id.value.trim(), cliente_id: empresa.id, nome: nome.value, imo: imo.value,
                               terra_id: terra.value }) });
      await atualizar();
      mostrarRecado(r.ok ? 'embarcação cadastrada: ' + r.corpo.id : 'recusado: ' + motivoDoErro(r), !r.ok);
    }));
    t.appendChild(caixa);
  }
  if (!empresa.embarcacoes.length) {
    t.appendChild(recado('Nenhuma embarcação nesta empresa ainda. Crie a primeira acima — a chave se '
      + 'gera ali e as câmeras da varredura aparecem depois que o PC de captura entrar com ela.', true));
  }
  /* TETO de transmissão da embarcação (dono, 26/11/2026: "precisamos deixar tudo mais simples"): é o
     que sobrava da tela "Configuração do bordo", que saiu. Uma leitura por embarcação — o cartão mostra
     o que foi publicado em terra e o que o bordo confirmou. */
  A.teto = {};
  for (const emb of empresa.embarcacoes) {
    const rc = await api('/api/config?embarcacao_id=' + encodeURIComponent(emb.id));
    A.teto[emb.id] = (rc.ok && rc.corpo) || { chaves: [], aplicadas: [] };
  }
  /* OS CARTOES DE EMBARCACAO EM COLUNA (rodada 048, dono 10/12/2026): grid de colunas de ~560 px no
     lugar do cartao de 1188 px. O cartao inteiro REFLUI (a grade de cameras e os campos se reacomodam). */
  if (empresa.embarcacoes.length) {
    const cartesEmb = document.createElement('div'); cartesEmb.className = 'cartes cartes-embarcacoes';
    for (const emb of empresa.embarcacoes) cartesEmb.appendChild(cartaoDaEmbarcacao(emb));
    t.appendChild(cartesEmb);
  }
}

/* SAUDE E DESEMPENHO NA EMBARCACAO (24/11/2026). O dono: "nao tenho nenhuma informacao de saude e
   desempenho". Antes so' havia o estado e a hora; agora vai o NUMERO de cada sinal, com o limiar e o
   "o que fazer" do proprio bordo (`sinais` do `classificar_saude`) — e "sem medida" quando o bordo nao
   conseguiu medir, nunca "ok" por omissao. */
function tomDaSaude(estado) { return ({ ok: 'ok', atencao: 'alerta', problema: 'ruim' })[estado] || 'neutro'; }

/* O USO DA GRAVAÇÃO EM GB (dono, 09/12/2026: "preciso saber quanto está sendo utilizado pela gravação,
   não apenas em porcentagem, mas também em GB"). O selo dizia o `% usado` do DISCO INTEIRO (66,2% do
   C:) — que não responde à pergunta: a gravação tem medida própria (os `bytes` da pasta) e uma cota
   escolhida. A régua do GB é a MESMA da cota (`cota_bytes` = `cota_gb` × 1024³, em `gravacao_continua`),
   por isso a fração bate. Sem retrato, diz que não mediu — nunca um número inventado. */
function textoDaGravacao(s) {
  const b = s.hd_radar_bytes;
  if (b === null || b === undefined || b === '') return 'gravação sem medida';
  const usado = Number(b) / (1024 * 1024 * 1024);
  const temCota = s.hd_escolha_cota_gb !== null && s.hd_escolha_cota_gb !== undefined && s.hd_escolha_cota_gb !== '';
  const cota = Number(s.hd_escolha_cota_gb);
  const pct = (temCota && cota > 0) ? Math.round(100 * usado / cota) : null;
  return 'gravação ' + usado.toFixed(1).replace('.', ',') + ' GB'
    + (temCota ? ' de ' + cota.toFixed(0) + ' GB' : '')
    + (pct !== null ? ' (' + pct + '%)' : '');
}

function tomDaGravacao(s) {
  const b = Number(s.hd_radar_bytes), cota = Number(s.hd_escolha_cota_gb);
  if (!b || !cota || cota <= 0) return 'neutro';
  const pct = 100 * (b / (1024 * 1024 * 1024)) / cota;
  return pct >= 90 ? 'ruim' : (pct >= 80 ? 'alerta' : 'neutro');
}

function painelDeSaude(emb, cfg) {
  const s = emb.saude || {};
  const cx = document.createElement('div'); cx.className = 'saude-emb';
  /* O MARCADOR DO REFRESCO CIRURGICO (rodada 047): e' por ele que o painel de CADA embarcacao e' achado e
     trocado sozinho a cada 10 s (068: era 60 s), sem tocar no resto do cartao. */
  cx.dataset.emb = emb.id;
  if (!s.estado) {
    /* 029/RN-04: o estado "sem retorno" fica no selo do cabeçalho (uma vez). Aqui vai a AÇÃO. */
    cx.appendChild(notaDe('Este PC de captura ainda não reportou saúde (sem retrato). '
      + 'Confira o app aberto no barco e a conexão.'));
    cx.appendChild(linhaDoJsonDoBordo(emb));
    return cx;
  }
  const num = (v, suf) => (v === null || v === undefined || v === '') ? 'sem medida' : (v + (suf || ''));
  const linha = document.createElement('div'); linha.className = 'linha-selos';
  linha.appendChild(seloDe(tomDaSaude(s.estado), 'saúde: ' + s.estado));
  linha.appendChild(seloDe('neutro', 'CPU ' + num(s.cpu_pct, '%')));
  linha.appendChild(seloDe('neutro', 'memória ' + num(s.memoria_pct, '%')));
  linha.appendChild(seloDe(tomDaGravacao(s), textoDaGravacao(s)));
  linha.appendChild(seloDe(s.ffmpeg === false ? 'ruim' : (s.ffmpeg ? 'ok' : 'neutro'),
    'ffmpeg ' + (s.ffmpeg === false ? 'ausente' : (s.ffmpeg ? 'presente' : 'sem medida'))));
  linha.appendChild(seloDe(s.mediamtx ? 'ok' : 'alerta', 'mediamtx ' + (s.mediamtx ? 'ativo' : 'sem medição')));
  linha.appendChild(seloDe('neutro', 'dispositivos de vídeo ' + num(s.dispositivos)));
  linha.appendChild(seloDe(s.varredura_ok === false ? 'alerta' : 'neutro', 'varredura ' + num(s.varredura)));
  cx.appendChild(linha);
  /* A TELEMETRIA EVIDENTE NO CARTÃO (dono, 27/11/2026: "note que não tem disco e nem rede"): a linha do
     disco da gravação e da rede medida, na mesma régua do item do dashboard. Sem medida, diz que não
     mediu — nunca um traço mudo. */
  const teln = document.createElement('div'); teln.className = 'numeros';
  teln.textContent = linhaDoDisco(s) + ' · ' + linhaDaRede(s);
  if (s.hd_radar_total_gb === null || s.hd_radar_total_gb === undefined) teln.classList.add('nota');
  cx.appendChild(teln);
  const horas = (s.uptime_s || s.uptime_s === 0) ? Math.round(s.uptime_s / 3600) + ' h no ar' : 'tempo no ar sem medida';
  cx.appendChild(notaDe('PC ' + (s.maquina || '?') + ' · app ' + (s.versao_app || 'versão não informada')
    + (s.so ? ' · ' + s.so : '') + ' · ' + horas
    + ' · último retrato ' + (s.em || '—')
    + (idadeDoRetrato(s.em) ? ' (' + idadeDoRetrato(s.em) + ')' : '')
    + (emb.maquinas && emb.maquinas.length ? ' · PC(s) com esta licença: ' + emb.maquinas.map((m) => m.maquina).join(', ') : '')
    + avisoDeVersao(cfg)));
  const fora = (s.sinais || []).filter((x) => x.estado && x.estado !== 'ok');
  if (fora.length) {
    const ul = document.createElement('ul'); ul.className = 'sinais';
    for (const x of fora) {
      const li = document.createElement('li');
      li.textContent = x.sinal + ' = ' + (x.valor === null || x.valor === undefined ? 'sem medida' : x.valor)
        + ' — ' + (x.o_que_fazer || '') + (x.limiar ? '  (' + x.limiar + ')' : '');
      ul.appendChild(li);
    }
    cx.appendChild(ul);
  } else if ((s.sinais || []).length) {
    cx.appendChild(notaDe('todos os sinais medidos estão dentro do limite (verde).'));
  }
  const nm = Object.keys(s.nao_medido || {});
  if (nm.length) cx.appendChild(notaDe('o bordo não conseguiu medir: ' + nm.join(', ')
    + ' — sem essa medida não dá para afirmar que está tudo bem.'));
  cx.appendChild(linhaDoJsonDoBordo(emb));
  return cx;
}

/* A IDADE DO RETRATO (rodada 047). O dono quer ver o painel "ao vivo" — e o painel so' pode ser tao novo
   quanto o retrato que o bordo mandou. Aqui a idade aparece por extenso ("há 12 min") para separar as duas
   coisas: numero velho = bordo mudo; numero ausente = bordo que nunca falou. Nunca inventa: sem `em`, "" */
function idadeDoRetrato(em) {
  if (!em) return '';
  const seg = (Date.now() - Date.parse(em)) / 1000;
  if (!isFinite(seg) || seg < 0) return '';
  if (seg < 90) return 'há ' + Math.round(seg) + ' s';
  if (seg < 5400) return 'há ' + Math.round(seg / 60) + ' min';
  if (seg < 172800) return 'há ' + Math.round(seg / 3600) + ' h';
  return 'há ' + Math.round(seg / 86400) + ' d';
}

/* O JSON CRU DO BORDO (dono, 10/12/2026): "preciso poder visualizar o json enviado pelo bordo com essas
   informacoes". A rota `GET /api/saude-do-bordo?embarcacao_id=` JA' entrega o retrato cru (`atual.retrato`)
   — aqui ele sobe sem tratamento nenhum, e' exatamente o que o bordo mandou. Regra de sempre: sem retrato,
   a janela DIZ o motivo (nunca abre vazia). */
function linhaDoJsonDoBordo(emb) {
  const d = document.createElement('div'); d.className = 'linha-selos';
  d.appendChild(botao('ver o JSON do bordo', 'mini', () => abrirJsonDoBordo(emb)));
  return d;
}

async function abrirJsonDoBordo(emb) {
  const r = await api('/api/saude-do-bordo?embarcacao_id=' + encodeURIComponent(emb.id));
  const dlg = document.createElement('dialog'); dlg.className = 'json-bordo';
  const titulo = document.createElement('h3');
  titulo.textContent = 'JSON enviado pelo bordo — ' + (emb.nome || emb.id);
  dlg.appendChild(titulo);
  const rodape = () => {
    const d = document.createElement('div'); d.className = 'linha-selos';
    d.appendChild(botao('fechar', 'mini', () => dlg.close()));
    return d;
  };
  const atual = (r.ok && r.corpo && r.corpo.atual) || {};
  if (!r.ok) {
    dlg.appendChild(notaDe('não consegui ler o retrato do bordo: ' + motivoDoErro(r)));
  } else if (atual.retrato === null || atual.retrato === undefined || atual.retrato === '') {
    dlg.appendChild(notaDe('este PC de captura ainda não enviou nenhum retrato (nada medido) — '
      + 'por isso não há JSON para mostrar.'));
  } else {
    dlg.appendChild(notaDe('recebido em ' + (atual.recebido_em || '—') + ' · estado ' + (atual.estado || '—')
      + ' · máquina ' + (atual.maquina || '—')
      + (atual.versao_app ? ' · versão ' + atual.versao_app : '')));
    const texto = typeof atual.retrato === 'string' ? atual.retrato : JSON.stringify(atual.retrato, null, 2);
    const pre = document.createElement('pre'); pre.className = 'json-do-bordo'; pre.textContent = texto;
    dlg.appendChild(pre);
    const copiar = botao('copiar', 'mini', async () => {
      try { await navigator.clipboard.writeText(texto); copiar.textContent = 'copiado!'; }
      catch (e) { copiar.textContent = 'selecione e copie à mão'; }
    });
    dlg.appendChild(copiar);
  }
  dlg.appendChild(rodape());
  // fechar tira a janela do DOM (senao cada clique empilharia um <dialog> a mais).
  dlg.addEventListener('close', () => dlg.remove());
  document.body.appendChild(dlg);
  dlg.showModal();
}

/* O REFRESCO CIRURGICO DO PAINEL (rodada 047). Diferente do `atualizarDoRelogio` (que troca a TELA
   inteira e por isso e' bloqueado nas telas de formulario), aqui troca SO' o no' do painel de cada cartao
   — os campos do cartao (nome da câmera, qualidade, tipo) nao sao tocados. Some da tela? Nao faz nada. */
async function atualizarPainelDeSaude() {
  if (A.tela !== 'empresas') return;
  if (digitandoNaTela()) return;
  if (!document.querySelector('.saude-emb[data-emb]')) return;
  const r = await api('/api/empresas');
  if (!r.ok) return;
  A.arvore = r.corpo || A.arvore;
  const todas = [];
  for (const e of ((A.arvore || {}).empresas || [])) for (const emb of (e.embarcacoes || [])) todas.push(emb);
  for (const emb of ((A.arvore || {}).embarcacoes_sem_empresa || [])) todas.push(emb);
  for (const emb of todas) {
    const alvo = document.querySelector('.saude-emb[data-emb="' + (window.CSS && CSS.escape ? CSS.escape(emb.id) : emb.id) + '"]');
    if (!alvo) continue;
    alvo.replaceWith(painelDeSaude(emb, (A.teto || {})[emb.id] || { chaves: [], aplicadas: [] }));
  }
}

/* A VERSAO DO APP DO PC DE CAPTURA (dono, 26/11/2026). Sem isto o admin ve "publicada LIGADA" e, no
   bordo, um "nada sera' gravado" que PARECE defeito do produto — quando o caso e' o app de captura
   estar velho. `bordo_desatualizado === null` e' "nao se sabe" (o bordo nao informou a versao, ou nao
   deu para comparar): isso NUNCA vira "esta tudo certo". */
function avisoDeVersao(cfg) {
  const c = cfg || {};
  if (c.bordo_desatualizado === true) {
    return ' — ⚠ ' + (c.motivo_da_versao || 'o app do PC de captura está desatualizado');
  }
  if (c.bordo_desatualizado === false) {
    return ' · app do PC de captura v' + (c.versao_do_bordo || '?') + ' (em dia)';
  }
  if (c.lado === 'terra' && c.versao_do_bordo) {
    return ' · ' + (c.motivo_da_versao || 'não deu para comparar as versões');
  }
  return '';
}

/* O CARTAO DA EMBARCACAO, COMPACTO (rodada 049 — dono, 10/12/2026: "os cards das embarcacoes devem
   exibir apenas foto, nome da embarcacao e dados de saude, para acessar o restante tem que clicar nele
   e abrir a tela"). O cartao passa a mostrar SO' a FOTO, o NOME (com o selo de estado) e o PAINEL DE
   SAUDE — e o cartao INTEIRO e' clicavel: abre a TELA da embarcacao (`A.embarcacaoId`), onde vive todo
   o resto (o editar, o HD do radar, a licenca, a varredura e as cameras). Medido: o cartao da
   embarcacao com foto + 7 cameras mede 4031 px; assim fica em ~406 px.
   O clique num controle DE DENTRO do painel (o "ver o JSON do bordo") NAO navega — o dialogo e' o que
   o admin pediu. Clicar no menu zera o `A.embarcacaoId` (volta para a lista de empresas). */
function cartaoDaEmbarcacao(emb) {
  const caixa = document.createElement('div');
  caixa.className = 'cartao-embarcacao cartao-embarcacao-compacto';
  caixa.dataset.emb = emb.id;
  /* Acessivel e operavel pelo teclado: o cartao e' um BOTAO grande (Enter/Espaco abrem a tela). */
  caixa.tabIndex = 0;
  caixa.setAttribute('role', 'button');
  caixa.title = 'abrir a embarcação — HD, licença, câmeras e edição';
  const abrir = () => { A.embarcacaoId = emb.id; desenhar(true); };
  caixa.addEventListener('click', (ev) => {
    if (ev.target.closest && ev.target.closest('button, a, input, select, textarea, dialog')) return;
    abrir();
  });
  caixa.addEventListener('keydown', (ev) => {
    if (ev.key !== 'Enter' && ev.key !== ' ' && ev.key !== 'Spacebar') return;
    if (ev.target.closest && ev.target.closest('button, a, input, select, textarea')) return;
    ev.preventDefault(); abrir();
  });
  /* A FOTO DA EMBARCACAO (rodada 048). O `?v=` e' a HORA da troca (senao o navegador guardaria a velha). */
  if (emb.tem_foto) {
    const foto = document.createElement('img'); foto.className = 'foto-embarcacao';
    foto.alt = 'foto de ' + emb.nome;
    foto.src = '/api/embarcacoes/' + encodeURIComponent(emb.id) + '/foto?v=' + encodeURIComponent(emb.foto_em || '');
    caixa.appendChild(foto);
  }
  const h = document.createElement('h2');
  h.appendChild(document.createTextNode(emb.nome + ' — ' + emb.id + '  '));
  const se = emb.saude && emb.saude.estado;
  h.appendChild(seloDe(tomDaSaude(se), se === 'ok' ? 'saúde ok' : (se === 'atencao' ? 'atenção'
    : (se ? 'problema' : 'sem retorno do bordo'))));
  caixa.appendChild(h);
  /* OS DADOS DE SAUDE (o painel da 047 — o mesmo que o timer de 10 s atualiza pelo `.saude-emb[data-emb]`,
     e a idade do retrato que ele escreve e' a de CADA embarcacao, nao a da frota). */
  caixa.appendChild(painelDeSaude(emb, (A.teto || {})[emb.id] || { chaves: [], aplicadas: [] }));
  return caixa;
}

/* O CONTEUDO COMPLETO DA EMBARCACAO (era o cartao ate' a rodada 048): agora vive na TELA da embarcacao,
   que abre ao clicar no cartao compacto. O corpo nao mudou — o que mudou foi ONDE ele e' montado. */
/* UMA SEÇÃO DA TELA DA EMBARCAÇÃO (rodada 050). Cinco seções com título substituem a pilha de doze
   blocos irmãos que o dono chamou de "bem bagunçada" (medido: 1188 x 2136 px, 12 filhos sem `<h3>`).
   Cada seção é `section.bloco-emb[data-secao]` com `header > h3 + .conta` e um `.corpo`. */
function blocoDaEmbarcacao(nome, titulo, conta) {
  const s = document.createElement('section');
  s.className = 'bloco-emb'; s.dataset.secao = nome;
  const cab = document.createElement('header');
  const h = document.createElement('h3'); h.textContent = titulo; cab.appendChild(h);
  const c = document.createElement('span'); c.className = 'conta'; c.textContent = conta || '';
  cab.appendChild(c);
  s.appendChild(cab);
  const corpo = document.createElement('div'); corpo.className = 'corpo'; s.appendChild(corpo);
  return { secao: s, corpo, cab, conta: c };
}

/* UMA LINHA DE AÇÃO: rótulo · controle · explicação. Substitui a `.linha-form` que dividia em partes
   IGUAIS e espremia a explicação em 33% da linha (medido: a nota da varredura com 34 px de altura e a
   frase cortada no meio). */
function linhaDeAcao(rotulo, controles, explicacao) {
  const l = document.createElement('div'); l.className = 'linha-acao';
  const r = document.createElement('div'); r.className = 'rot'; r.textContent = rotulo; l.appendChild(r);
  const c = document.createElement('div'); c.className = 'ctrl';
  for (const x of [].concat(controles)) if (x) c.appendChild(x);
  l.appendChild(c);
  const e = document.createElement('div'); e.className = 'exp';
  if (explicacao) e.appendChild(typeof explicacao === 'string' ? document.createTextNode(explicacao) : explicacao);
  l.appendChild(e);
  return l;
}

/* A FAIXA DE NÚMEROS DO BLOCO DE GRAVAÇÃO (rodada 050 — emenda do dono, verbatim, 10/12/2026: "o bloco
   de gravação precisa também de quantidade de espaço utilizado, não apenas percentual"). O `%` que
   aparecia sozinho era do DISCO INTEIRO; aqui ficam os GB: o que a GRAVAÇÃO ocupa (`hd_radar_bytes`, na
   mesma régua da cota: 1024³, como em `textoDaGravacao`), o que o disco tem livre e o estado. Sem
   retrato = "sem medida" — nunca um zero com cara de saúde. */
function faixaDaGravacao(emb) {
  const s = emb.saude || {};
  const cx = document.createElement('div'); cx.className = 'numeros';
  const GB = 1024 * 1024 * 1024;
  const numero = (v) => {
    if (v === null || v === undefined || v === '' || Number.isNaN(Number(v))) return null;
    /* vírgula decimal e ponto de milhar, como o dono viu no mockup aprovado ("12,3 GB", "1.000,0 GB") */
    const [inteiro, decimal] = Number(v).toFixed(1).split('.');
    return inteiro.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + ',' + decimal;
  };
  const grau = (pct) => (pct === null ? '' : (pct >= 90 ? ' ruim' : (pct >= 80 ? ' alerta' : '')));
  const card = (rot, valor, unidade, sub, pct) => {
    const c = document.createElement('div'); c.className = 'num-card';
    const r = document.createElement('div'); r.className = 'rot'; r.textContent = rot; c.appendChild(r);
    const v = document.createElement('div'); v.className = 'val'; v.textContent = valor || '—';
    if (unidade && valor) { const u = document.createElement('small'); u.textContent = unidade; v.appendChild(u); }
    c.appendChild(v);
    const sb = document.createElement('div'); sb.className = 'sub'; sb.textContent = sub || ''; c.appendChild(sb);
    if (pct !== null && pct !== undefined && !Number.isNaN(pct)) {
      const barra = document.createElement('div'); barra.className = 'barra' + grau(pct);
      const i = document.createElement('i'); i.style.width = Math.max(0, Math.min(100, pct)) + '%';
      barra.appendChild(i); c.appendChild(barra);
    }
    cx.appendChild(c);
    return c;
  };

  /* 1 — o que a GRAVAÇÃO ocupa (a pergunta do dono) */
  const bytes = s.hd_radar_bytes;
  const mediu = !(bytes === null || bytes === undefined || bytes === '');
  const usadoGb = mediu ? Number(bytes) / GB : null;
  const cota = (s.hd_escolha_cota_gb === null || s.hd_escolha_cota_gb === undefined || s.hd_escolha_cota_gb === '')
    ? null : Number(s.hd_escolha_cota_gb);
  const pctCota = (mediu && cota) ? 100 * usadoGb / cota : null;
  card('Usado pela gravação', mediu ? numero(usadoGb) : null, 'GB',
    mediu ? (cota ? 'de ' + numero(cota) + ' GB de cota · ' + Math.round(pctCota) + '%'
                  : 'sem cota definida (usa o disco inteiro)')
          : 'o bordo ainda não mandou o retrato', pctCota);

  /* 2 — o disco do radar: livre, total e o que já está ocupado */
  const livre = (s.disco_livre_gb !== undefined && s.disco_livre_gb !== null) ? s.disco_livre_gb : s.hd_radar_livre_gb;
  const total = (s.disco_total_gb !== undefined && s.disco_total_gb !== null) ? s.disco_total_gb : s.hd_radar_total_gb;
  const pctDisco = (s.disco_usado_pct !== undefined && s.disco_usado_pct !== null)
    ? s.disco_usado_pct : s.hd_radar_usado_pct;
  const usadoDisco = (total !== null && total !== undefined && livre !== null && livre !== undefined)
    ? Number(total) - Number(livre) : null;
  card('Livre no disco do radar', numero(livre), 'GB',
    (livre !== null && total !== null && total !== undefined && livre !== undefined)
      ? 'de ' + numero(total) + ' GB' + (usadoDisco !== null ? ' · ' + numero(usadoDisco) + ' GB usados (' + numero(pctDisco) + '%)' : '')
      : 'o bordo ainda não mediu o disco',
    (pctDisco !== null && pctDisco !== undefined) ? Number(pctDisco) : null);

  /* 3 — a gravação contínua, no estado REAL do bordo */
  const gravando = (s.discos || []).find((d) => d && d.gravando);
  card('Gravação contínua', gravando ? 'gravando' : ((s.discos || []).length ? 'parada' : null), '',
    gravando ? 'no HD do radar · gravador no ar' : ((s.discos || []).length ? 'o gravador não está no ar' : 'sem retrato do bordo'),
    null);
  return cx;
}

function cartaoCompletoDaEmbarcacao(emb) {
  const caixa = document.createElement('div'); caixa.className = 'cartao-embarcacao';
  caixa.dataset.emb = emb.id;

  /* ---------- CABEÇALHO ---------- */
  const cabecalho = document.createElement('div'); cabecalho.className = 'cab-emb';
  /* A FOTO DA EMBARCACAO no cartao (rodada 048, dono 10/12/2026: "quero poder inserir a foto da
     embarcacao"). O `?v=` e' a HORA da troca (senao o navegador guardaria a foto velha). */
  if (emb.tem_foto) {
    const foto = document.createElement('img'); foto.className = 'foto-embarcacao';
    foto.alt = 'foto de ' + emb.nome;
    foto.src = '/api/embarcacoes/' + encodeURIComponent(emb.id) + '/foto?v=' + encodeURIComponent(emb.foto_em || '');
    cabecalho.appendChild(foto);
  }
  const ide = document.createElement('div'); ide.className = 'cab-id';
  const h = document.createElement('h2');
  h.textContent = emb.nome + ' — ' + emb.id + ' ';
  const se = emb.saude && emb.saude.estado;
  h.appendChild(seloDe(tomDaSaude(se), se === 'ok' ? 'saúde ok' : (se === 'atencao' ? 'atenção'
    : (se ? 'problema' : 'sem retorno do bordo'))));
  ide.appendChild(h);
  /* O RESUMO que ficava como uma nota solta no fim do cartão vem para o cabeçalho — é "qual é esta
     embarcação", não uma seção. */
  const meta = document.createElement('div'); meta.className = 'meta';
  const separa = () => {
    if (!meta.childNodes.length) return;
    const sp = document.createElement('span'); sp.className = 'seg'; sp.textContent = '·'; meta.appendChild(sp);
  };
  /* "5 câmeras" — o NÚMERO em destaque e o rótulo colado nele */
  const pedaco = (valor, rotulo, colado) => {
    if (valor === null || valor === undefined || valor === '') return;
    separa();
    const s = document.createElement('span');
    const b = document.createElement('b'); b.textContent = String(valor); s.appendChild(b);
    s.appendChild(document.createTextNode((colado ? '' : ' ') + rotulo));
    meta.appendChild(s);
  };
  /* "app 0.66.0" — o rótulo primeiro e o VALOR em destaque */
  const pedacoAoContrario = (rotulo, valor) => {
    if (valor === null || valor === undefined || valor === '') return;
    separa();
    const s = document.createElement('span');
    s.appendChild(document.createTextNode(rotulo + ' '));
    const b = document.createElement('b'); b.textContent = String(valor); s.appendChild(b);
    meta.appendChild(s);
  };
  const r = emb.resumo || {};
  pedaco(r.cameras, 'câmeras');
  pedaco(r.no_ar, 'no ar');
  pedaco(r.ativas, 'ativas');
  pedaco(r.envios_mortos, 'envios mortos');
  pedaco(r.achadas_pela_varredura, 'achadas pela varredura');
  const vApp = (emb.saude || {}).versao_app;
  pedacoAoContrario('app', vApp);
  ide.appendChild(meta);
  cabecalho.appendChild(ide);
  const acoesDoTopo = document.createElement('div'); acoesDoTopo.className = 'cab-acoes';
  cabecalho.appendChild(acoesDoTopo);
  caixa.appendChild(cabecalho);

  /* O FORMULÁRIO DE EDITAR abre aqui — logo abaixo do cabeçalho, na largura toda do bloco (rodada 048). */
  const zonaDoForm = document.createElement('div'); zonaDoForm.className = 'zona-form';
  caixa.appendChild(zonaDoForm);

  /* ---------- AS CINCO SEÇÕES ---------- */
  const secTransmissao = blocoDaEmbarcacao('transmissao', 'Transmissão');
  const secGravacao = blocoDaEmbarcacao('gravacao', 'Gravação · HD do radar');
  const secCameras = blocoDaEmbarcacao('cameras', 'Câmeras',
    (emb.cameras || []).length + ' encontradas · ' + ((emb.resumo || {}).no_ar || 0) + ' no ar');
  /* "expandir todos": com as câmeras recolhidas o admin vê a frota inteira de uma vez; quando ele quer
     conferir os ajustes de todas, um clique abre todas (e outro recolhe). */
  const btExpandir = botao('expandir todos', 'mini', () => {
    const cams = Array.from(secCameras.corpo.querySelectorAll('details.cam'));
    /* só alterna quando TODAS já estão abertas — com uma ou duas abertas o clique continua sendo
       "expandir todos" (senão o botão fecharia justamente o que o admin quis ver) */
    const todosAbertos = cams.length > 0 && cams.every((d) => d.open);
    for (const d of cams) d.open = !todosAbertos;
    btExpandir.textContent = todosAbertos ? 'expandir todos' : 'recolher todos';
  });
  btExpandir.className = 'acao mini sec-mini';
  secCameras.cab.appendChild(btExpandir);
  const secSaude = blocoDaEmbarcacao('saude', 'Saúde do PC de captura');
  const secLicenca = blocoDaEmbarcacao('licenca', 'Licença do PC de captura');
  for (const s of [secTransmissao, secGravacao, secCameras, secSaude, secLicenca]) caixa.appendChild(s.secao);
  /* a emenda do dono: quantidade, não só percentual — os GB vêm antes do painel do HD */
  secGravacao.corpo.appendChild(faixaDaGravacao(emb));
  /* EDITAR a embarcação (dono, 25/11/2026): nome e IDENTIFICADOR (D3, renomeável). D4: só admin.
     O botão vive no CABEÇALHO (à direita) e o formulário abre logo abaixo dele, na largura toda. */
  if (A.usuario.papel === 'admin') {
    acoesDoTopo.appendChild(botao('editar embarcação', 'sec', () => formularioDeEdicao(zonaDoForm, [
      { chave: 'nome', rotulo: 'Nome da embarcação', valor: emb.nome, max: 120 },
      { chave: 'id_novo', rotulo: 'Identificador (renomeável)', valor: emb.id, max: 64 },
      { chave: 'terra_id', tipo: 'selecao', rotulo: 'Lado terra (lista)', valor: emb.terra_id || '', opcoes: opcoesDeTerra(emb.terra_id, true) },
      { chave: 'foto', tipo: 'imagem', rotulo: 'Foto da embarcação',
        rota: '/api/embarcacoes/' + encodeURIComponent(emb.id) + '/foto',
        tem: !!emb.tem_foto, marca: emb.foto_em || '' },
    ], async (corpo) => {
      const r = await api('/api/embarcacoes/' + encodeURIComponent(emb.id) + '/editar',
                          { method: 'POST', body: JSON.stringify(corpo) });
      await atualizar();
      mostrarRecado(r.ok ? ('embarcação atualizada: ' + ((r.corpo && r.corpo.id) || emb.id))
        : 'recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), !r.ok);
    })));
    /* O TETO DE TRANSMISSÃO SAIU DAQUI (dono, 09/12/2026: "isso precisa ser definido por câmera, não
       por embarcação e nem por empresa"). O campo agora vive no CARTÃO DE CADA CÂMERA — a mesma chave
       (`teto_s`), publicada com o `camera_id` da câmera — e vazio = sem limite (a transmissão segue
       enquanto a tela do cliente estiver aberta). Ver `cartaoDaCamera`. A nota mora na seção Câmeras. */
    secCameras.corpo.appendChild(notaDe('o teto de transmissão é por câmera — veja o cartão de cada câmera abaixo'));

    /* REFAZER VARREDURA (dono, 26/11/2026): "nesta tela preciso também de um botão para refazer
       varredura, para que caso tenha sido removida uma câmera por engano, ou não estão aparecendo
       câmeras novas, o app de captura precisa refazer a varredura das câmeras, mas apenas inclui as
       que não estão aparecendo, não remonta tudo pra não perder as configurações já feitas".
       O pedido viaja pela CONFIGURAÇÃO publicada (o terra não abre conexão para o bordo): o bordo olha,
       varre e confirma. A varredura SÓ ACRESCENTA — não duplica, não apaga e não mexe em alvo/ativo. */
    const cv = document.createElement('div'); cv.className = 'linha-form';
    const cfgVarrer = (A.teto || {})[emb.id] || { chaves: [], aplicadas: [] };
    const pedidoVarrer = (cfgVarrer.chaves || []).filter((x) => x.camera_id === '' && x.chave === 'varrer').pop();
    const aplicVarrer = (cfgVarrer.aplicadas || []).filter((x) => x.camera_id === '' && x.chave === 'varrer').pop();
    const btVarrer = botao('refazer varredura', 'mini', async () => {
      const r = await api('/api/config', { method: 'POST', body: JSON.stringify({
        embarcacao_id: emb.id, camera_id: '', chave: 'varrer', valor: '' }) });
      await refazerCartaoDaEmbarcacao(emb.id);
      mostrarRecado(r.ok ? ('varredura pedida ao PC de captura (v' + (((r.corpo || {}).versao) || '?')
        + '): ele inclui só as câmeras que faltam') : 'recusado: ' + motivoDoErro(r), !r.ok);
    });
    btVarrer.className = 'acao sec';
    /* O que o botão faz, nas palavras do dono — para ninguém achar que ele "remonta" a configuração. */
    btVarrer.title = 'só entram as câmeras que ainda não aparecem; nada já configurado é mexido';
    secTransmissao.corpo.appendChild(linhaDeAcao('Varredura das câmeras', btVarrer,
      'Só entram as câmeras que ainda não aparecem; nada já configurado é mexido.'));
    const notaVarrer = document.createElement('div'); notaVarrer.className = 'nota';
    /* 075 F9/RN-47 (dono, 29/12/2026): a pendencia declara a IDADE e a ORIGEM — e a varredura EXPIRA
       ("pedido de 4 dias esperando bordo que não vem é ruído, não pendência"). O teto vem do servidor. */
    notaVarrer.textContent = pedidoVarrer
      ? ('pedido ' + deQuemEQuando(pedidoVarrer)
         + (aplicVarrer && aplicVarrer.versao >= pedidoVarrer.versao
            ? ' — o bordo: ' + (aplicVarrer.motivo || 'aplicado')
            : (pedidoVarrer.expirada
                ? ' — EXPIRADO: ' + idadeHumana(pedidoVarrer.idade_s)
                  + ' sem resposta do bordo (não é pendência; peça de novo se ainda faz sentido)'
                : ' — aguardando o bordo ' + idadeHumana(pedidoVarrer.idade_s))))
      : 'nunca pedido';
    secTransmissao.corpo.appendChild(notaVarrer);

    /* LIMPEZA DO CADASTRO DE TESTE — CAMINHO NOMEADO (075 F9/RN-48/RN-49; dono, 29/12/2026: "limpeza de
       cadastro de teste precisa de caminho nomeado com backup, como a limpeza de 28/12" e, na resposta 15,
       "botão no admin com backup e auditoria — roteiro solto é semi-automatização pela tua mão").

       O botão roda o MESMO roteiro nomeado (`tools/limpar-cameras-teste.py` do lado terra; aqui, a rota
       `/api/limpeza-de-teste`, que faz o backup CONSISTENTE do banco antes e grava a linha de auditoria).
       Primeiro em SECO: mostra o que sairia; só apaga depois de confirmar. Nada automático, nada por tempo. */
    const btLimpeza = botao('limpar cadastro de teste', 'sec', async () => {
      const r = await api('/api/limpeza-de-teste', { method: 'POST',
        body: JSON.stringify({ embarcacao_id: emb.id, confirmar: false }) });
      if (!r.ok) return mostrarRecado('recusado: ' + motivoDoErro(r), true);
      const corpo = r.corpo || {};
      const sair = corpo.sair || [];
      if (!sair.length) return mostrarRecado('nada de teste a limpar nesta embarcação', false);
      if (!window.confirm('Vão SAIR ' + sair.length + ' câmera(s) de prova/duplicata: ' + sair.join(', ')
          + '\n\nAntes de apagar, o banco é copiado num backup consistente e a limpeza fica registrada na '
          + 'auditoria (caminho nomeado: tools/limpar-cameras-teste.py). Confirma?')) return;
      const r2 = await api('/api/limpeza-de-teste', { method: 'POST',
        body: JSON.stringify({ embarcacao_id: emb.id, confirmar: true }) });
      if (!r2.ok) return mostrarRecado('recusado: ' + motivoDoErro(r2), true);
      const c2r = r2.corpo || {};
      mostrarRecado('limpeza feita: ' + (c2r.apagadas || []).length + ' câmera(s) fora do cadastro; backup em '
        + (c2r.backup || '?') + ' e linha na auditoria (dados_de_teste_apagados)', false, true);
    });
    btLimpeza.title = 'tira do cadastro as câmeras de PROVA (vivo-*) e a duplicata; backup consistente antes, '
      + 'linha na auditoria depois; nada de câmera de verdade é tocado';
    const notaLimpeza = document.createElement('div'); notaLimpeza.className = 'nota';
    notaLimpeza.textContent = 'caminho nomeado desta limpeza: tira só as câmeras de prova (vivo-*) e a '
      + 'duplicata; backup consistente do banco antes e registro na auditoria depois.';
    secTransmissao.corpo.appendChild(linhaDeAcao('Cadastro de teste', btLimpeza, notaLimpeza.textContent));

    /* GRAVAÇÃO CONTÍNUA DO RADAR (dono, 26/11/2026: "sim, botão ligar/desligar + indicador"). A chave é da
       EMBARCAÇÃO (quem grava é o PC de captura dela) e o valor é 0/1; o bordo OLHA, aplica e confirma. O
       radar grava o tempo todo no HD do bordo (anel: o bloco mais antigo sai quando o disco enche) — e é
       isso que alimenta o HD pesquisável. Aqui não se vê imagem nenhuma: o indicador está no monitoramento. */
    const cg = document.createElement('div'); cg.className = 'linha-form';
    const cfgGrav = (A.teto || {})[emb.id] || { chaves: [], aplicadas: [] };
    const desejaGrav = (cfgGrav.chaves || []).filter((x) => x.camera_id === '' && x.chave === 'gravacao_continua').pop();
    const aplicGrav = (cfgGrav.aplicadas || []).filter((x) => x.camera_id === '' && x.chave === 'gravacao_continua').pop();
    const gravLigada = !!desejaGrav && String(desejaGrav.valor) === '1';
    const btGrav = botao(gravLigada ? 'desligar a gravação contínua do radar' : 'ligar a gravação contínua do radar',
      'mini', async () => {
        const r = await api('/api/config', { method: 'POST', body: JSON.stringify({
          embarcacao_id: emb.id, camera_id: '', chave: 'gravacao_continua', valor: gravLigada ? '0' : '1' }) });
        await refazerCartaoDaEmbarcacao(emb.id);
        mostrarRecado(r.ok ? ((gravLigada ? 'desligamento' : 'ligação') + ' da gravação contínua publicado (v'
          + (((r.corpo || {}).versao) || '?') + '): o bordo aplica no HD dele')
          : 'recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), !r.ok);
      });
    btGrav.title = 'o radar grava o tempo todo no HD do PC de captura; quando o disco enche, o bloco mais antigo sai';
    if (desejaGrav && gravLigada) btGrav.className = 'acao perigo';
    const notaGrav = document.createElement('div'); notaGrav.className = 'nota';
    notaGrav.textContent = desejaGrav
      ? ((gravLigada ? 'gravação contínua: publicada LIGADA' : 'gravação contínua: publicada DESLIGADA') + ' — '
        + (aplicGrav && aplicGrav.versao >= desejaGrav.versao
            ? 'o bordo: ' + (String(aplicGrav.valor) === '1' ? 'ligada' : 'desligada')
              + (aplicGrav.motivo ? ' (' + aplicGrav.motivo + ')' : '')
            : ('aguardando o bordo ' + idadeHumana(desejaGrav.idade_s)))
        + avisoDeVersao(cfgGrav))
      : 'gravação contínua do radar: nada publicado (nasce DESLIGADA)';
    /* O ESTADO EM CHIPS (rodada 050): a nota crua do bordo era uma parede de texto no meio dos botões;
       agora o resumo é legível num relance e o texto técnico vive no `<details>`. */
    const chipsGrav = document.createElement('div'); chipsGrav.className = 'chips';
    chipsGrav.appendChild(seloDe(desejaGrav ? (gravLigada ? 'ok' : 'neutro') : 'neutro',
      desejaGrav ? (gravLigada ? 'publicada LIGADA' : 'publicada DESLIGADA') : 'nada publicado'));
    chipsGrav.appendChild(seloDe(aplicGrav && desejaGrav && aplicGrav.versao >= desejaGrav.versao ? 'ok' : 'neutro',
      aplicGrav && desejaGrav && aplicGrav.versao >= desejaGrav.versao
        ? 'bordo: ' + (String(aplicGrav.valor) === '1' ? 'gravando' : 'parada')
        /* 075 F9/RN-47: a pendencia declara a IDADE (o dono: "não pode seguir (...) aguardando sem
           declaração de idade e origem"). */
        : ('bordo: aguardando ' + idadeHumana(desejaGrav && desejaGrav.idade_s))));
    if (vApp) chipsGrav.appendChild(seloDe('neutro', 'app ' + vApp));
    const detGrav = document.createElement('details'); detGrav.className = 'resumo';
    const sumGrav = document.createElement('summary'); sumGrav.textContent = 'detalhe técnico do bordo';
    const preGrav = document.createElement('pre'); preGrav.textContent = notaGrav.textContent;
    detGrav.appendChild(sumGrav); detGrav.appendChild(preGrav);
    secTransmissao.corpo.appendChild(linhaDeAcao('Gravação contínua do radar', btGrav,
      'O radar de óleo grava sem parar no HD do bordo, independente de quem está assistindo.'));
    secTransmissao.corpo.appendChild(linhaDeAcao('Estado publicado', chipsGrav, detGrav));

    /* QUAL DISCO E QUANTO DELE (dono, 27/11/2026: "precisamos definir qual disco e quanto dele será
       utilizado para gravação" / "o PC mede e propõe" / cota em GB / "um disco só fica nele, com dois ou
       mais escolhe"). O PC de captura MEDE os discos e manda no retrato; aqui o admin ESCOLHE. Com UM
       disco só não há o que escolher (a tela diz isso). A escolha viaja pela config publicada — o mesmo
       caminho da gravação contínua: o bordo olha, aplica e reinicia o gravador. Nada gravado é movido. */
    /* QUAL DISCO, QUANTO DELE E QUAIS CÂMERAS GRAVAM (dono, 27/11/2026 e 07/12/2026)
       O PC de captura MEDE os discos e manda no retrato; aqui o admin ESCOLHE o disco, a cota e as
       câmeras que gravam. A escolha viaja pela config publicada (o bordo olha, aplica e reinicia o
       gravador); nada do que já foi gravado é movido. DESENHO EM DOIS CARTÕES (dono, 07/12/2026:
       "está tudo muito bagunçado, precisa melhorar esse design"): antes tudo caía numa `.linha-form`
       (um grid auto-fit de 190px) e o caminho longo do disco vazava por cima do rótulo vizinho. */
    const sHd = emb.saude || {};
    const discosDoBordo = (sHd.discos || []).filter((d) => d && d.caminho);
    const cfgHd = (A.teto || {})[emb.id] || { chaves: [], aplicadas: [] };
    const desejaHd = (cfgHd.chaves || []).filter((x) => x.camera_id === '' && x.chave === 'hd_disco').pop();
    const desejaCota = (cfgHd.chaves || []).filter((x) => x.camera_id === '' && x.chave === 'hd_cota_gb').pop();
    const aplicHd = (cfgHd.aplicadas || []).filter((x) => x.camera_id === '' && x.chave === 'hd_disco').pop();
    const aplicCota = (cfgHd.aplicadas || []).filter((x) => x.camera_id === '' && x.chave === 'hd_cota_gb').pop();
    const emUso = discosDoBordo.find((d) => d.gravando) || discosDoBordo[0] || null;
    const ehAdmin = A.usuario.papel === 'admin';
    const desejadoDe = (chave) => ((cfgHd.chaves || []).filter((x) => x.camera_id === '' && x.chave === chave).pop() || null);
    const desejouCams = desejadoDe('hd_cameras');
    const aplicCams = ((cfgHd.aplicadas || []).filter((x) => x.camera_id === '' && x.chave === 'hd_cameras').pop() || null);

    /* "número + rótulo" numa linha só — o cabeçalho do cartão não vira um parágrafo corrido. */
    const cartaoHd = () => {
      const c = document.createElement('div'); c.className = 'hd-cartao';
      const cab = document.createElement('div'); cab.className = 'hd-cab';
      c.appendChild(cab); return { c, cab };
    };
    const tituloDo = (cab, texto, selo) => {
      const t = document.createElement('strong'); t.textContent = texto; cab.appendChild(t);
      if (selo) cab.appendChild(selo);
    };

    const painel = document.createElement('div'); painel.className = 'hd-painel';
    const acoes = document.createElement('div'); acoes.className = 'hd-acoes';

    /* ---------- cartão 1 — o disco e a cota ---------- */
    const c1 = cartaoHd();
    tituloDo(c1.cab, 'HD do radar', discosDoBordo.length ? (() => {
      const s = document.createElement('span');
      s.className = 'tag ' + (emUso && emUso.gravando ? 'ok' : 'off');
      s.textContent = emUso && emUso.gravando ? 'gravando' : 'parado';
      return s;
    })() : null);
    if (!discosDoBordo.length) {
      c1.c.appendChild(notaDe('o PC de captura ainda não mediu os discos desta máquina (sem retrato de saúde).'));
    } else {
      const caminho = document.createElement('div');
      caminho.className = 'hd-caminho';
      caminho.textContent = emUso ? emUso.caminho : '—';
      c1.c.appendChild(caminho);
      /* 029/RF-03: o disco livre, a cota APLICADA e a origem da escolha aparecem UMA vez — no painel de
         saúde do bordo, logo abaixo. Aqui fica só o caminho (o de-para do disco com o papel dele). */
    }
    if (discosDoBordo.length === 1) {
      c1.c.appendChild(notaDe('esta máquina tem um disco só: a gravação fica nele — não há disco para escolher.'));
    }
    painel.appendChild(c1.c);

    /* ---------- cartão 2 — as câmeras que gravam (o admin escolhe) ---------- */
    if (ehAdmin) {
      const c2 = cartaoHd();
      const escolhidas = String((desejouCams && desejouCams.valor) || '')
        .split(',').map((s) => s.trim()).filter(Boolean);
      const camsDaEmb = (A.cameras || []).filter((c) => c.embarcacao_id === emb.id);
      const marcadasAgora = camsDaEmb.filter((c) => (escolhidas.length ? escolhidas.includes(c.id) : c.tipo === 'radar'));
      const seloCam = document.createElement('span');
      seloCam.className = 'hd-conta';
      /* 075 F9/RN-46: a marcacao NUNCA e' por derivacao. Ou ela veio PUBLICADA (e a tela diz quem publicou
         e quando), ou e' o PADRAO da instalacao — dito com essas palavras. */
      seloCam.textContent = camsDaEmb.length
        ? (marcadasAgora.length + ' de ' + camsDaEmb.length + ' marcadas — '
           + (desejouCams ? ('publicado por ' + deQuemEQuando(desejouCams)) : 'padrão da instalação'))
        : '';
      tituloDo(c2.cab, 'Quais câmeras gravam', camsDaEmb.length ? seloCam : null);
      const dica = document.createElement('div'); dica.className = 'hd-dica';
      dica.textContent = camsDaEmb.length
        ? 'o radar de óleo é sempre gravado. marque as outras câmeras que o PC de captura deve gravar no HD.'
        : 'esta embarcação ainda não tem câmeras no cadastro para escolher.';
      c2.c.appendChild(dica);
      const wrapCams = document.createElement('div'); wrapCams.className = 'hd-cams';
      const estadoDasCams = new Map();
      for (const c of camsDaEmb) {
        const lab = document.createElement('label'); lab.className = 'hd-cam';
        const cb = document.createElement('input'); cb.type = 'checkbox'; cb.value = c.id;
        cb.className = 'hd-cam-' + emb.id;
        cb.checked = marcadasAgora.includes(c);
        const nome = document.createElement('span'); nome.className = 'hd-nome'; nome.textContent = c.rotulo || c.id;
        lab.appendChild(cb); lab.appendChild(nome);
        /* 075 F9/RN-46: a linha declara a IDADE do ultimo retrato DESTA camera — marcar para gravar uma
           camera que nao reporta mais e' uma decisao do operador, e ela so' pode ser tomada vendo isso. */
        const retrato = document.createElement('span'); retrato.className = 'hd-estado';
        const carimboRetrato = (c.estado || {}).atualizado_em || '';
        retrato.textContent = carimboRetrato ? ('último retrato ' + dashQuando(carimboRetrato))
                                             : 'nunca reportou';
        retrato.classList.add(carimboRetrato ? 'off' : 'off');
        lab.appendChild(retrato);
        if (c.tipo === 'radar') {
          const r = document.createElement('span'); r.className = 'hd-radar'; r.textContent = 'radar de óleo';
          lab.appendChild(r);
        }
        /* O ESTADO REAL, ao lado do desejo (rodada 032, Fase 3 — o defeito "marcada no admin e parada no
           bordo" não pode voltar invisível). O catálogo do HD é publicado pelo BORDO câmera a câmera
           (`ligada`/`gravando`); a caixa marcada aqui é só o PEDIDO. O rótulo é preenchido abaixo. */
        const est = document.createElement('span');
        est.className = 'hd-estado'; est.textContent = 'HD: …';
        lab.appendChild(est);
        estadoDasCams.set(c, est);
        wrapCams.appendChild(lab);
      }
      c2.c.appendChild(wrapCams);
      if (estadoDasCams.size) {
        void (async () => {
          let porCamera = new Map();
          try {
            const rr = await api('/api/hd/catalogo?embarcacao_id=' + encodeURIComponent(emb.id));
            const catalogos = (rr && rr.corpo && rr.corpo.catalogos) || [];
            porCamera = new Map(catalogos.map((x) => [String(x.camera_id), x]));
          } catch (e) { /* sem o catálogo, cada linha diz "sem medição" */ }
          for (const [cam, el] of estadoDasCams) {
            /* o radar pode vir no catálogo pelo id do cadastro OU pelo nome interno `radar` (032/D3) */
            const cat = porCamera.get(String(cam.id))
              || (cam.tipo === 'radar' ? porCamera.get('radar') : null);
            if (!cat) { el.textContent = 'HD: sem medição'; el.classList.add('off'); continue; }
            const res = cat.resumo || {};
            const gravando = !!res.gravando;
            el.textContent = gravando ? 'HD: gravando'
              : (res.ligada ? 'HD: ligada, sem bloco' : 'HD: desligada');
            el.classList.add(gravando ? 'ok' : 'off');
          }
        })();
      }
      /* a cota e o disco (este só quando há mais de um) moram no cartão 1 */
      const cota = document.createElement('input');
      cota.className = 'campo'; cota.type = 'number';
      cota.min = '0.1'; cota.step = '0.1'; cota.id = 'hd-cota-' + emb.id;
      cota.placeholder = 'vazio';
      cota.title = 'quanto do disco a gravação pode usar; ao bater, o trecho mais antigo sai';
      cota.value = (desejaCota && String(desejaCota.valor || '')) || (sHd.hd_escolha_cota_gb || '');
      const linhaCota = document.createElement('label');
      linhaCota.className = 'hd-campo';
      linhaCota.appendChild(document.createTextNode('cota de gravação'));
      linhaCota.appendChild(cota);
      const unid = document.createElement('span'); unid.textContent = 'GB (vazio = sem limite)';
      linhaCota.appendChild(unid);
      const linhaAjustes = document.createElement('div'); linhaAjustes.className = 'hd-linha';
      linhaAjustes.appendChild(linhaCota);
      let sel = null;
      if (discosDoBordo.length > 1) {
        sel = document.createElement('select'); sel.className = 'campo'; sel.id = 'hd-disco-' + emb.id;
        sel.title = 'os discos abaixo foram medidos pelo próprio PC de captura';
        for (const d of discosDoBordo) {
          const o = document.createElement('option'); o.value = d.caminho;
          o.textContent = d.caminho + ' — ' + numeroDaFrota(d.livre_gb) + '/' + numeroDaFrota(d.total_gb)
            + ' GB livres' + (d.gravando ? ' (gravando agora)' : '');
          sel.appendChild(o);
        }
        const oPadrao = document.createElement('option'); oPadrao.value = '';
        oPadrao.textContent = 'padrão da instalação (pasta do aplicativo)';
        sel.appendChild(oPadrao);
        sel.value = (desejaHd && String(desejaHd.valor || '')) || (emUso ? emUso.caminho : '');
        const linhaDisco = document.createElement('label');
        linhaDisco.className = 'hd-campo';
        linhaDisco.appendChild(document.createTextNode('disco'));
        linhaDisco.appendChild(sel);
        linhaAjustes.appendChild(linhaDisco);
      }
      c1.c.appendChild(linhaAjustes);
      const btHd = botao('aplicar no PC de captura', 'mini', async () => {
        const marcadas = [];
        for (const cb of wrapCams.querySelectorAll('input[type=checkbox]')) if (cb.checked) marcadas.push(cb.value);
        const corpo = { embarcacao_id: emb.id, cota_gb: cota.value, cameras: marcadas };
        corpo.disco = sel ? sel.value : ((desejaHd && String(desejaHd.valor || '')) || '');
        const rr = await api('/api/hd/escolher', { method: 'POST', body: JSON.stringify(corpo) });
        await refazerCartaoDaEmbarcacao(emb.id);
        mostrarRecado(rr.ok ? ('escolha do HD publicada (v' + (((rr.corpo || {}).versao) || '?')
          + '): o PC de captura aplica e reinicia a gravação')
          : 'recusado: ' + (((rr.corpo || {}).erro) || JSON.stringify(rr.corpo)), !rr.ok);
      });
      btHd.title = 'o PC grava no disco escolhido usando no máximo a cota, e só das câmeras marcadas; o que já foi gravado não é movido nem apagado';
      const notaHd = document.createElement('span');
      notaHd.className = 'hd-pub';
      // "chave desconhecida" NAO e' defeito da configuracao: e' o app do bordo ANTIGO (nao conhece a
      // chave publicada). Diz o que fazer em vez de mostrar o erro cru (dono, 07/12/2026).
      const motivoDoAplicado = (m) => (!m ? '' : (/^chave desconhecida/.test(m)
        ? 'o app do PC de captura não conhece esta chave — atualize o app do bordo'
        : m));
      const avisoAppVelho = [aplicHd && aplicHd.motivo, aplicCams && aplicCams.motivo]
        .filter((m) => m && /^chave desconhecida/.test(m)).map((m) => motivoDoAplicado(m))[0] || '';
      notaHd.textContent = (desejaHd || desejouCams)
        /* 029/RN-03: a linha de publicação diz o ESTADO — não repete o conteúdo da escolha (a cota já
           está no campo acima, as câmeras na lista) nem imprime id cru. */
        /* o aviso ACIONÁVEL (o app do bordo velho) NÃO se esconde — ele fica no TEXTO; o resto do
           detalhe cru (o caminho do disco e os ids das câmeras) vai para o título do aviso. */
        ? ('escolha publicada — ' + (aplicHd && desejaHd && aplicHd.versao >= desejaHd.versao
            ? 'o bordo aplicou' + (avisoAppVelho ? ' — ' + avisoAppVelho : '')
            /* 075 F9/RN-47: idade + origem da pendencia, nunca "aguardando" sem dizer desde quando. */
            : ('aguardando o bordo ' + idadeHumana(desejaHd ? desejaHd.idade_s : (desejouCams && desejouCams.idade_s))
               + ' (publicada por ' + deQuemEQuando(desejaHd || desejouCams) + ')')))
        : 'a gravação ainda não foi escolhida: vale o padrão da instalação (pasta do aplicativo, só o radar de óleo).';
      /* 029/2 (dono, 08/12/2026): o detalhe CRU do bordo (o caminho do disco e os ids das câmeras) não
         vira texto na tela — ele vive no TÍTULO do aviso (passar o mouse mostra). */
      const detalheHd = [aplicHd && motivoDoAplicado(aplicHd.motivo),
                         aplicCams && motivoDoAplicado(aplicCams.motivo)].filter(Boolean).join(' · ');
      if (detalheHd) notaHd.title = detalheHd;
      acoes.appendChild(btHd);
      acoes.appendChild(notaHd);
      /* 029/RN-05: sem câmera para escolher, o cartão "Quais câmeras gravam" não aparece — a mensagem
         de "sem câmeras" fica UMA vez, na lista de câmeras abaixo. */
      if (camsDaEmb.length) painel.appendChild(c2.c);
    }
    secGravacao.corpo.appendChild(painel);
    if (ehAdmin) secGravacao.corpo.appendChild(acoes);
  }
  /* O RESUMO da embarcação (câmeras / no ar / ativas / envios mortos) subiu para o CABEÇALHO — aqui
     virava uma nota solta no meio do cartão. */
  /* A config publicada desta embarcação (a MESMA que o bloco da gravação contínua leu lá dentro): o painel
     de saúde usa ela para ACUSAR o app de captura velho (o dono, 26/11/2026). `cfgGrav` nasce dentro do
     bloco do admin, então aqui se lê de novo de A.teto — a fonte é a mesma. */
  secSaude.corpo.appendChild(painelDeSaude(emb, (A.teto || {})[emb.id] || { chaves: [], aplicadas: [] }));
  secLicenca.corpo.appendChild(notaDe('Lado terra desta embarcação: ' + rotuloDoTerra(emb.terra)
    + ' — estado: ' + ((emb.terra && emb.terra.estado) || 'pendente')
    + ' · caminho: ' + ((emb.terra && emb.terra.caminho) || 'pendente')
    + '. A chave é curta (16 caracteres); a identidade se resolve no servidor e o endereço pendente no diretório.'));
  secLicenca.corpo.appendChild(fichaLicenca(emb));
  const cams = document.createElement('div'); cams.className = 'cartes-cameras';
  for (const c of emb.cameras) cams.appendChild(cartaoDaCamera(c, emb));
  if (!emb.cameras.length) {
    cams.appendChild(notaDe('Nenhuma câmera nesta embarcação ainda. No PC de captura, a varredura '
      + 'manda as câmeras encontradas com o nome do dispositivo — elas aparecem aqui, com o nome, para '
      + 'você configurar e ligar.'));
  }
  secCameras.corpo.appendChild(cams);
  return caixa;
}

/* A chave da licença NA EMBARCAÇÃO (dono, 19/11/2026: "inserir a chave da licença e assim fazer a
   conexão com a empresa e embarcação cadastradas"). Aqui é onde ela nasce: o admin gera, vê/copia e
   revoga — no mesmo lugar de tudo. A chave só aparece para o admin (a rota recusa o resto). */
function fichaLicenca(emb) {
  const caixa = document.createElement('div'); caixa.className = 'ficha-licenca';
  const l = emb.licenca || {};
  caixa.appendChild(notaDe(l.id
    ? ('Licença desta embarcação: ' + (l.validade_tipo === 'ate' ? 'até ' + l.validade_em : 'sem prazo')
       + ' · ' + (l.status || '?') + ' · ' + (l.maquinas_em_uso || 0) + ' PC(s) com esta licença'
       + (l.ultimo_uso_em ? ' · último uso em ' + l.ultimo_uso_em : ' · ainda não usada'))
    : 'Sem licença para esta embarcação — o PC de captura só entra no sistema depois de digitar uma chave gerada aqui.'));
  if (A.usuario.papel !== 'admin') return caixa;
  const acoes = document.createElement('div'); acoes.className = 'linha-form';
  if (!l.id) {
    acoes.appendChild(botao('Gerar chave', 'marca', () => gerarChave(emb, caixa)));
  } else {
    acoes.appendChild(botao('ver / copiar chave', 'mini', () => revelarChave(emb, caixa)));
    acoes.appendChild(botao('gerar outra chave', 'mini', async () => {
      if (!confirm('Gerar OUTRA chave para ' + emb.nome + '? A anterior deixa de valer.')) return;
      const r = await api('/api/licencas/' + l.id + '/reemitir', { method: 'POST', body: JSON.stringify({}) });
      if (r.ok && r.corpo.chave) { mostrarChave(emb.id, caixa, r.corpo.chave); } else { mostrarRecado('recusado: ' + motivoDoErro(r), true); }
      await atualizar();
    }));
    acoes.appendChild(botao('prazo e PCs (registro)', 'mini', () => editarLicenca(caixa, { id: l.id, validade_tipo: l.validade_tipo, validade_em: l.validade_em, maquinas_max: l.maquinas_max })));
    if (l.status === 'revogada') acoes.appendChild(botao('reativar', 'mini', () => agirLicenca('reativar', l, {})));
    else acoes.appendChild(botao('revogar', 'mini', () => agirLicenca('revogar', l, { motivo: 'revogada pelo admin' })));
  }
  caixa.appendChild(acoes);
  /* A chave JA' revelada volta a aparecer depois de qualquer redesenho (o timer do painel redesenha
     sozinho — sem isto ela aparecia por um instante e sumia na cara do admin). */
  if (A.chaveRevelada && A.chaveRevelada.emb === emb.id) caixa.appendChild(caixaDaChave(A.chaveRevelada.chave));
  return caixa;
}

async function gerarChave(emb, caixa) {
  const r = await api('/api/licencas', { method: 'POST', body: JSON.stringify({ embarcacao_id: emb.id,
    validade_tipo: 'indeterminada', validade_em: '', maquinas_max: 1 }) });
  if (r.ok && r.corpo.chave) { mostrarChave(emb.id, caixa, r.corpo.chave); }
  else { mostrarRecado('recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), true); }
  await atualizar();
}

async function revelarChave(emb, caixa) {
  const r = await api('/api/licencas');
  const l = ((r.corpo && r.corpo.licencas) || []).find((x) => x.embarcacao_id === emb.id);
  if (l && l.chave) mostrarChave(emb.id, caixa, l.chave);
  else mostrarRecado('esta chave antiga (termina em ' + ((l && l.chave_ultimos4) || '????') + ') foi guardada só como hash e não é recuperável: gere uma nova UMA única vez; a nova fica permanente e é a mesma no bordo e no terra', true);
}

function mostrarChave(embId, caixa, chave) {
  A.chaveRevelada = { emb: embId, chave: chave };
  const antigo = caixa.querySelector('.chave-revelada'); if (antigo) antigo.remove();
  caixa.appendChild(caixaDaChave(chave));
}

function caixaDaChave(chave) {
  const d = document.createElement('div'); d.className = 'chave-revelada';
  const c = document.createElement('code'); c.textContent = chave;
  c.style.cssText = 'font-size:15px;letter-spacing:1px;user-select:all';
  d.appendChild(c);
  d.appendChild(botao('copiar chave', 'mini', async () => {
    try { await navigator.clipboard.writeText(chave); mostrarRecado('chave copiada: ' + chave, false); }
    catch (e) { mostrarRecado('não consegui copiar — selecione a chave e copie na mão', true); }
  }));
  d.appendChild(notaDe('Digite esta chave curta (16 caracteres) no aplicativo do PC de captura. Ela não circula por e-mail nem por chat.'));
  return d;
}

/* ============================================================================ O PLAYER DE TESTE DA CÂMERA
   (rodada 050 — emenda do dono, verbatim, 10/12/2026: "nas câmeras poderia poder abrir um player para eu
   testar, ao invés de eu precisar abrir o monitoramento da frota para ver ao vivo").

   Ele NÃO inventa um caminho de vídeo: reusa `ligarCameraNoAdmin` (pede a sessão ao bordo) e
   `window.Video.ligar` (o mesmo player do Monitoramento da frota), e ao fechar chama
   `pararCameraNoAdmin` — a câmera não fica ligada por esquecimento. O bordo só transmite com alguém
   assistindo, então a janela diz "aguardando o bordo ligar esta câmera…" em vez de mostrar tela preta
   muda, e enquanto espera relê a árvore a cada 4 s (o bordo leva alguns segundos). */
function abrirPlayerAoVivo(c, emb) {
  const velho = document.getElementById('player-ao-vivo-da-camera');
  if (velho) { try { velho.close(); } catch (e) { /* já fechada */ } velho.remove(); }
  const dlg = document.createElement('dialog');
  dlg.className = 'janela-ao-vivo'; dlg.id = 'player-ao-vivo-da-camera';
  dlg.dataset.cam = c.id; dlg.dataset.emb = (emb || {}).id || '';
  const cab = document.createElement('header');
  const t = document.createElement('h3');
  t.textContent = (c.rotulo || c.id)
    + ((c.tipo && c.tipo !== 'camera') ? ' · ' + String(c.tipo).toUpperCase() : '');
  cab.appendChild(t);
  cab.appendChild(botao('parar e fechar', 'sec', () => dlg.close()));
  dlg.appendChild(cab);
  const corpo = document.createElement('div'); corpo.className = 'corpo';
  const v = document.createElement('video');
  v.muted = true; v.autoplay = true; v.playsInline = true; v.className = 'video-ao-vivo';
  corpo.appendChild(v);
  const aviso = document.createElement('div'); aviso.className = 'aviso-ao-vivo';
  corpo.appendChild(aviso);
  dlg.appendChild(corpo);
  document.body.appendChild(dlg);

  /* 074/F5 (dono, 28/12/2026): *"'conectando" so' conta sessao com VIVO MEDIDO no mediamtx"*. O aviso
     de "conectando…" passa a exigir a medida (`medido` = o caminho esta' pronto no mediamtx, `ready` com
     trilhas); sem ela a janela diz a verdade — nao ha' vivo medido ainda. */
  const ligar = (medido) => {
    const id = 'adm-cam-' + c.id;
    v.dataset.admId = id;
    /* 062 (dono, 14/12/2026): este aviso dizia "no ar" ANTES de qualquer quadro — era ele o verde em
       cima da tela preta (o `no_ar` e' a prontidao do mediamtx, nao prova que a imagem chegou). O
       painel so' vira "no ar" quando o VIDEO comeca a rodar de verdade (o evento `playing`); antes
       disso diz o que e' verdade: "conectando…". */
    v.addEventListener('playing', () => {
      aviso.className = 'aviso-ao-vivo no-ar';
      aviso.textContent = 'no ar — a transmissão para quando você fechar esta janela';
    }, { once: true });
    aviso.className = 'aviso-ao-vivo';
    aviso.textContent = medido
      ? 'conectando… — a transmissão para quando você fechar esta janela'
      : 'sem vivo medido no mediamtx ainda — a máquina de captura foi pedida e a imagem sobe em alguns segundos';
    try { window.Video.ligar(id, c.id, v); } catch (e) { /* sem player: fica o aviso */ }
  };
  /* `c.no_ar` e' a medida do mediamtx (caminho pronto com trilhas) vinda da arvore: e' o que autoriza o
     "conectando…". Sem a medida, a janela espera e so' chama o ligar quando a medida chegar (o tique). */
  if (c.no_ar) ligar(true);
  else {
    aviso.textContent = 'sem vivo medido no mediamtx ainda — a máquina de captura foi pedida e a imagem ' +
      'sobe em alguns segundos';
    ligarCameraNoAdmin(c.id, null, null);
  }
  const tique = setInterval(async () => {
    const tid = SESSAO_AO_VIVO[c.id];
    if (tid) {
      api('/api/transmissao/' + tid + '/batimento', { method: 'POST', body: '{}' })
        .catch(() => { /* volta no próximo */ });
    }
    if (v.dataset.admId) return;              /* já está tocando: nada a reler */
    const r = await api('/api/empresas');
    if (!r.ok) return;
    const arv = r.corpo || {};
    let achada = null;
    const procurar = (cams) => { for (const x of (cams || [])) if (x.id === c.id) achada = x; };
    for (const e of (arv.empresas || [])) for (const b of (e.embarcacoes || [])) procurar(b.cameras);
    for (const b of (arv.embarcacoes_sem_empresa || [])) procurar(b.cameras);
    if (achada && achada.no_ar) ligar(true);   /* so' aqui a medida chegou: agora sim, "conectando…" */
  }, 4000);

  let fechou = false;
  const fim = () => {
    if (fechou) return;
    fechou = true;
    clearInterval(tique);
    if (v.dataset.admId) { try { window.Video.parar(v.dataset.admId); } catch (e) { /* sem player */ } }
    if (SESSAO_AO_VIVO[c.id]) pararCameraNoAdmin(c.id, null, null);
    dlg.remove();
  };
  dlg.addEventListener('close', fim);
  dlg.addEventListener('cancel', fim);
  dlg.showModal();
}

function cartaoDaCamera(c, emb) {
  /* A CÂMERA É UM `<details>` (rodada 050 — o dono: a tela estava "bagunçada e alguns elementos
     espremidos"; com 7 câmeras abertas a seção media 1140 px de 2136, 53% do cartão). A LINHA DE CIMA
     fica sempre visível: nome, fluxo, selos e o "testar ao vivo"; os ajustes abrem ali mesmo. Nada foi
     removido — o que era a parede de campos virou o corpo recolhível. */
  const caixa = document.createElement('details'); caixa.className = 'cartao-camera cam' + (c.no_ar ? ' no-ar' : '');
  /* Marcador ESTÁVEL do cartão: é o que deixa recarregar SÓ este cartão depois de uma ação (e devolver
     o foco no campo certo depois de um redesenho). Sem ele, dez cartões seriam indistinguíveis. */
  caixa.dataset.cam = c.id; caixa.dataset.emb = emb.id;
  const sum = document.createElement('summary'); sum.className = 'cam-topo';
  /* O `<summary>` abre/fecha ao clique — mas o NOME é um campo de texto: clicar nele (para digitar) não
     pode recolher a câmera. Controles de dentro do resumo não alternam o `<details>`. */
  sum.addEventListener('click', (ev) => {
    if (ev.target.closest('input, button, select, textarea, a')) ev.preventDefault();
  });
  caixa.appendChild(sum);
  const topo = document.createElement('div'); topo.className = 'linha-form linha-nome';
  const nome = document.createElement('input');
  nome.type = 'text'; nome.value = c.rotulo || ''; nome.maxLength = 120; nome.className = 'nome-camera';
  nome.title = 'nome da câmera — ele desce para o PC de captura';
  topo.appendChild(nome);
  topo.appendChild(botao('salvar nome', 'mini', async () => {
    const r = await api('/api/cameras/' + encodeURIComponent(c.id) + '/nome',
      { method: 'POST', body: JSON.stringify({ rotulo: nome.value.trim() }) });
    // REFAZ SO' ESTE CARTAO: o recado vive dentro da tela e o redesenho o apagaria, e a tela do
    // usuario (a rolagem, os outros cartoes) nao pode ser remontada por baixo dele.
    await refazerCartao(c.id);
    if (r.ok) mostrarRecado('nome salvo e publicado para o PC de captura: ' + r.corpo.rotulo, false);
    else mostrarRecado('recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), true);
  }));
  sum.appendChild(topo);

  const selos = document.createElement('div'); selos.className = 'linha-selos';
  selos.appendChild(seloDe(c.no_ar ? 'ok' : 'neutro', c.no_ar ? 'no ar' : 'fora do ar'));
  /* O ADMIN MARCA SE A CÂMERA TRANSMITE (dono, 10/12/2026): "na área do admin eu devo poder marcar a
     câmera se transmite ou não". "não transmite" é o mesmo `ativo=0` de sempre (sai da tela do cliente),
     agora com o vocabulário do dono e sem o anúncio do bordo desfazê-lo. */
  selos.appendChild(seloDe(c.ativo ? 'ok' : 'neutro', c.ativo ? 'transmite' : 'não transmite'));
  if (c.achada_pela_varredura) selos.appendChild(seloDe('neutro', 'achada pela varredura'));
  if (c.local) selos.appendChild(seloDe('neutro', c.local));
  if (c.leitores) selos.appendChild(seloDe('neutro', c.leitores + ' assistindo'));
  /* O TIPO no selo (plano único, 25/11/2026): é o que o observador (Petrobras/IBAMA) vê de todas as
     empresas — radar de óleo e FLIR. O selo deixa o admin conferir num relance o que ele declarou. */
  if (c.tipo === 'radar') selos.appendChild(seloDe('alerta', 'radar de óleo'));
  else if (c.tipo === 'flir') selos.appendChild(seloDe('alerta', 'FLIR (térmica)'));
  sum.appendChild(selos);
  /* EMENDA DO DONO (10/12/2026, verbatim): "nas câmeras poderia poder abrir um player para eu testar, ao
     invés de eu precisar abrir o monitoramento da frota para ver ao vivo". O botão abre o player da
     CÂMERA aqui mesmo, sem sair da tela — os mesmos `ligarCameraNoAdmin`/`pararCameraNoAdmin` do
     Monitoramento da frota, para não haver dois caminhos de vídeo. */
  const btVivo = botao('▶ testar ao vivo', 'mini', (ev) => {
    if (ev && ev.stopPropagation) ev.stopPropagation();
    abrirPlayerAoVivo(c, emb);
  });
  btVivo.className = 'acao mini b-vivo';
  btVivo.title = 'abre a imagem desta câmera agora, sem ir para o monitoramento da frota';
  sum.appendChild(btVivo);

  /* o corpo recolhível: o que antes era uma parede de campos abertos */
  const corpo = document.createElement('div'); corpo.className = 'cam-corpo';
  caixa.appendChild(corpo);

  const enc = c.encoder || {};
  const alvo = String(c.alvo || '').replace(/k$/i, '');
  corpo.appendChild(notaDe('fluxo ' + c.fluxo_id + ' · qualidade de envio ' + (alvo || '—') + ' kbps'
    + (enc.codec ? ' · ' + enc.codec + (enc.resolucao ? ' ' + enc.resolucao : '') + (enc.fps ? ' ' + enc.fps + ' fps' : '') : '')
    + ' · ' + (c.estado && c.estado.estado ? c.estado.estado
        + (Number(c.estado.gravando_medido || 0) ? (Number(c.estado.gravando || 0) ? ' (gravando a bordo)' : '') : '') : 'sem retorno do bordo')
    + (c.estado && c.estado.motivo ? ' — ' + c.estado.motivo : '')
    // DESEMPENHO (24/11/2026): o que a captura mediu (espectadores) e desde quando esta' no ar.
    + (c.no_ar && c.estado && c.estado.desde ? ' · no ar desde ' + c.estado.desde : '')
    + (c.leitores ? ' · ' + c.leitores + ' espectador(es) aqui' : '')));
  const des = (c.config.desejada || []).map((x) => x.chave + '=' + x.valor + ' (v' + x.versao + ')').join(' · ');
  const apl = (c.config.aplicada || []).map((x) => x.chave + '=' + x.valor + (x.motivo ? ' [' + x.motivo + ']' : '')).join(' · ');
  corpo.appendChild(notaDe('publicado ao bordo: ' + (des || 'nada ainda') + (apl ? '  |  o bordo aplicou: ' + apl : '')));

  const acoes = document.createElement('div'); acoes.className = 'linha-form';
  acoes.appendChild(botao(c.ativo ? 'não transmitir' : 'transmitir', 'mini', async () => {
    if (c.ativo && !confirm('Marcar "' + (c.rotulo || c.id) + '" como NÃO transmitir? Ela sai da tela do cliente; o histórico fica guardado.')) return;
    const r = await api('/api/cameras/' + encodeURIComponent(c.id) + '/ativo', { method: 'POST', body: JSON.stringify({ ativo: !c.ativo }) });
    await refazerCartao(c.id);
    if (!r.ok) mostrarRecado('recusado: ' + motivoDoErro(r), true);
  }));
  const sel = document.createElement('select');
  /* `data-papel`: a prova de tela acha o menu da QUALIDADE sem confundir com o do TIPO (o cartão tem os
     dois desde a 0.20.0). */
  sel.dataset.papel = 'alvo';
  sel.title = 'qualidade de envio desta câmera (kbps) — desce para o PC de captura';
  /* DE ONDE VEM O VALOR MOSTRADO (defeito do dono, 3a vez, 27/11/2026 — "altero a qualidade e ela
     volta para a anterior"): `cameras.alvo` e' do LADO TERRA e chega VAZIO (quem escreve esse campo e'
     o PC de captura, em `aplicar_config_local`; o lado terra so' tem o que o bordo anuncia, e o anuncio
     nao levava o alvo). Com o campo vazio o menu caía no 1o item ("3000 kbps (padrão do produto)") e
     parecia que a escolha nao tinha sido guardada. A verdade do que foi mandado esta' na config
     PUBLICADA (a mesma que a linha "publicado ao bordo" mostra); `cameras.alvo` fica como reforco. */
  const alvoPublicado = ((c.config || {}).desejada || []).find((x) => x.chave === 'alvo_kbps');
  const alvoAtual = String(c.alvo || (alvoPublicado ? alvoPublicado.valor : '') || '').replace(/k$/i, '');
  /* O menu NAO pode ficar em branco (defeito visto no print do dono em 26/11/2026): sem `alvo`
     publicado, `sel.value = ''` nao casa com opcao nenhuma e o navegador mostra o campo vazio — parece
     que nao ha escolha. Com valor vazio a primeira opcao (a que o produto usa hoje) fica escolhida. */
  for (const a of ALVOS_DE_ENVIO) {
    const o = document.createElement('option');
    o.value = a;
    o.textContent = a + ' kbps' + (!alvoAtual && a === ALVOS_DE_ENVIO[0] ? ' (padrão do produto)' : '');
    sel.appendChild(o);
  }
  if (alvoAtual && !ALVOS_DE_ENVIO.includes(alvoAtual)) {   // alvo antigo/fora da lista nao some do menu
    const o = document.createElement('option'); o.value = alvoAtual; o.textContent = alvoAtual + ' (fora da lista)';
    sel.appendChild(o);
  }
  sel.value = alvoAtual || ALVOS_DE_ENVIO[0];   // `cameras.alvo` guarda "800k"; o menu e' "800"
  acoes.appendChild(sel);
  acoes.appendChild(botao('aplicar qualidade', 'mini', async () => {
    const r = await api('/api/config', { method: 'POST', body: JSON.stringify({
      embarcacao_id: emb.id, camera_id: c.id, chave: 'alvo_kbps', valor: sel.value }) });
    await refazerCartao(c.id);
    if (r.ok) mostrarRecado('qualidade publicada para o PC de captura: ' + sel.value + ' kbps', false);
    else mostrarRecado('recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), true);
  }));
  /* O TETO DESTA CÂMERA (dono, 09/12/2026 — "se deixar o teto de transmissão vazio, a câmera continua
     transmitindo enquanto a tela estiver aberta, pausa a transmissão nas outras regras…" e "isso
     precisa ser definido por câmera, não por embarcação e nem por empresa"). VAZIO = SEM LIMITE: a
     sessão vive enquanto a tela do cliente estiver aberta, e quem a encerra é a regra do batimento de
     60 s fora da tela (ou o bordo mudo). Mesma chave de sempre (`teto_s`), agora com o `camera_id`
     DESTA câmera. O campo mora aqui porque o valor é dela. */
  const tetoPublicado = ((c.config || {}).desejada || []).find((x) => x.chave === 'teto_s');
  const inpTeto = campo(acoes, 'cfg-teto-' + c.id, 'Teto de transmissão (minutos) — vazio = sem limite',
    tetoPublicado ? String(Math.round(Number(tetoPublicado.valor) / 60)) : '');
  const btTeto = botao('publicar teto', 'mini', async () => {
    const bruto = String(inpTeto.value || '').trim();
    const minutos = bruto === '' ? 0 : Number(bruto);
    if (Number.isNaN(minutos) || minutos < 0) { mostrarRecado('teto inválido: use minutos (vazio = sem limite)', true); return; }
    const r = await api('/api/config', { method: 'POST', body: JSON.stringify({
      embarcacao_id: emb.id, camera_id: c.id, chave: 'teto_s', valor: String(Math.round(minutos * 60)) }) });
    await refazerCartao(c.id);
    if (r.ok) mostrarRecado(minutos ? ('teto de ' + minutos + ' min publicado para esta câmera')
      : 'teto publicado: sem limite (a transmissão segue enquanto a tela estiver aberta)', false);
    else mostrarRecado('recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), true);
  });
  btTeto.id = 'cfg-teto-btn-' + c.id;
  acoes.appendChild(btTeto);
  const notaTeto = document.createElement('span'); notaTeto.className = 'nota';
  notaTeto.textContent = (tetoPublicado && Number(tetoPublicado.valor) > 0)
    ? ('publicado — ' + (Number(tetoPublicado.valor) / 60) + ' min')
    : 'sem limite — a transmissão segue enquanto a tela do cliente estiver aberta';
  acoes.appendChild(notaTeto);
  /* FPS E RESOLUÇÃO DESTA CÂMERA (dono, 14/12/2026 — "precisamos garantir que o que o admin definir
     será aplicado no bordo, tanto fps, quanto bitrate…"). A faixa é a do produto: 1 a 30 fps e as três
     resoluções que as câmeras do bordo entregam. O bordo obedece — vale para a GRAVAÇÃO e para o ENVIO
     AO VIVO (feature 063); o admin vê a recusa na hora se sair da faixa. */
  const desejada = (c.config || {}).desejada || [];
  const fpsPublicado = desejada.find((x) => x.chave === 'fps');
  const selFps = document.createElement('select');
  selFps.className = 'mini'; selFps.id = 'cfg-fps-' + c.id;
  for (const n of [5, 10, 15, 20, 25, 30]) {
    const o = document.createElement('option'); o.value = String(n); o.textContent = n + ' fps'; selFps.appendChild(o);
  }
  selFps.value = fpsPublicado ? String(fpsPublicado.valor) : '30';
  acoes.appendChild(selFps);
  acoes.appendChild(botao('publicar fps', 'mini', async () => {
    const r = await api('/api/config', { method: 'POST', body: JSON.stringify({
      embarcacao_id: emb.id, camera_id: c.id, chave: 'fps', valor: selFps.value }) });
    await refazerCartao(c.id);
    if (r.ok) mostrarRecado('fps publicado para o PC de captura: ' + selFps.value, false);
    else mostrarRecado('recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), true);
  }));
  const RES_DA_TELA = [['640x480', '480p'], ['1280x720', '720p'], ['1920x1080', '1080p']];
  const resPublicada = desejada.find((x) => x.chave === 'resolucao');
  const selRes = document.createElement('select');
  selRes.className = 'mini'; selRes.id = 'cfg-res-' + c.id;
  for (const par of RES_DA_TELA) {
    const o = document.createElement('option'); o.value = par[0]; o.textContent = par[1]; selRes.appendChild(o);
  }
  selRes.value = resPublicada ? String(resPublicada.valor) : '1280x720';
  acoes.appendChild(selRes);
  acoes.appendChild(botao('publicar resolução', 'mini', async () => {
    const r = await api('/api/config', { method: 'POST', body: JSON.stringify({
      embarcacao_id: emb.id, camera_id: c.id, chave: 'resolucao', valor: selRes.value }) });
    await refazerCartao(c.id);
    if (r.ok) mostrarRecado('resolução publicada para o PC de captura: ' + selRes.value, false);
    else mostrarRecado('recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), true);
  }));
  const notaFps = document.createElement('span'); notaFps.className = 'nota';
  notaFps.textContent = 'fps ' + (fpsPublicado ? fpsPublicado.valor : '30') + ' · resolução ' +
    (resPublicada ? resPublicada.valor : '1280x720') +
    (fpsPublicado || resPublicada ? ' (publicado)' : ' (padrão)');
  acoes.appendChild(notaFps);
  /* TIPO da câmera (plano único, 25/11/2026 — "quando eu puder renomear, o sistema saberá qual imagem é
     do radar de óleo e/ou câmera flir para que petrobrás/ibama possam acessar"). É o que decide o que o
     observador vê de TODAS as empresas. O bordo PROPÕE o tipo no anúncio; escolher aqui faz o admin
     MANDAR: a partir da escolha, o anúncio do bordo não sobrescreve mais (`tipo_definido_pelo_admin`). */
  const tipo = document.createElement('select');
  tipo.dataset.papel = 'tipo';
  for (const par of [['camera', 'câmera comum'], ['radar', 'radar de óleo'], ['flir', 'FLIR (térmica)']]) {
    const o = document.createElement('option'); o.value = par[0]; o.textContent = par[1]; tipo.appendChild(o);
  }
  tipo.value = ['camera', 'radar', 'flir'].includes(c.tipo) ? c.tipo : 'camera';
  tipo.title = 'o tipo desta câmera: é o que o observador (Petrobras/IBAMA) vê de todas as empresas';
  acoes.appendChild(tipo);
  acoes.appendChild(botao('aplicar tipo', 'mini', async () => {
    const r = await api('/api/cameras/' + encodeURIComponent(c.id) + '/editar',
      { method: 'POST', body: JSON.stringify({ tipo: tipo.value }) });
    await refazerCartao(c.id);
    if (r.ok) mostrarRecado('tipo gravado: ' + tipo.value + ' — o anúncio do bordo não sobrescreve mais', false);
    else mostrarRecado('recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), true);
  }));
  // D3 do dono (24/11/2026): "nao tem ligar agora do admin, so quem visualiza e' o cliente". O admin NAO
  // liga camera — quem liga e' a sessao de quem esta' assistindo. Fica so' o DESLIGAR (o stand-by da
  // operacao), e so' quando ha envio no ar.
  if (c.no_ar) {
    acoes.appendChild(botao('desligar o envio', 'mini', async () => {
      const r = await api('/api/cameras/desligar', { method: 'POST', body: JSON.stringify({ camera_id: c.id }) });
      await refazerCartao(c.id);
      if (r.ok) mostrarRecado('ordem de parar enviada ao PC de captura', false);
      else mostrarRecado('recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), true);
    }));
  }
  /* REMOVER o cadastro (dono, 25/11/2026: "não vejo onde editar as câmeras"). Some daqui E da tela do
     cliente; os trechos gravados e a auditoria continuam. O ENDEREÇO (IP) não se edita aqui — o
     apontamento é do app de captura (D1). D4: só o admin. */
  if (A.usuario.papel === 'admin') {
    acoes.appendChild(botao('remover', 'mini', async () => {
      if (!confirm('Remover "' + (c.rotulo || c.id) + '" de vez? Ela sai desta lista e da tela do ' +
                   'cliente. Os trechos gravados e a auditoria continuam.')) return;
      const r = await api('/api/cameras/' + encodeURIComponent(c.id) + '/remover',
                          { method: 'POST', body: JSON.stringify({}) });
      await refazerCartao(c.id);
      mostrarRecado(r.ok ? ('câmera ' + (c.rotulo || c.id) + ' removida do cadastro')
        : 'recusado: ' + ((r.corpo && r.corpo.erro) || motivoDoErro(r)), !r.ok);
    }));
  }
  corpo.appendChild(acoes);
  return caixa;
}

/* ACHA a câmera na árvore que a tela já tem (o cartão é desenhado a partir dela). */
function acharNaArvore(camId) {
  const arv = A.arvore || {};
  const filas = [].concat((arv.empresas || []).map((e) => e.embarcacoes || []), [arv.embarcacoes_sem_empresa || []]);
  for (const embs of filas) for (const emb of (embs || [])) for (const c of (emb.cameras || [])) {
    if (c.id === camId) return { camera: c, emb };
  }
  return null;
}

/* REFAZ SÓ O CARTÃO DAQUELA CÂMERA. O resto da tela (a rolagem do usuário, os outros cartões, o
   formulário aberto) fica exatamente como estava — é o pedido do dono (26/11/2026: re-varrer e
   configurar "não remonta tudo pra não perder as configurações já feitas"). Devolve `false` quando o
   cartão não está na tela (aí quem chamou redesenha). */
async function recarregarCartao(camId) {
  const alvo = '.cartao-camera[data-cam="' + (window.CSS && CSS.escape ? CSS.escape(camId) : camId) + '"]';
  const no = document.querySelector(alvo);
  if (!no) return false;
  await atualizarDados();
  const r = await api('/api/empresas');
  if (r.ok) A.arvore = r.corpo || { empresas: [], embarcacoes_sem_empresa: [] };
  const achado = acharNaArvore(camId);
  if (!achado) return false;
  const novo = cartaoDaCamera(achado.camera, achado.emb);
  /* O `<details>` da câmera (rodada 050): se estava aberto, o novo nasce aberto — quem acabou de mexer
     num campo não vê a câmera se fechar sozinha. */
  if (no.tagName === 'DETAILS' && no.open) novo.open = true;
  no.replaceWith(novo);
  A.marca = assinaturaTelas();   // a tela já reflete o que acabou de ser lido: o timer não precisa avisar
  return true;
}

/* Depois de uma ação no cartão: atualiza o cartão em cima do lugar; se ele não está na tela (a câmera
   foi removida, por exemplo), aí sim redesenha tudo. */
async function refazerCartao(camId) { if (!(await recarregarCartao(camId))) await atualizar(); }

/* ACHA a embarcação na árvore que a tela já tem. */
function acharEmbarcacao(embId) {
  const arv = A.arvore || {};
  for (const e of (arv.empresas || [])) for (const emb of (e.embarcacoes || [])) if (emb.id === embId) return emb;
  for (const emb of (arv.embarcacoes_sem_empresa || [])) if (emb.id === embId) return emb;
  return null;
}

/* Refaz SÓ o cartão daquela embarcação (o teto e o pedido de varredura são lidos POR embarcação: a
   leitura de `/api/config` é uma por embarcação). O resto da tela do usuário não é tocado. */
async function recarregarCartaoDaEmbarcacao(embId) {
  const alvo = '.cartao-embarcacao[data-emb="' + (window.CSS && CSS.escape ? CSS.escape(embId) : embId) + '"]';
  const no = document.querySelector(alvo);
  if (!no) return false;
  const rc = await api('/api/config?embarcacao_id=' + encodeURIComponent(embId));
  if (rc.ok) { A.teto = A.teto || {}; A.teto[embId] = rc.corpo || { chaves: [], aplicadas: [] }; }
  const r = await api('/api/empresas');
  if (r.ok) A.arvore = r.corpo || { empresas: [], embarcacoes_sem_empresa: [] };
  const emb = acharEmbarcacao(embId);
  if (!emb) return false;
  /* Na TELA da embarcacao (rodada 049) o no' e' o cartao COMPLETO; na lista da empresa, o compacto.
     Rodada 050: as câmeras que estavam ABERTAS continuam abertas depois do redesenho. */
  const abertas = new Set(Array.from(no.querySelectorAll('details.cam[open]')).map((d) => d.dataset.cam));
  const novo = A.embarcacaoId === embId ? cartaoCompletoDaEmbarcacao(emb) : cartaoDaEmbarcacao(emb);
  for (const d of novo.querySelectorAll('details.cam')) if (abertas.has(d.dataset.cam)) d.open = true;
  no.replaceWith(novo);
  A.marca = assinaturaTelas();
  return true;
}

async function refazerCartaoDaEmbarcacao(embId) {
  if (!(await recarregarCartaoDaEmbarcacao(embId))) await atualizar();
}

/* --------------------------------------------------------- interface */
$('form-entrar').addEventListener('submit', entrar);
$('form-primeiro').addEventListener('submit', primeiroAcesso);
$('btn-sair').addEventListener('click', async () => { await api('/api/sair', { method: 'POST' }); location.reload(); });
$('btn-atualizar').addEventListener('click', atualizar);
/* --------------------------------------------------- TRILHA DE AUDITORIA (feature 067, fases 9/10)
   A visão consolidada (empresa → embarcação) dos eventos de transmissão e gravação, os ALERTAS
   ativos com cor e SOM, e o REPARO da cadeia — tudo lido das rotas `/api/trilha*` do próprio
   sistema. O som só toca quando o CONJUNTO de alertas muda (não a cada atualização): o admin deixa
   o monitor dedicado ligado e é avisado quando algo muda, sem apitar sem motivo. */
const TRILHA = { alertas: null, integridade: null, eventos: [], ultimaChave: null, somLigado: true, contexto: null };

const ROTULO_ALERTA = { chain_quebrada: 'Cadeia quebrada', lacuna: 'Lacuna de tempo', evento_orfao: 'Evento órfão' };
const ROTULO_SEVERIDADE = { erro: 'Erro', aviso: 'Aviso', info: 'Info' };
const TRILHA_TIPO_ROTULO = {
  'transmissao.no_ar': 'Transmissão no ar', 'transmissao.encerrada': 'Transmissão encerrada',
  'transmissao.pedida': 'Transmissão pedida', 'gravacao.iniciada': 'Gravação iniciada',
  'gravacao.pronta': 'Gravação pronta', 'ordem.pedido': 'Ordem pedida', 'ordem.atendida': 'Ordem atendida',
  'desejo.ligar': 'Desejo: ligar', 'desejo.desligar': 'Desejo: desligar',
  'config.publicada': 'Config publicada', 'trilha.reparada': 'Trilha reparada',
  'trilha.sincronizada': 'Trilha sincronizada', 'trilha.alertas': 'Alertas revisados',
};

function tocarAlertaDaTrilha(severidade) {
  /* Som é enfeite: qualquer falha de áudio (autoplay bloqueado, sem placa) é engolida. */
  try {
    if (!TRILHA.somLigado) return;
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    TRILHA.contexto = TRILHA.contexto || new Ctx();
    const ctx = TRILHA.contexto;
    const bip = (freq, atraso, dur, tipo) => {
      const osc = ctx.createOscillator(); const g = ctx.createGain();
      osc.type = tipo || 'sine'; osc.frequency.value = freq; g.gain.value = 0.07;
      osc.connect(g); g.connect(ctx.destination);
      osc.start(ctx.currentTime + atraso); osc.stop(ctx.currentTime + atraso + dur);
    };
    if (severidade === 'erro') { bip(880, 0, 0.18, 'square'); bip(660, 0.22, 0.30, 'square'); }
    else { bip(560, 0, 0.16); }
  } catch (e) { /* nada */ }
}

async function carregarTrilha() {
  if (!$('trilha-alertas')) return;
  const [ra, ri, re] = await Promise.all([
    api('/api/trilha/alertas'), api('/api/trilha/integridade'), api('/api/trilha?limite=300')]);
  if (ra.ok) TRILHA.alertas = ra.corpo;
  if (ri.ok) TRILHA.integridade = ri.corpo;
  if (re.ok) TRILHA.eventos = (re.corpo && re.corpo.eventos) || [];
  const lista = (TRILHA.alertas && TRILHA.alertas.alertas) || [];
  const chave = lista.map((a) => a.id + ':' + a.severidade).sort().join('|');
  // Toca SÓ quando o conjunto muda E já havia uma leitura anterior (o primeiro desenho não apita).
  if (TRILHA.ultimaChave !== null && chave !== TRILHA.ultimaChave && chave !== '') {
    tocarAlertaDaTrilha(lista.some((a) => a.severidade === 'erro') ? 'erro' : 'aviso');
  }
  TRILHA.ultimaChave = chave;
  pintarTrilha();
}

function pintarTrilha() {
  const caixa = $('trilha-alertas');
  if (!caixa) return;
  limpar(caixa);
  const alertas = (TRILHA.alertas && TRILHA.alertas.alertas) || [];
  const sev = (TRILHA.alertas && TRILHA.alertas.por_severidade) || {};
  const integra = TRILHA.integridade && TRILHA.integridade.ok;

  const selo = document.createElement('div');
  selo.className = 'tr-selo ' + (integra ? 'ok' : 'ruim');
  selo.textContent = integra
    ? `✅ Cadeia íntegra · ${(TRILHA.integridade || {}).total || 0} evento(s)`
    : `❌ Cadeia QUEBRADA · ${(((TRILHA.integridade || {}).quebras) || []).length} quebra(s)`;
  caixa.appendChild(selo);

  const contadores = document.createElement('div');
  contadores.className = 'tr-contadores';
  [['erro', 'Erro'], ['aviso', 'Aviso'], ['info', 'Info']].forEach(([k, rot]) => {
    const c = document.createElement('span');
    c.className = 'tr-conta ' + k;
    c.textContent = `${rot}: ${sev[k] || 0}`;
    contadores.appendChild(c);
  });
  caixa.appendChild(contadores);

  if (!alertas.length) {
    const vazio = document.createElement('p');
    vazio.className = 'tr-vazio';
    vazio.textContent = 'Nenhum alerta ativo. A trilha está íntegra e sem lacunas.';
    caixa.appendChild(vazio);
  } else {
    const ul = document.createElement('ul');
    ul.className = 'tr-lista';
    alertas.forEach((a) => {
      const li = document.createElement('li');
      li.className = 'tr-alerta ' + a.severidade;
      const titulo = document.createElement('strong');
      titulo.textContent = `${ROTULO_SEVERIDADE[a.severidade] || a.severidade} · ${a.titulo || ROTULO_ALERTA[a.tipo] || a.id}`;
      const det = document.createElement('span');
      det.className = 'tr-detalhe';
      det.textContent = a.detalhe || '';
      li.appendChild(titulo); li.appendChild(det);
      ul.appendChild(li);
    });
    caixa.appendChild(ul);
  }

  const t = $('trilha-tabela');
  if (!t) return;
  limpar(t);
  t.appendChild(tabela(
    [{ rotulo: 'Empresa', campo: 'empresa' }, { rotulo: 'Embarcação', campo: 'embarcacao' },
      { rotulo: 'Câmera', campo: 'camera' }, { rotulo: 'Evento', campo: '_rotulo_tipo' },
      { rotulo: 'Origem', campo: 'origem' }, { rotulo: 'Quando (UTC)', campo: 'criado_em' }],
    TRILHA.eventos.map((e) => Object.assign({}, e, { _rotulo_tipo: TRILHA_TIPO_ROTULO[e.tipo] || e.tipo })),
    'nenhum evento na trilha ainda'));
}

/* O CONTADOR NO MENU: o alerta precisa estar visível de QUALQUER tela (o admin pode estar no
   monitoramento quando algo quebra). Busca só o endpoint de alertas, leve, a cada 5 s — e NÃO toca
   som nenhum aqui: o som é da tela da trilha, senão o painel apitava de qualquer lugar. */
async function atualizarBadgeDaTrilha() {
  const item = document.querySelector('.item[data-tela="trilha"]');
  if (!item) return;
  let r;
  try { r = await api('/api/trilha/alertas'); } catch (e) { return; }
  if (!r.ok) return;                                   // sem sessao: nada de selo
  const lista = (r.corpo && r.corpo.alertas) || [];
  let selo = item.querySelector('.tr-badge');
  if (!lista.length) { if (selo) selo.remove(); item.removeAttribute('title'); return; }
  if (!selo) { selo = document.createElement('span'); selo.className = 'tr-badge'; item.appendChild(selo); }
  selo.textContent = String(lista.length);
  selo.className = 'tr-badge ' + (lista.some((a) => a.severidade === 'erro') ? 'ruim' : 'aviso');
  item.title = `${lista.length} alerta(s) na trilha de auditoria`;
}

function telaTrilha(t) {
  const barra = document.createElement('div');
  barra.className = 'tr-barra';

  const bReparar = botao('Reparar cadeia', 'marca', async () => {
    if (!window.confirm('Recalcular a cadeia de hashes deste banco? O reparo fica registrado na própria trilha.')) return;
    const r = await api('/api/trilha/reparar', { method: 'POST', body: '{}' });
    const c = r.corpo || {};
    mostrarRecado(r.ok ? `Cadeia reparada: ${c.total_reparado} entrada(s) recalculada(s)` :
      (r.status === 409 ? 'A cadeia já estava íntegra — nada a reparar' : `Reparo recusado: ${JSON.stringify(c)}`),
      !r.ok && r.status !== 409);
    await carregarTrilha();
  });
  barra.appendChild(bReparar);

  const bSom = botao(TRILHA.somLigado ? '🔔 Som ligado' : '🔕 Som desligado', '', () => {
    TRILHA.somLigado = !TRILHA.somLigado;
    bSom.textContent = TRILHA.somLigado ? '🔔 Som ligado' : '🔕 Som desligado';
  });
  barra.appendChild(bSom);

  const bAtualizar = botao('Atualizar agora', '', () => carregarTrilha());
  barra.appendChild(bAtualizar);
  t.appendChild(barra);

  const caixa = document.createElement('div');
  caixa.id = 'trilha-alertas';
  caixa.className = 'tr-caixa';
  t.appendChild(caixa);

  const tabela1 = document.createElement('div');
  tabela1.id = 'trilha-tabela';
  t.appendChild(tabela1);

  return carregarTrilha();
}

/* RECOLHER O MENU e TELA CHEIA (dono, 11/12/2026): "preciso poder colapsar o side bar e deixar o
   dashboard em tela inteira, para eu deixar um monitor dedicado a ele". O estado do menu fica lembrado. */
$('btn-recolher').addEventListener('click', () => {
  const recolhido = document.body.classList.toggle('recolhido');
  try { localStorage.setItem('lecsor.menu-recolhido', recolhido ? '1' : '0'); } catch (e) {}
});
try { if (localStorage.getItem('lecsor.menu-recolhido') === '1') document.body.classList.add('recolhido'); } catch (e) {}
$('btn-tela-cheia').addEventListener('click', () => document.body.classList.toggle('tela-cheia'));
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') document.body.classList.remove('tela-cheia'); });
/* O TEMPO REAL DO MONITORAMENTO (055): a cada 5 s atualiza SÓ o que mudou (não remonta a tela). */
setInterval(() => { if (A.tela === 'frota' && A.frota && !document.hidden) atualizarFrota().catch(() => {}); }, 5000);
/* A TRILHA se atualiza sozinha a cada 5 s (o painel de alertas fica num monitor dedicado):
   `carregarTrilha` sai na hora quando a tela nao esta' montada e so' apita quando o conjunto muda. */
setInterval(() => { if (A.tela === 'trilha' && !document.hidden) carregarTrilha().catch(() => {}); }, 5000);
/* O selo de alertas no MENU, valendo para qualquer tela (nao so' a da trilha). */
setInterval(() => { if (!document.hidden) atualizarBadgeDaTrilha().catch(() => {}); }, 5000);
atualizarBadgeDaTrilha().catch(() => {});
document.querySelectorAll('.item[data-tela]').forEach((b) => b.addEventListener('click', () => {
  A.tela = b.dataset.tela;
  A.empresaId = null;   // clicar no menu volta para a LISTA de empresas (sai de dentro do cliente)
  A.embarcacaoId = null;   // ...e tambem sai de dentro da EMBARCACAO (rodada 049)
  A.chaveRevelada = null;   // e a chave revelada nao fica pendurada na tela
  A.frotaEscopo = { empresa: '', embarcacao: '' };   // clicar no menu volta para a FROTA (nível 1)
  document.querySelectorAll('.item[data-tela]').forEach((x) => x.classList.toggle('on', x === b));
  desenhar(true);   // troca de tela pelo menu sempre redesenha
}));
function relogio() { const d = new Date(); const p = (n) => String(n).padStart(2, '0');
  $('relogio-servidor').textContent = `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`; }
setInterval(relogio, 1000); relogio();
abrir();

// VERSAO DO APP (073 D4, dono, 22/12/2026: "nos apps precisa ser identificado sempre qual a versao do app").
// O numero vem de `/api/saude` (campo `versao`, do `versao_do_app()` do motor); sem numero a tela escreve
// "versao nao informada" — o silencio de um app velho e' o defeito, nao um "esta em dia".
(async function versaoDoApp() {
  const alvo = document.getElementById('versao-app');
  if (!alvo) return;
  try {
    const r = await fetch('/api/saude', { cache: 'no-store' });
    const j = await r.json();
    const v = String((j && j.versao) || '').trim();
    alvo.textContent = v ? ('app v' + v) : 'versão não informada';
  } catch (e) {
    alvo.textContent = 'versão não informada';
  }
})();
