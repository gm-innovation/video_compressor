/* Front do cliente no formato VMS: grade ao vivo com paginacao, selecao, alertas, gravacoes,
   relatorios e cadastros. Fala somente com a API do produto. */
const S = {
  usuario: null, embarcacoes: [], cameras: [], embarcacaoId: null,
  /* O SELETOR DE EMBARCAÇÕES (rodada 045, dono 09/12/2026): o que está MARCADO na lista. Abre com
     TODAS (o dono: "por padrão iniciar já todos selecionados"); vazio = nenhuma (a tela fica vazia,
     para o cliente ver que foi ele quem desmarcou). */
  embarcacoesSel: new Set(),
  /* as empresas ABERTAS na árvore de Gravações do observador (rodada 054) */
  empresasAbertas: new Set(),
  tela: 'visualizar', layout: 3, auto: true, pagina: 1, selecionadas: new Set(), ia: false, destaque: [],
  podeCamera: false, trechoEmCurso: false,
  /* a PROPORCAO real de cada camera (videoWidth/videoHeight, lida do video): e' ela que dimensiona a
     area da imagem e a grade — o dono exige a imagem INTEIRA, sem corte e sem faixa preta (24/11/2026) */
  proporcao: {},
  eventos: [], contagens: [], relatorios: null, timer: null,
  analises: { agentes: [], contagens: [], eventos: [] }, agentesPorCamera: {},
  /* transmissao a pedido do cliente: o que esta' no ar, o historico e o tempo configurado */
  transmissao: { abertas: [], historico: [], tempos: [], tempo_maximo_s: 900 }, minhas: [],
    /* HD do radar de oleo: o catalogo do que existe no PC de captura (nada de video sem pedido) */
    hd: null,
  /* A LINHA DO TEMPO CONTÍNUA (dono, 30/11/2026: "modelo 3 ... sem a divisão dos blocos"): a janela do
     zoom (minutos visíveis), o cursor (minuto do dia), a seleção marcada por arraste e o arraste em si.
     O PADRÃO É 20 min (dono, 01/12/2026: "a agulha se mova por segundos, não por minutos"): a fita tem
     ~1316 px; com 24 h (1440 min) 1 px valia 65,7 s — a agulha só podia andar de minuto em minuto. Com
     20 min, 1 px ≈ 0,9 s: a agulha anda (e o relógio conta) de segundo em segundo. `agoraMin` é o minuto
     do relógio quando o dia escolhido é hoje — a fita não abre vazio à direita dele. */
  janela: 20, cursor: null, selecao: null, arrastando: null, janelaIni: null, agoraMin: null,
  blocosDoDia: [], intervalo: null,
  /* a JANELA VIGENTE da fita (o que o `desenharLinhaDoDia()` desenhou de fato): a AGULHA usa para mover
     o cursor sem redesenhar o dia inteiro a cada `timeupdate` do <video> */
  fitaIni: 0, fitaJanela: 1440
  };
const $ = (id) => document.getElementById(id);
const limpar = (el) => { while (el.firstChild) el.removeChild(el.firstChild); };
const esc = (s) => String(s === null || s === undefined ? '' : s);
const dois = (n) => String(n).padStart(2, '0');
/* O NOME DA CÂMERA NA TELA. O `S.cameras` é a lista da EMBARCAÇÃO (o admin cadastrou ali); o id que vem
   do HD pode ser o id CRU do dispositivo que o PC de captura achou (`cam-device-xyz`) — nesse caso o nome
   está no catálogo do bordo. Sem este recuo o cliente via o id cru na lista (defeito medido na VPS do dono,
   02/12/2026: "onde estão esses componentes?"). */
const NOMES_DE_TIPO = { radar: 'Radar de óleo', flir: 'FLIR (térmica)' };
const rotuloDe = (id) => {
  const achou = (S.cameras || []).find((c) => c.id === id);
  if (achou && achou.rotulo) return achou.rotulo;
  const cat = ((S.hd || {}).catalogos || []).find((c) => c.camera_id === id);
  const r = (cat && cat.resumo) || {};
  const nome = r.camera_rotulo || NOMES_DE_TIPO[r.camera] || '';
  return nome ? String(nome) : id;
};

async function api(rota, opcoes) {
  const r = await fetch(rota, Object.assign({ credentials: 'same-origin', headers: { 'Content-Type': 'application/json' } }, opcoes));
  const texto = await r.text();
  let corpo = null;
  try { corpo = texto ? JSON.parse(texto) : null; } catch (e) { corpo = { bruto: texto }; }
  return { ok: r.ok, status: r.status, corpo };
}

/* ---------------------------------------------------------------- entrada */
async function entrar(ev) {
  ev.preventDefault();
  const d = await api('/api/entrar', { method: 'POST', body: JSON.stringify({ email: $('email').value, senha: $('senha').value }) });
  if (!d.ok) { const e = $('entrada-erro'); e.textContent = (d.corpo && d.corpo.erro) || 'não foi possível entrar'; e.classList.remove('oculto'); return; }
  await abrir();
}

async function abrir() {
  const eu = await api('/api/eu');
  if (!eu.corpo || !eu.corpo.autenticado) return;
  S.usuario = eu.corpo;
  S.papel = eu.corpo.papel;
  // ligar/desligar a CAMERA so faz sentido onde a camera esta plugada: a propria maquina de
  // captura (local) ou a operacao. O cliente remoto nunca ve esses botoes.
  S.podeCamera = !!((eu.corpo.local || eu.corpo.papel !== 'cliente')
                    && !['cliente', 'observador'].includes(eu.corpo.papel));
  $('entrada').classList.add('oculto'); $('sistema').classList.remove('oculto');
  $('conta-email').textContent = eu.corpo.email;
  /* O TIPO DO CLIENTE NA TELA (dono, 25/11/2026: "que tipo de cliente é esse? só acessa uma
     embarcação, várias embarcações, todas de uma empresa, todas de todas as empresas?"). O servidor
     manda o escopo em `/api/eu` e o chip diz por extenso. */
  const TIPOS_DE_CLIENTE = {
    uma_embarcacao_da_empresa: 'Cliente · 1 embarcação',
    algumas_embarcacoes_da_empresa: 'Cliente · algumas embarcações da empresa',
    todas_as_embarcacoes_da_empresa: 'Cliente · todas as embarcações da empresa',
    todas_as_empresas: 'Observador (Petrobras/IBAMA) · todas as empresas',
  };
  S.escopo = eu.corpo.escopo || '';
  /* "LIGAR TODAS" e' do CLIENTE (rodada 043): o observador (tipo 4) e' de LEITURA — o servidor devolve
     403 em `/iniciar` (`tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py`) — e a operacao
     nao tem a carteira de uma empresa (o escopo dela e' TUDO, e "ligar todas" viraria a frota inteira). */
  /* RODADA 053 (dono, 10/12/2026: "na area do observador e' onde e' mais importante poder ligar todas as
     transmissoes ao mesmo tempo"): o OBSERVADOR tambem tem os dois botoes. O que ele alcanca e' o radar de
     oleo e a camera FLIR — o limite e' de TIPO, e quem o garante e' o SERVIDOR (`pode_o_observador_ver`). */
  for (const id of ['btn-ligar-todas', 'btn-desligar-todas']) {
    const el = $(id); if (el) el.classList.toggle('oculto', !['cliente', 'observador'].includes(eu.corpo.papel));
  }
  $('conta-papel').textContent = TIPOS_DE_CLIENTE[S.escopo]
    || (eu.corpo.papel === 'cliente' ? 'Cliente' : 'Operação LECSOR');
  if (eu.corpo.papel === 'observador') return abrirObservador();
  $('iniciais').textContent = eu.corpo.nome.split(/\s+/).filter((p) => p.length > 2).slice(0, 2).map((p) => p[0]).join('').toUpperCase() || 'LC';
  const em = await api('/api/embarcacoes');
  S.embarcacoes = (em.corpo && em.corpo.embarcacoes) || [];
  S.embarcacoesSel = new Set(S.embarcacoes.map((e) => e.id));   /* A3: abre com TODAS marcadas */
  if (S.embarcacoes.length) S.embarcacaoId = S.embarcacoes[0].id;
  desenharSeletorDeEmbarcacoes();
  await atualizar();
  /* O LOGIN TERMINA COM A TELA DESENHADA (rodada 054). O `atualizar()` so' chama o `desenharTela()`
     nas telas de tabela (o `else` de la') — no RADAR AO VIVO ele nunca era chamado, e a visibilidade do
     seletor de embarcacao (que agora e' decidida la') ficava a cargo de uma troca de tela que podia nao
     acontecer: o seletor nascia escondido para o cliente de 2+ embarcacoes. */
  desenharTela();
  /* A RECARGA NAO E' SAIDA (dono, 25/11/2026): o `pagehide` da pagina que sai avisou o lado terra e o
     pedido ficou PENDENTE por alguns segundos — esta pagina, que acabou de voltar, cancela no primeiro
     "estou aqui". Sem isto, recarregar (F5) interrompia a transmissao. */
  baterPonto();
  if (!S.timer) S.timer = setInterval(atualizar, 5000);
  // RELOGIO DE 1 s DA CONTAGEM (dono, 24/11/2026): o contador da transmissao anda a cada segundo na
  // propria tela, sem depender do ciclo de 5 s do servidor — o cliente ve o tempo correndo de fato.
  if (!S.tick) S.tick = setInterval(tickDaContagem, 1000);
}

/* Observador (tipo 4 — Petrobras, plano de 19/11/2026, Fase 4): o radar de oleo de todas as
   embarcacoes, de todas as empresas, e nada mais. Sem cadastro, sem transmissao, sem analytics —
   o servidor ja' devolve so' radar para este papel; aqui a tela apenas esconde o que nao existe. */
async function abrirObservador() {
  for (const b of document.querySelectorAll('.lateral .item')) {
    if (!['visualizar', 'gravacoes'].includes(b.dataset.tela)) b.classList.add('oculto');
  }
  for (const g of document.querySelectorAll('.lateral .grupo')) g.classList.add('oculto');
  /* O observador (tipo 4) NAO tem grade: a tela dele e' o radar ao vivo, entao o botao de grade sai
     (rodada 044 — antes eram os quatro botoes de layout escondidos + o "Automatico" renomeado). */
  const bGrade = $('btn-grade'); if (bGrade) bGrade.classList.add('oculto');
  /* RODADA 053: os dois botoes FICAM (o pedido do dono, 10/12/2026) — e o que ele alcanca e' o radar de oleo
     e a camera FLIR das embarcacoes marcadas; o servidor recusa qualquer outra camera. */
  for (const id of ['btn-ligar-todas', 'btn-desligar-todas']) { const x = $(id); if (x) x.classList.remove('oculto'); }
  const bL = $('btn-ligar-todas');
  if (bL) bL.title = 'Ligar o radar de óleo e a câmera FLIR das embarcações marcadas';
  const bD = $('btn-desligar-todas');
  if (bD) bD.title = 'Desligar as transmissões do radar de óleo e da FLIR que são suas';
  /* O QUE ELE ENXERGA, DITO NA TELA (dono, 10/12/2026: "só precisa deixar claro que o observador só enxerga
     as imagens do radar de óleo e câmera flir"). O chip da conta e o subtítulo dizem isso — o subtítulo se
     repinta em `desenharTela()`, que consulta esta mesma marca. */
  const chip = $('conta-papel');
  if (chip) chip.textContent = 'Observador (Petrobras/IBAMA) · radar de óleo e FLIR de todas as empresas';
  const itVis = document.querySelector('.lateral .item[data-tela="visualizar"]');
  if (itVis) itVis.innerHTML = '<span class="ic">🛰</span>Radar ao vivo';
  const em = await api('/api/embarcacoes');
  S.embarcacoes = (em.corpo && em.corpo.embarcacoes) || [];
  /* O observador (tipo 4) recebe TODAS as embarcações (de todas as empresas) e agora abre com TODAS
     marcadas (rodada 045): o radar de todo mundo no mesmo lugar, que é o que ele veio ver. Antes a
     tela abria numa embarcação só (a primeira com radar) e o resto ficava atrás do seletor. */
  S.embarcacoesSel = new Set(S.embarcacoes.map((e) => e.id));
  S.embarcacaoId = (S.embarcacoes[0] || {}).id || null;
  /* RODADA 054: ele abre vendo TODAS (o comportamento de sempre) e escolhe a embarcação da linha do
     tempo na ÁRVORE do menu — o `''` é "todas". */
  S.embarcacaoDoHd = '';
  S.empresasAbertas = new Set();   /* a árvore abre FECHADA: só os links das empresas */
  desenharSeletorDeEmbarcacoes();
  /* Abre no RADAR AO VIVO: e' nele que o seletor de embarcacao (todo o grupo, de todas as empresas)
     fica a mao. O HD do radar e' a outra aba, e la' a tabela ja' diz de qual embarcacao e' cada
     trecho — nao precisa de seletor. */
  await trocarTela('visualizar');
  await atualizar();
  if (!S.timer) S.timer = setInterval(atualizar, 5000);
  // RELOGIO DE 1 s DA CONTAGEM (dono, 24/11/2026): o contador da transmissao anda a cada segundo na
  // propria tela, sem depender do ciclo de 5 s do servidor — o cliente ve o tempo correndo de fato.
  if (!S.tick) S.tick = setInterval(tickDaContagem, 1000);
}

async function atualizar() {
  if (!(S.embarcacoes || []).length) return;
  /* A CONSULTA VAI COM O QUE ESTÁ MARCADO (rodada 045): `null` = nenhuma marcada (a tela fica vazia,
     para o cliente ver que foi ele quem desmarcou tudo); `''` = todas (o servidor devolve o escopo
     inteiro, sem parâmetro — o de sempre); `a,b,c` = o subconjunto marcado. */
  const emb = embarcacoesDaConsulta();
  if (emb === null) {
    S.cameras = []; S.selecionadas = new Set(); S.pagina = 1;
    if (S.tela === 'visualizar') { desenharVisualizar(); atualizarRodape(); }
    return;
  }
  const d = await api('/api/cameras' + (emb ? '?embarcacao=' + encodeURIComponent(emb) : ''));
  const novas = (d.corpo && d.corpo.cameras) || [];
  /* Compara o que a tela usa de verdade (id, estado, motivo, resolução). Sem isto, um bitrate
     novo ou uma câmera mudar de lugar na lista derrubava e remontava todas as janelas de vídeo. */
  const chaveCam = (c) => c.id + '|' + (c.no_ar ? 1 : 0) + '|' + (c.motivo || '') + '|' + ((c.encoder || {}).resolucao || '');
  const mudouLista = novas.map(chaveCam).sort().join('#') !== S.cameras.map(chaveCam).sort().join('#');
  S.cameras = novas;
  if (S.selecionadas.size === 0) S.cameras.forEach((c) => S.selecionadas.add(c.id));
  for (const id of Array.from(S.selecionadas)) if (!S.cameras.some((c) => c.id === id)) S.selecionadas.delete(id);
  /* O ACESSO AO GRAVADO A BORDO NÃO SE ESCONDE (plano único, 25/11/2026): o item fica SEMPRE no menu;
     quem explica a ausência de blocos é a própria tela. Na 0.24.0 o item virou "Gravações" (dono,
     26/11/2026) e quem diz "Radar de óleo (HD)" é o TÍTULO DO BLOCO dentro da página — o nome antigo
     não se perde e o menu para de mudar de rótulo conforme a embarcação. */
  const an = await api('/api/analises');
  if (an.ok && an.corpo) {
    S.analises = an.corpo;
    S.agentesPorCamera = {};
    for (const ag of (an.corpo.agentes || [])) S.agentesPorCamera[ag.camera_id] = ag;
  }
  if (S.tela === 'alertas') await dadosExtras();
  // a GRADE tambem precisa das transmissoes abertas: e' nela que o cliente inicia/para a transmissao,
  // ve a contagem e o "Reconectar" (dono, 24/11/2026 — os controles sairam da tela "Transmitir").
  if (S.tela === 'gravacoes' || S.tela === 'visualizar') await carregarTransmissao();
  /* a página "Gravações" mostra as DUAS origens: o HD do bordo e o que já chegou em terra (0.24.0) */
  if (S.tela === 'gravacoes') await carregarHd();
  if (S.tela === 'visualizar') {
    if (mudouLista || !$('palco').dataset.montado) desenharVisualizar();
    else { pintarEstados(); S.cameras.forEach((c) => desenharCaixas(c.id)); }
    // O aviso da gravacao pronta tem que aparecer nos DOIS caminhos: o caminho leve nao redesenha a
    // GRADE, e a gravacao pode ficar pronta enquanto o cliente so' olha a tela (prova J5).
    pintarAvisoDeGravacao();
  }
  else {
    /* Nas telas de tabela a tela é atualizada no lugar (tabelaEmPalco só troca a célula que mudou),
       então repintar a cada 5 s não apaga mais nada; a marca evita trabalho quando nada mudou. */
    // Na tela de TEMPO a unica coisa que muda por fora e' o valor gravado: redesenhar a cada 5 s
    // recriava o <select> e apagava a escolha do cliente (mandava o valor antigo ao gravar — o
    // defeito que a prova de tela pegou). Aqui so' redesenha quando o valor GRAVADO muda.
    const marca = (S.tela === 'configuracao')
      ? 'config|' + S.transmissao.tempo_maximo_s
      : assinaturaTelas();
    if (marca !== marcaTela) { marcaTela = marca; desenharTela(); }
  }
  atualizarRodape();
}

/* Impressão digital do que a tela mostra. Campos que mudam sozinhos (relógio do resumo, idade da
   detecção) ficam fora: sozinhos não justificam repintar a tela. */
let marcaTela = '';
function assinaturaTelas() {
  try {
    return JSON.stringify([S.tela, S.cameras, S.eventos, S.contagens, S.relatorios, S.analises, S.transmissao, S.hd],
      (k, v) => ((k === 'gerado_em' || k === 'caixas_idade' || k === 'agora' || k === 'atualizado_em') ? undefined : v));
  } catch (e) { return 'erro:' + Math.random(); }
}

async function dadosExtras() {
  const ev = await api('/api/eventos');
  S.eventos = (ev.corpo && ev.corpo.eventos) || [];
  const rs = await api('/api/resumo');
  S.contagens = (rs.corpo && rs.corpo.contagens) || [];
  S.relatorios = rs.corpo;
}

/* ---------------------------------------------------------------- visualizar */
function porPagina() {
  if (S.auto) return S.cameras.length <= 4 ? 2 : S.cameras.length <= 9 ? 3 : 4;
  return S.layout;
}
function paginas() { return Math.max(1, Math.ceil(S.selecionadas.size / (porPagina() * porPagina()))); }
function camerasDaPagina() {
  const n = porPagina();
  const lista = S.cameras.filter((c) => S.selecionadas.has(c.id));
  const inicio = (S.pagina - 1) * n * n;
  return lista.slice(inicio, inicio + n * n);
}

/* ------------------------------------------------- a imagem INTEIRA na grade (dono, 24/11/2026)
   "não cortar ... preciso das imagens inteiras". Com o card abaixo e a célula esticada, o `cover`
   cortava a imagem (a área nunca tinha a proporção da câmera). Aqui a área da imagem recebe a
   proporção REAL do vídeo (`videoWidth/videoHeight`) e a grade é dimensionada por ela: a imagem
   entra inteira, sem corte e sem faixa preta; a sobra da tela vira margem do painel. */
const LACO_DA_GRADE = 5;

/* A PROPORCAO VEM DO FLUXO DECLARADO (dono, 25/11/2026: "quando as transmissões estão pausadas, a tela
   diminui"). O `<video>` de uma camera PARADA entrega um tamanho que nao e' o do fluxo (zero, um quadro
   de "sem sinal" quadrado). A grade usa UMA proporcao para todas as celulas — entao a camera parada
   encolhia a grade inteira, e as imagens junto. A resolucao do encoder (que o lado terra ja' conhece)
   e' a verdade: ela entra primeiro e o metadado do video so' CORRIGE se for um tamanho plausivel. */
const ALTURA_MINIMA_DO_VIDEO = 90;

function proporcaoDeclarada(c) {
  const m = /^(\d{2,5})\s*[xX*]\s*(\d{2,5})$/.exec(String((c.encoder && c.encoder.resolucao) || '').trim());
  if (!m) return 0;
  const l = Number(m[1]), a = Number(m[2]);
  const r = l / a;
  return (l > 0 && a > 0 && r >= 0.2 && r <= 5) ? r : 0;
}

function proporcaoDaImagem(img, v, c) {
  /* A proporcao REAL da camera e' guardada para ESCOLHER a grade (quantas colunas dao a MAIOR imagem)
     e para o `<video>` se ajustar sozinho com `object-fit:contain`. A area da imagem NAO e' mais
     TRAVADA na proporcao do video (dono, 24/11/2026: "as imagens continuam ocupando metade do espaco
     possivel na tela"): quem manda no tamanho agora e' o espaco da grade — a celula preenche a area e
     a imagem entra inteira, do maior tamanho que cabe. */
  const aplicar = () => {
    if (!v.videoWidth || !v.videoHeight) return;
    /* camera PARADA/caindo entrega um quadro de "sem sinal" (1x1, 16x16, 320x180 de barras): tamanho que
       NAO e' o do fluxo. Abaixo do minimo, vale a proporcao DECLARADA (a resolucao do encoder) — e a
       grade nao encolhe por causa de uma camera fora do ar. */
    if (v.videoHeight < ALTURA_MINIMA_DO_VIDEO) return;
    const r = v.videoWidth / v.videoHeight;
    const mudou = S.proporcao[c.id] !== r;
    S.proporcao[c.id] = r;
    /* so' redimensiona a grade quando a proporcao MUDOU — nada de repintar por repintar */
    if (mudou) ajustarGrade();
  };
  v.addEventListener('loadedmetadata', aplicar);
  v.addEventListener('resize', aplicar);
  aplicar();
}

/* A proporção da grade é a MEDIANA das conhecidas (era a MENOR até a 0.17.0). Com uma câmera de forma
   diferente — uma de retrato, ou o quadro quadrado de uma câmera parada —, a MENOR encolhia TODAS as
   células e, junto, a imagem de todas as outras (dono, 25/11/2026: "quando as transmissões estão
   pausadas, a tela diminui"). A mediana deixa a maioria mandar; quem está fora da forma entra na célula
   com sobra (barras), sem encolher ninguém. */
function proporcaoDaGrade(grade) {
  const vistas = Array.from(grade.querySelectorAll('.janela'))
    .map((j) => S.proporcao[j.dataset.cam])
    .filter((r) => r > 0)
    .sort((a, b) => a - b);
  if (!vistas.length) return 16 / 9;
  const meio = Math.floor(vistas.length / 2);
  return vistas.length % 2 ? vistas[meio] : (vistas[meio - 1] + vistas[meio]) / 2;
}

/* A CELULA TEM A FORMA DO VIDEO E A GRADE CENTRALIZA O PAINEL (dono, 24/11/2026: "deve haver outra
   forma de exibir as imagens sem ficar com essas faixas laterais pretas, sem cortar as imagens e sem
   deixar os videos pequenos na tela"). O que a grade faz: escolhe QUANTAS COLUNAS dao a MAIOR imagem
   (medindo a area que cada hipotese entrega) e, em vez de esticar a celula ate' a borda do palco (o que
   virava tarja preta DENTRO da celula — medido: 176 px de cada lado no print de 1908x841), dimensiona a
   trilha em px na PROPORCAO DO FLUXO e centra o painel: a sobra do palco vira margem simetrica, nao
   faixa em volta de cada imagem. O card nao entra mais na conta — ele flutua SOBRE a imagem. */
function ajustarGrade() {
  for (const grade of document.querySelectorAll('.grade-vms')) {
    const janelas = grade.querySelectorAll('.janela');
    const alvo = grade.parentElement;
    if (!janelas.length || !alvo) continue;
    const est = getComputedStyle(alvo);
    const aw = alvo.clientWidth - (parseFloat(est.paddingLeft) || 0) - (parseFloat(est.paddingRight) || 0);
    let ah = alvo.clientHeight - (parseFloat(est.paddingTop) || 0) - (parseFloat(est.paddingBottom) || 0);
    /* o que divide a altura com a grade (o topo do destaque, a tarja de vazio) sai da conta */
    for (const irmao of alvo.children) if (irmao !== grade && irmao.offsetHeight) ah -= irmao.offsetHeight;
    const r = proporcaoDaGrade(grade);
    const n = janelas.length;
    /* QUANTAS COLUNAS DAO' A MAIOR IMAGEM (dono, 24/11/2026: "as telas ainda estao pequenas ... utilizem
       o maior espaco possivel"). Em "Automatico" a grade TESTA de 1 a 4 colunas e fica com a que der a
       maior imagem que cabe na tela. O modo manual (2x2 / 3x3 / 4x4) continua mandando sozinho. */
    const manuais = S.auto ? 0 : (Number(grade.dataset.cols) || 0);
    const hipoteses = manuais ? [manuais] : [1, 2, 3, 4].filter((k) => k <= n);
    let melhor = null;
    for (const cols of hipoteses) {
      const linhas = Math.max(1, Math.ceil(n / cols));
      const celW = (aw - (cols - 1) * LACO_DA_GRADE) / cols;
      const celH = (ah - (linhas - 1) * LACO_DA_GRADE) / linhas;
      /* a CELULA tem a proporcao do video: a maior caixa que CABE na vaga (a largura manda ou a altura
         manda). A area e' o que se compara entre as hipoteses. */
      const larg = Math.min(celW, celH * r);
      const alt = larg / r;
      if (!(larg > 40) || !(alt > 20)) continue;  // sem espaço: não mexe (a janela é pequena demais)
      const area = larg * alt;
      if (!melhor || area > melhor.area) {
        melhor = { cols: cols, linhas: linhas, area: area, l: larg, a: alt };
      }
    }
    if (!melhor) continue;
    /* trilhas em px NA PROPORCAO DO FLUXO + painel CENTRADO (a sobra fica no palco, entre o painel e a
       borda — nunca entre a imagem e a borda da celula).
       ARREDONDAR PARA INTEIRO TRAZ A FAIXA DE VOLTA: medido (janela de 1908x841), 646x363 de trilha
       deixa a caixa da imagem 2,2 px mais larga que a imagem desenhada — 2,1 px de faixa de cada lado,
       que foi reprovado na propria prova. Com a casa decimal a caixa fica exatamente na proporcao do
       fluxo e a sobra vira fracao de pixel (a 1 px de borda de cada lado entra nessa conta). */
    const l = Math.round(melhor.l * 100) / 100, a = Math.round(melhor.a * 100) / 100;
    grade.style.setProperty('--razao', String(r));
    grade.style.gridTemplateColumns = 'repeat(' + melhor.cols + ', ' + l + 'px)';
    grade.style.gridTemplateRows = 'repeat(' + melhor.linhas + ', ' + a + 'px)';
    grade.style.justifyContent = 'center';
    grade.style.alignContent = 'center';
    grade.dataset.escolhidas = String(melhor.cols);
    grade.dataset.imagem = Math.round(melhor.l) + 'x' + Math.round(melhor.a);
  }
}

function desenharVisualizar() {
  const palco = $('palco');
  const n = porPagina();
  const lista = camerasDaPagina();
  const ids = lista.map((c) => c.id);
  /* APROVEITA A JANELA QUE JA' ESTA' NA TELA (dono, 24/11/2026: "elas ficam mudando o tamanho").
     Antes, `limpar(palco)` jogava fora o <video> e a area da imagem a cada 5 s; o elemento novo
     voltava ao 16/9 do CSS e a imagem encolhia. Agora so' sai quem saiu da lista — quem fica e' o
     MESMO elemento, com o mesmo <video> ligado. */
  const jaPostas = new Map();
  for (const antigo of Array.from(palco.querySelectorAll('.janela'))) {
    const id = antigo.dataset.cam;
    if (!ids.includes(id)) { window.Video.parar(id); antigo.remove(); continue; }
    jaPostas.set(id, antigo);
    antigo.remove();
  }
  limpar(palco);
  palco.dataset.montado = '1';
  const grade = document.createElement('div');
  grade.className = 'grade-vms ' + (n === 1 ? 'g1' : n === 2 ? 'g2' : n === 3 ? 'g3' : 'g4');
  grade.dataset.cols = String(n);
  /* LINHAS REAIS: com 2 cameras em 2 colunas a imagem usa a altura inteira — antes o calculo dividia
     por `n` linhas mesmo com uma so' ocupada, e a imagem saia pequena. */
  grade.dataset.linhas = String(Math.max(1, Math.ceil(lista.length / n)));
  palco.appendChild(grade);
  const vazio = document.createElement('div');
  vazio.className = 'vazio oculto';
  palco.appendChild(vazio);
  if (!lista.length) {
    vazio.classList.remove('oculto');
    vazio.textContent = S.cameras.length
      ? 'Nenhuma câmera selecionada — use "Limpar seleção" para voltar a todas.'
      : 'Esta embarcação ainda não tem câmera publicando.';
    montarPaginacao(); return;
  }
  for (const c of lista) {
    const pronta = jaPostas.get(c.id);
    if (pronta) {
      /* a janela e' a MESMA (nao recria <video>, nao perde a proporcao, nao pisca): so' volta para a
         grade e o quadro de controle e' repintado com o estado fresco. */
      grade.appendChild(pronta);
      const ctr = pronta.querySelector('.controle-transmissao');
      if (ctr) atualizarControle(c, ctr);
      desenharCaixas(c.id);
      continue;
    }
    const jan = document.createElement('div');
    jan.className = 'janela' + (S.selecionadas.has(c.id) ? ' selecionada' : '');
    jan.dataset.cam = c.id;
    jan.dataset.noAr = c.no_ar ? '1' : '0';
    /* a proporcao DECLARADA entra antes de qualquer imagem: a grade tem tamanho ESTAVEL mesmo com a
       camera parada (o metadado do video so' corrige, e so' se for um tamanho plausivel). */
    if (!S.proporcao[c.id]) { const declarada = proporcaoDeclarada(c); if (declarada) S.proporcao[c.id] = declarada; }
    const v = document.createElement('video');
    v.id = 'v-' + c.id; v.muted = true; v.autoplay = true; v.playsInline = true;
    v.onclick = () => selecionar(c.id);
    // o duplo clique abre a JANELA em tela cheia (o card e o aviso vão junto — ver alternarTelaCheia)
    v.ondblclick = (ev) => { ev.stopPropagation(); alternarTelaCheia(jan); };
    const marca = document.createElement('span'); marca.className = 'marca-dagua'; marca.dataset.relogio = '1';
    const rot = document.createElement('span'); rot.className = 'rotulo-cam';
    const ponto = document.createElement('span'); ponto.className = 'ponto' + (c.no_ar ? '' : ' ruim');
    const nome = document.createElement('span');
    // o rotulo carrega so o essencial; o motivo completo aparece no aviso dentro da janela
    /* O CARD DIZ DE QUAL EMBARCAÇÃO É A CÂMERA (dono, 25/11/2026: "e essa, qual a embarcação?"): com o
       observador (tipo 4) saltando entre embarcações de empresas diferentes, o nome da câmera sozinho
       não diz onde ela está. A ordem é câmera · embarcação · resolução. */
    const embDaCamera = nomeDaEmbarcacaoDaCamera(c);
    nome.dataset.base = c.rotulo + (embDaCamera ? ' · ' + embDaCamera : '')
      + (c.encoder && c.encoder.resolucao ? ' · ' + c.encoder.resolucao : '');
    nome.textContent = nome.dataset.base + (c.no_ar ? '' : ' · fora do ar');
    rot.appendChild(ponto); rot.appendChild(nome);
    const caixas = document.createElement('div'); caixas.className = 'caixas'; caixas.id = 'caixas-' + c.id;
    /* CARD ABAIXO DA IMAGEM (dono, 24/11/2026): nome/estado e TODOS os botoes moram aqui, nao mais por
       cima do video. A imagem fica limpa; sobre ela so' a marca d'agua e as caixas da IA. */
    const card = document.createElement('div'); card.className = 'card-cam';
    /* a imagem e seus avisos (marca d'agua, caixas da IA, tarja de "fora do ar") vivem na area da
       imagem; o card fica FORA dela, abaixo. */
    const img = document.createElement('div'); img.className = 'img-cam';
    img.appendChild(v);
    proporcaoDaImagem(img, v, c);   // a área da imagem recebe a proporção REAL da câmera
    if (S.podeCamera) {
      // botao de energia da camera: desligar solta o dispositivo de captura (a camera "desliga"),
      // ligar reabre com o ultimo ajuste. Sem precisar desconectar nada fisicamente.
      const ctrl = document.createElement('span');
      ctrl.className = 'controle-cam';
      const b = document.createElement('button');
      b.className = 'botao-cam';
      b.textContent = c.no_ar ? 'Desligar' : 'Ligar';
      b.title = c.no_ar ? 'Desliga a câmera (solta o dispositivo de captura)'
                        : 'Liga a câmera de novo com o último ajuste';
      b.onclick = (ev) => { ev.stopPropagation(); energia(c.id, !c.no_ar); };
      ctrl.appendChild(b);
      card.appendChild(ctrl);
    }
    // aviso no lugar da tela preta: sem isso o operador nao sabe se a camera caiu, foi desligada
    // ou falhou. Fica sempre no DOM e o pintarEstados() atualiza o texto a cada 5 s.
    const aviso = document.createElement('div'); aviso.className = 'aviso-cam';
    aviso.style.cssText = 'position:absolute;left:8%;right:8%;top:34%;text-align:center;padding:0 6px;' +
      'color:#ffb4b4;font-size:12px;line-height:1.3;pointer-events:none;text-shadow:0 1px 2px #000;' +
      'max-height:3.9em;overflow:hidden';
    img.appendChild(aviso);
    pintarAviso(c, jan);
    // ---- Baixar 1 minuto: baixa 60 s do vídeo COMO ELE CHEGA no lado terra (o servidor grava em
    // -c copy, sem reencodar) para conferir o TAMANHO do arquivo. O comparativo de Mbps (declarado
    // x medido) saiu daqui a pedido do dono (16/11/2026): "vamos fazer um teste cego" — o tamanho
    // do arquivo se compara à mão com o Mbps que o admin/captura exibe.
    const ctrlT = document.createElement('span');
    ctrlT.className = 'controle-trecho';
    const bT = document.createElement('button');
    bT.className = 'botao-trecho';
    _icone(bT, '⤓', 'Baixar 1 minuto — 60 s do vídeo como ele chega no lado terra, sem reencodar');
    bT.onclick = (ev) => { ev.stopPropagation(); baixarTrecho(c, bT); };
    ctrlT.appendChild(bT);
    // ver ESTA câmera em destaque (1 clique) — o duplo clique na janela faz o mesmo
    const bD = document.createElement('button');
    bD.className = 'botao-trecho';
    _icone(bD, '⤢', 'Ver esta câmera em destaque (tela cheia)');
    bD.onclick = (ev) => { ev.stopPropagation(); abrirDestaque([c.id]); };
    ctrlT.appendChild(bD);
    jan.ondblclick = (ev) => { ev.stopPropagation(); abrirDestaque([c.id]); };
    card.appendChild(ctrlT);
    /* TRANSMISSAO NO PROPRIO QUADRO (dono, 24/11/2026): o cliente inicia/para a transmissao AQUI,
       ve a contagem regressiva, recebe o aviso do ultimo minuto ("quer continuar conectado?"), tem o
       botao de gravar e o "Reconectar" quando a sessao cai. Antes isso so' existia na tela
       "Transmitir" — que o dono nao usava; agora vale na tela em que ele esta'. */
    const ctrlS = document.createElement('span');
    ctrlS.className = 'controle-transmissao';
    ctrlS.dataset.st = c.id;
    card.appendChild(ctrlS);
    montarControle(c, ctrlS, jan, img);
    const linhaT = document.createElement('div'); linhaT.className = 'trecho-linha'; linhaT.style.display = 'none';
    img.appendChild(linhaT);
    card.appendChild(rot);
    img.appendChild(marca); img.appendChild(caixas);
    jan.appendChild(img); jan.appendChild(card);
    grade.appendChild(jan);
    window.Video.ligar(c.id, c.id, v);
    desenharCaixas(c.id);
  }
  montarPaginacao();
  /* O AVISO DA GRAVACAO PRONTA mora na GRADE (plano único, 25/11/2026): ele era chamado so' pela tela
     "Transmitir", que saiu do cliente — sem isto o cliente gravava e NUNCA era avisado de que o
     arquivo estava pronto para baixar (a suite J5 mede exatamente isso). O poll da tela repinta o
     aviso a cada batida; aqui ele entra no desenho completo. */
  pintarAvisoDeGravacao();
  pintarEstados();
  ajustarGrade();   // a grade é dimensionada depois de montada (imagem inteira, sem corte)
}

function selecionar(id) {
  if (S.selecionadas.has(id) && S.selecionadas.size > 1) S.selecionadas.delete(id); else S.selecionadas.add(id);
  S.pagina = 1;
  desenharVisualizar(); atualizarRodape();
}

/* Liga/desliga a CAMERA pela tela: desligar solta o dispositivo de captura (ninguem precisa
   desconectar nada fisicamente); ligar reabre a camera com o ultimo ajuste dela. */
async function energia(cameraId, ligar) {
  const d = await api(ligar ? '/api/cameras/ligar' : '/api/cameras/desligar',
                      { method: 'POST', body: JSON.stringify({ camera_id: cameraId }) });
  if (!d.ok) { alert((d.corpo && d.corpo.erro) || 'não foi possível ligar/desligar a câmera'); return; }
  await atualizar();
}

/* ------------------------------------------------------------------ Baixar 1 minuto (teste cego)
   Baixa 60 s do vídeo COMO ELE CHEGA no lado terra e mostra só o que é do ARQUIVO: nome, MB e
   duração. O Mbps do arquivo (MB x 8 / segundos) se compara à mão com o que o admin/captura exibe —
   nenhum comparativo, veredito ou compressão aparece aqui (dono, 16/11/2026). A gravação é feita
   pelo servidor em -c copy (bits que chegaram, sem reencodar) e a tela mostra os MB subindo. */
function janelaDa(cameraId) {
  return document.querySelector('.janela[data-cam="' + String(cameraId).replace(/"/g, '\\"') + '"]');
}

/* ------------------------------------------------------------------ destaque (1 a 4 câmeras)
   Ver uma câmera em tela cheia, ou 2 a 4 em destaque, sem mexer na grade do palco. Cada janela do
   destaque abre a SUA propria sessão (`destaque-<id>`), então o mesmo fluxo pode estar na grade e no
   destaque ao mesmo tempo. Nada aqui muda banda, resolução ou o que o servidor envia — isso é a
   seleção de qualidade por câmera, que é da operação. */
function cameraPorId(id) { return S.cameras.find((c) => c.id === id) || null; }

/* TELA CHEIA NA JANELA, NUNCA NO `<video>` (dono, 25/11/2026). Na tela do próprio `<video>` o navegador
   renderiza SÓ ele: o card (com a contagem e o botão "Continuar conectado") e o aviso do último minuto
   são IRMÃOS dele e desaparecem — era por isso que a sessão morria sem o cliente ter onde clicar. Na
   janela, tudo entra junto; e o `Esc` continua saindo (é o navegador). */
function alternarTelaCheia(alvo) {
  if (document.fullscreenElement) document.exitFullscreen();
  else if (alvo && alvo.requestFullscreen) alvo.requestFullscreen();
}

function abrirDestaque(ids) {
  const lista = (ids || []).map(cameraPorId).filter(Boolean).slice(0, 4);
  if (!lista.length) { alert('selecione de 1 a 4 câmeras para destacar'); return; }
  fecharDestaque(true);
  const caixa = document.createElement('div');
  caixa.className = 'destaque'; caixa.id = 'destaque';
  const topo = document.createElement('div'); topo.className = 'destaque-topo';
  const titulo = document.createElement('span'); titulo.className = 'destaque-titulo';
  titulo.textContent = lista.length === 1
    ? 'Em destaque: ' + lista[0].rotulo
    : lista.length + ' câmeras em destaque: ' + lista.map((c) => c.rotulo).join(' · ');
  topo.appendChild(titulo);
  const bCheia = document.createElement('button'); bCheia.className = 'pil'; bCheia.textContent = 'Tela cheia do destaque';
  bCheia.onclick = () => alternarTelaCheia(caixa);
  const bVoltar = document.createElement('button'); bVoltar.className = 'pil'; bVoltar.textContent = 'Voltar à grade';
  bVoltar.onclick = () => fecharDestaque();
  topo.appendChild(bCheia); topo.appendChild(bVoltar);
  caixa.appendChild(topo);
  const grade = document.createElement('div');
  grade.className = 'grade-vms g' + (lista.length === 1 ? '1' : lista.length === 2 ? '2' : lista.length === 3 ? '3' : '4');
  grade.dataset.cols = String(lista.length === 1 ? 1 : lista.length === 2 ? 2 : lista.length === 3 ? 3 : 4);
  grade.dataset.linhas = String(Math.max(1, Math.ceil(lista.length / Number(grade.dataset.cols))));
  caixa.appendChild(grade);
  for (const c of lista) {
    const jan = document.createElement('div');
    jan.className = 'janela'; jan.dataset.camDestaque = c.id; jan.dataset.cam = c.id;
    if (!S.proporcao[c.id]) { const declarada = proporcaoDeclarada(c); if (declarada) S.proporcao[c.id] = declarada; }
    const v = document.createElement('video');
    v.id = 'vdestaque-' + c.id; v.muted = true; v.autoplay = true; v.playsInline = true;
    const img = document.createElement('div'); img.className = 'img-cam'; img.appendChild(v);
    proporcaoDaImagem(img, v, c);   // a área da imagem recebe a proporção REAL da câmera
    const card = document.createElement('div'); card.className = 'card-cam';
    const rot = document.createElement('span'); rot.className = 'rotulo-cam';
    rot.textContent = c.rotulo;
    card.appendChild(rot);
    /* O DESTAQUE TEM O MESMO CONTROLE DA GRADE (dono, 25/11/2026: "quando o vídeo está em tela cheia, a
       contagem regressiva e o botão para permanecer conectado não aparecem e quando o tempo se esgota, a
       transmissão é interrompida"). A contagem, o aviso do último minuto e os botões vêm do MESMO
       `montarControle` da grade — nada de uma segunda versão da regra. */
    const ctrlS = document.createElement('span');
    ctrlS.className = 'controle-transmissao'; ctrlS.dataset.st = c.id;
    card.appendChild(ctrlS);
    jan.appendChild(img); jan.appendChild(card);
    grade.appendChild(jan);
    montarControle(c, ctrlS, jan, img);
    window.Video.ligar('destaque-' + c.id, c.id, v);
  }
  document.body.appendChild(caixa);
  S.destaque = lista.map((c) => c.id);
  ajustarGrade();
}

function fecharDestaque(silencioso) {
  const antigo = document.getElementById('destaque');
  if (antigo) {
    for (const jan of Array.from(antigo.querySelectorAll('.janela'))) {
      window.Video.parar('destaque-' + jan.dataset.camDestaque);
    }
    if (document.fullscreenElement === antigo) document.exitFullscreen();
    antigo.remove();
  }
  S.destaque = [];
  return !silencioso;
}

function linhaTrecho(jan, texto) {
  const linha = jan && jan.querySelector('.trecho-linha');
  if (!linha) return;
  linha.style.display = 'block';
  linha.textContent = texto;
}

async function baixarTrecho(camera, botao) {
  const jan = janelaDa(camera.id);
  if (S.trechoEmCurso) { linhaTrecho(jan, 'já existe um trecho sendo gravado nesta tela — espere terminar'); return; }
  S.trechoEmCurso = true;
  let timer = null;
  botao.disabled = true;
  linhaTrecho(jan, 'gravando 60 s…');
  try {
    timer = setInterval(async () => {
      const e = await api('/api/cameras/' + encodeURIComponent(camera.id) + '/trecho/estado');
      const c = e.corpo || {};
      if (c.gravando) {
        linhaTrecho(jan, 'gravando ' + Math.round(c.segundos || 0) + ' s… ' + (c.mb || 0).toFixed(1) +
          ' MB recebidos (' + (c.kbps_agora || 0) + ' kbps agora)');
      }
    }, 1000);
    const r = await fetch('/api/cameras/' + encodeURIComponent(camera.id) + '/trecho?segundos=60',
                          { credentials: 'same-origin' });
    if (!r.ok) {
      let j = {};
      try { j = JSON.parse(await r.text()); } catch (e) { j = {}; }
      throw new Error(j.erro || ('HTTP ' + r.status));
    }
    const bytes = Number(r.headers.get('X-Lecsor-Bytes') || 0);
    const dur = Number(r.headers.get('X-Lecsor-Duracao-S') || 0);
    const id = r.headers.get('X-Lecsor-Trecho-Id') || '';
    const cd = r.headers.get('Content-Disposition') || '';
    const nome = (cd.split('filename="')[1] || 'trecho.mp4').replace('"', '');
    const blob = await r.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = nome;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 120000);
    camera.trecho = { id, bytes, duracao: dur, nome, mb: bytes / 1e6 };
    // o tamanho do arquivo é o que se compara com o Mbps do admin/captura — nada de comparativo aqui
    linhaTrecho(jan, 'baixado: ' + nome + ' · ' + (bytes / 1e6).toFixed(1) + ' MB em ' + Math.round(dur) +
      ' s (confira o tamanho do arquivo com o Mbps do admin)');
  } catch (e) {
    linhaTrecho(jan, 'não foi possível baixar o trecho: ' + (e && e.message ? e.message : e));
  } finally {
    if (timer) clearInterval(timer);
    botao.disabled = false;
    S.trechoEmCurso = false;
  }
}

/* O comparativo de Mbps (medido no arquivo x declarado, compressao recalculada, veredito `bate`,
   sha256) SAIU da tela do cliente a pedido do dono (16/11/2026, teste cego do Mbps): o
   `/api/trechos/<id>/atestado` continua existindo, mas so' a operacao/admin alcanca. Aqui a tela
   entrega o ARQUIVO e o tamanho dele e' a prova. */

function pintarAviso(c, jan) {
  const aviso = jan.querySelector('.aviso-cam');
  if (!aviso) return;
  if (!c.no_ar && c.motivo) { aviso.textContent = '⚠ ' + c.motivo; aviso.style.display = 'block'; }
  else { aviso.textContent = ''; aviso.style.display = 'none'; }
}

function pintarEstados() {
  for (const c of S.cameras) {
    const jan = $('palco').querySelector(`[data-cam="${c.id}"]`);
    if (!jan) continue;
    const ponto = jan.querySelector('.rotulo-cam .ponto');
    if (ponto) ponto.className = 'ponto' + (c.no_ar ? '' : ' ruim');
    // o botao de energia e o aviso seguem o estado FRESCO da camera: sem isso o rotulo ficava
    // preso no estado antigo e o segundo clique repetia a acao errada.
    const b = jan.querySelector('.botao-cam');
    if (b) {
      b.textContent = c.no_ar ? 'Desligar' : 'Ligar';
      b.title = c.no_ar ? 'Desliga a câmera (solta o dispositivo de captura)'
                        : 'Liga a câmera de novo com o último ajuste';
      b.onclick = (ev) => { ev.stopPropagation(); energia(c.id, !c.no_ar); };
    }
    pintarAviso(c, jan);
    // o rotulo tambem segue o estado: o motivo entra quando a camera cai e sai quando ela volta
    const nome = jan.querySelector('.rotulo-cam span:last-child');
    if (nome && nome.dataset.base) nome.textContent = nome.dataset.base + (c.no_ar ? '' : ' · fora do ar');
    // a camera voltou depois de desligada/caida: rearma o player, senao a janela fica preta
    // mesmo com o fluxo no ar (o player sozinho pode demorar ou desistir depois de varios erros).
    const v = jan.querySelector('video');
    if (v && c.no_ar && jan.dataset.noAr === '0') window.Video.ligar(c.id, c.id, v);
    jan.dataset.noAr = c.no_ar ? '1' : '0';
    jan.classList.toggle('selecionada', S.selecionadas.has(c.id));
  }
}

/* Analises de video (Fase 5): a caixa vem do agente (metadado), nunca do video do cliente.
   O que a tela recebe e o resultado (caixa, contagem, linha), nao o video analisado nem credencial. */
function desenharCaixas(cameraId) {
  const alvo = $('caixas-' + cameraId);
  if (!alvo) return;
  limpar(alvo);
  if (!S.ia) return;
  const ag = S.agentesPorCamera[cameraId];
  if (!ag) return;
  const jan = $('palco').querySelector(`[data-cam="${cameraId}"]`);
  /* Linha e zonas vêm em fração do quadro (0..1) desenhadas pelo operador: o SVG estica junto
     com a janela, então a marca aparece exatamente onde foi desenhada. */
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 100 56.25');
  svg.setAttribute('preserveAspectRatio', 'none');
  svg.setAttribute('class', 'camada-ia');
  const criar = (tag, attrs) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
  for (const z of (ag.zonas || [])) {
    svg.appendChild(criar('rect', { x: z.x * 100, y: z.y * 56.25, width: z.l * 100, height: z.a * 56.25,
                                    fill: 'rgba(239,68,68,.14)', stroke: '#ef4444', 'stroke-width': .35 }));
  }
  for (const l of (ag.linhas || [])) {
    if (!l || !l.a || !l.b) continue;
    const e = criar('line', { x1: l.a[0] * 100, y1: l.a[1] * 56.25, x2: l.b[0] * 100, y2: l.b[1] * 56.25,
                              stroke: '#38bdf8', 'stroke-width': .5, 'stroke-dasharray': '2 1.5', 'class': 'linha-ia' });
    svg.appendChild(e);
  }
  alvo.appendChild(svg);
  /* Deteccao velha nao fica desenhada: sem leitura nova, a caixa sai da tela (evita
     moldura congelada fingindo deteccao ao vivo). Linha e zonas do operador continuam. */
  const idade = Number(ag.caixas_idade || 0);
  const fresca = idade <= 3;
  for (const c of (fresca ? (ag.caixas || []) : [])) {
    const d = document.createElement('div');
    d.className = 'caixa';
    d.style.left = (c.caixa[0] * 100) + '%'; d.style.top = (c.caixa[1] * 100) + '%';
    d.style.width = ((c.caixa[2] - c.caixa[0]) * 100) + '%'; d.style.height = ((c.caixa[3] - c.caixa[1]) * 100) + '%';
    const s = document.createElement('span'); s.textContent = `${esc(c.classe)} ${Math.round((c.confianca || 0) * 100)}%`;
    d.appendChild(s); alvo.appendChild(d);
  }
  const ultima = (S.analises.contagens || []).find((x) => x.camera_id === cameraId);
  if (ultima && jan) {
    const selo = document.createElement('span');
    selo.className = 'selo-ia';
    const quando = idade >= 2 ? `há ${idade.toFixed(0)}s` : 'agora';
    const n = (ag.caixas || []).length;
    selo.innerHTML = fresca
      ? `👤 <b>${n}</b> ${quando} · entrou <b>${ultima.entrou}</b> · saiu <b>${ultima.saiu}</b>`
      : (n ? `✨ sem detecção nova há ${idade.toFixed(0)}s (última: ${n}) · entrou <b>${ultima.entrou}</b> · saiu <b>${ultima.saiu}</b>`
           : `✨ nenhuma pessoa detectada · entrou <b>${ultima.entrou}</b> · saiu <b>${ultima.saiu}</b>`);
    if (!fresca) selo.classList.add('ia-velha');   // leitura antiga: o selo explica, a caixa sai
    jan.appendChild(selo);
  }
}

function montarPaginacao() {
  const p = $('paginacao');
  const total = paginas();
  if (S.tela !== 'visualizar' || total <= 1) { p.classList.add('oculto'); limpar(p); return; }
  p.classList.remove('oculto'); limpar(p);
  const botao = (texto, pagina, ativo) => {
    const b = document.createElement('button'); b.textContent = texto;
    if (ativo) b.classList.add('on');
    b.onclick = () => { S.pagina = pagina; desenharVisualizar(); };
    return b;
  };
  p.appendChild(botao('«', 1));
  p.appendChild(botao('‹', Math.max(1, S.pagina - 1)));
  for (let i = 1; i <= total; i++) p.appendChild(botao(String(i), i, i === S.pagina));
  p.appendChild(botao('›', Math.min(total, S.pagina + 1)));
  const fim = document.createElement('span'); fim.style.marginLeft = '8px';
  fim.textContent = `Página ${S.pagina} de ${total}`;
  p.appendChild(fim);
}

/* ---------------------------------------------------------------- outras telas */
/* Monta só a tabela — usada pela página de uma tabela e pelos BLOCOS da página "Gravações"
   (0.24.0). Ficou separada para os dois caminhos desenharem a MESMA tabela. */
function montarTabela(colunas, linhas, vazio) {
  const t = document.createElement('table'); t.style.width = '100%'; t.style.borderCollapse = 'collapse';
  t.style.fontSize = '13px'; t.style.background = 'var(--painel)';
  const th = document.createElement('thead'); const tr = document.createElement('tr');
  for (const c of colunas) { const e = document.createElement('th'); e.textContent = c.rotulo;
    e.style.cssText = 'text-align:left;padding:8px 10px;border-bottom:1px solid #1e293b;color:#94a3b8;font-weight:600'; tr.appendChild(e); }
  th.appendChild(tr); t.appendChild(th);
  const tb = document.createElement('tbody');
  if (!linhas.length) {
    const tr2 = document.createElement('tr'); const td = document.createElement('td');
    td.colSpan = colunas.length; td.textContent = vazio; td.style.cssText = 'padding:16px 10px;color:#94a3b8';
    tr2.appendChild(td); tb.appendChild(tr2);
  }
  for (const l of linhas) {
    const tr2 = document.createElement('tr');
    for (const c of colunas) { const td = document.createElement('td');
      td.style.cssText = 'padding:8px 10px;border-bottom:1px solid #16202f';
      const v = c.valor ? c.valor(l) : l[c.campo];
      if (v instanceof Node) td.appendChild(v); else td.textContent = esc(v);
      tr2.appendChild(td); }
    tb.appendChild(tr2);
  }
  t.appendChild(tb);
  return t;
}

/* ---------------------------------------------------------- página "Gravações" em BLOCOS (0.24.0)
   `tabelaEmPalco` LIMPA o palco, então dois blocos na mesma página precisam de um desenho próprio:
   cada bloco é título + explicação + tabela, e o palco só é remontado quando a IMPRESSÃO DIGITAL do
   que está na tela muda. Remontar a cada ciclo de 5 s era o "piscar" corrigido na 0.22.0. */
function impressaoDosBlocos(blocos) {
  return JSON.stringify(blocos.map((b) => [b.titulo, b.sub, b.colunas.map((c) => c.rotulo),
    b.linhas.map((l) => b.colunas.map((c) => {
      const v = c.valor ? c.valor(l) : l[c.campo];
      return v instanceof Node ? String(v.textContent) : String(v == null ? '' : v);
    }))]));
}

function blocoEmPalco(b) {
  const sec = document.createElement('section'); sec.className = 'bloco-gravacao';
  const h = document.createElement('h2'); h.textContent = b.titulo;
  h.style.cssText = 'margin:14px 10px 2px;font-size:14px;color:#e2e8f0';
  const p = document.createElement('div'); p.textContent = b.sub;
  p.style.cssText = 'margin:0 10px 8px;font-size:12px;color:#94a3b8';
  sec.appendChild(h); sec.appendChild(p); sec.appendChild(montarTabela(b.colunas, b.linhas, b.vazio));
  return sec;
}

function blocosEmPalco(blocos) {
  const palco = $('palco');
  const impressao = impressaoDosBlocos(blocos);
  /* nada mudou de verdade: não encosta no DOM (é isto que evita a tela piscar) */
  if (palco.dataset.blocos === impressao && palco.querySelectorAll('table').length === blocos.length) return;
  limpar(palco); palco.dataset.montado = ''; palco.dataset.colunas = ''; palco.dataset.linhas = '';
  for (const b of blocos) palco.appendChild(blocoEmPalco(b));
  palco.dataset.blocos = impressao;
}

/* "há 3 min" — o pedido de um trecho mostra a IDADE dele: era isso que faltava para o "chegando…" não
   parecer travado (dono, 26/11/2026). O servidor fecha o pedido vencido como `sem_resposta` (10 min). */
function textoDeEspera(seg) {
  if (seg === null || seg === undefined) return '';
  const s = Math.max(0, Number(seg) || 0);
  if (s < 60) return ' há ' + Math.round(s) + ' s';
  if (s < 3600) return ' há ' + Math.floor(s / 60) + ' min';
  return ' há ' + Math.floor(s / 3600) + ' h ' + (Math.floor(s / 60) % 60) + ' min';
}

/* --------------------------------------------------------------------------- O DIA (um caminho só)
   (dono, 30/11/2026: "isso está muito confuso"). O filtro `de…até` com os 4 atalhos SAIU: o único
   controle é o DIA, e a HORA e o MINUTO se escolhem na própria linha do tempo. Nada de campo de texto. */
function partesLocais(quando) {
  const p = (n) => String(n).padStart(2, '0');
  return { data: `${quando.getFullYear()}-${p(quando.getMonth() + 1)}-${p(quando.getDate())}`,
           hora: p(quando.getHours()), min: p(quando.getMinutes()) };
}

/* O dia que a linha do tempo está mostrando: o que está no campo ou hoje. */
function diaEscolhido() {
  return (($('hd-de-data') || {}).value || '').slice(0, 10) || partesLocais(new Date()).data;
}

/* Anda o dia para trás/à frente e devolve o dia a mostrar. Não deixa pular para o futuro (não há
   gravação que ainda não existe) nem para antes de ontem — o acervo do bordo gira em anel. */
function andarDia(passo) {
  const d = new Date(diaEscolhido() + 'T12:00:00');
  d.setDate(d.getDate() + passo);
  const alvo = partesLocais(d).data;
  if (alvo > partesLocais(new Date()).data) return diaEscolhido();
  const campo = $('hd-de-data');
  if (campo) campo.value = alvo;
  S.cursor = null; S.selecao = null;
  return alvo;
}

/* ----------------------------------------------------------------------------- LINHA DO TEMPO E PLAY
   (dono, 27/11/2026 · D4 = "do bordo em tempo real" · D5 = "contínua"). A barra mostra O QUE EXISTE: cada
   bloco é um segmento, os buracos aparecem como buracos e o fim da linha é o "agora". O trecho é puxado do
   PC de captura pelo caminho que já existe (o cliente pede, o bordo envia) e o player toca o que já chegou
   (`/api/hd/tocar` serve o arquivo que CRESCE — o bloco é mp4 fragmentado, então o prefixo é decodificável). */
function chaveDaCamera(c) {
  const r = (c && c.resumo) || {};
  return String(r.camera || r.rotulo || '');
}

function camerasDoCatalogo(catalogos) {
  const lista = (catalogos || []).filter((c) => c && c.camera_id);
  const chaves = [];
  for (const c of lista) { const k = chaveDaCamera(c); if (k && !chaves.includes(k)) chaves.push(k); }
  /* Qualquer catálogo SEM o tipo (`resumo.camera`) e' bordo antigo: a tela fica a de sempre — sem
     filtro nenhum —, e o seletor não aparece (não se inventa tipo que o bordo não publicou). */
  return chaves.length && chaves.length === new Set(lista.map(chaveDaCamera)).size ? chaves : [];
}

function cameraDoHd(catalogos, escolhida) {
  const chaves = camerasDoCatalogo(catalogos);
  if (escolhida && chaves.includes(String(escolhida))) return String(escolhida);
  return chaves[0] || '';
}

/* A lista de catálogos QUE A FITA MOSTRA: só os do tipo escolhido (numa embarcação ou em TODAS — o
   observador). Sem tipo no catálogo, devolve a lista inteira — a tela de sempre. */
function catalogosDaCamera(catalogos, escolhida) {
  const lista = (catalogos || []).filter((c) => c && c.camera_id);
  if (!lista.length) return [];
  const chave = cameraDoHd(lista, escolhida);
  return chave ? lista.filter((c) => chaveDaCamera(c) === chave) : lista;
}

/* O CATÁLOGO DA VEZ: o que a fita, o acervo do dia e o resumo usam. */
function catalogosDoHd() {
  const cat = (S.hd || {}).catalogos || [];
  /* NIVEL 2 da cascata (Fase 4): o acervo da vez e' o da EMBARCACAO escolhida, dentro da EMPRESA
     escolhida (`daEmbarcacaoEscolhida`). Sem etiqueta confiavel no payload, vale o recorte do servidor. */
  return catalogosDaCamera(daEmbarcacaoEscolhida(cat), S.cameraDoHd);
}

/* O NOME DE VERDADE DA CÂMERA (037 — dono, 09/12/2026, com o print do seletor dizendo
   `cam-device-pnp-usb-vid-534d-pid-2109-mi-00-6-37f`): o bordo JÁ publica o rótulo no catálogo
   (`resumo.camera_rotulo`) e o app JÁ o usava nas listas (`rotuloDe`) — o SELETOR é que caía no mapa de
   TIPOS (`radar`, `flir`) e, quando o bordo publica o id do dispositivo como tipo, o cliente lia o id.
   A MESMA fonte da lista: um nome só na tela. */
function nomeDoCatalogo(tipo) {
  const cat = ((S.hd || {}).catalogos || []).find((c) => chaveDaCamera(c) === String(tipo));
  const r = (cat && cat.resumo) || {};
  return String(r.camera_rotulo || NOMES_DE_TIPO[tipo] || tipo);
}

/* O SELETOR DE CÂMERA: só existe quando o bordo publica mais de um TIPO (com um só, a tela é a de sempre).
   Feature 012, item 1 (dono, 02/12/2026): mostra o NOME do catálogo, não o tipo cru. */
function preencherSeletorDeCamera() {
  /* A CASCATA ANDA DE CIMA PARA BAIXO (Fase 4): primeiro a EMPRESA (nivel 1), depois a EMBARCACAO
     (nivel 2, que vem do seletor do cliente ou da arvore do observador) e por ultimo a CAMERA/RADAR
     (nivel 3). Esta funcao e' chamada no desenho da tela, entao o nivel 1 se preenche aqui. */
  preencherSeletorDeEmpresa();
  const caixa = $('hd-camera-caixa'), sel = $('hd-camera');
  if (!caixa || !sel) return;
  /* O OBSERVADOR SO' VE' RADAR DE OLEO E FLIR (dono, 10/12/2026): a camera comum NAO entra no seletor,
     mesmo que o bordo a esteja gravando — essa gravacao e' do CLIENTE. A barreira de verdade e' o
     SERVIDOR (que ja' nao manda o catalogo dela, `catalogo_do_observador`); esta e' a segunda, na tela. */
  const cat = ((S.hd || {}).catalogos || [])
    .filter((c) => S.papel !== 'observador' || ['radar', 'flir'].includes(chaveDaCamera(c)));
  /* NIVEL 3: a camera/radar e' escolha DENTRO da embarcacao (nivel 2), dentro da EMPRESA (nivel 1) —
     a lista do seletor e' a do escopo escolhido, nunca a de outra embarcacao. */
  const catDaVez = daEmbarcacaoEscolhida(cat);
  const chaves = camerasDoCatalogo(catDaVez);
  /* A CAMERA E' UMA ESCOLHA DENTRO DA EMBARCACAO (dono, 18/12/2026, verbatim: "se esta' marcado todas as
     embarcacoes, nao tem porque escolher a camera, so' escolhe camera se escolher embarcacao antes").
     Sem embarcacao escolhida (escopo = todas), o seletor SOME e o acervo vale INTEIRO: `S.cameraDoHd`
     fica vazio — antes ele era normalizado para a primeira camera da lista, e era isso que dava a
     impressao de ja' estar escolhida. Respostas 1 e 2 do dono (18/12/2026): "1. sumir" e
     "2. todas as cameras". Vale para a aba "Gravado do HD"; a "Linha do tempo" tem regra propria
     (a cascata empresa > embarcacao > camera/radar, Fase 4 do plano). */
  const escopoDaVez = embarcacoesDoHd();
  /* A CASCATA SE COMPLETA SOZINHA QUANDO SO' HA' UMA OPCAO (dono, 18/12/2026, verbatim: "se houver apenas
     uma embarcacao, e uma unica camera, nao precisa abrir mais nenhum seletor"; e "a fita ... deveria
     aparecer ja' quando selecionada a empresa no topo, ja' que a empresa tem apenas uma embarcacao").
     MEDIDO em 18/12/2026: a prova 014 (uma embarcacao, uma camera) passou a parar na fita depois da
     cascata, porque nada escolhia essa embarcacao sozinha - a fita so' desenha com a escolha completa.
     Com UMA empresa e UMA embarcacao, as duas ja' valem: o dono nao precisa abrir seletor nenhum. */
  const nomesDeEmpresa = empresasDoHd();
  if (!S.empresaDoHd && nomesDeEmpresa.length === 1) S.empresaDoHd = nomesDeEmpresa[0];
  const soUma = embarcacoesDaEmpresa();
  if (soUma.length === 1) {
    if (S.papel === 'observador') { if (!S.embarcacaoDoHd) S.embarcacaoDoHd = soUma[0].id; }
    else if (S.embarcacoesSel && S.embarcacoesSel.size === 0) S.embarcacoesSel = new Set([soUma[0].id]);
  }
  S.cameraDoHd = escopoDaVez ? cameraDoHd(catDaVez, S.cameraDoHd) : '';
  /* O SELETOR FICA À VISTA (dono, 02/12/2026, componente 1 dos recortes do mockup: "onde estão esses
     componentes?"). Antes ele só aparecia com 2+ tipos publicados e ficava escondido com um só — o cliente
     não sabia de QUAL câmera era a gravação. R-C03: ele vale só para o que vem do HD. */
  /* A REGRA DO DONO (18/12/2026, verbatim): "se houver apenas uma embarcacao, e uma unica camera, nao
     precisa abrir mais nenhum seletor, mas se houver mais de uma embarcacao e mais de uma camera,
     precisa abrir o seletor pra elas". Entao o seletor de camera SO' aparece com MAIS DE UMA camera no
     escopo escolhido: com uma so', ela ja' vale (`S.cameraDoHd` fica com ela) e a tela nao pede nada.
     (Supera a regra de 02/12/2026, que queria o seletor a' vista mesmo com uma camera - o dono mudou.) */
  caixa.hidden = chaves.length <= 1 || !escopoDaVez;
  sel.innerHTML = '';
  /* Mapa de tipos para nomes (feature 012): radar → "Radar de óleo", flir → "FLIR (térmica)" — o mesmo
     NOMES_DE_TIPO que a lista usa (uma fonte só, para a tela não dizer dois nomes diferentes). */
  for (const k of chaves) {
    const o = document.createElement('option');
    o.value = k;
    o.textContent = nomeDoCatalogo(k);
    if (k === S.cameraDoHd) o.selected = true;
    sel.appendChild(o);
  }
}
function trechosDoCatalogo() {
  const cat = catalogosDoHd();
  const saida = [];
  for (const c of cat) {
    for (const b of (c.blocos || [])) {
      saida.push({ camera_id: c.camera_id, arquivo: b.arquivo, inicio: String(b.inicio || ''),
                   bytes: b.bytes || 0, embarcacao: c.embarcacao_nome || c.embarcacao_id || '' });
    }
  }
  saida.sort((a, b) => String(a.inicio).localeCompare(String(b.inicio)));
  return saida;
}

function pedidoDoTrecho(camera_id, arquivo) {
  return (((S.hd || {}).pedidos) || []).find((p) => p.camera_id === camera_id && p.arquivo === arquivo) || null;
}

/* O BORDO AVISA QUE ESTÁ GRAVANDO BLOCO QUE NÃO ABRE (dono, 30/11/2026 · D4 = sim). O próprio bordo mede
   o `avcC` do bloco que ACABOU de fechar e publica a MEDIDA no resumo do catálogo (`bloco_ilegivel`).
   Assim o cliente (e o admin) sabem ANTES de tentar tocar — e o motivo é medido, não suposto. */
function blocoIlegivelDoCatalogo() {
  for (const c of catalogosDoHd()) {
    const b = (c.resumo || {}).bloco_ilegivel;
    if (b) return b;
  }
  return null;
}

/* O ACERVO DO BARCO POR DIA (dono, 30/11/2026: "onde estão as gravações anteriores? ficou o final de
   semana inteiro gravando e não posso ver nada"). O bordo publica o `indice` do acervo — uma linha por
   dia com quantos blocos aquele dia tem — e é isso que responde "o que o HD tem" mesmo quando os
   minutos daquele dia já saíram da lista que o terra guarda. A pasta do acervo agora fica FORA do
   aplicativo (`acervo_fora_do_app`), então a atualização do app no PC de captura não apaga mais nada. */
function acervoDoCatalogo() {
  const dias = {};
  for (const c of catalogosDoHd()) {
    for (const d of (c.indice || [])) {
      const dia = String(d.dia || '').slice(0, 10);
      if (!dia) continue;
      const it = dias[dia] || (dias[dia] = { dia: dia, blocos: 0, bytes: 0, primeiro: '', ultimo: '' });
      it.blocos += Number(d.blocos) || 0;
      it.bytes += Number(d.bytes) || 0;
      if (d.primeiro && (!it.primeiro || String(d.primeiro) < it.primeiro)) it.primeiro = String(d.primeiro);
      if (d.ultimo && (!it.ultimo || String(d.ultimo) > it.ultimo)) it.ultimo = String(d.ultimo);
    }
  }
  return Object.keys(dias).sort().map((k) => dias[k]);
}

function dataLegivel(iso) {
  const s = String(iso || '');
  return s.length >= 16 ? (s.slice(8, 10) + '/' + s.slice(5, 7) + ' ' + s.slice(11, 16)) : '';
}

/* "o HD do barco tem gravação de 27/11 16:25 até agora" — o acervo REAL, dito sem enfeite. */
function notaDoAcervo() {
  const acervo = acervoDoCatalogo();
  if (!acervo.length) return '';
  const dias = acervo.length;
  const blocos = acervo.reduce((s, d) => s + d.blocos, 0);
  return 'o HD do barco tem ' + blocos + ' bloco(s) em ' + dias + ' dia(s), de '
    + dataLegivel(acervo[0].primeiro || acervo[0].dia) + ' até agora';
}

function notaPil(texto) { const p = document.createElement('p'); p.className = 'nota'; p.textContent = texto; return p; }

/* ---------------------------------------------------- A LINHA DO TEMPO CONTÍNUA (o "NVR" do cliente)
   (dono, 30/11/2026: "modelo 3, mas a gravação deve ser contínua, mesmo que seja gravado em blocos, na
   linha do tempo não deve ter a divisão dos blocos"). O bordo grava em BLOCOS de 60 s; o cliente vê UMA
   FITA: os blocos vizinhos são costurados e só uma PARADA de verdade abre um vão. A régua tem 4 zoom
   (24h/2h/1h/30m), o cursor marca a posição e ARRASTAR marca o trecho (assistir / baixar).

   O desenho é o do NVR de referência (o modelo 3 que o dono escolheu): a régua de horas em cima, a fita
   com o trecho gravado, o cursor e os controles. O que NÃO existe no catálogo fica VAZIO — nunca pintado.
   A fonte é a mesma de sempre: o `inicio` de cada bloco que o bordo publica. Nada é inventado. */
const BLOCO_SEGUNDOS = 60;
const FAIXA_TOLERANCIA_SEGUNDOS = 90;      /* um bloco perdido NÃO abre vão; 2 ou mais abrem */
const JANELAS_DA_FITA = [['24h', 1440], ['2h', 120], ['1h', 60], ['30m', 30], ['20m', 20], ['5m', 5]];

/* R-C02 (dono, 02/12/2026: "some"): o trecho que NÃO ABRE (gravado sem SPS/PPS) SAI da fita. O motivo é
   medido pelo bordo e já está no pedido daquele bloco — mostrar a faixa seria prometer o que não toca. */
function trechoPerdido(b) {
  const p = pedidoDoTrecho(b.camera_id, b.arquivo);
  return !!(p && p.estado === 'erro' && /SPS\/PPS/i.test(p.motivo || ''));
}
function blocosDoDia(dia) {
  return trechosDoCatalogo()
    .filter((b) => String(b.inicio).slice(0, 10) === dia)
    .filter((b) => !trechoPerdido(b));
}

/* O minuto do relógio (0..1440) a partir do `inicio` do bloco — o componente LOCAL do ISO, que é o
   relógio do barco (o mesmo que o resto da tela já usa). */
function minutosDoISO(iso) {
  const s = String(iso || '');
  /* UM ISO VAZIO NAO E' MEIA-NOITE (medido na prova da 020, 03/12/2026): `String(undefined||'')` = '' e
     `Number('')` = 0 (nao NaN!), entao `minutosDoISO(undefined)` devolvia 0 e o `usarSlot()` calculava um
     `off` de `de*60` (~58.770 s) — o <video> buscava no FIM do bloco e terminava na hora, pulando de bloco
     em bloco. Sem o `inicio` nao ha' minuto: NaN (o chamador decide). */
  if (s.length < 16) return NaN;
  const h = Number(s.slice(11, 13)), m = Number(s.slice(14, 16));
  return (Number.isFinite(h) && Number.isFinite(m)) ? h * 60 + m : NaN;
}
function hhmm(min) {
  const m = Math.max(0, Math.min(1440, Math.round(Number(min) || 0)));
  /* a fita pode TERMINAR na meia-noite (o último bloco do dia): 1440 é "24:00", não "00:00" — senão o
     fim de um trecho que atravessa o fim do dia apareceria antes do começo dele. */
  return m >= 1440 ? '24:00' : (dois(Math.floor(m / 60) % 24) + ':' + dois(m % 60));
}
/* O RELÓGIO DA AGULHA, COM O SEGUNDO (dono, 01/12/2026: "deve ser segundo a segundo"): o `hhmm` só tem o
   minuto, então a agulha "travava" por 60 s na leitura mesmo com a fita ampliada. */
function hhmmss(min) {
  const s = Math.max(0, Math.min(86400, Math.round((Number(min) || 0) * 60)));
  return s >= 86400 ? '24:00:00' : (dois(Math.floor(s / 3600) % 24) + ':' + dois(Math.floor(s / 60) % 60)
    + ':' + dois(s % 60));
}

/* AS FAIXAS CONTÍNUAS (o coração do pedido do dono): os blocos vizinhos viram UM trecho só. O buraco de
   UM bloco (a captura engasgou um minuto) NÃO abre vão — é exatamente o que faria reaparecer a "divisão
   dos blocos". Um vão só aparece quando a gravação parou DE VERDADE. */
function faixasDoDia(blocos) {
  const itens = blocos.map((b) => ({ min: minutosDoISO(b.inicio), b: b }))
    .filter((x) => Number.isFinite(x.min))
    .sort((x, y) => x.min - y.min);
  const salto = 1 + FAIXA_TOLERANCIA_SEGUNDOS / BLOCO_SEGUNDOS;      /* 1,5 bloco */
  const faixas = [];
  for (const it of itens) {
    const ult = faixas[faixas.length - 1];
    if (ult && it.min - ult.ultimoMin <= salto) {
      ult.fimMin = it.min; ult.ultimoMin = it.min; ult.itens.push(it);
    } else {
      faixas.push({ iniMin: it.min, fimMin: it.min, ultimoMin: it.min, itens: [it] });
    }
  }
  return faixas;
}

/* A QUALIDADE DE CADA BLOCO — A EMENDA QUE A FITA NÃO PODE ESCONDER (feature 010, F3, item 2).
   O bordo grava em blocos de 60 s e o `bytes` de cada bloco vem no catálogo: a banda MEDIDA sai do
   tamanho dividido pela duração. Com o acervo contínuo, a ORDEM DE QUALIDADE DO ADMIN pode mudar no
   meio do dia — então a MESMA faixa pode ter blocos de bandas diferentes, e o cliente tem de ver ONDE
   a emenda está (é justamente o que o "costurados sem emenda" esconderia). Nada é estimado pelo alvo:
   a conta é sobre o que o arquivo tem. */
function kbpsDoBloco(b) {
  const seg = Number(b && b.segundos) || BLOCO_SEGUNDOS;
  const bytes = Number(b && b.bytes) || 0;
  return (bytes > 0 && seg > 0) ? Math.round((bytes * 8) / seg / 1000) : 0;
}
/* Onde a banda MEDIDA mudou entre blocos vizinhos. 35 % de diferença é o limiar: abaixo disso é o
   próprio encoder variando o tamanho do quadro, não uma troca de ordem do admin. */
function emendasDaFaixa(f) {
  const marcas = [];
  let anterior = 0;
  for (const it of (f.itens || [])) {
    const k = kbpsDoBloco(it.b);
    if (!k) continue;
    if (anterior && Math.abs(k - anterior) > 0.35 * Math.max(k, anterior)) {
      marcas.push({ min: it.min, kbps: k, de: anterior });
    }
    anterior = k;
  }
  return marcas;
}
/* A faixa de banda da faixa inteira ([menor, maior]) — vazia quando o catálogo não trouxe o tamanho. */
function bandaDaFaixa(f) {
  const k = (f.itens || []).map((x) => kbpsDoBloco(x.b)).filter(Boolean);
  return k.length ? [Math.min.apply(null, k), Math.max.apply(null, k)] : [];
}

/* A janela visível da fita (o zoom). 24h mostra o dia inteiro; os outros níveis ficam centrados no cursor
   — e CONGELAM durante um arraste (senão a seleção fugiria debaixo do dedo). */
function janelaDaFita() {
  const janela = Number(S.janela) || 1440;
  if (janela >= 1440) return 0;
  /* A JANELA CONGELADA: `S.janelaIni` vale enquanto for um número de verdade — durante o arrasto E DEPOIS
     dele. O `Number(null)` é 0 e PASSA no `Number.isFinite` (era o defeito da sonda 019, 02/12/2026: fora
     do zoom de 24h o índice do arrasto virava relativo a 00:00 e a fita saltava para o começo do dia).
     Antes, este teste exigia `S.arrastando` ligado: acabado o arrasto, a janela se recalculava pelo CURSOR
     e a marcação — redesenhada na escala nova — aparecia fora do que o cliente arrastou (medido na prova
     015: arrasto em x 574..899, faixa em x 791..1116). Quem devolve o foco à fita é o ZOOM, a troca de dia
     ou um clique sem arrasto — nunca um gesto que acabou de acontecer. */
  if (S.janelaIni !== null && S.janelaIni !== undefined && Number.isFinite(Number(S.janelaIni))) {
    return Number(S.janelaIni);
  }
  const c = Number.isFinite(Number(S.cursor)) ? Number(S.cursor) : 720;
  /* A AGULHA ANDA NO MEIO E O "AGORA" FECHA A JANELA (dono, 01/12/2026: "a agulha se mova por segundos,
     não por minutos"): centrada no cursor, a agulha tem o passado e o futuro à vista. Quando o cursor
     alcança o "agora" (o dia de hoje), a janela TERMINA no agora — senão metade da fita abriria vazia. */
  let ini = c - janela / 2;
  if (S.agoraMin !== null && S.agoraMin !== undefined && Number.isFinite(Number(S.agoraMin))) {
    ini = Math.min(ini, Number(S.agoraMin) - janela * 0.85);
  }
  return Math.max(0, Math.min(1440 - janela, Math.round(ini)));
}

/* O bloco que cobre o minuto do cursor (ou o bloco gravado mais próximo, a menos de 1,5 min). */
function blocoDoCursor(blocos) {
  const c = Number(S.cursor);
  if (!Number.isFinite(c)) return null;
  let exato = null, perto = null, dist = 1e9;
  for (const b of (blocos || [])) {
    const m = minutosDoISO(b.inicio);
    if (!Number.isFinite(m)) continue;
    /* O BLOCO MAIS PRÓXIMO DO CURSOR (o `Math.round`, como sempre foi): o bloco de início `m` é o rótulo que
       o cliente aponta na régua e o cursor agora cai no segundo. Manter aqui o `Math.round` é o que segura o
       clique de 1 px de erro (a prova `e2e-play-do-trecho-e-seletor-sem-digitar` clica no INÍCIO do bloco: com
       `Math.floor` o deslize de 1 px escolhia o bloco ANTERIOR). A precisão da feature 019 é da AGULHA e das
       bordas da faixa — o bloco tocado é o mais próximo. */
    if (m === Math.round(c)) exato = b;
    const d = Math.abs(m - c);
    if (d < dist) { dist = d; perto = b; }
  }
  return exato || (dist <= 1.5 ? perto : null);
}

/* O primeiro bloco gravado que cai na seleção marcada. */
function blocoDaSelecao(blocos, sel) {
  if (!sel) return null;
  const dentro = (blocos || []).filter((b) => {
    const m = minutosDoISO(b.inicio);
    return Number.isFinite(m) && m >= sel.de - 1.5 && m <= sel.ate + 0.5;
  });
  dentro.sort((a, b) => minutosDoISO(a.inicio) - minutosDoISO(b.inicio));
  return dentro[0] || null;
}

function minutosDaSelecao(sel) {
  if (!sel) return 0;
  /* O BORDO CONTINUA MANDANDO BLOCOS DE 60 s (o protocolo não muda): o arquivo que o cliente baixa é o dos
     blocos que COBREM a marcação — do começo do bloco que contém `de` até o fim do bloco que contém `ate`
     (feature 019). Um trecho marcado de 11:47:07 a 11:49:32 pede 3 blocos (11:47, 11:48, 11:49). */
  return Math.max(1, Math.min(120, Math.ceil(sel.ate) - Math.floor(sel.de) || 1));
}

/* O MINUTO DO DIA DO RELÓGIO, COM OS SEGUNDOS (feature 020). Usado pelo "agora" da fita e pelo tique. */
function minutosDoAgora() {
  const d = new Date();
  return d.getHours() * 60 + d.getMinutes() + d.getSeconds() / 60;
}

/* O MARCADOR DO "AGORA" ANDA NO RELÓGIO (feature 020, dono 03/12/2026: "como o marcador amarelo mostra o
   momento atual se não está em sincronia com o horário do computador e está 1 minuto antes do final da
   gravação?"). A sonda 025 (03/12/2026) mediu, na tela real: o `#ldd-agora` ficou em 814,01 enquanto o
   relógio andou 0,70 min em 45 s — o marcador só era reescrito dentro do `desenharLinhaDoDia()`, que roda
   quando a TELA é redesenhada. Este tique move SÓ o marcador (a mesma economia da agulha do vídeo): NÃO
   redesenha a fita e NÃO pede nada ao bordo. Fora de hoje, o marcador some (como sempre). */
function tiqueDoAgora() {
  if (S.tela !== 'gravacoes') return;
  const el = $('ldd-agora');
  if (!el) return;
  const hoje = partesLocais(new Date()).data;
  const dia = (($('hd-de-data') || {}).value || '').slice(0, 10) || hoje;
  if (dia !== hoje) { S.agoraMin = null; el.classList.add('oculto'); return; }
  const min = minutosDoAgora();
  S.agoraMin = min;
  const janela = Number(S.fitaJanela) || Number(S.janela) || 1440;
  const ini = Number(S.fitaIni) || 0;
  if (min >= ini && min <= ini + janela) {
    el.style.left = ((min - ini) / janela) * 100 + '%';
    el.classList.remove('oculto');
  } else {
    el.classList.add('oculto');
  }
}

function desenharLinhaDoDia() {
  const cx = $('hd-linha-do-dia');
  if (!cx) return;
  if (S.tela !== 'gravacoes') { cx.classList.add('oculto'); return; }
  cx.classList.remove('oculto');
  ligarTrilha();
  const hoje = partesLocais(new Date()).data;
  const dia = (($('hd-de-data') || {}).value || '').slice(0, 10) || hoje;
  /* A ESCOLHA COMPLETA E' OBRIGATORIA NA "LINHA DO TEMPO" (dono, 18/12/2026, verbatim: "para linha do
     tempo precisa selecionar empresa>embarcacao>camera/radar"). Sem embarcacao escolhida (o escopo em
     "todas") ou sem camera/radar, a fita NAO desenha nada e o vazio diz o que falta escolher — nada de
     costurar embarcacoes diferentes (o defeito que a rodada 054 corrigiu). A aba "Gravado do HD" tem regra
     propria (Fase 1: sem embarcacao o seletor de camera some e o acervo vale inteiro). */
  const escopoDaVez = embarcacaoEscolhida();
  const faltaEscolher = !escopoDaVez
    ? 'escolha a embarcacao (e a camera/radar) para ver a linha do tempo'
    : (!S.cameraDoHd ? 'escolha a camera/radar para ver a linha do tempo' : '');
  if (faltaEscolher) {
    const conta = $('ldd-conta');
    if (conta) conta.textContent = faltaEscolher;
    S.blocosDoDia = [];
    S.selecao = null;
    return;
  }
  const blocos = blocosDoDia(dia);
  S.blocosDoDia = blocos;

  const rotuloDia = $('ldd-dia');
  if (rotuloDia) rotuloDia.textContent = dia.split('-').reverse().join('/');
  const ilegivel = blocoIlegivelDoCatalogo();
  /* O OBSERVADOR VE EMBARCACOES DEMAIS (dono: "petrobras ou ibama pode acessar todas as embarcacoes de
     todas as empresas"). A linha do tempo junta os trechos de TODAS elas, entao o nome de cada uma
     precisa estar A VISTA — no cabecalho do dia e no `title` de cada trecho. */
  const embarcacoes = [...new Set(blocos.map((b) => b.embarcacao).filter(Boolean))];
  const conta = $('ldd-conta');
  if (conta) {
    /* A NOTA DA FITA É A CURTA DO PRINT (prova 015, 02/12/2026): "N minuto(s) gravado(s) neste dia · o HD
       do barco tem N bloco(s)". A versão anterior costurava frase de acervo ("... em 3 dia(s), de 30/11
       15:31 até agora") e "gravando agora" — texto que o print não tem e que empurrava a fita para baixo. */
    const doAcervo = acervoDoCatalogo().find((d) => d.dia === dia);
    const blocosNoBarco = catalogosDoHd()
      .reduce((t, c) => t + (Number((c.resumo || {}).blocos) || 0), 0);
    const pedacos = [];
    if (blocos.length) {
      pedacos.push(blocos.length + ' minuto(s) gravado(s) neste dia');
      if (embarcacoes.length > 1) pedacos.push(embarcacoes.length + ' embarcações: ' + embarcacoes.join(', '));
    } else if (doAcervo) {
      pedacos.push('nenhum minuto neste dia, mas o HD do barco guarda a gravação');
    } else {
      pedacos.push('nenhum minuto gravado neste dia');
    }
    if (blocosNoBarco) pedacos.push('o HD do barco tem ' + blocosNoBarco + ' bloco(s)');
    if (ilegivel) pedacos.push('o bordo está gravando blocos que não abrem');
    conta.textContent = pedacos.join(' · ');
    conta.classList.toggle('aviso', !!ilegivel);
  }
  /* O CAMPO DA DATA MOSTRA O DIA EM FOCO — NUNCA VAZIO (prova 015, componente 7 do print: em 02/12/2026 o
     campo do app aparecia em `dd/mm/aaaa`). Vazio, o cliente não sabia que dia estava vendo nem como voltar
     àquele dia; preenchido, o `type=date` do navegador já abre no dia certo. */
  const campoData = $('hd-de-data');
  if (campoData && !campoData.value) campoData.value = dia;
  /* O QUE A TELA DIZ QUANDO NÃO TEM NADA PARA MOSTRAR (nem catálogo, nem bloco): o motivo REAL, medido
     pelo bordo. Sem isto o cliente vê uma faixa vazia e acha que o produto está quebrado. */
  const resumo = $('hd-resumo');
  if (resumo) {
    const cat = catalogosDoHd();
    const doBordo = cat.find((c) => (c.resumo || {}).ligada) || cat[0] || {};
    const gr = doBordo.resumo || {};
    resumo.textContent = !cat.length
      ? 'o computador de captura ainda não publicou o catálogo'
      : (ilegivel ? (ilegivel.motivo || 'o bordo está gravando blocos que não abrem')
        : (blocos.length ? '' : (gr.motivo && !gr.dispositivo
            ? 'gravação ligada a bordo, mas o computador de captura não achou o dispositivo do radar: ' + gr.motivo
            : 'o computador de captura publicou o catálogo, mas ainda não há trecho gravado')));
    resumo.classList.toggle('aviso', !!resumo.textContent);
  }

  /* ---- o cursor: nasce no "agora" (hoje) ou no fim do último trecho; NÃO se perde a cada ciclo ---- */
  const faixas = faixasDoDia(blocos);
  /* O "AGORA" COM OS SEGUNDOS (feature 020, dono 03/12/2026: "o marcador amarelo ... não está em sincronia
     com o horário do computador e está 1 minuto antes do final da gravação"). Antes, o `getMinutes()` era o
     minuto cheio: o marcador nascia até 59 s atrás do relógio e, como o acervo termina no bloco do minuto
     corrente, ele aparecia "1 min antes do fim da gravação". Agora ele carrega a fração (e o `tiqueDoAgora()`
     o mantém andando a cada segundo, fora do redesenho da fita). */
  const agoraMin = dia === hoje ? minutosDoAgora() : null;
  S.agoraMin = agoraMin;   /* a fita não abre metade vazia à direita do "agora" (ver `janelaDaFita`) */
  if (S.diaEscolhido !== dia) { S.diaEscolhido = dia; S.cursor = null; S.selecao = null; S.intervalo = null; S.janelaIni = null; S.agulhaDoUsuario = false; }
  if (S.intervalo && S.intervalo.dia && S.intervalo.dia !== dia) S.intervalo = null;
  if (S.cursor === null || S.cursor === '' || !Number.isFinite(Number(S.cursor))) {
    S.cursor = agoraMin !== null ? agoraMin : (faixas.length ? faixas[faixas.length - 1].fimMin : 720);
  }
  const janela = Number(S.janela) || 1440;
  const ini = janelaDaFita();
  const pos = (m) => ((m - ini) / janela) * 100;
  /* A JANELA VIGENTE fica guardada: a AGULHA (o `timeupdate` do <video>) precisa saber ONDE a fita esta'
     desenhada para mover o cursor sem redesenhar o dia inteiro a cada quadro (ver `agulhaDoVideo`). */
  S.fitaIni = ini; S.fitaJanela = janela;

  /* ---- A RÉGUA (o zoom decide o passo) ---- */
  const regua = $('ldd-regua');
  if (regua) {
    limpar(regua);
    /* o passo da régua acompanha o zoom: 20 m e 5 m ganham marca de MINUTO (senão a régua ficaria só
       com a hora e o cliente não teria onde se orientar dentro dos 20 min) */
    const passo = janela >= 1440 ? 60 : (janela >= 120 ? 30 : (janela >= 60 ? 15 : (janela >= 30 ? 5 : 1)));
    for (let m = Math.ceil(ini / passo) * passo; m <= ini + janela; m += passo) {
      const t = document.createElement('i');
      t.className = 'ldd-tick' + (m % 60 === 0 ? ' hora' : '');
      t.style.left = pos(m) + '%';
      const l = document.createElement('span');
      l.textContent = janela >= 1440 ? hhmm(m).slice(0, 2) : hhmm(m);
      t.appendChild(l);
      regua.appendChild(t);
    }
  }

  /* ---- A FITA: UMA faixa por trecho contínuo. Os blocos de 60 s NÃO aparecem como emenda. ---- */
  const fita = $('ldd-fita');
  if (fita) {
    limpar(fita);
    for (const f of faixas) {
      if (f.fimMin < ini - 1 || f.iniMin > ini + janela) continue;
      const e = document.createElement('div');
      e.className = 'ldd-faixa';
      /* A FAIXA É RECORTADA NA JANELA (prova 015, 02/12/2026): com o acervo grande do barco, a faixa era
         desenhada com o minuto do DIA em cima de uma escala de JANELA — 16284 px no zoom de 20m (o VPS
         media 42631 px, começando em x = -41407). Ela pintava certo na tela por estar fora do quadro, mas
         o QUE A TELA MOSTRAVA não era o trecho que o cliente apontava. Recortada, a faixa vive só na
         janela: o que está à vista é o gravado, e o ponteiro aponta o minuto que o cliente vê. */
      const l = Math.max(0, pos(f.iniMin));
      const r = Math.min(100, pos(f.fimMin + 1));
      e.style.left = l + '%';
      e.style.width = Math.max(0.15, r - l) + '%';
      e.dataset.ini = hhmm(f.iniMin);
      e.dataset.fim = hhmm(f.fimMin + 1);
      const marcas = emendasDaFaixa(f);
      const banda = bandaDaFaixa(f);
      const rotulo = !banda.length ? ''
        : (banda[0] === banda[1] ? ' · ' + banda[0] + ' kbps'
          : ' · ' + banda[0] + '–' + banda[1] + ' kbps');
      e.dataset.emendas = String(marcas.length);
      e.dataset.banda = banda.join('-');
      /* DE QUEM É O TRECHO (rodada 054): na visão "todas as embarcações" a faixa pode juntar barcos
         DIFERENTES — e antes ela dizia "costurados sem emenda" mesmo quando o barco trocava no meio.
         Agora ela diz de quem é, e quando há mais de um não afirma que é contínuo. */
      const donos = [...new Set(f.itens.map((x) => x.b.embarcacao).filter(Boolean))];
      const deQuem = donos.length === 1 ? ' · ' + donos[0]
        : donos.length > 1 ? ' · ' + donos.length + ' embarcações (' + donos.join(', ') + ')' : '';
      e.title = hhmm(f.iniMin) + ' → ' + hhmm(f.fimMin + 1) + ' · ' + f.itens.length
        + ' bloco(s) de 1 min' + rotulo + deQuem
        + (marcas.length
          ? ' · a qualidade MUDOU em ' + marcas.map((m) => hhmm(m.min) + ' (' + m.de + ' → ' + m.kbps + ' kbps)').join(', ')
          : (donos.length > 1 ? ' · trechos de embarcações diferentes' : ' · costurados sem emenda'));
      fita.appendChild(e);
      /* A MARCA DA EMENDA: a faixa e' UMA so', mas a banda MEDIDA mudou no meio dela (a ordem do admin
         vale a partir daquele momento — D-02). Sem esta marca a fita diria "sem emenda" e mentiria. */
      for (const m of marcas) {
        const t = document.createElement('i');
        t.className = 'ldd-emenda';
        t.style.left = pos(m.min) + '%';
        t.title = 'mudança de qualidade em ' + hhmm(m.min) + ': ' + m.de + ' → ' + m.kbps + ' kbps';
        fita.appendChild(t);
      }
    }
  }

  /* ---- O "AGORA" (só no dia de hoje, e só se estiver na janela) ---- */
  const agora = $('ldd-agora');
  if (agora) {
    if (agoraMin !== null && agoraMin >= ini && agoraMin <= ini + janela) {
      agora.style.left = pos(agoraMin) + '%'; agora.classList.remove('oculto');
    } else { agora.classList.add('oculto'); }
  }

  /* ---- A SELEÇÃO (marcada por arraste) ---- */
  const sel = S.selecao;
  const caixaSel = $('ldd-selecao');
  if (caixaSel) {
    if (sel) {
      caixaSel.classList.remove('oculto');
      caixaSel.style.left = pos(sel.de) + '%';
      caixaSel.style.width = Math.max(0.2, pos(sel.ate) - pos(sel.de)) + '%';
    } else { caixaSel.classList.add('oculto'); }
  }

  /* ---- O CURSOR ---- */
  const cur = $('ldd-cursor');
  if (cur) {
    cur.classList.remove('oculto');
    cur.style.left = pos(S.cursor) + '%';
    const b = cur.querySelector('b');
    if (b) b.textContent = hhmmss(S.cursor);
  }

  /* ---- O ZOOM ---- */
  const zoom = $('ldd-zoom');
  if (zoom) {
    limpar(zoom);
    for (const par of JANELAS_DA_FITA) {
      const bt = document.createElement('button');
      bt.type = 'button';
      bt.className = 'pil ldd-zoom-bt' + (janela === par[1] ? ' escolhido' : '');
      bt.textContent = par[0];
      bt.dataset.janela = String(par[1]);
      bt.title = 'ver ' + par[0] + ' da fita';
      bt.addEventListener('click', () => { S.janela = par[1]; S.janelaIni = null; desenharLinhaDoDia(); });
      zoom.appendChild(bt);
    }
  }

  /* ---- AS AÇÕES DO TRECHO MARCADO (e o estado do intervalo em voo) ---- */
  desenharIntervalo(blocos);
}

/* A FAIXA DE AÇÕES: "trecho marcado de X a Y (N min) — assistir / baixar" e o estado do intervalo que o
   TERRA junta num arquivo só (o dono: "não quero por blocos, preciso que seja contínuo"). */
function desenharIntervalo(blocos) {
  const cx = $('ldd-intervalo');
  if (!cx) return;
  limpar(cx);
  const sel = S.selecao;
  const it = S.intervalo;
  /* A BARRA OCUPA O LUGAR DELA SEMPRE (dono, 02/12/2026: "precisa ficar tudo fixo na tela"): enquanto ela
     era `display:none` sem marcação, a fita pulava 50 px ao marcar/limpar (medido na prova 016: a caixa da
     fita ia de 164 px para 114 px). O lugar reservado é a altura da barra cheia (`.ldd-intervalo`). */
  cx.classList.remove('oculto');
  if (!sel && !it) {
    const vazio = document.createElement('span');
    vazio.className = 'ldd-int-vazio';
    vazio.textContent = 'arraste na fita para marcar o trecho — assistir dali nao guarda (e cache); '
      + 'o trecho marcado voce guarda por 7 dias ou baixa';
    cx.appendChild(vazio);
    return;
  }
  if (sel) {
    const minutos = minutosDaSelecao(sel);
    const tem = !!blocoDaSelecao(blocos, sel);
    const rot = document.createElement('span');
    rot.className = 'ldd-int-rotulo';
    /* O TRECHO MARCADO SAI NO SEGUNDO (feature 019): o mesmo relógio da agulha (`hhmmss`), não o `hhmm`
       que arredondava a marcação para o minuto cheio. */
    rot.textContent = 'Trecho marcado: ' + hhmmss(sel.de) + ' → ' + hhmmss(sel.ate) + ' (' + minutos + ' min)'
      + (tem ? '' : ' — sem gravação neste trecho');
    const b1 = document.createElement('button');
    b1.type = 'button'; b1.className = 'pil'; b1.textContent = 'assistir dali';
    b1.disabled = !tem;
    b1.addEventListener('click', () => {
      const b = blocoDaSelecao(blocos, sel);
      if (b) tocarTrecho(b.camera_id, b.arquivo);
    });
    const bg = document.createElement('button');
    bg.type = 'button'; bg.className = 'pil'; bg.textContent = 'guardar por 7 dias';
    bg.disabled = !tem;
    bg.addEventListener('click', () => {
      const b = blocoDaSelecao(blocos, sel);
      if (b) guardarTrecho(b.camera_id, b.arquivo, bg);
    });
    const b2 = document.createElement('button');
    b2.type = 'button'; b2.className = 'pil'; b2.textContent = 'baixar o trecho (' + minutos + ' min)';
    b2.disabled = !tem;
    b2.addEventListener('click', () => {
      const b = blocoDaSelecao(blocos, sel);
      if (!b) { return; }
      pedirIntervalo(b.camera_id, b.inicio, minutosDaSelecao(sel));
    });
    const b3 = document.createElement('button');
    b3.type = 'button'; b3.className = 'pil'; b3.textContent = 'limpar';
    b3.addEventListener('click', () => { S.selecao = null; desenharLinhaDoDia(); });
    cx.append(rot, b1, bg, b2, b3);
  }
  const estado = document.createElement('span');
  estado.className = 'ldd-int-estado';
  if (it) {
    const erro = it.erro || it.erro_de_juncao;
    if (erro) {
      estado.textContent = erro;
      estado.classList.add('aviso');
    } else if (it.pronto) {
      estado.textContent = it.total + ' minuto(s) em UM arquivo (' + emMB(it.bytes || 0) + ')';
      /* UM BOTAO SO (dono, 04/12/2026: "pra que 2 botoes para baixar o arquivo? clico no botao baixar
         trecho, ele carrega e aí aparece o botao baixar o arquivo. deveria ser apenas um botao, quando o
         arquivo termina de carregar, abre a janela para definir onde salvar e o nome do arquivo"). O
         "baixar o trecho" PEDE; quando o arquivo fica pronto o download DISPARA sozinho. O guarda
         `S.intervaloBaixado` evita disparar a cada passada da tela. */
      if (!S.intervaloBaixado) {
        S.intervaloBaixado = true;
        baixarIntervalo(it);
      }
      const a = document.createElement('a');
      a.className = 'pil'; a.textContent = 'baixar de novo';
      a.href = it.url; a.download = nomeDoIntervalo(it);
      estado.append(' — ', a);
      if (it.erros && it.erros.length) {
        estado.append(' · ' + it.erros.length + ' trecho(s) não vieram: ' + it.erros[0].motivo);
        estado.classList.add('aviso');
      }
    } else {
      estado.textContent = 'juntando: ' + it.prontos + ' de ' + it.total
        + ' minuto(s) já chegaram do barco — a página se atualiza sozinha';
    }
  }
  cx.appendChild(estado);
}

/* T010 (069, 18/12/2026 — aprovado pelo dono): os TRES ESTADOS com rotulo proprio. "assistir" traz o
   trecho como CACHE (temporario, so' na tela "Gravado do HD"); "guardar" e' a acao DELIBERADA que o mantem
   por 7 dias (D6) e registra quem guardou; "baixar" puxa o arquivo e registra quem baixou. Nenhum rotulo
   faz duas coisas — e o pedido tem de EXISTIR antes de guardar (nao se guarda o que nao chegou). */
async function guardarTrecho(camera_id, arquivo, botao) {
  const jan = document.querySelector('.ldd-int-estado');
  const pedido = pedidoDoTrecho(camera_id, arquivo);
  if (!pedido || !pedido.id) {
    if (jan) {
      jan.textContent = 'este trecho ainda nao esta no terra: assista ou baixe primeiro — guardar nao e o mesmo que baixar';
      jan.classList.add('aviso');
    }
    return;
  }
  if (botao) botao.disabled = true;
  try {
    const d = await api('/api/hd/guardar', { method: 'POST', body: JSON.stringify({ id: pedido.id }) });
    if (!d.ok) throw new Error((d.corpo && d.corpo.erro) || ('HTTP ' + d.status));
    if (jan) {
      jan.classList.remove('aviso');
      jan.textContent = 'guardado no terra por ' + ((d.corpo && d.corpo.guarda_dias) || 7) + ' dias';
    }
  } catch (e) {
    if (jan) { jan.textContent = 'nao foi possivel guardar: ' + (e && e.message ? e.message : e); jan.classList.add('aviso'); }
  } finally {
    if (botao) botao.disabled = false;
  }
}

/* O DOWNLOAD DO INTERVALO (feature 024, 04/12/2026). Um botao so': o "baixar o trecho" pede, e quando o
   arquivo fica pronto isto dispara o download — o navegador abre a caixa de salvar com o nome sugerido. */
function nomeDoIntervalo(it) {
  const dia = String(it.de || '').slice(0, 10) || 'dia';
  const hh = String(it.de || '').slice(11, 16).replace(':', '') || 'hora';
  return 'trecho-' + (it.camera_id || 'camera') + '-' + dia + '-' + hh + '-' + (it.minutos || '') + 'min.mp4';
}
function baixarIntervalo(it) {
  if (!it || !it.url) return;
  const a = document.createElement('a');
  a.href = it.url; a.download = nomeDoIntervalo(it);
  document.body.appendChild(a); a.click(); a.remove();
}

/* O minuto (0..1440) debaixo do ponteiro, dentro da janela visível. */
function minutoDoEvento(ev) {
  const campo = $('ldd-campo');
  if (!campo) return null;
  const r = campo.getBoundingClientRect();
  if (!r.width) return null;
  const janela = Number(S.janela) || 1440;
  const m = janelaDaFita() + ((ev.clientX - r.left) / r.width) * janela;
  /* AO SEGUNDO (feature 019, 03/12/2026). O ponteiro do navegador anda no PIXEL inteiro, então a conversão
     px→minuto entrega um valor com sujeira sub-segundo (medido: 762,0000002), e essa sujeira quebrava as
     tolerâncias de ±1 min das provas antigas (`e2e-a-fita-o-cabecalho-e-as-abas-como-o-print` lê
     `selecao.de - 1 <= minuto`) e o próprio tamanho do trecho. O dono quer a agulha no SEGUNDO (o balão
     mostra `hh:mm:ss`): `Math.round(m * 60) / 60` devolve o segundo exato — e volta a ser o INTEIRO exato
     quando o clique cai no minuto cheio (45720/60 = 762.0 no binário). */
  return Math.max(0, Math.min(1440, Math.round(m * 60) / 60));
}

/* A TRILHA É O CONTROLE (dono: "clique = levar o cursor e assistir dali; arrastar = marcar o trecho").
   Os ouvintes ficam no pai (a trilha), que NÃO é reconstruído a cada ciclo — só os filhos são. */
function ligarTrilha() {
  const trilha = $('ldd-trilha');
  if (!trilha || trilha.dataset.ligada === '1') return;
  trilha.dataset.ligada = '1';
  trilha.addEventListener('pointerdown', (ev) => {
    const m = minutoDoEvento(ev);
    if (m === null) return;
    /* A AGULHA E' DO USUARIO A PARTIR DAQUI (feature 021, dono 03/12/2026: "clico em varios lugares da
       fita a agulha nunca fica no lugar onde eu clico"). O `agulhaDoVideo()` — chamado a CADA QUADRO pelo
       `animarAgulha` — sobrescrevia `S.cursor` com o minuto do bloco que o <video> segura, entao o clique
       (que quase sempre cai num bloco SEM bytes e nao troca o video) durava UM QUADRO e sumia. Marcando o
       cursor como do usuario aqui, o video so' volta a mandar na agulha quando TROCA de bloco (`usarSlot`,
       abaixo) — ai' a agulha acompanha o filme de novo. */
    S.agulhaDoUsuario = true;
    /* A JANELA VIGENTE É CONGELADA ANTES DE LIGAR O ARRASTO (sonda 019, 02/12/2026) — e a vigente é A QUE
       ESTÁ DESENHADA (`S.fitaIni`, a régua e a fita que o cliente está vendo), não a que o cursor pediria
       agora: o cursor acompanha o ponteiro sem redesenhar, então o `janelaDaFita()` recalculado no
       `pointerdown` saía 4 min à frente da fita visível (medido na prova 015: janela congelada em 789 com a
       régua mostrando 785..805). Congelada a fita que ele vê, o arrasto e a faixa marcada falam a mesma
       língua. */
    S.janelaIni = Number.isFinite(Number(S.fitaIni)) ? Number(S.fitaIni) : janelaDaFita();
    /* O LIMIAR DO ARRASTO É O MENOR ENTRE 1 MINUTO E 4 PX (feature 019, 03/12/2026). Antes era sempre 1
       MINUTO: com a janela de 20 min num campo de 1084 px isso é 54 px — um arrasto curto não marcava nada e
       parecia "não funciona"; com a janela de 24 h, 1 min é 0,75 px e um arrasto de 4 min (3 px) marcava. O
       teto de 4 px dá o dedo fino nos zooms apertados (o caso do dono) e o teto de 1 minuto preserva o
       arrasto curto que já funcionava no zoom de 24 h (a prova `e2e-pagina-unica-de-gravacoes` mede os dois). */
    const campo = $('ldd-campo');
    const r = campo ? campo.getBoundingClientRect() : null;
    const janela = Number(S.janela) || 1440;
    const limiar = (r && r.width) ? Math.min(1, (4 / r.width) * janela) : 1;
    S.arrastando = { base: m, min: m, max: m, moveu: false, limiar: limiar };
    try { trilha.setPointerCapture(ev.pointerId); } catch (e) { /* sem captura, segue */ }
    ev.preventDefault();
  });
  trilha.addEventListener('pointermove', (ev) => {
    const a = S.arrastando;
    if (!a) return;
    const m = minutoDoEvento(ev);
    if (m === null) return;
    a.min = Math.min(a.base, m); a.max = Math.max(a.base, m);
    if (Math.abs(m - a.base) >= (a.limiar || 1)) a.moveu = true;
    /* NO SEGUNDO, NÃO NO MINUTO (dono, 03/12/2026: "clico em uma posição e a agulha fica ao lado, não onde
       eu cliquei, da mesma forma que a seleção do recorte do vídeo"): o `Math.round` que jogava a agulha e
       as bordas da marcação no minuto cheio sai daqui — o `minutoDoEvento` já devolve a fração. */
    S.selecao = a.moveu ? { de: a.min, ate: a.max } : null;
    S.cursor = m;
    desenharLinhaDoDia();
  });
  const soltar = () => {
    const a = S.arrastando;
    /* A JANELA NÃO RECENTRA DEPOIS DO ARRASTO (prova 015, 02/12/2026): zerar o `S.janelaIni` aqui fazia a
       janela se recentrar no cursor um instante depois de o cliente soltar; a marcação, redesenhada com a
       escala da janela NOVA, aparecia deslocada do que ele arrastou (arrasto em x 574..899 → faixa em
       x 791..1116). Congelada a janela que ele VIU, a faixa marcada fica em cima do dedo. Só o clique (sem
       arrasto) e o zoom refocam a fita. */
    const janelaVista = janelaDaFita();
    S.arrastando = null;
    if (!a) return;   /* eventos repetidos do mesmo gesto (cancel + up) não mexem na janela que o cliente viu */
    if (a.moveu) {
      S.janelaIni = janelaVista;
      S.selecao = { de: a.min, ate: a.max };
      S.cursor = S.selecao.de;
      /* O TRECHO MARCADO VAI PARA O PLAYER (feature 020, dono 03/12/2026: "quando eu seleciono um trecho, a
         agulha precisa ir para esse trecho e ficar mostrando só esse trecho no player"). A agulha vai para o
         COMEÇO do trecho (o `S.cursor` acima) e o player abre o bloco que cobre o `de`; daí o
         `proximoBlocoDe` com o TETO do trecho faz o `aoTerminarSlot` ciclar dentro dele (D-1: repete) e não
         vazar para o resto do acervo. Marcar na fita é pedir o trecho ao bordo (a mesma regra do clique). */
      /* O BLOCO DO TRECHO E' O QUE COBRE O `de`, NAO O MAIS PROXIMO (feature 020, medido na prova: o `de`
         de 951,5 abria o bloco das 15:52). O `blocoDoCursor()` arredonda o minuto — o certo para o CLIQUE
         ("toque o bloco daqui") —, mas quem manda no ciclo e' o `limitesDoTrecho()`, que comeca no bloco do
         `floor(de)` (o das 15:51). Os dois TEM de ser o mesmo bloco, senao o primeiro bloco tocado fica
         fora do trecho e a agulha nasce no bloco errado. */
      const lim = limitesDoTrecho(S.blocosDoDia);
      if (lim) {
        pedirSeFalta(lim.primeiro.camera_id, lim.primeiro.arquivo);
        tocarTrecho(lim.primeiro.camera_id, lim.primeiro.arquivo);
      }
    } else {
      /* O CLIQUE NA FITA NAO APAGA O TRECHO MARCADO (dono, 02/12/2026, sobre a 0.48.0: "quando clico na
         faixa o player fecha, esta' cheio de bugs"): a marcação e o intervalo do cliente ficam de pé — o
         trecho marcado só sai no "limpar".
         O QUE O CLIQUE FAZ (039, dono 09/12/2026: "quando eu seleciono um ponto da fita pra ver, que seja
         carregado e comece a transmitir na tela, como deveria ser"): leva o cursor, PEDE o bloco apontado
         ao bordo e APONTA O TRECHO PARA ELE (a regra do DVR: "clique = levar o cursor e assistir dali").
         A guarda que só trocava quando o bloco já tinha bytes em terra deixava o pior caso medido: o pedido
         nascia, o bordo mandava, e a tela ficava no trecho velho PARA SEMPRE (o pedido de 08/12 20:39 veio
         com 3,7 MB e o título seguiu em "09/12/2026 09:59:01"). Sem bytes, quem aparece é a frase de estado
         do player ("o bordo está enviando este trecho…") — a caixa do <video> esconde sozinha
         (`pintaEstadoDoTrecho`), não é tela vazia — e o vídeo abre assim que os primeiros bytes chegam. O
         `tocarTrecho` já cria o pedido quando ele não existe. */
      S.cursor = a.base;
      const b = blocoDoCursor(S.blocosDoDia);
      if (b) tocarTrecho(b.camera_id, b.arquivo);
    }
    desenharLinhaDoDia();
  };
  trilha.addEventListener('pointerup', soltar);
  /* O CANCELAMENTO DO GESTO SEGUE A MESMA REGRA DO SOLTAR (prova 015): o navegador cancela o ponteiro no
     meio do arrasto (troca de app, rolagem, perda de captura) e, antes, isso zerava a janela — a marcação
     pulava de lugar depois do gesto. Cancelado ou solto, o trecho que o cliente arrastou é o trecho dele. */
  trilha.addEventListener('pointercancel', soltar);
}

/* O cliente pediu o INTERVALO: o terra pede os blocos ao bordo, junta e devolve UM arquivo. */
async function pedirIntervalo(cameraId, de, minutos) {
  S.intervaloBaixado = false;   /* trecho novo: o download volta a disparar sozinho quando ficar pronto */
  const r = await api('/api/hd/intervalo', {
    method: 'POST', body: JSON.stringify({ camera_id: cameraId, de: de, minutos: minutos }) });
  if (!r.ok) { alert((r.corpo && r.corpo.erro) || 'não consegui pedir o intervalo'); return; }
  S.intervalo = Object.assign({ de: de, camera_id: cameraId, minutos: minutos, dia: S.diaEscolhido }, r.corpo || {});
  if (S.tela === 'gravacoes') desenharLinhaDoDia();
}
/* Acompanha o intervalo em voo: "3 de 10 minutos chegaram" ate' o terra juntar o arquivo. */
async function atualizarIntervalo() {
  const it = S.intervalo;
  if (!it || it.pronto || it.erro) return;
  const r = await api('/api/hd/intervalo', {
    method: 'POST', body: JSON.stringify({ camera_id: it.camera_id, de: it.de, minutos: it.minutos }) });
  if (!r.ok) return;
  S.intervalo = Object.assign({ de: it.de, camera_id: it.camera_id, minutos: it.minutos, dia: it.dia }, r.corpo || {});
  if (S.tela === 'gravacoes') desenharLinhaDoDia();
}

/* O player: abre quando o cliente clica na fita (ou num trecho dela) e EMENDA um bloco no outro (D5).
   CONTINUIDADE (dono, 30/11/2026: "quando passa para o outro bloco a imagem para pra carregar, o buffer
   tem que acontecer enquanto o bloco anterior está sendo transmitido"). Por isso são DOIS <video> na
   MESMA caixa: um na tela (o que toca) e um OCULTO. Enquanto o bloco atual toca, o PRÓXIMO é BAIXADO
   INTEIRO (blob) e fica pronto no <video> oculto; quando o atual acaba, a troca é só VISIBILIDADE — sem
   recriar o elemento (era a recriação que dava a pausa "para carregar"). */
let PLAYER = null;
const PRE = {};          // arquivo -> URL do blob (o bloco inteiro já baixado)
const PRE_VOANDO = {};   // arquivo -> promessa da pré-busca em voo
const PRE_ORDEM = [];    // a ordem de chegada dos blobs (para não crescer sem fim)
/* RE-MONTAGEM do <video> (007): o erro de mídia de um <video> e' PEGAJOSO — se ele foi montado com um
   trecho de 0 byte (ou truncado), fica em 0:00 para sempre. `TENTATIVAS` conta as re-montagens por
   arquivo e entra na URL como cache-buster; `MAX_TENTATIVAS` impede laco infinito num bloco podre. */
const TENTATIVAS = {};
const MAX_TENTATIVAS = 3;

function tituloDoArquivo(arquivo) {
  return String(arquivo).replace('bloco-', '').replace('.mp4', '')
    .replace(/(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})(\d{2})/, '$3/$2/$1 $4:$5:$6');
}

/* OS LIMITES DO TRECHO MARCADO na fita (feature 020, dono 03/12/2026: "quando eu seleciono um trecho, a
   agulha precisa ir para esse trecho e ficar mostrando só esse trecho no player"). O `S.selecao` é
   `{de, ate}` em minutos do dia, com fração; o PRIMEIRO bloco é o que cobre o `de` e o ÚLTIMO é o que cobre
   o `ate`. Sem marcação, devolve `null` (e o player volta ao comportamento de sempre). */
function limitesDoTrecho(blocos) {
  const sel = S.selecao;
  if (!sel || !Number.isFinite(Number(sel.de)) || !Number.isFinite(Number(sel.ate))) return null;
  /* O MESMO CRITÉRIO DO `minutosDaSelecao()` (feature 019): o bloco que COBRE o `de` é o de `floor(de)` e o
     que cobre o `ate` é o de `ceil(ate)-1` — os blocos que o terra vai pedir ao bordo. Uma tolerância larga
     aqui elegia um bloco A MAIS (o `de` exato de 13:46 puxava o bloco das 13:45) e o "primeiro do trecho" do
     player divergia do bloco que o pedido cobre. */
  const de = Math.floor(Number(sel.de));
  const ate = Math.ceil(Number(sel.ate)) - 1;
  const dentro = (blocos || []).filter((b) => {
    const m = minutosDoISO(b.inicio);
    return Number.isFinite(m) && m >= de && m <= ate;
  });
  if (!dentro.length) return null;
  dentro.sort((a, b) => minutosDoISO(a.inicio) - minutosDoISO(b.inicio));
  return { primeiro: dentro[0], ultimo: dentro[dentro.length - 1] };
}

/* O PRÓXIMO BLOCO DENTRO DO TRECHO MARCADO (feature 020). Com um trecho marcado, o player NÃO vaza para o
   resto do acervo: o próximo é o próximo do TRECHO e, no último, ele volta para o PRIMEIRO — D-1 (dono,
   03/12/2026: "repete o trecho"). Sem marcação, o de sempre: o próximo do acervo inteiro. */
function proximoBlocoDe(arquivo) {
  const lista = trechosDoCatalogo();
  const i = lista.findIndex((b) => b.arquivo === arquivo);
  if (i < 0) return null;
  const lim = limitesDoTrecho(S.blocosDoDia);
  if (lim) {
    const j = lista.findIndex((b) => b.arquivo === lim.ultimo.arquivo);
    const k = lista.findIndex((b) => b.arquivo === lim.primeiro.arquivo);
    if (j >= 0 && k >= 0) return (i < j) ? (lista[i + 1] || null) : lista[k];
  }
  return lista[i + 1] || null;
}

/* O BLOCO ANTERIOR (038, dono 09/12/2026: "o botão '-10s' não está funcionando corretamente, o máximo que
   ele retorna é até o final do bloco atual"). É o espelho do `proximoBlocoDe` para o RECUO: o `<video>`
   carrega UM bloco (~60 s), então o `−10 s` nunca voltava de bloco. NÃO vaza para fora do que está tocando:
   no PRIMEIRO bloco do trecho (ou o do começo do dia) devolve `null` e o recuo para na borda. */
function blocoAnteriorDe(arquivo) {
  const lista = trechosDoCatalogo();
  const i = lista.findIndex((b) => b.arquivo === arquivo);
  if (i <= 0) return null;
  const lim = limitesDoTrecho(S.blocosDoDia);
  if (lim && lim.primeiro.arquivo === arquivo) return null;   // o primeiro do trecho: não volta para fora dele
  return lista[i - 1] || null;
}

/* A URL do trecho no canal do bordo (o endpoint que serve o arquivo que CRESCE). */
function urlDoTrecho(bloco) {
  const p = pedidoDoTrecho(bloco.camera_id, bloco.arquivo);
  if (!p) return null;
  const t = TENTATIVAS[bloco.arquivo] || 0;                      // 0 = 1ª montagem; >0 = re-montagem (007)
  return '/api/hd/tocar?id=' + encodeURIComponent(p.id) + '&q=' + (p.parcial_bytes || 0)
    + (t ? '&t=' + t : '');
}

/* O trecho JÁ TEM BYTES em terra? Só assim vale montar o <video> (007): montar com 0 byte dá
   `MEDIA_ELEMENT_ERROR: Format error` e o erro fica pegajoso. `enviado` = completo; `pedindo` só conta
   quando já chegaram bytes. */
function trechoTemBytes(p) {
  return !!p && p.estado !== 'erro' && p.estado !== 'sem_resposta'
    && (p.estado === 'enviado' || (p.parcial_bytes || 0) > 0);
}

/* A PRÉ-BUSCA: baixa o bloco INTEIRO para um blob — é o "buffer enquanto o bloco anterior está sendo
   transmitido" que o dono pediu. Só vale a pena quando o bloco já está COMPLETO em terra (`enviado`);
   um que ainda está chegando toca direto (o prefixo é decodificável — mp4 fragmentado). */
function preBuscar(bloco) {
  const p = pedidoDoTrecho(bloco.camera_id, bloco.arquivo);
  if (!p || p.estado !== 'enviado') return Promise.resolve(null);
  if (PRE[bloco.arquivo]) return Promise.resolve(PRE[bloco.arquivo]);
  if (PRE_VOANDO[bloco.arquivo]) return PRE_VOANDO[bloco.arquivo];
  const url = urlDoTrecho(bloco);
  if (!url) return Promise.resolve(null);
  PRE_VOANDO[bloco.arquivo] = fetch(url, { cache: 'no-store' })
    .then((r) => (r.ok ? r.blob() : null))
    .then((b) => { if (b) { PRE[bloco.arquivo] = URL.createObjectURL(b); PRE_ORDEM.push(bloco.arquivo); } return PRE[bloco.arquivo] || null; })
    .catch(() => null)
    .then((u) => {
      delete PRE_VOANDO[bloco.arquivo];
      while (PRE_ORDEM.length > 4) { const velho = PRE_ORDEM.shift(); if (PRE[velho]) { URL.revokeObjectURL(PRE[velho]); delete PRE[velho]; } }
      return u;
    });
  return PRE_VOANDO[bloco.arquivo];
}

/* O pedido do bloco ao bordo, UMA vez por sessão (o redesenho da tela não repete o pedido). */
function pedirSeFalta(camera_id, arquivo, origem) {
  if (pedidoDoTrecho(camera_id, arquivo)) return;
  const chave = camera_id + '|' + arquivo;
  if (S.pedidosFeitos && S.pedidosFeitos[chave]) return;
  (S.pedidosFeitos = S.pedidosFeitos || {})[chave] = 1;
  pedirTrechoDoHd(camera_id, arquivo, null, true, origem);
}

/* Monta o player UMA vez (o cabeçalho + os DOIS <video> + o estado + as ações). Feature 012, itens 2 e 4:
   controles próprios (play/pause, tela cheia do player) em vez dos controles nativos do <video>. */
/* 017 (dono, 03/12/2026): as sobras laterais da caixa do vídeo (o letterbox do `object-fit:contain`) são o
   lugar dos botões de comando ("como acaba sobrando bastante espaço nas laterais, podemos utilizar esse
   espaço para botões"). Esta função mede a sobra de cada lado e a publica na variável CSS `--barra-lateral`
   (o CSS posiciona as colunas nessa largura). Quando a sobra não cabe uma coluna (janela estreita ou
   vertical), a caixa ganha a classe `estreito` e os botões descem para uma faixa sobre a base da imagem —
   a mesma regra do "card sobre a imagem" de 25/11/2026. */
function ajustarLaterais() {
  const P = PLAYER;
  if (!P || !P.caixa) return;
  const b = P.caixa.getBoundingClientRect();
  if (!b.width || !b.height) return;
  const v = P.vids[P.ativo];
  const vw = (v && v.videoWidth) ? v.videoWidth : 16;
  const vh = (v && v.videoHeight) ? v.videoHeight : 9;
  const sobra = Math.max(0, (b.width - vw * Math.min(b.width / vw, b.height / vh)) / 2);
  P.caixa.style.setProperty('--barra-lateral', Math.round(sobra) + 'px');
  P.caixa.classList.toggle('estreito', sobra < 120);
}
window.addEventListener('resize', () => ajustarLaterais());

function montarPlayer(cx) {
  if (PLAYER && PLAYER.cx === cx) return PLAYER;
  limpar(cx);
  const chapeu = document.createElement('div'); chapeu.className = 'chapeu-trecho';
  const h = document.createElement('h2'); h.id = 'hd-trecho-h';
  /* Feature 012, item 2 (dono, 02/12/2026): BOTÃO NOSSO de play/pausa. */
  const play = document.createElement('button'); play.className = 'pil'; play.textContent = '▶';
  play.setAttribute('data-papel', 'play'); play.setAttribute('aria-label', 'Pausar');
  play.addEventListener('click', () => {
    const v = PLAYER.vids[PLAYER.ativo];
    if (!v) return;
    if (v.paused) { v.play(); play.textContent = '❚❚'; play.setAttribute('aria-label', 'Pausar'); }
    else { v.pause(); play.textContent = '▶'; play.setAttribute('aria-label', 'Continuar'); }
  });
  /* Feature 012, item 4 (dono, 02/12/2026): BOTÃO de tela cheia na JANELA (vídeo + fita + controles).
     O RÓTULO é do mockup congelado ("⛶ tela cheia") — o dono cobrou: só o símbolo não diz o que faz. */
  const cheia = document.createElement('button'); cheia.className = 'pil'; cheia.textContent = '⛶ tela cheia';
  cheia.setAttribute('data-papel', 'cheia'); cheia.setAttribute('aria-label', 'Tela cheia');
  cheia.addEventListener('click', () => {
    /* A tela cheia é da .janela-do-player (#hd-janela-player), que contém o player E a fita. Assim ambos
       entram em tela cheia juntos. Usa a função alternarTelaCheia() que já existe (app.js:513-516). */
    alternarTelaCheia($('hd-janela-player'));
  });
  /* BAIXAR O TRECHO, no cabecalho (feature 013, o mockup congelado: "baixar o trecho (11 min)"). E' um LINK
     de download de verdade (`<a download>`): o href entra em `desenharTrecho()`, quando o pedido da vez e'
     conhecido — e a prova da 012 procura exatamente `#hd-trecho a[href*="/api/hd/baixar?id="]`. */
  const baixarTrecho = document.createElement('a'); baixarTrecho.className = 'pil';
  baixarTrecho.setAttribute('download', '');
  baixarTrecho.setAttribute('data-papel', 'baixarTrecho');
  baixarTrecho.textContent = 'baixar o trecho';
  /* O CLIQUE SEM DESTINO NÃO PODE SER UM BECO SEM SAÍDA (dono, 02/12/2026: "o botão de baixar o trecho
     também não funciona"). Com o trecho em terra, o `href` está posto e o navegador baixa; sem o arquivo,
     o clique PEDE o trecho ao bordo e a tela passa a dizer em que pé está. */
  baixarTrecho.addEventListener('click', (ev) => {
    if (baixarTrecho.getAttribute('href')) return;
    ev.preventDefault();
    const t = S.tocando;
    if (!t) return;
    const marcado = S.selecao ? blocoDaSelecao(S.blocosDoDia || [], S.selecao) : null;
    const alvo = marcado || t;
    pedirSeFalta(alvo.camera_id, alvo.arquivo);
    desenharTrecho();
  });
  /* VOLTAR para a lista (feature 012: o player esconde a lista, o "voltar" mostra ela de novo). */
  const voltar = document.createElement('button'); voltar.className = 'pil'; voltar.textContent = '← voltar para a lista';
  voltar.setAttribute('data-voltar', ''); voltar.setAttribute('aria-label', 'Voltar para a lista');
  voltar.addEventListener('click', () => { S.tocando = null; desenharTrecho(); });
  /* O DONO (02/12/2026, com os recortes numerados do mockup): a PAUSA é o PRIMEIRO controle da BARRA de
     reprodução, não do cabeçalho. O cabeçalho leva título, "baixar o trecho", "tela cheia" e "voltar". */
  /* 017 (dono, 03/12/2026): o chapéu fica SÓ com o título — os botões descem para as faixas laterais e não
     podem aparecer duas vezes ("está colocando duas vezes os mesmos botões"). */
  chapeu.append(h);
  /* REMOVIDO "janela" desta div: ela colide com a classe .janela das células da grade. */
  const caixa = document.createElement('div'); caixa.className = 'duplo-video';
  /* Feature 012, item 2: SEM controles nativos do <video> — os controles são os nossos (acima). */
  const v0 = document.createElement('video'); v0.className = 'video-trecho na-tela';
  v0.controls = false; v0.playsInline = true; v0.preload = 'auto';
  const v1 = document.createElement('video'); v1.className = 'video-trecho';
  v1.controls = false; v1.playsInline = true; v1.preload = 'auto';
  caixa.append(v0, v1);
  /* 017 (dono, 03/12/2026): "como acaba sobrando bastante espaço nas laterais, podemos utilizar esse espaço
     para botões de comando como +10s e -10s, dentre outros". A barra de reprodução SAI do rodapé e os
     MESMOS botões passam a viver nas duas faixas pretas ao lado da imagem (o letterbox do
     `object-fit:contain`): a coluna da ESQUERDA leva o transporte (pausa, −10 s, +10 s, volume) e a da
     DIREITA, os comandos da tela (tela cheia, baixar o trecho, voltar). O progresso e os tempos saíram — o
     lugar da barra é a fita, que já marca o trecho. */
  const esq = document.createElement('div'); esq.className = 'controles-laterais esq';
  const dir = document.createElement('div'); dir.className = 'controles-laterais dir';
  const volta10 = document.createElement('button'); volta10.className = 'pil'; volta10.textContent = '−10 s';
  volta10.setAttribute('data-papel', 'volta10'); volta10.setAttribute('aria-label', 'Voltar 10 segundos');
  const avanca10 = document.createElement('button'); avanca10.className = 'pil'; avanca10.textContent = '+10 s';
  avanca10.setAttribute('data-papel', 'avanca10'); avanca10.setAttribute('aria-label', 'Avançar 10 segundos');
  const volume = document.createElement('button'); volume.className = 'pil'; volume.textContent = '🔊';
  volume.setAttribute('data-papel', 'volume'); volume.setAttribute('aria-label', 'Ligar/desligar o som');
  esq.append(play, volta10, avanca10, volume);
  dir.append(cheia, baixarTrecho, voltar);
  caixa.append(esq, dir);
  /* O `pintarBarra` virou a MEDIDA das faixas laterais (é ela que decide a largura das colunas de botões). */
  const pintarBarra = () => ajustarLaterais();
  const estado = document.createElement('div'); estado.className = 'estado-trecho';
  /* 036 (dono, 09/12/2026): o estado do trecho é um AVISO, não um parágrafo mudo — o leitor de tela o
     anuncia quando ele muda ("pedindo o trecho…", "chegando do bordo…"). */
  estado.setAttribute('role', 'status'); estado.setAttribute('aria-live', 'polite');
  const acoes = document.createElement('div'); acoes.className = 'acoes-trecho';
  /* O `estado` (sem bytes / erro / o barco não respondeu) OCUPA O LUGAR da caixa quando não há imagem e
     fica VAZIO (e sem altura) quando o trecho está no ar — é o aviso, não uma linha fixa de rodapé. */
  cx.append(chapeu, caixa, estado, acoes);
  PLAYER = { cx: cx, h: h, caixa: caixa, vids: [v0, v1], ativo: 0, arq: null, estado: estado, acoes: acoes,
             btnPlay: play, btnBaixar: baixarTrecho, volume: volume, esq: esq, dir: dir,
             pintarBarra: pintarBarra };
  v0.addEventListener('ended', () => aoTerminarSlot(0));
  v1.addEventListener('ended', () => aoTerminarSlot(1));
  /* Atualiza o botão de play/pausa quando o vídeo tocar/pausar (pelo navegador ou pelo usuário). */
  const atualizarPlay = () => {
    /* O PLAYER PODE JÁ TER FECHADO QUANDO O EVENTO CHEGA (medido na prova 016, 02/12/2026: fechar o trecho
       tira os <video> da tela, mas o `pause` que a remoção dispara chega depois — `PLAYER` já é null e o
       handler estourava `Cannot read properties of null (reading 'vids')` no console do cliente). */
    if (!PLAYER) return;
    const v = PLAYER.vids[PLAYER.ativo];
    if (v && play) {
      play.textContent = v.paused ? '▶' : '❚❚';
      play.setAttribute('aria-label', v.paused ? 'Continuar' : 'Pausar');
    }
  };
  for (const v of [v0, v1]) {
    v.addEventListener('play', atualizarPlay); v.addEventListener('pause', atualizarPlay);
    v.addEventListener('timeupdate', pintarBarra); v.addEventListener('loadedmetadata', pintarBarra);
    v.addEventListener('durationchange', pintarBarra);
  }
  const comVideo = (fn) => { const v = PLAYER && PLAYER.vids[PLAYER.ativo]; if (v) fn(v); };
  /* PÕE O BLOCO (o anterior) no player e leva o `<video>` ao ponto pedido — o caminho do RECUO do `pulo`.
     Reusa o mesmo caminho do clique no bloco (`tocarTrecho`) e busca o ponto quando o metadado chega, a
     mesma espera do `usarSlot`. A agulha volta a ser do FILME: quem manda no pulo é o vídeo. */
  const irParaBloco = (bloco, off) => {
    S.agulhaDoUsuario = false;
    tocarTrecho(bloco.camera_id, bloco.arquivo);
    /* O BLOCO PODE AINDA NAO ESTAR MONTADO (o pedido do bloco de cima pode estar chegando): a busca
       espera o `<video>` MOSTRAR o bloco pedido e o metadado chegar — e só então busca o ponto. Sem
       isto, o seek caía num `<video>` sem o bloco e o quadro voltava ao 0 (medido na prova 038). */
    let tentativas = 0;
    const busca = () => {
      const P = PLAYER; if (!P) return;
      const v = P.vids[P.ativo];
      const pronto = v && v.dataset.arquivo === bloco.arquivo && v.readyState >= 1;
      if (!pronto) { if (++tentativas < 60) setTimeout(busca, 250); return; }
      try { v.currentTime = Math.max(0, off); } catch (e) { if (++tentativas < 60) setTimeout(busca, 250); return; }
      const pr = v.play(); if (pr && pr.catch) pr.catch(() => { /* o autoplay pode esperar o gesto */ });
    };
    busca();
    pintarBarra();
  };
  /* O PULO ±10 s ATRAVESSA A BORDA DO BLOCO (038, dono 09/12/2026: "o botão '-10s' não está funcionando
     corretamente, o máximo que ele retorna é até o final do bloco atual"). O `<video>` carrega UM bloco
     (~60 s): o `currentTime` vive de 0 ao fim DELE e o `Math.max(0, …)` prendia o recuo no início do bloco.
     O `+10 s` já atravessava (o `ended` do bloco emenda no próximo, `aoTerminarSlot`); o RECUO não tinha
     espelho. Agora o recuo que passa do início do bloco vai para o bloco ANTERIOR, descontando o excedente
     (`d + alvo` = quanto falta para trás no bloco de cima) e sem vazar do trecho (nem do dia). */
  const pulo = (seg) => comVideo((v) => {
    const d = isFinite(v.duration) && v.duration > 0 ? v.duration : 0;
    const alvo = (v.currentTime || 0) + seg;
    if (seg < 0 && alvo < 0 && d > 0) {
      const antes = blocoAnteriorDe(S.tocando && S.tocando.arquivo);
      if (antes) { irParaBloco(antes, d + alvo); return; }
    }
    v.currentTime = Math.max(0, Math.min(d || 1e9, alvo)); pintarBarra();
  });
  volta10.addEventListener('click', () => pulo(-10));
  avanca10.addEventListener('click', () => pulo(10));
  /* Sem o `<input range>` do progresso (017), a busca no trecho é a própria fita ("assistir dali"). */
  volume.addEventListener('click', () => comVideo((v) => {
    v.muted = !v.muted; volume.textContent = v.muted ? '🔇' : '🔊';
  }));
  /* A AGULHA ACOMPANHA O VIDEO (dono, 30/11/2026: "a agulha precisa movimentar para acompanhar o andamento
     do video"): o `timeupdate` do <video> que esta' na tela leva o cursor da fita para o minuto que esta'
     tocando. O outro <video> (o oculto, pre-carregando) nao mexe na agulha. */
  v0.addEventListener('timeupdate', () => agulhaDoVideo(0));
  v1.addEventListener('timeupdate', () => agulhaDoVideo(1));
  /* e o rAF, para a agulha não depender do `timeupdate` (que o navegador segura fora de foco) */
  for (const v of [v0, v1]) { v.addEventListener('play', ligarAgulha); v.addEventListener('playing', ligarAgulha); }
  return PLAYER;
}

/* Põe o bloco no slot. `tocar=false` = só PRÉ-CARREGA (não aparece, não toca — é o buffer do próximo). */
function usarSlot(slot, bloco, tocar) {
  const P = PLAYER;
  const v = P.vids[slot];
  const p = pedidoDoTrecho(bloco.camera_id, bloco.arquivo);
  if (!p) return false;
  const url = PRE[bloco.arquivo] || urlDoTrecho(bloco);
  if (!url) return false;
  if (v.dataset.arquivo !== bloco.arquivo || v.dataset.url !== url) {
    v.dataset.arquivo = bloco.arquivo;
    v.dataset.url = url;
    v.dataset.pedido = p.id;
    v.src = url;
    v.load();
    /* BLOCO NOVO NO <video>: A AGULHA VOLTA A SER DELE (feature 021, 03/12/2026). So' quando o video TROCA
       de verdade o bloco que esta' carregado (o dono clicou num bloco com bytes, ou o `aoTerminarSlot` do
       ciclo avancou). Um re-render do MESMO bloco (`desenharTrecho` a cada passada) NAO baixa a bandeira —
       senao a agulha do usuario seria arrancada a cada 2 s. */
    if (tocar) S.agulhaDoUsuario = false;
  }
  if (tocar) {
    /* O TRECHO COMECA NO `de`, NAO NO COMECO DO BLOCO (feature 020, dono 03/12/2026: "a agulha precisa ir
       para esse trecho"). O bloco tem 60 s e o `de` pode cair no MEIO dele (o `de` de 948,40 num bloco de
       948,00): sem a busca, o <video> abria no 0 e o `agulhaDoVideo()` levava a agulha para o INICIO do
       BLOCO — ate' 59 s ao lado do ponto marcado (medido na sonda 027, na VPS: a agulha parava em 948,00
       com o trecho comecando em 948,40). A busca acontece SO' no primeiro bloco do trecho, e so' quando o
       video ainda nao passou do ponto — assim o `aoTerminarSlot`/a troca de aba nao arrastam o video de
       volta para o `de` a cada volta do ciclo. */
    if (S.selecao) {
      const lim = limitesDoTrecho(S.blocosDoDia);
      /* O `S.tocando` SO' TEM `camera_id`+`arquivo` (nao tem `inicio`): o minuto de inicio vem do catalogo do
         dia, por `arquivo`. Sem isto o `off` saia de `minutosDoISO(undefined)` (bug medido: seek no fim). */
      const doCatalogo = (S.blocosDoDia || []).find((b) => b.arquivo === bloco.arquivo);
      const iniMin = minutosDoISO(doCatalogo ? doCatalogo.inicio : bloco.inicio);
      if (lim && lim.primeiro.arquivo === bloco.arquivo && Number.isFinite(Number(S.selecao.de))
          && Number.isFinite(iniMin)) {
        const off = Math.max(0, (Number(S.selecao.de) - iniMin) * 60);
        /* A AGULHA VOLTA A SER DO VIDEO QUANDO O SEEK CONCLUI (feature 024, 04/12/2026). O defeito do dono:
           "eu selecionei um trecho, o video esta' rodando, mas a agulha esta' parada" — quando o trecho cai
           no bloco que JA' esta' carregado, o bloco nao troca, a bandeira `S.agulhaDoUsuario` (feature 021)
           nunca baixa e o `agulhaDoVideo` fica congelado. Baixar no `seeked` (o instante em que o video
           alcanca o ponto clicado) devolve a agulha ao filme SEM arranca-la do clique antes da hora. */
        const soltar = () => { S.agulhaDoUsuario = false; };
        if (off > 0.25) {
          const buscar = () => {
            try {
              if (v.currentTime < off - 0.5) v.currentTime = off;
            } catch (e) { /* o metadado ainda nao chegou: o `loadedmetadata` chama de novo */ }
          };
          v.addEventListener('seeked', soltar, { once: true });
          if (v.readyState >= 1) buscar();
          else v.addEventListener('loadedmetadata', buscar, { once: true });
        } else {
          soltar();   /* ja' estamos no inicio do trecho: nada a buscar */
        }
      }
    }
    P.vids[1 - slot].classList.remove('na-tela');
    v.classList.add('na-tela');
    P.ativo = slot;
    const pr = v.play(); if (pr && pr.catch) pr.catch(() => { /* o autoplay pode esperar o gesto */ });
  }
  return true;
}

/* O PLAYER VOLTA AO INICIO DO TRECHO NO CICLO (feature 025, dono 04/12/2026: *"a agulha continua retornando
   fora do trecho selecionado quando o finaliza"*). O `usarSlot()` so' busca o `de` quando ELE poe o bloco no
   <video>; no ciclo dentro de UM BLOCO SO' o `desenharTrecho` ve o MESMO `arquivo` e nem chama o `usarSlot`
   — o <video> ficava no FIM do bloco, parado, e a agulha voltava FORA do trecho (medido na prova 025:
   `de`=904,70, a agulha em 904,87 com o video parado em 60 s). Aqui o seek acontece SEMPRE na volta do ciclo,
   no <video> que esta' na tela, e o filme volta a tocar. Roda SO' no ciclo — um re-render do mesmo bloco no
   MEIO do trecho nao pode arrastar o video de volta ao `de` (regra da feature 020). */
function voltarAoInicioDoTrecho() {
  const P = PLAYER;
  const lim = limitesDoTrecho(S.blocosDoDia);
  if (!P || !lim || !S.selecao) return;
  const v = P.vids[P.ativo];
  const b = (S.blocosDoDia || []).find((x) => x.arquivo === lim.primeiro.arquivo);
  const iniMin = b ? minutosDoISO(b.inicio) : NaN;
  if (!v || !Number.isFinite(Number(S.selecao.de)) || !Number.isFinite(iniMin)) return;
  const off = Math.max(0, (Number(S.selecao.de) - iniMin) * 60);
  S.agulhaDoUsuario = false;                 // o filme volta a mandar na agulha
  const ir = () => {
    try { v.currentTime = off; } catch (e) { return; }
    const pr = v.play(); if (pr && pr.catch) pr.catch(() => { /* autoplay pode esperar o gesto */ });
  };
  if (v.readyState >= 1) ir();
  else v.addEventListener('loadedmetadata', ir, { once: true });
}

/* Um bloco acabou: emenda no PRÓXIMO (D5). Se o próximo já está pré-carregado no slot oculto, isso é
   TROCA DE VISIBILIDADE (sem recarregar) — é isto que tira a pausa "para carregar". */
function aoTerminarSlot(slot) {
  const P = PLAYER;
  if (!P || slot !== P.ativo || !S.tocando) return;
  const proximo = proximoBlocoDe(S.tocando.arquivo);
  if (!proximo) return;                       // fim da linha: para na última imagem
  S.tocando = { camera_id: proximo.camera_id, arquivo: proximo.arquivo };
  /* A VOLTA DO CICLO (feature 025, 04/12/2026). Quando o proximo e' o PRIMEIRO bloco do trecho, o <video>
     tem de VOLTAR ao `de` — inclusive quando o bloco NAO troca de <video> (trecho dentro de um bloco so',
     em que o `desenharTrecho` nem chama o `usarSlot`). O seek explicito esta' abaixo. */
  const lim0 = limitesDoTrecho(S.blocosDoDia);
  const voltaAoInicio = !!(lim0 && lim0.primeiro.arquivo === proximo.arquivo);
  const oculto = 1 - P.ativo;
  if (P.vids[oculto].dataset.arquivo === proximo.arquivo) {
    P.arq = proximo.arquivo;                  // troca: o próximo JÁ está no oculto
    usarSlot(oculto, proximo, true);
  } else {
    desenharTrecho();                         // ainda não chegou: o caminho normal decide
  }
  if (voltaAoInicio) voltarAoInicioDoTrecho();  // o seek de volta ao `de` (feature 025)
  const depois = proximoBlocoDe(proximo.arquivo);
  if (depois) preBuscar(depois);              // a pre-busca continua avancando
  pintaEstadoDoTrecho();
}

/* O FIM DO TRECHO MARCADO, NO `ate` (feature 022, dono 03/12/2026: "quando a agulha chega ao final do
   trecho marcado, ela deveria retornar ao inicio do trecho, mas ela passa alguns segundos e somente depois
   retorna ao inicio do trecho"). O `aoTerminarSlot` so' avanca quando o BLOCO termina — e o `ate` marcado
   quase nunca cai na borda do bloco: o player tocava ate' o fim do ultimo bloco, ALÉM do trecho. Medido na
   sonda 031f (VPS, `ate`=11:48:49 no bloco de 11:48): a agulha ia ate' 11:48:59,85 — 10,6 s de sobra.
   Aqui, ao alcancar o `ate` dentro do ULTIMO bloco do trecho, a troca para o PRIMEIRO bloco acontece NA
   HORA (o `aoTerminarSlot` faz o ciclo D-1). Devolve `true` quando dispara, para o `agulhaDoVideo()` nao
   reescrever a agulha com a posicao velha no mesmo quadro. Sem trecho marcado, nao faz nada. */
function pararNoAte(slot) {
  const P = PLAYER;
  if (!P || slot !== P.ativo || !S.tocando || !S.selecao) return false;
  const lim = limitesDoTrecho(S.blocosDoDia);
  if (!lim || lim.ultimo.arquivo !== S.tocando.arquivo) return false;   // so' o ULTIMO bloco do trecho
  const v = P.vids[slot];
  const bloco = (S.blocosDoDia || []).find((b) => b.arquivo === S.tocando.arquivo);
  const iniMin = bloco ? minutosDoISO(bloco.inicio) : NaN;
  const ate = Number(S.selecao.ate);
  if (!v || !Number.isFinite(iniMin) || !Number.isFinite(v.currentTime) || !Number.isFinite(ate)) return false;
  if (iniMin + v.currentTime / 60 < ate - 0.03) return false;
  aoTerminarSlot(slot);                       // ciclo D-1: volta ao PRIMEIRO bloco do trecho
  return true;
}

/* A AGULHA (o cursor da fita) SEGUE O VIDEO (dono, 30/11/2026: "a agulha precisa movimentar para
   acompanhar o andamento do video"). O minuto da agulha = o inicio do BLOCO que esta' tocando + o
   `currentTime` do <video>. Move so' o cursor (leve); quando ele sai da janela do zoom, redesenha a fita
   para recentralizar. Nao mexe no `S.tocando` nem pede nada ao bordo. */
function agulhaDoVideo(slot) {
  if (!PLAYER || slot !== PLAYER.ativo || !S.tocando) return;
  if (S.tela !== 'gravacoes') return;
  /* CHEGOU AO `ate` MARCADO: volta ao PRIMEIRO bloco do trecho JÁ (feature 022). Roda ANTES da bandeira
     da agulha do usuario: o fim do trecho manda, mesmo com a agulha posicionada por um clique. */
  if (pararNoAte(slot)) return;
  /* ENQUANTO A AGULHA E' DO USUARIO, O VIDEO NAO PUXA (feature 021, 03/12/2026). Um clique na fita poe o
     cursor onde o dono apontou e SO' TROCA o bloco do <video> quando o bloco apontado tem bytes; enquanto
     isso nao acontece, o video que esta' tocando NAO pode arrastar a agulha de volta. Quando o bloco troca,
     o `usarSlot()` baixa esta bandeira e a agulha volta a acompanhar o filme. */
  if (S.agulhaDoUsuario) return;
  const v = PLAYER.vids[slot];
  const bloco = (S.blocosDoDia || []).find((b) => b.arquivo === S.tocando.arquivo);
  const iniMin = bloco ? minutosDoISO(bloco.inicio) : NaN;
  if (!Number.isFinite(iniMin) || !v || !Number.isFinite(v.currentTime)) return;
  const minuto = iniMin + v.currentTime / 60;
  S.cursor = minuto;
  const janela = Number(S.fitaJanela) || 1440;
  const ini = Number.isFinite(S.fitaIni) ? S.fitaIni : 0;
  const p = ((minuto - ini) / janela) * 100;
  const cur = $('ldd-cursor');
  if (cur && p >= -1 && p <= 101) {
    cur.style.left = p + '%';
    const rotulo = cur.querySelector('b');
    if (rotulo) rotulo.textContent = hhmmss(minuto);
  } else {
    desenharLinhaDoDia();                     // saiu da janela: o redesenho recentraliza
  }
}

/* O PASSO PRÓPRIO DA AGULHA (dono, 01/12/2026: "a agulha se mova por segundos"): o `timeupdate` do
   <video> chega ~4x/s, mas o navegador o segura quando o vídeo perde o foco. Enquanto o <video> ATIVO
   toca, um `requestAnimationFrame` mantém a agulha no segundo e o relógio `hh:mm:ss` andando; para
   sozinho quando o vídeo pausa, termina, ou a tela sai de Gravações. */
let AGULHA_RAF = 0;
function animarAgulha() {
  AGULHA_RAF = 0;
  if (!PLAYER || !S.tocando || S.tela !== 'gravacoes') return;
  const v = PLAYER.vids[PLAYER.ativo];
  if (!v || v.paused || v.ended) return;
  agulhaDoVideo(PLAYER.ativo);
  AGULHA_RAF = window.requestAnimationFrame(animarAgulha);
}
function ligarAgulha() {
  if (!AGULHA_RAF) AGULHA_RAF = window.requestAnimationFrame(animarAgulha);
}

/* O estado (chegando/pronto/erro) e as ações (baixar/pedir de novo) do trecho atual. */
function pintaEstadoDoTrecho() {
  const P = PLAYER;
  if (!P || !S.tocando) return;
  const t = S.tocando;
  const p = pedidoDoTrecho(t.camera_id, t.arquivo);
  /* O TETO DO PEDIDO E' O DO SERVIDOR (10 min, o mesmo que fecha a linha como `sem_resposta`). */
  const TETO_DO_PEDIDO_S = 600;
  const t0 = (S.pedidoEm || {})[t.camera_id + '|' + t.arquivo];
  const segEsperando = t0 ? Math.max(0, (Date.now() - t0) / 1000) : null;
  const venceu = !p && segEsperando !== null && segEsperando > TETO_DO_PEDIDO_S;
  const pronto = p && p.estado === 'enviado';
  const parcial = (p && p.parcial_bytes) || 0;
  const temBytes = trechoTemBytes(p);
  P.caixa.classList.toggle('oculto', !temBytes);      // sem bytes não há o que mostrar (007)
  P.estado.classList.toggle('aviso', !!(p && p.estado === 'erro'));
  if (!p) {
    /* A ESPERA DIZ O QUE ESPERA (dono, 18/12/2026, verbatim: "posicionei a agulha na fita, e demora muito
       o retorno, na verdade eu nem sei se esta realmente funcionando"). Medido no VPS no mesmo dia: os
       ultimos 3 pedidos viraram `enviado` em 4, 5 e 6 s, e o servidor fecha o pedido vencido em 10 min
       (`sem_resposta`). Aqui a tela mostra o tempo decorrido e o teto - e, passado o teto, para de
       parecer que esta' so' demorando. */
    if (segEsperando > TETO_DO_PEDIDO_S) {
      P.estado.textContent = 'o computador de captura não respondeu em ' + Math.round(TETO_DO_PEDIDO_S / 60)
        + ' min — o pedido venceu (' + textoDeEspera(segEsperando) + '). Peça de novo.';
    } else {
      P.estado.textContent = 'pedindo o trecho ao computador de captura…'
        + (segEsperando === null ? '' : textoDeEspera(segEsperando))
        + ' — os últimos pedidos responderam em poucos segundos; o pedido vence em '
        + Math.round(TETO_DO_PEDIDO_S / 60) + ' min';
    }
  } else if (p.estado === 'erro') {
    const velho = /SPS\/PPS/i.test(p.motivo || '');
    P.estado.textContent = velho
      ? 'este trecho é anterior à correção do gravador (o bloco saiu sem SPS/PPS) e não abre em nenhum '
        + 'player — os blocos gravados a partir da atualização do PC de captura já tocam.'
      : 'o bordo não conseguiu enviar este trecho: ' + (p.motivo || 'motivo não informado');
  } else if (p.estado === 'sem_resposta') {
    P.estado.textContent = 'o bordo não respondeu ainda — as imagens continuam no HD da embarcação.';
  } else {
    /* 017 (dono, 03/12/2026, com a imagem da linha recortada): a frase "trecho marcado na fita … · N MB —
       guardado no lado terra · o streaming só se mantém enquanto você está acompanhando" SAI da tela — ela
       era a linha de rodapé que comia o espaço da imagem, e o trecho marcado já está na fita. O aviso fica
       só quando o trecho AINDA NÃO está no ar (chegando/enviando). */
    P.estado.textContent = pronto
      ? ''
      : (parcial > 0
         ? ('chegando do bordo em tempo real: já recebi ' + emMB(parcial)
            + (p.bytes > parcial ? (' de ' + emMB(p.bytes)) : '')
            + textoDaBanda(p)
            + ' — o vídeo toca o que chegou e continua buscando' + textoDeEspera(p.ha_segundos))
         : ('o bordo está enviando este trecho' + (p.bytes > 0 ? (' (' + emMB(p.bytes) + ')') : '')
            + textoDaBanda(p)
            + ' — o vídeo abre assim que os primeiros bytes chegarem' + textoDeEspera(p.ha_segundos)));
  }
  limpar(P.acoes);
  /* O "baixar" do trecho mora no CABEÇALHO ("baixar o trecho (N min)"), como no mockup congelado da 013:
     aqui embaixo só fica o "pedir de novo" dos casos em que repetir pode dar outro resultado. */
  /* "pedir de novo" SÓ quando repetir pode dar outro resultado. Bloco sem SPS/PPS está perdido: insistir
     é mentir para o cliente (dono, 30/11/2026). */
  const perdido = p && p.estado === 'erro' && /SPS\/PPS/i.test(p.motivo || '');
  if (venceu || (p && (p.estado === 'sem_resposta' || (p.estado === 'erro' && !perdido)))) {
    const r = document.createElement('button'); r.className = 'pil'; r.textContent = 'pedir de novo';
    r.addEventListener('click', () => pedirTrechoDoHd(t.camera_id, t.arquivo, null));
    P.acoes.appendChild(r);
  }
}

/* A BANDA MEDIDA DO TRECHO (feature 018, dono, 03/12/2026: "quando estou vendo as gravacoes do HD nao
   estou tendo a medicao da banda utilizada"). O numero vem do SERVIDOR (`kbps_agora`/`kbps_medio`), medido
   sobre os bytes que CHEGARAM — nunca sobre o alvo declarado pelo admin. Vazio quando nao ha o que medir. */
function textoDaBanda(p) {
  if (!p) return '';
  const agora = Number(p.kbps_agora) || 0;
  const medio = Number(p.kbps_medio) || 0;
  const n = (v) => v.toLocaleString('pt-BR');
  if (agora > 0) return ' · ' + n(agora) + ' kbps agora';
  if (medio > 0) return ' · ' + n(medio) + ' kbps';
  return '';
}

/* O PALCO VAZIO (feature 019): sem trecho, o palco continua ocupando o lugar dele — só muda o conteúdo.
   É isto que impede a fita de subir/descer a cada clique (o "tamanho da tela variando" do dono). */
function montarVazio(cx) {
  if (cx.dataset.vazio === '1' && cx.querySelector('.duplo-video')) return;
  limpar(cx);
  cx.classList.remove('oculto');
  const chapeu = document.createElement('div'); chapeu.className = 'chapeu-trecho';
  const h = document.createElement('h2'); h.id = 'hd-trecho-h'; h.textContent = 'Reprodução do trecho';
  chapeu.append(h);
  const caixa = document.createElement('div'); caixa.className = 'duplo-video vazio';
  const nota = document.createElement('div'); nota.className = 'vazio-trecho';
  nota.textContent = 'clique na fita para assistir a partir dali · arraste para marcar o trecho';
  caixa.append(nota);
  cx.append(chapeu, caixa);
  cx.dataset.vazio = '1';
}

function desenharTrecho() {
  const cx = $('hd-trecho');
  if (!cx) return;
  const t = S.tocando;
  if (!t) {
    /* O PALCO NÃO PODE SUMIR (feature 019, dono 03/12/2026: "o tamanho da tela fica variando quando tento
       fazer a seleção, o que atrapalha"). Antes, sem trecho o palco era `display:none` e a fita SUBIA para
       o topo; quando o cliente clicava na fita, o palco abria e a fita DESCAVA 475 px (medido na sonda 024:
       `top` 154 → 629) — o arrasto seguinte caía fora da trilha e não marcava nada. Agora o palco SEMPRE
       ocupa o lugar dele: vazio, ele diz o que fazer; com trecho, ele toca. A fita fica no MESMO lugar. */
    PLAYER = null;
    montarVazio(cx);
    desenharAbas();
    return;
  }
  cx.classList.remove('oculto');
  delete cx.dataset.vazio;
  /* Feature 012: quando o player abre, esconde as listas (elas voltam quando o player fechar). */
  desenharAbas();
  const P = montarPlayer(cx);
  ajustarLaterais();      // 017: as colunas de botões vivem na sobra lateral medida da caixa do vídeo
  const p = pedidoDoTrecho(t.camera_id, t.arquivo);
  const proximo = proximoBlocoDe(t.arquivo);
  const quando = quandoDoBloco(t.arquivo);
  P.h.textContent = 'Reprodução do trecho · ' + (quando ? (quando.dia + ' ' + quando.hora)
                                                       : tituloDoArquivo(t.arquivo));
  if (P.btnBaixar) {
    /* R-C04 (dono, 02/12/2026): "baixar o trecho" baixa O TRECHO MARCADO na fita. Se não há marcação,
       baixa o que está tocando — e o rótulo com o tamanho NUNCA sai vazio (o dono viu a pílula vazia).
       O BOTÃO NÃO PODE OFERECER UM LINK QUE NÃO BAIXA (dono, 02/12/2026, sobre a 0.48.0: "o botão de baixar
       o trecho também não funciona"): `/api/hd/baixar` responde 404 "trecho não está pronto em terra" para
       o pedido que ainda não chegou — e o `href` era escrito assim que o pedido existia, pronto ou não. O
       `href` passa a existir SÓ quando o trecho está em terra; sem ele, o botão diz o que falta ("aguardando
       o barco") e o clique pede o trecho ao bordo (o DOM do botão não pode ser um beco sem saída).
       O rótulo diz o tamanho do arquivo que o botão entrega — antes ele mostrava os minutos do trecho
       MARCADO ao lado do pedido de UM bloco (marcar 3 min e receber 1 min é o "não funciona" do dono). */
    const marcado = S.selecao ? blocoDaSelecao(S.blocosDoDia || [], S.selecao) : null;
    const pMarcado = marcado ? pedidoDoTrecho(marcado.camera_id, marcado.arquivo) : null;
    /* SEM PEDIDO NÃO HÁ ARQUIVO PARA BAIXAR (prova 015, 02/12/2026): marcado o trecho, o pedido dele é feito
       aqui — senão o "baixar o trecho" abria o trecho que está tocando, ou pior, ficava sem destino nenhum.
       Para o cliente, marcar na fita é pedir o trecho. */
    if (marcado && !pMarcado) pedirSeFalta(marcado.camera_id, marcado.arquivo);
    const pBaixar = marcado ? pMarcado : p;
    const pronto = !!(pBaixar && pBaixar.estado === 'enviado');
    if (pronto) {
      P.btnBaixar.href = '/api/hd/baixar?id=' + encodeURIComponent(pBaixar.id);
      P.btnBaixar.removeAttribute('aria-disabled');
    } else {
      P.btnBaixar.removeAttribute('href');
      P.btnBaixar.setAttribute('aria-disabled', 'true');
    }
    const fx = faixaDoBloco((marcado || t).arquivo);
    P.btnBaixar.textContent = 'baixar o trecho' + (fx ? (' (' + fx.min + ')') : '')
      + (pronto ? '' : ' — aguardando o barco');
  }
  if (!p) pedirSeFalta(t.camera_id, t.arquivo);
  /* A ORDEM do PRÓXIMO bloco vai CEDO (não no fim do atual) — o bordo já começa a mandar. */
  if (proximo) pedirSeFalta(proximo.camera_id, proximo.arquivo, 'cache');
  /* O VIZINHO ANTERIOR também (D6/069, aprovado 18/12/2026): o dono pediu os DOIS lados no cache de sessão
     — 1 para cada lado, em cache, que sai sozinho e não entra na lista de ninguém. ISTO É SÓ DA TELA
     "Gravado do HD": a transmissão ao vivo não tem vizinho nem cache. */
  const anterior = blocoAnteriorDe(t.arquivo);
  if (anterior && anterior.arquivo !== t.arquivo) pedirSeFalta(anterior.camera_id, anterior.arquivo, 'cache');
  const temBytes = trechoTemBytes(p);
  const alvo = P.vids[P.ativo].dataset.arquivo === t.arquivo ? P.ativo : 1 - P.ativo;
  /* O <video> QUEBROU (erro de mídia pegajoso): refaz o elemento — só quando o trecho já tem bytes e
     dentro do limite de tentativas. É a recuperação do caso do dono (007). */
  const quebrado = P.vids[alvo].dataset.arquivo === t.arquivo && !!P.vids[alvo].error
    && (TENTATIVAS[t.arquivo] || 0) < MAX_TENTATIVAS;
  if (temBytes && (P.arq !== t.arquivo || quebrado)) {
    if (quebrado) TENTATIVAS[t.arquivo] = (TENTATIVAS[t.arquivo] || 0) + 1;
    P.arq = t.arquivo;
    const oculto = 1 - P.ativo;
    if (P.vids[oculto].dataset.arquivo === t.arquivo) usarSlot(oculto, t, true);
    else usarSlot(P.ativo, t, true);
  } else if (temBytes && P.pausadoPelaTela) {
    /* VOLTOU PARA A TELA: retoma o trecho que estava aberto (a pausa foi da troca de tela, nao do cliente). */
    P.pausadoPelaTela = false;
    const v = P.vids[P.ativo];
    if (v) { const pr = v.play(); if (pr && pr.catch) pr.catch(() => { /* autoplay pode esperar o gesto */ }); }
  }
  /* A PRÉ-BUSCA do próximo: baixa o bloco inteiro e o deixa pronto no <video> oculto. */
  if (proximo) {
    const livre = 1 - P.ativo;
    if (P.vids[livre].dataset.arquivo !== t.arquivo) {
      preBuscar(proximo).then((url) => {
        if (!PLAYER || PLAYER !== P) return;
        if (!S.tocando || S.tocando.arquivo !== t.arquivo) return;   // o cliente mudou de bloco: não pisa
        if (P.vids[livre].dataset.arquivo === t.arquivo) return;
        if (url) usarSlot(livre, proximo, false);
      });
    }
  }
  pintaEstadoDoTrecho();
}

/* O cliente clicou na fita (ou num trecho): o trecho é pedido ao bordo (se ainda não foi) e o player abre
   na hora. O buffer do PRÓXIMO bloco já começa aqui. */
function tocarTrecho(camera_id, arquivo) {
  S.tocando = { camera_id: camera_id, arquivo: arquivo };
  /* O TRECHO ABRE NA ABA ONDE ELE VIVE (prova 015, 02/12/2026): a fita e o player são a aba "Linha do
     tempo". Aberto o trecho da lista do HD, a tela vai para a fita — senão o vídeo tocaria numa aba onde a
     janela do player está fora de cena. */
  S.abaGravacoes = 'linha';
  if (!pedidoDoTrecho(camera_id, arquivo)) pedirSeFalta(camera_id, arquivo);
  desenharTrecho();
}



/* BLOCO 2 — o que já chegou EM TERRA nas transmissões (o vídeo que passou pela rede). Nada é apagado
   do histórico; o cliente baixa o arquivo que sobrou de cada sessão. */
function blocoDeTerra() {
  const feitas = (((S.transmissao || {}).historico) || []).filter((x) => x.gravacao && x.gravacao.tem);
  const eu = (S.usuario || {}).email;
  return {
    titulo: 'Suas gravações · o que você gravou no ao vivo',
    sub: 'As gravações que VOCÊ pediu pelo quadro da câmera, na tela ao vivo. Elas saem do lado terra '
         + 'quando você deixa a tela (é a regra) — aqui é onde elas ficam enquanto isso e onde se baixa.',
    colunas: [
      { rotulo: 'Quando', campo: 'quando' },
      { rotulo: 'Câmera', campo: 'camera' },
      { rotulo: 'Quem', campo: 'quem' },
      { rotulo: 'Durou', campo: 'durou' },
      { rotulo: 'Tamanho', campo: 'tamanho' },
      /* o ESTADO de cada sessao era a coluna da tela "Transmitir" (que saiu do cliente na 0.20.0):
         a informacao nao se perde — ela entra aqui, junto do arquivo que sobrou dela. */
      { rotulo: 'Estado', campo: 'estado' },
      { rotulo: 'Gravação', valor: (l) => l.baixar },
    ],
    linhas: feitas.map((x) => ({
      quando: (x.criada_em || '').replace('T', ' ').slice(0, 19),
      camera: rotuloDe(x.camera_id),
      quem: x.usuario_email || '',
      durou: duracaoDa(x),
      tamanho: emMB((x.gravacao || {}).bytes),
      estado: textoDaSessao(x, eu),
      baixar: (() => {
        const a = document.createElement('a');
        a.href = '/api/gravacoes/' + encodeURIComponent(x.id);
        a.textContent = 'baixar';
        return a;
      })(),
    })),
    vazio: 'Nenhuma gravação ainda. Grave pelo quadro da câmera na tela ao vivo — a gravação fica no lado terra e não é apagada.',
  };
}

/* AS ABAS DA TELA DE GRAVAÇÕES (feature 012, item 5 — dono, 02/12/2026): "Gravado do HD" (os trechos
   tirados do HD do bordo, guardados no terra por 7 dias — baixar não apaga) e "Gravado ao Vivo" (o que o
   cliente gravou na tela ao vivo). Cada aba mostra a lista dela e esconde a outra. */
/* O INÍCIO DO BLOCO pelo nome do arquivo (`bloco-YYYYMMDD-HHMMSS-<camera>.mp4`) — a tela escreve a data e a
   hora do trecho (feature 013, o front do mockup congelado). */
function quandoDoBloco(arquivo) {
  const m = /bloco-(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})(\d{2})/.exec(String(arquivo));
  return m ? { dia: `${m[3]}/${m[2]}/${m[1]}`, hora: `${m[4]}:${m[5]}:${m[6]}`,
               ddmm: `${m[3]}/${m[2]}`,
               inicio: new Date(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +m[6]) } : null;
}

/* A FAIXA do trecho: o bloco do bordo tem BLOCO_SEGUNDOS = 60, entao o trecho vai de X a X+60s. */
function faixaDoBloco(arquivo) {
  const q = quandoDoBloco(arquivo);
  if (!q) return null;
  const fim = new Date(q.inicio.getTime() + 60 * 1000);
  const hh = (d) => [d.getHours(), d.getMinutes(), d.getSeconds()].map((n) => String(n).padStart(2, '0')).join(':');
  return { de: hh(q.inicio), ate: hh(fim), min: '1 min', dia: q.ddmm };
}

/* O PRAZO DE GUARDA do trecho em terra (7 dias). O `criado_em` JA' VEM COM OFFSET (`em_iso` no api.py): somar
   "Z" nele dava `guarda até Invalid Date` — o defeito medido na 013. */
function prazoDeGuarda(criadoEm) {
  const t = Date.parse(String(criadoEm || '').replace(' ', 'T'));
  if (isNaN(t)) return '';
  const d = new Date(t + 7 * 24 * 60 * 60 * 1000);
  const p2 = (n) => String(n).padStart(2, '0');
  return `${p2(d.getDate())}/${p2(d.getMonth() + 1)}/${d.getFullYear()} ${p2(d.getHours())}:${p2(d.getMinutes())}`;
}

/* AS ABAS DA TELA DE GRAVAÇÕES (feature 012, item 5 — e feature 013, dono 02/12/2026: "nas outras abas são as
   listas"): "Linha do tempo" (a fita do dia — e' a aba INICIAL), "Gravado do HD" (os trechos tirados do HD do
   bordo, guardados no terra por 7 dias — baixar não apaga) e "Gravado ao Vivo" (o que o cliente gravou na tela
   ao vivo). Nas duas abas de lista a janela do player/fita sai de cena; com um trecho aberto ela volta (o player
   por cima, como no mockup). */
function desenharAbas() {
  const barraAbas = $('grav-abas');
  if (!barraAbas) return;
  const abaLinha = barraAbas.querySelector('[data-aba="linha"]');
  const abaHd = barraAbas.querySelector('[data-aba="hd"]');
  const abaVivo = barraAbas.querySelector('[data-aba="vivo"]');
  const listaHd = $('grav-lista-hd');
  const listaVivo = $('grav-lista-vivo');
  const janela = $('hd-janela-player');
  if (!abaLinha || !abaHd || !abaVivo || !listaHd || !listaVivo) return;

  /* A aba INICIAL e' a "Linha do tempo" (dono, 02/12/2026: "a aba de linha do tempo que e' a inicial"). */
  if (!S.abaGravacoes) S.abaGravacoes = 'linha';

  abaLinha.classList.toggle('on', S.abaGravacoes === 'linha');
  abaHd.classList.toggle('on', S.abaGravacoes === 'hd');
  abaVivo.classList.toggle('on', S.abaGravacoes === 'vivo');

  /* A JANELA DO PLAYER É A DA ABA "LINHA DO TEMPO" — E AS LISTAS NÃO SOMEM POR CAUSA DELA (prova 015,
     02/12/2026): até a 0.47.0, `playerAberto` escondia as duas listas e mantinha a janela em cima, então
     com um trecho aberto — exatamente o estado do print do dono — clicar em "Gravado do HD" ou "Gravado ao
     Vivo" não mostrava nada (medido: estado `linha→hd→vivo`, tela igual, listas ocultas). Cada aba agora
     manda na sua parte: a fita mora na "Linha do tempo", cada lista na sua aba. */
  const playerAberto = !!S.tocando;
  /* A TELA MANDA NA VISIBILIDADE DA LISTA (defeito medido pelo dono, 18/12/2026: "saí da tela de gravações
     para a de transmissão e o bloco de lista de gravações foi junto"). As condições abaixo só olhavam a ABA
     (`S.abaGravacoes`), que fica grudada na última escolhida: quem saía da aba "Gravado do HD" para o Radar
     ao vivo levava o cartão dos trechos junto — e ele desenhava com os valores da tela viva ("4 embarcações"
     na coluna EMBARCAÇÃO). Fora da tela de gravações, nenhuma lista aparece (nem é desenhada). */
  const naTelaDeGravacoes = S.tela === 'gravacoes';
  if (janela) janela.classList.toggle('oculto', !naTelaDeGravacoes || (S.abaGravacoes !== 'linha' && !playerAberto));
  listaHd.classList.toggle('oculto', !naTelaDeGravacoes || S.abaGravacoes !== 'hd' || playerAberto);
  listaVivo.classList.toggle('oculto', !naTelaDeGravacoes || S.abaGravacoes !== 'vivo' || playerAberto);

  /* Desenha o conteúdo de AMBAS as listas (elas ficam prontas, independente da aba ativa). A lista do "Gravado
     ao Vivo" NÃO é desenhada para o observador (ele não tem essa aba). */
  if (!naTelaDeGravacoes) { limpar(listaHd); limpar(listaVivo); return; }
  desenharListaDoHd();
  if (S.papel !== 'observador') desenharListaDoVivo();
}


/* LISTA "Gravado do HD" (feature 012/013): os trechos GRAVADOS DO HD que vieram para o terra, num cartão com a
   tabela do mockup (embarcação, câmera, trecho, duração, tamanho, guarda até). O acervo do HD do bordo NÃO
   entra aqui (dono, 02/12/2026: *"a" só o que foi gravado do hd*) — ele vive na fita, na aba "Linha do tempo". */
function desenharListaDoHd() {
  const cx = $('grav-lista-hd');
  if (!cx) return;
  const pedidos = ((S.hd || {}).pedidos || []);
  const emb = nomeDaEmbarcacao();
  let html = '<section class="cartao-gravacao"><div class="chapeu-gravacao">'
    + '<div class="t">Gravado do HD · os trechos que você tirou do HD do barco</div>'
    + '<div class="dir"><button class="pil" data-ir-linha="1" type="button">escolher outro trecho no HD</button></div>'
    + '</div>';
  if (!pedidos.length) {
    html += '<div class="nota-gravacao">Nenhum trecho guardado no terra ainda. Vá à aba <b>Linha do tempo</b>, '
      + 'escolha o dia e clique num bloco da fita: o trecho chega em instantes e fica aqui por <b>7 dias</b> — '
      + 'baixar não apaga.</div>';
  } else {
    html += '<table class="tab-gravacao"><thead><tr><th>embarcação</th><th>câmera</th><th>trecho</th><th>duração</th>'
      + '<th>tamanho</th><th>guarda até</th><th></th></tr></thead><tbody>';
    for (const p of pedidos) {
      const q = quandoDoBloco(p.arquivo);
      const faixa = faixaDoBloco(p.arquivo);
      const prazo = prazoDeGuarda(p.criado_em);
      const emVoo = (p.estado === 'pedido' || p.estado === 'pedindo') && !p.trecho;
      const pronto = !!p.trecho;
      const onde = faixa && q ? (q.ddmm + ' ' + faixa.de + ' → ' + faixa.ate) : String(p.arquivo || '');
      html += '<tr>'
        + `<td>${esc(emb || '—')}</td><td>${esc(rotuloDe(p.camera_id))}</td><td>${esc(onde)}</td>`
        + `<td>${esc(faixa ? faixa.min : '—')}</td><td>${esc((emMB(p.bytes || 0) || 'chegando...') + textoDaBanda(p))}</td>`
        + `<td data-guarda="${esc(prazo)}">${esc(prazo)}</td><td class="acoes-linha">`;
      if (pronto) {
        html += `<button class="pil" data-assistir="${esc(p.id)}" type="button">assistir</button>`
          + `<a class="pil" download style="text-decoration:none;" href="/api/hd/intervalo?chave=${encodeURIComponent(p.trecho)}&camera_id=${encodeURIComponent(p.camera_id)}">baixar</a>`;
      } else {
        html += `<span class="chegando">${esc(emVoo ? 'chegando…' : (p.estado || ''))}</span>`;
      }
      html += '</td></tr>';
    }
    html += '</tbody></table>';
  }
  html += '</section>';
  cx.innerHTML = html;
  /* "assistir" toca o trecho que JÁ está em terra; "escolher outro trecho no HD" leva à fita. */
  cx.querySelectorAll('[data-assistir]').forEach((b) => {
    b.addEventListener('click', () => {
      const p = pedidos.find((x) => x.id === b.getAttribute('data-assistir'));
      if (p) tocarTrecho(p.camera_id, p.arquivo);
    });
  });
  const ir = cx.querySelector('[data-ir-linha]');
  if (ir) ir.addEventListener('click', () => { S.abaGravacoes = 'linha'; desenharAbas(); });
}

/* LISTA "Gravado ao Vivo" (feature 013, dono, 02/12/2026: *"lista de gravações também, da mesma forma que a aba
   'Gravado do HD'"*): o que o cliente gravou na tela ao vivo, no mesmo padrão de cartão + tabela. A regra J5
   continua: o arquivo sai do lado terra quando o cliente deixa a tela. Mantém `section.bloco-gravacao` (o
   contrato que a prova da 012 procura). */
function desenharListaDoVivo() {
  const cx = $('grav-lista-vivo');
  if (!cx) return;
  const bloco = blocoDeTerra();
  const emb = nomeDaEmbarcacao();
  let html = '<section class="bloco-gravacao cartao-gravacao"><div class="chapeu-gravacao">'
    + '<div class="t">Gravado ao Vivo · o que você gravou na tela ao vivo</div></div>'
    + `<div class="nota-gravacao">${esc(bloco.sub)}</div>`;
  if (!bloco.linhas.length) {
    html += `<div class="nota-gravacao">${esc(bloco.vazio)}</div>`;
  } else {
    html += '<table class="tab-gravacao"><thead><tr><th>embarcação</th><th>câmera</th><th>quando</th><th>duração</th>'
      + '<th>tamanho</th><th></th></tr></thead><tbody>';
    for (const l of bloco.linhas) {
      html += `<tr><td>${esc(emb || '—')}</td><td>${esc(l.camera)}</td><td>${esc(l.quando)}</td>`
        + `<td>${esc(l.durou)}</td><td>${esc(l.tamanho)}</td><td class="acoes-linha" data-baixar="1"></td></tr>`;
    }
    html += '</tbody></table>';
  }
  html += '</section>';
  cx.innerHTML = html;
  /* Os botões de baixar vêm do blocoDeTerra() como NÓS: reinjeta cada um na linha dele. */
  const alvos = cx.querySelectorAll('[data-baixar]');
  bloco.linhas.forEach((l, i) => { if (alvos[i] && l.baixar) alvos[i].appendChild(l.baixar); });
}

function tabelaEmPalco(colunas, linhas, vazio) {
  const palco = $('palco');
  const assinaturaCols = colunas.map((c) => c.rotulo).join('|');
  /* Mesma tabela com a mesma quantidade de linhas: troca somente a célula que mudou de texto.
     Sem isso, cada ciclo apagava a tabela inteira e repintava — o "recarregamento" que a tela
     mostrava a cada poucos segundos. */
  const atual = palco.querySelector('table');
  if (atual && linhas.length && palco.dataset.colunas === assinaturaCols && Number(palco.dataset.linhas) === linhas.length) {
    atualizarTabela(atual, colunas, linhas);
    return;
  }
  limpar(palco); palco.dataset.montado = ''; palco.dataset.blocos = '';
  palco.appendChild(montarTabela(colunas, linhas, vazio));
  palco.dataset.colunas = assinaturaCols; palco.dataset.linhas = String(linhas.length);
}

/* Troca no lugar só as células cujo texto mudou: nada de apagar e remontar a tabela. */
function atualizarTabela(t, colunas, linhas) {
  const trs = t.querySelectorAll('tbody tr');
  for (let i = 0; i < linhas.length; i++) {
    const tds = trs[i] ? trs[i].children : [];
    for (let j = 0; j < colunas.length; j++) {
      const td = tds[j];
      if (!td) continue;
      const v = colunas[j].valor ? colunas[j].valor(linhas[i]) : linhas[i][colunas[j].campo];
      if (v instanceof Node) continue;
      const texto = esc(v);
      if (td.textContent !== texto) td.textContent = texto;
    }
  }
}

const TELAS = {
  visualizar: ['Transmissões ao vivo', 'Monitoramento em tempo real das câmeras selecionadas.'],
  alertas: ['Alertas', 'Queda de câmera, perda de sinal e eventos das análises de vídeo.'],
  /* PÁGINA ÚNICA (dono, 26/11/2026: "as telas 'Gravações' e 'Radar de óleo (HD)' podem ser uma
     página apenas 'Gravações'"): o HD do computador de captura a bordo e o que já chegou em terra
     ficam na MESMA página, em dois blocos. */
  gravacoes: ['Gravações', 'O radar de óleo e a FLIR no computador de captura — escolha o dia e o minuto.'],
  cameras: ['Câmeras', 'Câmeras liberadas para a sua empresa e o estado de cada uma.'],
  /* Saíram do cliente (plano único, 25/11/2026): `relatorios` (lia `analytics_*`, que ninguém
     escreve), `transmissao` (repetia o controle da GRADE) e `configuracao` (o teto é do admin). */
};

/* A EMBARCAÇÃO NA TELA (dono, 25/11/2026: "e essa, qual a embarcação? não está aparecendo lá"): ela
   existia só no <select> do cabeçalho. O subtítulo passa a dizer de qual embarcação são as imagens, e
   o card de cada câmera repete — o observador (tipo 4) salta entre embarcações de empresas diferentes
   e precisa saber onde está. */
function nomeDaEmbarcacao() {
  const ems = S.embarcacoes || [];
  if (!ems.length) return '';
  const sel = ems.filter((e) => S.embarcacoesSel.has(e.id));
  if (sel.length === 1) return sel[0].nome;
  if (sel.length === ems.length) return ems.length === 1 ? ems[0].nome : ems.length + ' embarcações';
  return sel.length + ' de ' + ems.length + ' embarcações';
}

/* A EMBARCAÇÃO DA CÂMERA (o dono, 25/11/2026: "e essa, qual a embarcação?"): o card mostra o dono da
   imagem. Com a grade mostrando VÁRIAS embarcações de uma vez (rodada 045), o nome do seletor não
   serve para o quadro — cada um tem de dizer de onde é. */
function nomeDaEmbarcacaoDaCamera(c) {
  const achou = (S.embarcacoes || []).find((e) => e.id === (c && c.embarcacao_id));
  if (achou) return achou.nome;
  return (S.embarcacoes || []).length > 1 ? '' : nomeDaEmbarcacao();
}

/* --------------------------------------------------------------------------------------------------
   O SELETOR DE EMBARCAÇÕES (rodada 045, dono 09/12/2026): "se é cliente que pode ver apenas uma
   embarcação, nem precisa de seletor, se pode ver várias embarcações, precisa poder selecionar uma,
   mais de uma ou todas as embarcações ... sendo por padrão iniciar já todos selecionados".

   O que o cliente PODE ver é o escopo do servidor (`/api/embarcacoes`). Com UMA, o seletor some e o
   nome fica como texto (A1). Com DUAS ou mais, a pílula abre a lista com as caixas de marcar, todas
   marcadas ao abrir (A2/A3). A grade, a transmissão e o HD consultam o que está marcado (A4) — e o
   observador (tipo 4) tem o mesmo controle (A5). O servidor aceita a lista (`embarcacao=a,b,c`, A6).
   -------------------------------------------------------------------------------------------------- */
function idsSelecionados() {
  const todas = (S.embarcacoes || []).map((e) => e.id);
  return todas.filter((id) => S.embarcacoesSel.has(id));
}

/* A `embarcacao` para as rotas: `null` = NENHUMA marcada (a tela fica vazia); `''` = TODAS (o servidor
   devolve o escopo inteiro, sem parâmetro — o comportamento de sempre); `a,b,c` = o subconjunto. */
function embarcacoesDaConsulta() {
  const todas = (S.embarcacoes || []).map((e) => e.id);
  const sel = idsSelecionados();
  if (!sel.length) return null;
  if (sel.length === todas.length) return '';
  return sel.join(',');
}

function pintarRotuloDoSeletor() {
  const el = $('embarcacao-rotulo'); if (!el) return;
  const todas = (S.embarcacoes || []).length;
  const sel = idsSelecionados();
  el.textContent = sel.length === 1 ? sel[0].nome
    : sel.length === 0 ? 'nenhuma embarcação'
      : (sel.length === todas ? todas + ' embarcações' : sel.length + ' de ' + todas + ' embarcações');
  const cx = $('embarcacao');
  if (cx) cx.title = 'Embarcações: ' + sel.length + ' de ' + todas + ' marcadas';
}

/* A marcação mudou: a grade tem de ser a das embarcações marcadas. A seleção das CÂMERAS é refeita
   (o `atualizar()` remarca todas quando ela está vazia) e a página volta à primeira. */
function recarregarPelaSelecao() {
  S.cameras = []; S.selecionadas = new Set(); S.pagina = 1;
  atualizar();
  /* RODADA 054: com a marcação mudada na tela de GRAVAÇÕES, a linha do tempo é a das embarcações
     marcadas — o catálogo se recarrega com o novo escopo (antes o cliente só o via mudar saindo e
     voltando à tela). */
  if (S.tela === 'gravacoes') carregarHd().then(desenharTela);
}

function desenharSeletorDeEmbarcacoes() {
  const cx = $('embarcacao'); if (!cx) return;
  /* A CASCATA (dono, 18/12/2026): com a EMPRESA escolhida, o seletor de embarcacao lista SO' as
     embarcacoes daquela empresa. Sem empresa escolhida, a lista inteira - como sempre. */
  const ems = embarcacoesDaEmpresa();
  limpar(cx);
  /* A1 — UMA embarcação: não há seletor; o nome fica como texto. */
  if (ems.length <= 1) {
    cx.classList.add('fixo');
    cx.textContent = ems.length
      ? (ems[0].nome + (ems[0].imo ? ' (IMO ' + ems[0].imo + ')' : '')) : 'sem embarcação';
    return;
  }
  cx.classList.remove('fixo');
  const b = document.createElement('button');
  b.type = 'button'; b.id = 'embarcacao-btn'; b.className = 'seletor-emb-btn';
  b.setAttribute('aria-haspopup', 'true');
  b.innerHTML = '<span id="embarcacao-rotulo"></span><span class="seta" aria-hidden="true">▾</span>';
  b.onclick = (ev) => { ev.stopPropagation(); const l = $('embarcacao-lista'); l.classList.toggle('oculto'); };
  const lista = document.createElement('div');
  lista.id = 'embarcacao-lista'; lista.className = 'seletor-emb-lista oculto';
  const atalhos = document.createElement('div'); atalhos.className = 'seletor-emb-atalhos';
  const bTodas = document.createElement('button'); bTodas.type = 'button'; bTodas.textContent = 'todas';
  bTodas.onclick = () => {
    S.embarcacoesSel = new Set(ems.map((e) => e.id));
    desenharSeletorDeEmbarcacoes(); recarregarPelaSelecao();
  };
  const bNenhuma = document.createElement('button'); bNenhuma.type = 'button'; bNenhuma.textContent = 'nenhuma';
  bNenhuma.onclick = () => {
    S.embarcacoesSel = new Set();
    desenharSeletorDeEmbarcacoes(); recarregarPelaSelecao();
  };
  atalhos.append(bTodas, bNenhuma);
  lista.appendChild(atalhos);
  for (const e of ems) {
    const lab = document.createElement('label'); lab.className = 'seletor-emb-item';
    const cb = document.createElement('input'); cb.type = 'checkbox'; cb.dataset.emb = e.id;
    cb.checked = S.embarcacoesSel.has(e.id);
    cb.onchange = () => {
      if (cb.checked) S.embarcacoesSel.add(e.id); else S.embarcacoesSel.delete(e.id);
      pintarRotuloDoSeletor();
      recarregarPelaSelecao();
    };
    const sp = document.createElement('span');
    sp.textContent = e.nome + (e.imo ? ' (IMO ' + e.imo + ')' : '');
    lab.append(cb, sp);
    lista.appendChild(lab);
  }
  cx.append(b, lista);
  pintarRotuloDoSeletor();
}

function desenharTela() {
  /* A TELA ATUAL NO <body> (dono, 01/12/2026: "precisa ajustar ao tamanho da tela, com o player
     tocando"). O CSS do "cabe na janela" (vms.css) precisa saber em que tela está para dar a altura
     certa ao player e à fita SEM tocar nas outras telas — a grade do "Visualizar" usa o mesmo
     `#palco`. É só um espelho de `S.tela` para o seletor `body[data-tela=...]`. */
  document.body.dataset.tela = S.tela;
  const [titulo, sub] = TELAS[S.tela] || TELAS.visualizar;
  /* RODADA 054: na tela de GRAVAÇÕES o nome que importa é o da embarcação ESCOLHIDA (a árvore do
     observador, ou o seletor do cliente) — não o "N embarcações" do escopo do Radar ao vivo. */
  const emb = S.tela === 'gravacoes'
    ? (nomeDaEmbarcacaoDoHd() || nomeDaEmbarcacao()) : nomeDaEmbarcacao();
  $('titulo-tela').textContent = titulo;
  /* O OBSERVADOR ENXERGA RADAR DE OLEO E FLIR — E ISSO E' DITO NA TELA (dono, 10/12/2026). */
  const subDoObservador = S.papel === 'observador' && S.tela === 'visualizar'
    ? 'Você vê o radar de óleo e a câmera FLIR de todas as embarcações — e nada mais.' : sub;
  $('sub-tela').textContent = subDoObservador + (emb ? ' · ' + emb : '');
  $('controles').classList.toggle('oculto', S.tela !== 'visualizar');
  /* O SELETOR DE EMBARCAÇÕES, TELA A TELA (rodada 054). No Radar ao vivo ele é o escopo da grade e da
     transmissão. Na tela de GRAVAÇÕES ele passou a valer também — mas só para o CLIENTE com 2+ 
     embarcações: o observador escolhe a dele na ÁRVORE do menu, e ter os dois seria duas fontes para a
     mesma decisão. */
  const selEmb = $('embarcacao');
  if (selEmb) {
    const mostra = S.tela === 'visualizar'
      || (S.tela === 'gravacoes' && S.papel === 'cliente' && (S.embarcacoes || []).length > 1);
    selEmb.classList.toggle('oculto', !mostra);
  }
  desenharArvoreDeGravacoes();
  $('hd-filtro').classList.toggle('oculto', S.tela !== 'gravacoes');
  /* AS ABAS ("Linha do tempo" / "Gravado do HD" / "Gravado ao Vivo") SAO DA TELA DE GRAVACOES — e' o que
     o dono cobrou (10/12/2026): "na transmissao ao vivo tem aba 'Linha do tempo' e 'Gravado do HD' que
     nao funcionam, elas sao apenas da tela 'Gravacoes'". Elas so' eram ACHADAS em Gravacoes (nada as
     escondia ao sair) e ficavam no Radar ao vivo para sempre. */
  $('grav-abas').classList.toggle('oculto', S.tela !== 'gravacoes');
  /* AS DUAS LISTAS TAMBEM SAO DA TELA DE GRAVACOES (T024, medido pelo dono em 18/12/2026 — e de novo no
     observador depois do primeiro fix): a barra acima ja' sumia por `S.tela`, mas as listas so' eram
     escondidas dentro de `desenharAbas()`, que so' roda quando a aba e' redesenhada — e na troca de tela do
     observador isso nao acontece, entao o cartao dos trechos ia junto para o Radar ao vivo. Aqui, no
     `desenharTela()`, que roda em TODA troca de tela, a lista some (e nem fica desenhada). */
  if (S.tela !== 'gravacoes') {
    for (const idLista of ['grav-lista-hd', 'grav-lista-vivo']) {
      const el = $(idLista);
      if (el) { el.classList.add('oculto'); limpar(el); }
    }
  }
  /* O SELETOR DE CAMERA e' da tela de Gravacoes e desenha ANTES da fita (a fita usa a camera da vez). */
  if (S.tela === 'gravacoes') preencherSeletorDeCamera();
  /* Feature 012: a JANELA do player (vídeo + fita + controles) é da tela de Gravações. Fora dela, some. */
  const janelaPlayer = $('hd-janela-player');
  if (janelaPlayer) janelaPlayer.classList.toggle('oculto', S.tela !== 'gravacoes');
  /* O PLAYER TAMBEM PERTENCE A UMA TELA SO' (dono, 30/11/2026: "quando retorno da pagina Gravacoes e vou
     para Visualizar, as paginas sao misturadas"). O `#hd-trecho` fica DENTRO de #hd-janela-player, que é
     quem some ao sair da tela. Ao SAIR da tela o video PAUSA (nada de continuar tocando escondido); ao
     VOLTAR, o `desenharTrecho()` retoma. */
  const foraDaGravacao = S.tela !== 'gravacoes';
  const cxTrecho = $('hd-trecho');
  if (cxTrecho) {
    /* Fora da tela de gravações, o player SEMPRE fica escondido (.oculto), independentemente de S.tocando. */
    if (foraDaGravacao) {
      cxTrecho.classList.add('oculto');
      if (PLAYER) {
        /* `||` de proposito: o `desenharTela()` roda a cada ciclo; sem o `||` a 2a passada (ja' pausado)
           zeraria o sinal e o trecho NAO voltaria a tocar ao voltar para a tela. */
        PLAYER.pausadoPelaTela = PLAYER.pausadoPelaTela || PLAYER.vids.some((v) => !v.paused);
        PLAYER.vids.forEach((v) => { try { v.pause(); } catch (e) { /* o <video> pode nem ter carregado */ } });
      }
    } else {
      /* Dentro da tela de gravações, o palco NUNCA some (feature 019, dono 03/12/2026): ele ocupa o lugar
         dele vazio (a instrução) ou tocando — é isso que impede a fita de andar. Quem decide o CONTEÚDO é
         o `desenharTrecho()`. */
      cxTrecho.classList.remove('oculto');
    }
  }
  $('paginacao').classList.add('oculto');
  const t = S.tela;
  if (t === 'alertas') {
    const caidas = S.cameras.filter((c) => !c.no_ar).map((c) => ({ tipo: 'camera_fora_do_ar', camera_id: c.rotulo, inicio: 'agora', confianca: '', clipe: '' }));
    const rotulos = {};
    for (const c of S.cameras) rotulos[c.id] = c.rotulo;
    const daAnalise = (S.analises.eventos || []).map((e) => ({
      tipo: e.tipo === 'entrada' ? 'contagem · entrada' : e.tipo === 'saida' ? 'contagem · saída' : e.tipo,
      camera_id: rotulos[e.camera_id] || e.camera_id, inicio: e.inicio,
      confianca: e.confianca ? Math.round(e.confianca * 100) + '%' : '', clipe: e.clipe }));
    const ev = S.eventos.map((e) => ({ tipo: e.tipo, camera_id: rotulos[e.camera_id] || e.camera_id, inicio: e.inicio, confianca: e.confianca, clipe: e.clipe }));
    tabelaEmPalco([{ rotulo: 'Quando', campo: 'inicio' }, { rotulo: 'Tipo', campo: 'tipo' },
                   { rotulo: 'Câmera', campo: 'camera_id' }, { rotulo: 'Confiança', campo: 'confianca' },
                   { rotulo: 'Clipe', campo: 'clipe' }], caidas.concat(daAnalise).concat(ev),
      'Nenhum alerta: todas as câmeras da sua embarcação estão no ar.');
  } else if (t === 'gravacoes') {
    /* Feature 012, item 5 (dono, 02/12/2026): AS ABAS ("Gravado do HD" / "Gravado ao Vivo") acima do
       player, logo abaixo da linha de data. O observador (Petrobras/IBAMA) não tem gravação ao vivo: para
       ele a aba "vivo" fica escondida (palco vazio por desenho). */
    $('grav-abas').classList.toggle('oculto', false);
    /* Esconde a aba "ao vivo" do observador: ele só vê o HD do bordo. */
    const abaVivo = $('grav-abas').querySelector('[data-aba="vivo"]');
    if (abaVivo) abaVivo.hidden = S.papel === 'observador';
    desenharAbas();
    /* O PLAY (dono, 27/11/2026): a linha do tempo + o player ficam colados à lista e se atualizam sozinhos
       enquanto o trecho chega do bordo (o `parcial_bytes` cresce e a impressão muda). */
    desenharLinhaDoDia();
    desenharTrecho();
    /* Limpa o #palco: ele não é mais usado na tela de Gravações (as listas ficam nas abas). */
    limpar($('palco'));
  } else if (t === 'cameras') {
    /* A coluna Tipo (dono, 25/11/2026): radar de óleo e FLIR (térmica) aparecem nomeados — o
       observador (Petrobras/IBAMA) vê só esses dois; o cliente vê os seus. */
    const tipoDa = (l) => ({ radar: 'Radar de óleo', flir: 'FLIR (térmica)' }[l.tipo] || 'Câmera');
    tabelaEmPalco([{ rotulo: 'Câmera', campo: 'rotulo' }, { rotulo: 'Tipo', valor: tipoDa },
                   { rotulo: 'Local', campo: 'local' },
                   { rotulo: 'Estado', valor: (l) => (l.no_ar ? 'no ar' : 'fora do ar') },
                   { rotulo: 'Resolução', valor: (l) => (l.encoder && l.encoder.resolucao) || '—' },
                   { rotulo: 'Bitrate', valor: (l) => (l.encoder && l.encoder.bitrate) || '—' }], S.cameras, 'Nenhuma câmera liberada.');
  }
}

/* Redesenha a TELA que esta' aberta depois de mexer numa transmissao. Na GRADE nao se remonta o palco
   (remontar recria os <video> e a imagem pisca): so' o quadro de controle de cada janela e' repintado
   (dono, 24/11/2026 — sem isto o botao ficava "pedindo…" para sempre na grade). */
function redesenharTransmissao() {
  if (S.tela !== 'visualizar') { desenharTela(); return; }
  const palco = $('palco');
  for (const c of (S.cameras || [])) {
    const el = palco.querySelector(`[data-st="${c.id}"]`);
    if (el) atualizarControle(c, el);
  }
}

/* ---------------------------------------------- transmissao a pedido do cliente (17/11/2026)
   O CLIENTE abre a transmissao pela web; a ordem nasce no lado terra e vai ate' a maquina de captura
   da embarcacao. A tela bate um "estou aqui" enquanto esta' aberta: fechou a tela ou desligou o
   computador, o lado terra derruba SO' a sessao de quem fechou — se outro cliente esta' vendo, a
   transmissao continua para ele. */
/* ===================== transmissao NO QUADRO (dono, 24/11/2026) =====================
   O que o dono fixou: (a) a transmissao vive so' enquanto ALGUEM assiste — saiu o cliente e
   ninguem mais esta' vendo, para (ele testou: "sai da tela e continuou transmitindo"); (b) a tela
   mostra o tempo que falta, avisa no ULTIMO MINUTO perguntando se quer continuar (D1=1 minuto),
   e se nao houver resposta DESLIGA (D2= "silencio desliga"); (c) depois de cair aparece "Reconectar";
   (d) um botao para gravar (so' o que ja' chegou no lado terra — D4). Tudo na tela que ele usa. */

/* Qual sessao MINHA existe nesta camera agora, e se ja' houve alguma (para "Iniciar" x "Reconectar"). */
function sessaoDaCamera(camId) {
  const t = S.transmissao || {};
  const meu = (S.usuario || {}).email;
  const abertas = (t.abertas || []).filter((x) => x.camera_id === camId);
  const minha = abertas.find((x) => x.usuario_email === meu) || null;
  const quantos = new Set(abertas.map((x) => x.usuario_email)).size;
  const jaViu = !!minha || (t.historico || []).some((x) => x.camera_id === camId && x.usuario_email === meu);
  return { minha, quantos, jaViu };
}

function _bt(papel, texto, classe) {
  const b = document.createElement('button');
  b.dataset.papel = papel; b.className = (classe || 'botao-st'); b.textContent = texto;
  return b;
}

/* Botao do CARD, so' ICONE (dono, 24/11/2026: o card tem de ser UMA linha — o texto longo era o que
   empilhava os botoes e encolhia a imagem). O nome completo NUNCA se perde: vai no `title` (mouse) e
   no `aria-label` (leitor de tela) — e' por eles que as provas de tela reconhecem o botao. */
function _icone(b, icone, texto) {
  if (!b) return b;
  b.textContent = icone;
  b.title = texto; b.setAttribute('aria-label', texto);
  return b;
}
function _btIc(papel, icone, texto, classe) {
  const b = _bt(papel, '', classe);
  return _icone(b, icone, texto);
}

/* Monta o quadro de controle UMA vez; o criador de texto fica em atualizarControle (roda a cada 1 s). */
function montarControle(c, el, jan, imgDaCamera) {
  el.innerHTML = '';
  const est = document.createElement('span'); est.dataset.papel = 'estado'; est.className = 'st-estado';
  /* `data-estado="<camera>"`: e' por aqui que a prova de tela le' o estado DAQUELA camera (a tela
     "Transmitir" saiu na 0.20.0 — plano unico, 25/11/2026 — e o estado passou a viver so' na grade). */
  est.dataset.estado = c.id;
  const cont = document.createElement('span'); cont.dataset.papel = 'contagem'; cont.className = 'st-contagem';
  const aviso = document.createElement('div'); aviso.dataset.papel = 'aviso'; aviso.className = 'st-aviso';
  el.append(est, cont, _btIc('iniciar', '▶', 'Iniciar transmissão'),
            _btIc('gravar', '⏺', 'Gravar (no lado terra)'), _btIc('parar', '⏹', 'Parar transmissão'));
  /* O AVISO DO ULTIMO MINUTO mora DENTRO da imagem (o card tem UMA linha e nao pode crescer — dono,
     24/11/2026). O elemento da imagem vem por ARGUMENTO: quando esta funcao roda, o `.img-cam` ainda
     NAO foi pendurado no quadro (`jan.appendChild(img)` vem depois), entao o `querySelector` devolvia
     null e o aviso caia no card — e ali, com o card em uma linha, a caixa do aviso estourava a largura
     da janela e os botoes (o "Continuar conectado") ficavam FORA da area visivel, cortados pelo
     `overflow:hidden` do quadro. Medido na sonda: botao em x=852..967 numa janela que termina em 906 —
     o centro do botao cai fora dela e o clique nao chega (dono, 24/11/2026: "nao da pra clicar no botao
     para continuar conectado nas duas cameras"). */
  ((imgDaCamera && imgDaCamera.classList.contains('img-cam') ? imgDaCamera : null)
    || (jan && jan.querySelector('.img-cam')) || el).appendChild(aviso);
  el._aviso = aviso;          // o aviso NAO e' filho do `el`: a referencia evita procura-lo a cada 1 s
  atualizarControle(c, el);
}

/* Reconstrói o estado do controle a partir da sessao ATUAL. Roda a cada 1 s (relogio) e a cada
   atualizacao de 5 s — por isso so' troca TEXTO; os botoes do aviso sao montados uma vez por sessao
   (senao o clique do cliente era engolido pela reconstrucao do botao no meio do segundo). */
function atualizarControle(c, el) {
  const { minha, quantos, jaViu } = sessaoDaCamera(c.id);
  const q = (p) => el.querySelector(`[data-papel="${p}"]`);
  /* O aviso do ultimo minuto mora DENTRO da imagem — IRMAO do card, nao filho do `el`. Quem monta o
     controle guarda a referencia em `el._aviso` (o `el` e' reaproveitado entre repinturas); a procura
     no quadro cobre qualquer caminho antigo, e a rede de seguranca (elemento solto) garante que um
     `aviso` inexistente NUNCA derrube a pintura da grade inteira. */
  const aviso = el._aviso || q('aviso')
    || (el.closest && el.closest('.janela') ? el.closest('.janela').querySelector('[data-papel="aviso"]') : null)
    || document.createElement('div');
  const est = q('estado'), cont = q('contagem');
  const bIni = q('iniciar'), bGrav = q('gravar'), bPar = q('parar');
  const avisoSeg = (S.transmissao && S.transmissao.aviso_segundos) || 60;
  /* O TETO DESTA CAMERA (dono, 09/12/2026 — "se deixar o teto de transmissão vazio, a câmera continua
     transmitindo enquanto a tela estiver aberta"): quando o teto está VAZIO a sessão não ganha
     `termina_em` — não há cronômetro nem aviso do último minuto; a transmissão segue enquanto a tela
     estiver aberta e quem a encerra é a regra do batimento de 60 s fora da tela. */
  const temTeto = !!(minha && minha.termina_em);
  const restante = temTeto
    ? Math.round((new Date(minha.termina_em).getTime() - Date.now()) / 1000) : 0;
  est.textContent = ''; cont.textContent = '';
  aviso.classList.remove('mostra');
  bIni.style.display = 'none'; bGrav.style.display = 'none'; bPar.style.display = 'none';

  if (!minha) {
    aviso.dataset.sig = '';
    if (quantos > 0) { est.className = 'st-estado ok'; est.textContent = 'no ar — outro cliente assistindo'; }
    else { est.className = 'st-estado' + (c.no_ar ? ' ok' : ''); est.textContent = c.no_ar ? 'no ar agora' : 'parada'; }
    /* FASE 6 (dono, 24/11/2026: "desinstalei o app e a transmissao continua"): quando a ultima sessao
       desta camera morreu porque o BORDO ficou mudo, a tela diz o MOTIVO REAL — e nao "no ar agora"
       com a imagem parada. So' vale para o bordo mudo/sem sinal (nao para a parada pedida pelo
       proprio cliente) e so' enquanto isso for recente. */
    const ultima = (S.transmissao && S.transmissao.historico ? S.transmissao.historico : [])
      .filter((x) => x.camera_id === c.id && x.encerrada_em && ['sem_sinal', 'erro'].indexOf(x.estado) >= 0)[0];
    const fim = ultima ? Date.parse(ultima.encerrada_em) : NaN;
    est.title = '';
    if (ultima && ultima.motivo && isFinite(fim) && (Date.now() - fim) < 10 * 60000) {
      est.className = 'st-estado ruim';
      est.textContent = 'última: ' + ultima.motivo;
      est.title = ultima.motivo;
    }
    bIni.style.display = ''; bIni.disabled = false;
    /* a janela de fora-da-tela vem do servidor: se voce sair da tela e voltar dentro dela, a sessao
       continua de pe — sem precisar reconectar. */
    const jan = (S.transmissao && S.transmissao.janela_sem_tela) || 60;
    _icone(bIni, jaViu ? '⟳' : '▶', (jaViu ? 'Reconectar' : 'Iniciar transmissão')
      + ' — a transmissão segue no ar por ' + jan + ' s se você sair desta tela e voltar');
    bIni.onclick = (ev) => { ev.stopPropagation(); pedirTransmissao(c.id, bIni); };
    return;
  }
  const vivo = minha.estado === 'no_ar' || minha.estado === 'pedida';
  est.className = 'st-estado ok';
  est.textContent = minha.estado === 'no_ar' ? 'no ar' : 'conectando…';
  if (quantos > 1) est.textContent += ' (' + quantos + ' assistindo)';
  cont.textContent = vivo ? (temTeto ? '· ' + mmss(Math.max(0, restante)) : '· sem limite') : '';
  if (!vivo) { aviso.dataset.sig = ''; return; }

  const gravando = !!minha.gravando || !!(minha.gravacao && minha.gravacao.gravando);
  bGrav.style.display = ''; bGrav.classList.toggle('on', gravando);
  /* RELIGA os botoes a cada passagem (dono, 24/11/2026: "quando eu paro a transmissao e depois reinicio,
     o botao de parar transmissao fica desativado"). A acao desativa o botao enquanto a requisicao
     corre; como o MESMO botao volta a ser usado na sessao seguinte, alguem tinha de devolver o
     `disabled = false` — so' o "Iniciar" era religado. */
  bGrav.disabled = false;
  /* o icone e' sempre o mesmo (a COR — classe `on` — diz que esta gravando): o nome muda no
     `title`/`aria-label`, sem mexer no tamanho do botao. */
  _icone(bGrav, '⏺', gravando ? 'Parar gravação' : 'Gravar (no lado terra)');
  bGrav.onclick = (ev) => { ev.stopPropagation(); marcarGravando(minha.id, !gravando, bGrav); };
  bPar.style.display = ''; bPar.disabled = false; _icone(bPar, '⏹', 'Parar transmissão');
  bPar.onclick = (ev) => { ev.stopPropagation(); pararTransmissao(minha.id, bPar); };

  /* AVISO DO ULTIMO MINUTO (D1/D2): pergunta se quer continuar. Nao ha resposta "automatica": se o
     cliente nao clicar, a sessao expira no prazo sozinha e o botao vira "Reconectar" — que e' o que
     o dono pediu ("silencio desliga"). */
  if (temTeto && restante <= avisoSeg) {
    const sig = 'aviso|' + minha.id;
    if (aviso.dataset.sig !== sig) {
      aviso.dataset.sig = sig; aviso.innerHTML = '';
      const t = document.createElement('span'); t.className = 'st-aviso-txt'; t.dataset.papel = 'aviso-txt';
      const bc = _bt('continuar', 'Continuar conectado', 'botao-st ok');
      bc.onclick = (ev) => { ev.stopPropagation(); continuarTransmissao(minha.id, bc); };
      const bn = _bt('nao', 'Não, encerrar', 'botao-st');
      bn.onclick = (ev) => { ev.stopPropagation(); pararTransmissao(minha.id, bn); };
      aviso.append(t, bc, bn);
    }
    aviso.classList.add('mostra');
    const txt = aviso.querySelector('[data-papel="aviso-txt"]');
    if (txt) txt.textContent = 'Sua transmissão será encerrada em ' + mmss(Math.max(0, restante)) + '. Continuar conectado?';
  } else { aviso.dataset.sig = ''; aviso.innerHTML = ''; }
}

function tickDaContagem() {
  if (S.tela !== 'visualizar') return;
  const palco = $('palco');
  /* o DESTAQUE (e a tela cheia) tem o MESMO controle: sem ele aqui, a contagem so' andava na grade e
     no destaque ficava congelada (dono, 25/11/2026). */
  const destaque = document.getElementById('destaque');
  for (const c of (S.cameras || [])) {
    const el = palco.querySelector(`[data-st="${c.id}"]`);
    if (el) atualizarControle(c, el);
    if (destaque) {
      const el2 = destaque.querySelector(`[data-st="${c.id}"]`);
      if (el2) atualizarControle(c, el2);
    }
  }
}

async function continuarTransmissao(tid, botao) {
  if (botao) { botao.disabled = true; botao.textContent = 'continuando…'; }
  const d = await api('/api/transmissao/' + tid + '/continuar', { method: 'POST', body: '{}' });
  if (!d.ok) alert((d.corpo && d.corpo.erro) || 'não deu para continuar a transmissão');
  await carregarTransmissao();
  redesenharTransmissao();
}

async function carregarTransmissao() {
  /* As embarcações MARCADAS (rodada 045): uma conta só, e o servidor devolve a união das sessões
     (`embarcacao=a,b,c`). Nenhuma marcada = não há transmissão para mostrar. */
  const ids = idsSelecionados();
  if (!ids.length) {
    S.transmissao = { abertas: [], historico: [], tempos: [], tempo_maximo_s: 0 };
    S.gravacoesProntas = []; S.minhas = [];
    return;
  }
  const d = await api('/api/transmissao?embarcacao=' + encodeURIComponent(ids.join(',')));
  if (d.ok && d.corpo) S.transmissao = d.corpo;
  // gravacoes prontas esperando o cliente baixar (o aviso da tela sai daqui)
  S.gravacoesProntas = (S.transmissao && S.transmissao.gravacoes_prontas) || [];
  const meu = (S.usuario || {}).email;
  S.minhas = (S.transmissao.abertas || []).filter((t) => t.usuario_email === meu).map((t) => t.id);
  /* O BOTAO "LIGAR TODAS" ABRE A CARTEIRA INTEIRA (rodada 043): o cliente de UMA embarcacao, o de
     VARIAS, o de TODAS as de uma empresa. A grade so' mostra a embarcacao do SELETOR, mas as sessoes
     abertas nas OUTRAS embarcacoes tambem precisam do batimento de 60 s — sem ele, elas morrem
     sozinhas. `S.minhas` passa a ser TUDO que ainda e' meu e visivel (o servidor filtra); o tempo, o
     historico e o aviso continuam vindo do `S.transmissao` da embarcacao do seletor. */
  const mm = await api('/api/transmissao/minhas');
  if (mm.ok && mm.corpo && Array.isArray(mm.corpo.minhas)) S.minhas = mm.corpo.minhas.map((t) => t.id);
}

/* --------------------------------------------------------------------------------------------
   GRAVACAO: aviso para baixar e apagamento quando o cliente sai (dono, 18/11/2026).

   O que o dono fixou: ao fim da gravacao o cliente E' AVISADO para baixar; quando ele sair da tela
   (ou desligar o sistema) o ARQUIVO e' apagado — o que fica e' o historico. Aqui fica o aviso, o
   botao de baixar, o "ja' baixei" (que apaga na hora) e o aviso do navegador antes de sair.
   -------------------------------------------------------------------------------------------- */
function baixadosLocal() {
  try { return JSON.parse(localStorage.getItem('lecsor-baixei') || '[]'); } catch (e) { return []; }
}

function marcarBaixado(id) {
  const l = baixadosLocal();
  if (!l.includes(id)) l.push(id);
  try { localStorage.setItem('lecsor-baixei', JSON.stringify(l)); } catch (e) { /* sem memoria local */ }
}

function gravacoesNaoBaixadas() {
  const feitas = baixadosLocal();
  return (S.gravacoesProntas || []).filter((g) => !feitas.includes(g.transmissao_id));
}

async function jaBaixei(g, botao) {
  if (botao) { botao.disabled = true; botao.textContent = 'apagando…'; }
  const d = await api('/api/gravacoes/' + encodeURIComponent(g.transmissao_id) + '/pronto',
                      { method: 'POST', body: '{}' });
  if (!d.ok) {
    alert((d.corpo && d.corpo.erro) || 'não deu para apagar agora');
    if (botao) { botao.disabled = false; botao.textContent = 'Já baixei — pode apagar'; }
    return;
  }
  marcarBaixado(g.transmissao_id);
  await carregarTransmissao();
  redesenharTransmissao();
}

function minutosAte(carimbo) {
  if (!carimbo) return null;
  const resta = Math.round((new Date(carimbo) - new Date()) / 60000);
  return resta > 0 ? resta : 0;
}

/* O aviso da gravacao pronta NAO vive no quadro: quem cuida dele e' esta funcao, chamada a cada
   batida da tela (dono, 25/11/2026 — o aviso era pintado so' pela tela "Transmitir", que saiu do
   cliente). Ela e' idempotente: apaga o aviso anterior e repinta com o que acabou de chegar do lado
   terra, entao pode ser chamada tanto no desenho completo quanto no caminho leve do poll. */
function pintarAvisoDeGravacao() {
  const antigo = document.getElementById('aviso-gravacao');
  if (antigo) antigo.remove();
  const palco = $('palco');
  if (palco) avisoDeGravacao(palco);
}

/* A faixa fica no alto da tela de transmissão enquanto houver gravacao pronta para baixar. */
function avisoDeGravacao(p) {
  const prontas = S.gravacoesProntas || [];
  if (!prontas.length || (S.usuario || {}).papel !== 'cliente') return;
  const cx = document.createElement('div'); cx.className = 'aviso-gravacao'; cx.id = 'aviso-gravacao';
  const t = document.createElement('div'); t.className = 'aviso-titulo';
  t.textContent = prontas.length === 1 ? 'Gravação pronta — baixe agora'
                                       : prontas.length + ' gravações prontas — baixe agora';
  cx.appendChild(t);
  const explica = document.createElement('div'); explica.className = 'aviso-explica';
  explica.textContent = 'O arquivo é apagado quando você sair da tela ou desligar o computador.';
  cx.appendChild(explica);
  for (const g of prontas) {
    const l = document.createElement('div'); l.className = 'aviso-linha'; l.dataset.gravacao = g.transmissao_id;
    const nome = document.createElement('span'); nome.className = 'aviso-nome';
    nome.textContent = rotuloDe(g.camera_id) + ' · ' + emMB(g.bytes) + ' · ' + mmss(g.segundos || 0);
    const resta = minutosAte(g.baixar_ate);
    if (resta !== null) nome.textContent += ' · restam ' + resta + ' min para baixar';
    l.appendChild(nome);
    const baixar = document.createElement('a'); baixar.className = 'pil'; baixar.id = 'baixar-' + g.transmissao_id;
    baixar.href = '/api/gravacoes/' + encodeURIComponent(g.transmissao_id);
    baixar.textContent = 'Baixar';
    baixar.addEventListener('click', () => marcarBaixado(g.transmissao_id));
    l.appendChild(baixar);
    const pronto = document.createElement('button'); pronto.className = 'pil';
    pronto.id = 'ja-baixei-' + g.transmissao_id;
    pronto.textContent = 'Já baixei — pode apagar';
    pronto.onclick = () => jaBaixei(g, pronto);
    l.appendChild(pronto);
    cx.appendChild(l);
  }
  p.appendChild(cx);
}

function mmss(seg) {
  const total = Math.max(0, Math.round(seg));
  return dois(Math.floor(total / 60)) + ':' + dois(total % 60);
}

function duracaoDa(t) {
  if (!t.criada_em) return '—';
  const fim = t.encerrada_em ? new Date(t.encerrada_em) : new Date();
  const seg = Math.max(0, Math.round((fim - new Date(t.criada_em)) / 1000));
  return mmss(seg);
}

function textoDaSessao(t, meu) {
  if (t.estado === 'no_ar') {
    return 'no ar' + (t.usuario_email === meu ? ' — a sua transmissão' : ' — outro cliente assistindo');
  }
  if (t.estado === 'pedida') return 'pedido enviado à máquina de captura…';
  if (t.estado === 'expirada') return 'parada: o tempo acabou — inicie de novo';
  if (t.estado === 'sem_sinal') return 'sem resposta da máquina de captura';
  return (t.estado || '') + (t.motivo ? ' — ' + t.motivo : '');
}

async function pedirTransmissao(cameraId, botao) {
  if (botao) { botao.disabled = true; botao.textContent = 'pedindo…'; }
  const d = await api('/api/transmissao/iniciar', { method: 'POST', body: JSON.stringify({ camera_id: cameraId }) });
  if (!d.ok) {
    alert((d.corpo && d.corpo.erro) || 'não deu para pedir a transmissão');
    if (botao) { botao.disabled = false; botao.textContent = 'Iniciar transmissão'; }
    return;
  }
  await carregarTransmissao();
  redesenharTransmissao();
}

/* --------------------------------------------------------------------------------------------
   LIGAR TODAS / DESLIGAR TODAS (rodada 043, dono 09/12/2026): "preciso de um botao no app do cliente
   'Transmissoes ao vivo' para ligar todas as camaras de uma vez, para nao precisar ligar cada uma
   individualmente".

   O botao cobre a CARTEIRA INTEIRA do cliente — o de UMA embarcacao, o de VARIAS, o de TODAS as de
   uma empresa (dono, 09/12/2026). Quem decide o que ele alcanca e' o SERVIDOR: `GET /api/cameras`
   SEM o parametro `embarcacao` devolve exatamente as camaras do escopo do cliente — o TIPO dele nao
   muda uma linha de codigo. Cada camera e' aberta pelo MESMO `/api/transmissao/iniciar` do botao do
   quadro, UMA POR VEZ (em serie), para nao afogar o servidor nem o bordo. A camera que ja' esta'
   aberta nao vira segunda sessao: o servidor responde `ja_aberta` (a mesma regra de reenviar o clique
   no quadro). O botao so' existe para o CLIENTE — o observador (tipo 4) e' de LEITURA (o servidor
   devolve 403 em `/iniciar`) e a operacao nao tem a carteira de uma empresa.
   -------------------------------------------------------------------------------------------- */
const ROTULO_LIGAR_TODAS = '\u25b6 Ligar todas';
/* O TETO POR CLIQUE do "Ligar todas" (Fase 3 do plano da 053, P2 — dono, 10/12/2026). 12 e' o numero
   que o plano sugeriu: cabe em qualquer frota que o observador marque e nao afoga um bordo. */
const LIMITE_DE_PEDIDOS_POR_CLIQUE = 12;
const ROTULO_DESLIGAR_TODAS = '\u23f9 Desligar todas';

async function ligarTodasAsCameras(botao) {
  const b = botao || $('btn-ligar-todas');
  if (b) { b.disabled = true; b.textContent = 'ligando\u2026'; }
  let noAr = 0, jaEstavam = 0, falhas = 0, total = 0, deFora = 0;
  try {
    /* SEM `embarcacao`: o servidor devolve TODAS as cameras do escopo do cliente de uma vez.
       O OBSERVADOR E' A EXCECAO (rodada 053): o escopo dele e' `todas_as_empresas` — sem o filtro, um clique
       pediria a frota do mundo. O botao dele cobre AS EMBARCACOES MARCADAS no seletor (o que ele esta'
       olhando); sem nada marcado, nao ha o que ligar e ele avisa. O que volta sao so' radar de oleo e FLIR
       (o servidor filtra pelo tipo, e recusa qualquer outra camera). */
    const soMarcadas = (S.papel === 'observador');
    const emb = soMarcadas ? embarcacoesDaConsulta() : '';
    if (soMarcadas && emb === null) {
      if (b) { b.disabled = false; b.textContent = ROTULO_LIGAR_TODAS; }
      alert('marque pelo menos uma embarcação no seletor para ligar o radar de óleo e a FLIR');
      return { noAr: 0, jaEstavam: 0, falhas: 0, total: 0 };
    }
    const d = await api('/api/cameras' + (emb ? '?embarcacao=' + encodeURIComponent(emb) : ''));
    const cams = (d.corpo || {}).cameras || [];
    total = cams.length;
    /* O FREIO DE MAO (Fase 3 do plano da 053 — P2, pedido do dono, 10/12/2026): "a frota inteira" num
       clique pode afogar o bordo. O teto e' POR CLIQUE (nao para o mundo): o clique pede no maximo N
       transmissoes NOVAS — as que JA' estao abertas nao contam contra o teto (senao o 2o clique repetiria
       as mesmas 12 e as outras nunca chegariam) — e o resumo diz quantas ficaram de fora, para o
       operador clicar de novo e seguir de onde parou. */
    const abertas = new Set((((S.transmissao || {}).abertas) || []).map((t) => t.camera_id));
    const pendentes = cams.filter((c) => !abertas.has(c.id));
    jaEstavam = cams.length - pendentes.length;
    const fila = pendentes.slice(0, LIMITE_DE_PEDIDOS_POR_CLIQUE);
    deFora = pendentes.length - fila.length;
    for (let i = 0; i < fila.length; i++) {
      if (b) b.textContent = 'ligando ' + (i + 1) + ' de ' + fila.length + '\u2026';
      const r = await api('/api/transmissao/iniciar',
                          { method: 'POST', body: JSON.stringify({ camera_id: fila[i].id }) });
      if (!r.ok) { falhas += 1; continue; }
      if (r.corpo && r.corpo.ja_aberta) jaEstavam += 1; else noAr += 1;
    }
    S.deForaDoLimite = deFora;
  } catch (e) { /* a tela volta a pintar o que o servidor tem */ }
  await carregarTransmissao();
  redesenharTransmissao();
  if (b) {
    b.disabled = false;
    const resumo = noAr + ' no ar \u00b7 ' + jaEstavam + ' j\u00e1 estava' + (jaEstavam === 1 ? '' : 'm')
      + (falhas ? ' \u00b7 ' + falhas + ' falhou' + (falhas === 1 ? '' : 'ram') : '')
      + (deFora ? ' \u00b7 ' + deFora + ' ficaram de fora (limite de ' + LIMITE_DE_PEDIDOS_POR_CLIQUE
                  + ' por clique)' : '');
    b.title = resumo;
    b.textContent = resumo;
    setTimeout(() => { if (b.textContent === resumo) b.textContent = ROTULO_LIGAR_TODAS; }, 8000);
  }
  return { noAr, jaEstavam, falhas, total, deFora };
}

/* DESLIGAR TODAS: encerra as MINHAS sessoes (as que o botao de cima abriu, em TODA a carteira) — as
   de outro cliente NUNCA sao tocadas (o corte por sessao ja existe, rodada anterior). */
async function desligarTodasAsCameras(botao) {
  const b = botao || $('btn-desligar-todas');
  if (b) { b.disabled = true; b.textContent = 'desligando\u2026'; }
  for (const id of (S.minhas || [])) {
    try { await api('/api/transmissao/' + id + '/encerrar', { method: 'POST', body: '{}' }); }
    catch (e) { /* uma que falhou nao trava as outras */ }
  }
  await carregarTransmissao();
  redesenharTransmissao();
  if (b) { b.disabled = false; b.textContent = ROTULO_DESLIGAR_TODAS; }
}

function emMB(bytes) { return (Math.max(0, bytes || 0) / 1048576).toFixed(1) + ' MB'; }

/* Gravação no lado terra: o cliente liga e desliga; enquanto grava, o corte por tempo não acontece. */
async function marcarGravando(tid, ligado, botao) {
  if (botao) { botao.disabled = true; botao.textContent = ligado ? 'gravando…' : 'parando…'; }
  const d = await api('/api/transmissao/' + tid + '/gravando',
    { method: 'POST', body: JSON.stringify({ gravando: !!ligado }) });
  await carregarTransmissao();
  redesenharTransmissao();
  if (!d.ok) alert((d.corpo && d.corpo.erro) || 'não deu para gravar');
}

async function pararTransmissao(tid, botao) {
  if (botao) { botao.disabled = true; botao.textContent = 'parando…'; }
  await api('/api/transmissao/' + tid + '/encerrar', { method: 'POST', body: '{}' });
  await carregarTransmissao();
  redesenharTransmissao();
}

/* O "estou aqui": enquanto esta' tela estiver aberta a sessao vive. E' o que faz fechar a tela (ou
   desligar o computador) interromper a transmissao sem ninguem precisar clicar em nada.

   SAIDA DA TELA (dono, 24/11/2026): o batimento vale SO' na tela das cameras e com a aba visivel. Antes
   ele corria em qualquer tela, entao a sessao nunca expirava. Agora, saindo da tela, o lado terra deixa
   de receber o "estou aqui" e encerra a sessao depois da janela (SEGUNDOS_SEM_BATIMENTO = 60 s) — o
   cliente pode sair, ver outras coisas e VOLTAR dentro de 60 s sem precisar reconectar.

   O TRECHO DO HD TAMBEM (feature 018, dono, 03/12/2026: "quando estou vendo as gravacoes do HD ...
   nao esta' seguindo as regras de parar a transmissao quando nao tiver ninguem acompanhando, da mesma
   forma que as cameras ao vivo"). A tela de Gravacoes bate ponto no pedido do trecho em voo: sem ele o
   lado terra CANCELA o pedido em 60 s e o bordo para de enviar (a flag so' oferece o que esta' em
   `pedido`). A mesma janela e a mesma regra do ao vivo — sair da tela, fechar o computador ou cair a
   conexao interrompem o envio. */
async function baterPonto() {
  if (document.visibilityState !== 'visible') return;
  if (S.tela === 'visualizar') {
    for (const id of (S.minhas || [])) {
      try { await api('/api/transmissao/' + id + '/batimento', { method: 'POST', body: '{}' }); } catch (e) { /* volta na proxima */ }
    }
  }
  if (S.tela === 'gravacoes') {
    for (const p of ((S.hd || {}).pedidos || [])) {
      if (p.estado !== 'pedido' && p.estado !== 'pedindo') continue;
      try { await api('/api/hd/pedido/' + p.id + '/batimento', { method: 'POST', body: '{}' }); } catch (e) { /* volta na proxima */ }
    }
  }
}

/* PARA O HD E ENCERRA O QUE ESTA' EM VOO (feature 024, 04/12/2026): a MESMA regra do ao vivo. Usado ao sair
   da tela de Gravacoes e ao esconder a aba — o dono nao pode "ficar consumindo a banda de bordo sem
   necessidade". O PLAYER para (nao toca escondido) e o pedido em voo NAO e' cancelado na hora: quem cancela
   o "ninguem acompanhando" e' a janela de 60 s do terra (o batimento do HD so' corre nesta tela e visivel),
   entao voltar dentro da janela RETOMA de onde parou (feature 016 — e' o que a prova
   `e2e-o-player-nao-vaza-de-tela` mede). */
function pararOEencerrarHd() {
  for (const slot of [0, 1]) {
    const v = ((PLAYER || {}).vids || [])[slot];
    if (v) { try { v.pause(); } catch (e) { /* sem player aberto, segue */ } }
  }
  S.hdPausadoPorMim = true;   /* quem voltar tem de RETOMAR (feature 016) */
}

/* VOLTOU PARA A TELA (ou para a aba): RETOMA DE ONDE PAROU (feature 016 + 024). */
function retomarHd() {
  if (S.tela !== 'gravacoes' || !S.tocando || !S.hdPausadoPorMim) return;
  S.hdPausadoPorMim = false;
  const v = ((PLAYER || {}).vids || [])[PLAYER.ativo];
  if (v) { try { v.play(); } catch (e) { /* o autoplay pode esperar o gesto */ } }
}

/* ---------------------------------------------------------------- rodape e utilidades */
function atualizarRodape() {
  const total = S.cameras.length, sel = S.selecionadas.size;
  const inicio = total ? 1 : 0;
  const fim = Math.min(porPagina() * porPagina() * (S.pagina - 1) + porPagina() * porPagina(), sel);
  /* o rodape agora e' so' a linha de direitos (dono, 24/11/2026): a contagem so' existe se o elemento
     estiver na tela — sem ele, nada quebra. */
  const alvo = $('contagem-selecao');
  if (alvo) alvo.textContent = `Mostrando ${inicio}-${fim} de ${sel} câmeras selecionadas (total ${total})`;
}
function relogios() {
  const d = new Date();
  const sela = `${d.getFullYear()}-${dois(d.getMonth() + 1)}-${dois(d.getDate())} ${dois(d.getHours())}:${dois(d.getMinutes())}:${dois(d.getSeconds())}`;
  document.querySelectorAll('[data-relogio]').forEach((e) => { e.textContent = sela; });
}

function trocarTela(tela) {
  /* SAIR DA TELA DE GRAVACOES ENCERRA O TRECHO DO HD (feature 024, 04/12/2026). O `pagehide` so' dispara
     ao FECHAR a aba/navegador — trocar de tela DENTRO do app nao o dispara, e o trecho seguia sendo
     tocado/baixado com a tela fora (defeito do dono: "eu sai da tela ... ainda estava transmitindo"). */
  /* SAIR DA TELA DE GRAVACOES: o batimento do HD para (entao o terra cancela o pedido sozinho na janela de
     60 s) e o player JA' E' PAUSADO pela propria troca de tela (feature 016). Aqui so' se' marca que QUEM
     VOLTAR tem de retomar — a pausa explicita deste helper e' da ABA ESCONDIDA. (Medido na regressao:
     repetir a pausa aqui abortava a troca — a prova `e2e-pagina-unica-de-gravacoes` deixava de desenhar a
     tabela da tela Cameras, e o `e2e-o-player-nao-vaza-de-tela` deixava de retomar.) */
  if (S.tela === 'gravacoes' && tela !== 'gravacoes') S.hdPausadoPorMim = true;
  S.tela = tela; S.pagina = 1;
  if (tela === 'gravacoes') retomarHd();
  document.querySelectorAll('.item[data-tela]').forEach((b) => b.classList.toggle('on', b.dataset.tela === tela));
  /* entrou na tela de Gravacoes: desenha E bate ponto na hora (o pedido do HD tem a mesma janela de
     60 s do ao vivo — feature 018). O batimento depende da lista de pedidos, por isso vem no `then`. */
  if (tela === 'gravacoes') { Promise.all([carregarTransmissao(), carregarHd()]).then(() => { desenharTela(); baterPonto(); }); }
  if (tela === 'visualizar') {
    desenharVisualizar();
    /* voltou para a tela do video: bate o "estou aqui" NA HORA (nao espera o tick de 10 s) — assim o
       retorno dentro da janela de 60 s nunca perde a sessao por atraso. */
    baterPonto();
  }
  else if (S.eventos.length === 0) dadosExtras().then(desenharTela);
  else desenharTela();
  desenharTela();
  atualizarRodape();
}

/* ---------------------------------------------------------------- eventos de interface */
$('form-entrar').addEventListener('submit', entrar);

/* O ENDERECO da tela do cliente (plano, Fase 1 P1): quem recebe o acesso recebe tambem o link — o
   cliente so' abre o endereco, sem manual e sem instalar nada. */
(function mostrarEndereco() {
  const url = location.origin + '/app/';
  const alvo = document.getElementById('endereco-texto');
  if (alvo) alvo.textContent = url;
  const b = document.getElementById('copiar-endereco');
  if (b) b.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(url); b.textContent = 'copiado'; }
    catch (e) { b.textContent = 'selecione e copie'; }
  });
})();
document.querySelectorAll('.item[data-tela]').forEach((b) => b.addEventListener('click', () => trocarTela(b.dataset.tela)));
/* A GRADE NUM ÍCONE SÓ (rodada 044, dono 09/12/2026): o botão de grade percorre os MESMOS quatro modos
   que os quatro botões percorriam — Automático → 2×2 → 3×3 → 4×4 → volta. O rótulo ao lado do ícone diz
   em que modo está, então o estado não fica escondido no ícone. O comportamento de cada modo é o de
   antes: o manual reinicia a seleção (todas as câmeras) e o Automático não. */
const MODOS_DA_GRADE = [
  { rotulo: 'Automático', auto: true, layout: 3 },
  { rotulo: '2×2', auto: false, layout: 2 },
  { rotulo: '3×3', auto: false, layout: 3 },
  { rotulo: '4×4', auto: false, layout: 4 },
];
function modoDaGrade() {
  const i = MODOS_DA_GRADE.findIndex((m) => (m.auto ? S.auto : (!S.auto && S.layout === m.layout)));
  return i < 0 ? 0 : i;
}
function pintarBotaoDaGrade() {
  const b = $('btn-grade'), r = $('btn-grade-modo');
  if (!b) return;
  const m = MODOS_DA_GRADE[modoDaGrade()];
  if (r) r.textContent = m.rotulo;
  b.title = 'Grade de vídeo — clique para trocar (agora: ' + m.rotulo + ')';
}
$('btn-grade').addEventListener('click', () => {
  const m = MODOS_DA_GRADE[(modoDaGrade() + 1) % MODOS_DA_GRADE.length];
  S.auto = m.auto; S.layout = m.layout; S.pagina = 1;
  if (!S.auto) S.selecionadas = new Set(S.cameras.map((c) => c.id));
  pintarBotaoDaGrade();
  desenharVisualizar(); atualizarRodape();
});
/* O "IA · Análises" saiu da TELA (dono, 09/12/2026: "IA-Análises não vamos utilizar por enquanto, pode
   remover"). O caminho de analytics continua no código, DORMENTE: S.ia nasce false e desenharCaixas
   volta cedo sem ele (app.js: "if (!S.ia) return;") — voltar a ligar é recolocar o botão. */
/* "LIGAR TODAS" / "DESLIGAR TODAS" (rodada 043): acao de grupo, nao do quadro de uma camera. */
{ const _bL = $('btn-ligar-todas'); if (_bL) _bL.addEventListener('click', () => ligarTodasAsCameras()); }
{ const _bD = $('btn-desligar-todas'); if (_bD) _bD.addEventListener('click', () => desligarTodasAsCameras()); }
/* O "Destacar" e o "Tela cheia" saíram da BARRA (dono, 09/12/2026: "deve ser apenas um botãozinho no
   player, como já tem o ver em tela cheia"). O destaque/tela cheia de UMA câmera vive no botão do
   PRÓPRIO quadro (o `⤢`, que chama abrirDestaque([c.id])) e no duplo clique na janela — o abrirDestaque
   e o alternarTelaCheia continuam existindo e são usados por lá. */
/* RECOLHER/ABRIR O MENU (dono, 24/11/2026: "pode inclusive colocar um botao para colapsar o sidemenu e
   aumentar ainda mais o espaco util"). O estado fica guardado no navegador, a barra fica `inert`
   (nada de tabular por dentro de uma barra de 0 px) e a grade se recalcula sozinha. */
const CHAVE_MENU = 'lecsor-menu-recolhido';
function aplicarMenu(recolhido) {
  document.body.classList.toggle('recolhido', recolhido);
  const b = $('btn-menu'), lat = $('lateral');
  if (b) {
    b.textContent = recolhido ? '»' : '«';
    const nome = recolhido ? 'Abrir menu' : 'Recolher menu';
    b.title = nome + ' (atalho: [)';
    b.setAttribute('aria-label', nome);
    b.setAttribute('aria-expanded', String(!recolhido));
  }
  if (lat) {
    lat.setAttribute('aria-hidden', String(recolhido));
    if ('inert' in lat) lat.inert = recolhido;
  }
  ajustarGrade();
}
try { aplicarMenu(localStorage.getItem(CHAVE_MENU) === '1'); } catch (e) { /* sem memoria local */ }
$('btn-menu').addEventListener('click', () => {
  const proximo = !document.body.classList.contains('recolhido');
  try { localStorage.setItem(CHAVE_MENU, proximo ? '1' : '0'); } catch (e) { /* sem memoria local */ }
  aplicarMenu(proximo);
});
document.addEventListener('keydown', (ev) => {
  const alvo = (ev.target && ev.target.tagName) || '';
  if (ev.key === '[' && !/^(INPUT|TEXTAREA|SELECT)$/.test(alvo)) $('btn-menu').click();
});
/* O cliente saiu da tela (fechou, desligou o computador): avisa o lado terra na hora — e' o que faz o
   arquivo da gravacao ser apagado. Sem isto, a varredura do lado terra apaga sozinha depois do prazo. */
function avisarQueSaio(pendente) {
  try {
    const corpo = JSON.stringify({ embarcacao_id: S.embarcacaoId || '', pendente: !!pendente });
    const bolo = new Blob([corpo], { type: 'application/json' });
    if (!(navigator.sendBeacon && navigator.sendBeacon('/api/transmissao/sair', bolo))) {
      fetch('/api/transmissao/sair', { method: 'POST', body: corpo, keepalive: true });
    }
  } catch (e) { /* a varredura do lado terra apaga depois do prazo */ }
}

/* Gravacao pronta e ainda NAO baixada: o navegador avisa antes de a tela sumir. */
window.addEventListener('beforeunload', (ev) => {
  if (gravacoesNaoBaixadas().length) {
    ev.preventDefault();
    ev.returnValue = 'Há gravação para baixar: ela é apagada quando você sair da tela.';
    return ev.returnValue;
  }
});

/* O `pagehide` dispara IGUAL numa recarga (F5) e ao fechar a aba: o pedido vai marcado `pendente` e o
   lado terra o segura por alguns segundos — a pagina que RECARREGAR cancela no primeiro batimento. */
window.addEventListener('pagehide', () => avisarQueSaio(true));
/* a janela mudou de tamanho: a grade é recalculada (a imagem da câmera continua inteira, sem corte) */
window.addEventListener('resize', () => ajustarGrade());
/* O palco muda de tamanho SEM a janela mudar: barra lateral recolhida, tela cheia/Destaque, zoom e o
   proprio primeiro calculo (a janela ainda esta' montando quando a grade nasce). E' o ResizeObserver
   que faz a grade ser RESPONSIVA de verdade — sem ele a grade so' se reajustava no `resize` da janela
   (dono, 24/11/2026: "as telas precisam ser mais responsivas e utilizar o maior espaco possivel"). */
if (typeof ResizeObserver === 'function') {
  const palcoVivo = document.getElementById('palco');
  if (palcoVivo) new ResizeObserver(() => ajustarGrade()).observe(palcoVivo);
}

$('btn-sair').addEventListener('click', async () => {
  avisarQueSaio();                                        /* apaga o que foi gravado para ele */
  await api('/api/sair', { method: 'POST' });
  location.reload();
});
/* O SELETOR DE EMBARCAÇÕES (rodada 045) ouve os PRÓPRIOS cliques — o controle é montado pelo
   `desenharSeletorDeEmbarcacoes()` (o `change` do antigo `<select>` saiu). Aqui fica só o que fecha a
   lista quando o cliente clica fora dela (ou aperta Esc). */
document.addEventListener('click', (ev) => {
  const lista = $('embarcacao-lista');
  if (!lista || lista.classList.contains('oculto')) return;
  if (!(ev.target && ev.target.closest && ev.target.closest('.seletor-emb'))) lista.classList.add('oculto');
});
document.addEventListener('keydown', (ev) => {
  if (ev.key !== 'Escape') return;
  const lista = $('embarcacao-lista');
  if (lista) lista.classList.add('oculto');
});
/* Os botoes do rodape SAIRAM na 0.13.2 (dono, 24/11/2026: "diminua o rodape ... mantenha apenas
   'Lecsor - Todos os direitos reservados'"): os listeners ficam ligados SO' se o elemento existir,
   para o app nao quebrar no boot com um rodape enxuto. */
const bLimpar = $('limpar');
if (bLimpar) bLimpar.addEventListener('click', () => { S.selecionadas = new Set(); S.pagina = 1; desenharVisualizar(); atualizarRodape(); });
const bAlertas = $('todos-alertas');
if (bAlertas) bAlertas.addEventListener('click', () => trocarTela('alertas'));
const bRelat = $('ir-relatorios');
if (bRelat) bRelat.addEventListener('click', () => trocarTela('relatorios'));
/* o ano da linha de direitos vem do relogio da maquina (nunca fica velho na tela) */
const elAno = $('ano'); if (elAno) elAno.textContent = String(new Date().getFullYear());
/* O DIA DA GRAVAÇÃO (dono, 30/11/2026: "isso está muito confuso"). Um clique por passo — nada de
   digitar. O campo `date` fica para quem quer pular longe; "hoje" volta ao dia corrente. */
/* O COMANDO EM EXECUÇÃO AVISA (036 — dono, 09/12/2026, com dois prints da tela de Gravações: "quando eu
   seleciono uma câmera, e depois seleciono outra, fica aparecendo ainda a primeira na tela sem nenhum
   aviso, então parece que não funcionou ... precisa ter algo que mostre o usuário que o comando está em
   execussão"). O aviso mora no PALCO DO TRECHO (onde o cliente olha), com `role="status"` para o leitor de
   tela anunciar, e some SOZINHO quando o conteúdo novo já está na tela — aviso que fica preso é mentira. */
let AVISO_TRABALHANDO = 0;
function mostrarTrabalhando(texto) {
  const cx = $('hd-trecho');
  if (!cx) return;
  let el = cx.querySelector('.hd-trabalhando');
  if (!el) {
    el = document.createElement('div');
    el.className = 'hd-trabalhando';
    el.setAttribute('role', 'status'); el.setAttribute('aria-live', 'polite');
    cx.appendChild(el);   // por ULTIMO: o palco acabou de ser redesenhado
  }
  el.textContent = texto || 'trabalhando…';
  el.hidden = false;
  if (AVISO_TRABALHANDO) clearTimeout(AVISO_TRABALHANDO);
  AVISO_TRABALHANDO = setTimeout(() => { AVISO_TRABALHANDO = 0; esconderTrabalhando(); }, 1500);
}
function esconderTrabalhando() {
  const cx = $('hd-trecho');
  const el = cx && cx.querySelector('.hd-trabalhando');
  if (el) el.hidden = true;
}

/* O TRECHO PERTENCE AO DIA (039, dono 09/12/2026: "selecionei o dia 08/12 (ontem) … mas não carrega").
   Trocar o dia fecha o trecho aberto — a MESMA regra do seletor de câmera (`:3269`, rodada 036) e das abas
   (`:3285`). Sem isto o player ficava com o quadro e o título de OUTRO dia (medido: a fita em 08/12 e o
   título do trecho em "09/12/2026 09:59:01"), e o clique no bloco apontado não trocava a imagem. */
const fecharOTrechoDoDia = () => { S.tocando = null; };
const campoDia = $('hd-de-data');
if (campoDia) campoDia.addEventListener('change', () => {
  fecharOTrechoDoDia();
  S.cursor = null; S.selecao = null; desenharTela(); mostrarTrabalhando('mudando o dia…');
});
const botaoDiaAntes = $('hd-dia-antes');
if (botaoDiaAntes) botaoDiaAntes.addEventListener('click', () => {
  fecharOTrechoDoDia();
  andarDia(-1); desenharTela(); mostrarTrabalhando('mudando o dia…');
});
const botaoDiaDepois = $('hd-dia-depois');
if (botaoDiaDepois) botaoDiaDepois.addEventListener('click', () => {
  fecharOTrechoDoDia();
  andarDia(1); desenharTela(); mostrarTrabalhando('mudando o dia…');
});
const botaoHoje = $('hd-hoje');
if (botaoHoje) botaoHoje.addEventListener('click', () => {
  const campo = $('hd-de-data'); if (campo) campo.value = '';
  fecharOTrechoDoDia();
  S.cursor = null; S.selecao = null; desenharTela(); mostrarTrabalhando('voltando para hoje…');
});
/* A CÂMERA DA VEZ (feature 010, F4): trocar de câmera é trocar a fita, o acervo e o player dela.
   O TRECHO PERTENCE À FITA, E A FITA É DA CÂMERA DA VEZ (036 — dono, 09/12/2026: "fica aparecendo ainda a
   primeira na tela"). Trocar de câmera FECHA o trecho aberto — a MESMA regra da troca de aba (`:3184`) —,
   senão o player continua mostrando o quadro da câmera anterior e o cliente acha que nada aconteceu. */
const seletorCamera = $('hd-camera');
if (seletorCamera) seletorCamera.addEventListener('change', () => {
  S.cameraDoHd = seletorCamera.value; S.cursor = null; S.selecao = null;
  const fechou = !!S.tocando;
  S.tocando = null;
  desenharTela();
  /* O NOME vem da opção escolhida (o rótulo bonito que o seletor já mostra) — o id do cadastro não é
     linguagem de cliente. */
  const op = seletorCamera.options[seletorCamera.selectedIndex];
  const rotulo = (op && op.textContent) || 'a câmera escolhida';
  mostrarTrabalhando('mostrando a gravação de ' + rotulo + (fechou ? ' — o trecho anterior fechou' : '') + '…');
});

/* O NIVEL 1 DA CASCATA (Fase 4 - dono, 18/12/2026: "para linha do tempo precisa selecionar
   empresa>embarcacao>camera/radar"): trocar a EMPRESA zera a embarcacao e a camera/radar - a cascata
   desce, nunca fica com escolha de uma empresa anterior. E' a prova que o dono pediu: trocar a empresa
   e ver as embarcacoes E as cameras trocarem. */
const seletorEmpresa = $('hd-empresa');
if (seletorEmpresa) seletorEmpresa.addEventListener('change', () => {
  S.empresaDoHd = seletorEmpresa.value;
  S.embarcacaoDoHd = ''; S.cameraDoHd = '';
  /* A REGRA DO DONO (18/12/2026, verbatim): "se houver apenas uma embarcacao, e uma unica camera, nao
     precisa abrir mais nenhum seletor, mas se houver mais de uma embarcacao e mais de uma camera,
     precisa abrir o seletor pra elas". Entao: a empresa com UMA embarcacao ja' a marca sozinha (a
     cascata segue sem ele abrir nada); com mais de uma, a escolha fica com ele e o seletor do menu
     mostra SO' as embarcacoes daquela empresa. */
  const daCasa = embarcacoesDaEmpresa();
  /* O CLIENTE marca embarcacoes no seletor do cabecalho (`S.embarcacoesSel`) e o OBSERVADOR escolhe na
     ARVORE (`S.embarcacaoDoHd`). Com a empresa de UMA embarcacao, OS DOIS ganham ela sozinha - e' o
     pedido do dono (18/12/2026): "a fita so' aparece se selecionar a embarcacao na lateral, deveria
     aparecer ja' quando selecionada a empresa no topo, ja' que a empresa tem apenas uma embarcacao". */
  S.embarcacoesSel = new Set(daCasa.length === 1 ? [daCasa[0].id] : []);
  S.embarcacaoDoHd = daCasa.length === 1 ? daCasa[0].id : '';
  S.cursor = null; S.selecao = null;
  desenharSeletorDeEmbarcacoes();
  desenharTela();
  mostrarTrabalhando('mostrando as gravações de ' + (S.empresaDoHd || 'todas as empresas') + '…');
});

/* AS ABAS (feature 012, item 5 — dono, 02/12/2026): ao clicar numa aba, troca o estado e redesenha.
   SAIR DA "LINHA DO TEMPO" FECHA O TRECHO (prova 015, 02/12/2026): com um trecho aberto, a janela do player
   ficava por cima das listas e o clique nas abas "Gravado do HD"/"Gravado ao Vivo" não mostrava lista nenhuma
   — o defeito que o dono mediu na tela viva. O trecho pertence à fita: saiu da fita, o trecho fecha. */
document.querySelectorAll('#grav-abas [data-aba]').forEach((b) => b.addEventListener('click', () => {
  const aba = b.getAttribute('data-aba');
  if (aba !== 'linha' && S.tocando) S.tocando = null;
  S.abaGravacoes = aba;
  desenharTela();
}));

/* HD do radar: o cliente ve o catalogo, pede o trecho e baixa (o bordo e' quem envia). */
/* O ESCOPO DO HD (rodada 054, dono 10/12/2026): a linha do tempo tem de ser a de UMA embarcação. O
   observador escolhe na ÁRVORE do menu (`S.embarcacaoDoHd`); o cliente, no seletor do cabeçalho. '' =
   todas — o comportamento de sempre. */
function embarcacoesDoHd() {
  let esc = (S.papel === 'observador') ? (S.embarcacaoDoHd || '') : (embarcacoesDaConsulta() || '');
  /* UMA EMBARCACAO SO' NAO E' ESCOLHA (dono, 18/12/2026, verbatim: "se houver apenas uma embarcacao, e
     uma unica camera, nao precisa abrir mais nenhum seletor"). MEDIDO na prova 014 (18/12/2026): com UMA
     embarcacao a lista do cliente considera "todas" (`embarcacoesDaConsulta` devolve '' quando a marcacao
     cobre a lista inteira), o escopo voltava vazio e a fita pedia uma escolha que nao existe -
     `nota: "escolha a embarcacao (e a camera/radar) para ver a linha do tempo"`, `zoom20: false`. Com uma
     so' na lista, "todas" E' ela. */
  if (!esc) {
    const daVez = embarcacoesDaEmpresa();
    if (daVez.length === 1) esc = daVez[0].id;
  }
  if (!esc) return '';
  /* NIVEL 2 DENTRO DO NIVEL 1: a embarcacao so' vale se for da EMPRESA escolhida. Trocar a empresa zera
     a embarcacao e a camera (o handler do `#hd-empresa` faz isso), e esta checagem garante que uma
     escolha antiga nao sobreviva a troca. */
  const e = ((S.hd || {}).embarcacoes || []).find((x) => String(x.id) === String(esc));
  if (e && S.empresaDoHd && String(e.empresa_nome || '') !== String(S.empresaDoHd)) return '';
  return esc;
}

/* A EMBARCACAO DA VEZ (nivel 2), VALENDO PARA OS DOIS PAPEIS: o observador escolhe na arvore
   (`S.embarcacaoDoHd`); o cliente, no seletor do cabecalho (`embarcacoesDaConsulta()`). Uma so'
   embarcacao = a da vez; varias marcadas (lista `a,b`) = sem filtro por embarcacao, porque o servidor
   ja' recortou o payload por elas. */
function embarcacaoDaVez() {
  if (S.papel === 'observador') return S.embarcacaoDoHd || '';
  const c = embarcacoesDaConsulta() || '';
  return c.includes(',') ? '' : c;
}

/* A EMBARCACAO DA VEZ JA' PASSADA PELO NIVEL 1: se a escolha do nivel 2 nao e' da EMPRESA escolhida
   (o caso da troca de empresa, quando a embarcacao antiga ainda esta' marcada), ela nao vale - a cascata
   desce e a tela espera a escolha nova. */
function embarcacaoEscolhida() {
  /* O MESMO ESCOPO DA FITA (18/12/2026): com UMA embarcacao so', `embarcacoesDoHd()` ja' a devolve -
     antes o `embarcacaoDaVez()` do cliente voltava '' ("todas") e a fita ficava pedindo escolha. */
  const id = embarcacoesDoHd() || embarcacaoDaVez();
  if (!id) return '';
  const e = ((S.hd || {}).embarcacoes || []).find((x) => String(x.id) === String(id));
  if (e && S.empresaDoHd && String(e.empresa_nome || '') !== String(S.empresaDoHd)) return '';
  return id;
}

/* O ACERVO DE UMA EMBARCACAO (nivel 2 na pratica): o payload de hoje etiqueta o catalogo por
   `embarcacao_nome` (a rota do HD grava `cat["embarcacao_nome"] = e["nome"]`), e pode vir tambem o
   `embarcacao_id`. Tenta pelo id; se o payload nao trouxer id nenhum, casa pelo NOME da embarcacao
   escolhida. Sem etiqueta confiavel, vale o recorte que o servidor ja' mandou - nunca zera a tela. */
function daEmbarcacaoEscolhida(cat) {
  /* NIVEL 1: com a EMPRESA escolhida, o acervo e' o das embarcacoes DELA - as outras empresas saem da
     tela, inclusive a camera da embarcacao antiga que ficou marcada na troca. */
  let fora = cat;
  if (S.empresaDoHd) {
    const daCasa = embarcacoesDaEmpresa();
    const ids = new Set(daCasa.map((e) => String(e.id)));
    const nomes = new Set(daCasa.map((e) => String(e.nome || '')));
    const casa = (c) => ids.has(String(c.embarcacao_id || '')) || nomes.has(String(c.embarcacao_nome || ''));
    if (cat.some(casa)) fora = cat.filter(casa);
  }
  /* NIVEL 2: a EMBARCACAO escolhida (ja' validada pela empresa). */
  const id = embarcacaoEscolhida();
  if (!id) return fora;
  const porId = fora.filter((c) => String(c.embarcacao_id || '') === String(id));
  if (porId.length) return porId;
  const e = ((S.hd || {}).embarcacoes || []).find((x) => String(x.id) === String(id));
  const nome = e ? String(e.nome || '') : '';
  if (nome) {
    const porNome = fora.filter((c) => String(c.embarcacao_nome || '') === nome);
    if (porNome.length) return porNome;
  }
  return fora;
}

/* AS EMPRESAS DO HD (Fase 4, nivel 1): os nomes saem das embarcacoes que o payload ja' traz, cada uma
   com `empresa_nome` (medido: ground/api.py:5748 no observador e :5786 no cliente). Ordem alfabetica. */
function empresasDoHd() {
  const nomes = [];
  for (const e of ((S.hd || {}).embarcacoes || [])) {
    const n = String(e.empresa_nome || '');
    if (!nomes.includes(n)) nomes.push(n);
  }
  return nomes.sort((x, y) => x.localeCompare(y));
}

/* AS EMBARCACOES DA EMPRESA ESCOLHIDA (nivel 2): e' o que a arvore do observador mostra. Sem empresa
   escolhida, devolve todas (a tela de sempre). */
function embarcacoesDaEmpresa() {
  const emp = S.empresaDoHd || '';
  const todas = (S.hd || {}).embarcacoes || [];
  return emp ? todas.filter((e) => String(e.empresa_nome || '') === emp) : todas;
}

/* O NIVEL 1 NA TELA: o seletor de EMPRESA. A escolha nao pode apontar para empresa que sumiu do payload
   (troca de papel/dia): cai para '' e a cascata reinicia pelo topo. */
function preencherSeletorDeEmpresa() {
  if (S.empresaDoHd == null) S.empresaDoHd = '';
  const sel = $('hd-empresa'); if (!sel) return;
  const nomes = empresasDoHd();
  if (S.empresaDoHd && !nomes.includes(S.empresaDoHd)) { S.empresaDoHd = ''; S.embarcacaoDoHd = ''; S.cameraDoHd = ''; }
  sel.innerHTML = '';
  const vazia = document.createElement('option');
  vazia.value = ''; vazia.textContent = 'escolha a empresa';
  sel.appendChild(vazia);
  for (const n of nomes) {
    const o = document.createElement('option');
    o.value = n; o.textContent = n || 'Sem empresa';
    if (n === S.empresaDoHd) o.selected = true;
    sel.appendChild(o);
  }
}

function nomeDaEmbarcacaoDoHd() {
  if (S.papel !== 'observador' || !S.embarcacaoDoHd) return '';
  const e = ((S.hd || {}).embarcacoes || []).find((x) => x.id === S.embarcacaoDoHd);
  return e ? e.nome : '';
}

/* A ÁRVORE DE GRAVAÇÕES (rodada 054 — a ideia é do dono, 10/12/2026: "e se houvessem sublinks no
   sidebar? Gravações > Empresa1 > Embarcação1 Embarcação2 Embarcação3; Empresa2 > Embarcação1"). É o
   observador (tipo 4) escolhendo DE QUAL barco é o radar cuja linha do tempo ele vê — antes os radares
   de barcos diferentes eram costurados numa faixa só e a tela ainda dizia "costurados sem emenda". A
   árvore diz o que cada embarcação TEM publicado, para não levar o observador a uma tela em branco. */
function desenharArvoreDeGravacoes() {
  const cx = $('arvore-grav'); if (!cx) return;
  /* SUBLINKS DE VERDADE, QUE ABREM E FECHAM (dono, 10/12/2026: "não é assim, são sublinks normais de
     sidebar, tem que colapsar, clica em Gravações, mostra os links de empresas, clica nos links das
     empresas, abre os links das embarcações daquela empresa"). Duas regras dele:
       - a árvore é DA TELA DE GRAVAÇÕES: fora dela (o Radar ao vivo) o menu não a mostra;
       - a empresa é um SUBLINK QUE ABRE: as embarcações dela só aparecem depois do clique. */
  /* A ARVORE E' A CASCATA NA TELA DO OBSERVADOR: com a EMPRESA escolhida no nivel 1, so' o grupo dela
     aparece (a embarcacao do nivel 2 sai daqui). Sem empresa escolhida, a arvore inteira - como era. */
  const ems = embarcacoesDaEmpresa();
  const mostra = S.papel === 'observador' && S.tela === 'gravacoes' && ems.length > 0;
  cx.classList.toggle('oculto', !mostra);
  if (!mostra) { limpar(cx); return; }
  limpar(cx);
  const bTodas = document.createElement('button');
  bTodas.type = 'button';
  bTodas.className = 'arvore-todas' + (S.embarcacaoDoHd ? '' : ' on');
  bTodas.textContent = 'todas as embarcações';
  bTodas.title = 'a linha do tempo de todas as embarcações de todas as empresas';
  bTodas.onclick = () => escolherEmbarcacaoDoHd('');
  cx.appendChild(bTodas);
  const porEmpresa = new Map();
  for (const e of ems) {
    const k = e.empresa_nome || 'Sem empresa';
    if (!porEmpresa.has(k)) porEmpresa.set(k, []);
    porEmpresa.get(k).push(e);
  }
  for (const [empresa, lista] of porEmpresa) {
    const aberta = S.empresasAbertas.has(empresa);
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'arvore-empresa' + (aberta ? ' aberta' : '');
    b.dataset.empresa = empresa;
    b.setAttribute('aria-expanded', aberta ? 'true' : 'false');
    b.title = empresa + ' — ' + lista.length + ' embarcação(ões) · clique para '
      + (aberta ? 'fechar' : 'abrir');
    const seta = document.createElement('span');
    seta.className = 'arvore-seta';
    seta.textContent = aberta ? '▾' : '▸';
    const nome = document.createElement('span');
    nome.className = 'arvore-empresa-nome';
    nome.textContent = empresa;
    const conta = document.createElement('span');
    conta.className = 'arvore-conta';
    conta.textContent = String(lista.length);
    b.append(seta, nome, conta);
    b.onclick = () => {
      if (aberta) S.empresasAbertas.delete(empresa); else S.empresasAbertas.add(empresa);
      desenharArvoreDeGravacoes();
    };
    cx.appendChild(b);
    if (!aberta) continue;
    for (const e of lista) {
      const tem = (Number(e.catalogos) || 0) > 0;
      const eb = document.createElement('button');
      eb.type = 'button';
      eb.className = 'arvore-embarcacao' + (S.embarcacaoDoHd === e.id ? ' on' : '') + (tem ? '' : ' vazia');
      eb.dataset.emb = e.id;
      eb.title = tem
        ? (e.nome + ' — ' + e.catalogos + ' câmera(s) com gravação publicada'
           + (e.empresa_nome ? ' (' + e.empresa_nome + ')' : ''))
        : (e.nome + ' — o bordo não publicou gravação nenhuma');
      /* O NOME OCUPA A LINHA (a barra tem 216 px): o aviso de "sem HD publicado" vai ABAIXO, em letra
         menor — ao lado, ele espremia o nome da embarcação em duas linhas (visto na captura da prova). */
      const nm = document.createElement('span');
      nm.className = 'arvore-nome';
      nm.textContent = e.nome;
      eb.appendChild(nm);
      if (!tem) {
        const s = document.createElement('span');
        s.className = 'arvore-sem';
        s.textContent = 'sem HD publicado';
        eb.appendChild(s);
      }
      eb.onclick = () => escolherEmbarcacaoDoHd(e.id);
      cx.appendChild(eb);
    }
  }
}

function escolherEmbarcacaoDoHd(id) {
  S.embarcacaoDoHd = (id && S.embarcacaoDoHd !== id) ? id : '';
  /* escolhida uma embarcação, a empresa dela fica ABERTA (o observador vê onde está) */
  if (S.embarcacaoDoHd) {
    const e = ((S.hd || {}).embarcacoes || []).find((x) => x.id === S.embarcacaoDoHd);
    if (e) S.empresasAbertas.add(e.empresa_nome || 'Sem empresa');
  }
  if (S.tela !== 'gravacoes') { trocarTela('gravacoes'); return; }
  carregarHd().then(() => desenharTela());
}

async function carregarHd() {
  const emb = embarcacoesDoHd();
  const r = await api('/api/hd/catalogo' + (emb ? '?embarcacao=' + encodeURIComponent(emb) : ''));
  S.hd = (r.ok && r.corpo) || { catalogos: [], pedidos: [], embarcacoes: [] };
  return S.hd;
}
async function pedirTrechoDoHd(cameraId, arquivo, botao, silencioso, origem) {
  if (botao) { botao.disabled = true; botao.textContent = 'pedindo…'; }
  /* `origem: 'cache'` (D6/069, aprovado 18/12/2026): é o VIZINHO da tela "Gravado do HD" — o servidor
     cria a linha como cache, que não aparece na lista de ninguém e sai sozinha quando deixamos a tela. */
  const corpo = { camera_id: cameraId, arquivo };
  if (origem === 'cache') corpo.origem = 'cache';
  const r = await api('/api/hd/pedir', { method: 'POST', body: JSON.stringify(corpo) });
  if (r.ok) {
    /* A MARCA DO PEDIDO FEITO (dono, 18/12/2026): o servidor responde 4-6 s depois e a lista de pedidos
       pode demorar a trazer a chave; sem a marca, a tela ficava "pedindo" para sempre quando a linha do
       pedido nao aparecia ou ja' tinha virado `enviado` fora da lista. */
    (S.pedidoEm = S.pedidoEm || {})[cameraId + '|' + arquivo] = Date.now();
    await carregarHd(); desenharTela(); return;
  }
  if (botao) { botao.disabled = false; botao.textContent = 'pedir'; }
  /* A pré-busca dispara o pedido sozinha: um alerta ali seria um susto sem clique nenhum. */
  if (!silencioso) alert((r.corpo && r.corpo.erro) || 'não consegui pedir este trecho');
}
setInterval(relogios, 1000); setInterval(() => { if (S.tela === 'visualizar') pintarEstados(); }, 2000);
/* o marcador do "agora" da fita anda no relógio, sem redesenhar a fita (feature 020) */
setInterval(tiqueDoAgora, 1000);
/* "estou aqui" da transmissao (10 s): e' o que mantem viva a sessao aberta nesta tela */
setInterval(baterPonto, 10000);
/* O PEDIDO DE TRECHO NAO PODE PARECER TRAVADO (dono, 26/11/2026): com pedido vivo nesta tela o catalogo
   se atualiza sozinho a cada 15 s — o servidor fecha o pedido vencido (10 min) como `sem_resposta` e a
   linha passa a dizer "o bordo não respondeu…", com o botão de pedir de novo. */
setInterval(async () => {
  if (S.tela !== 'gravacoes') return;
  const vivos = (((S.hd || {}).pedidos) || []).some((p) => p.estado === 'pedido');
  if (vivos) {
    await carregarHd();
    if (S.tela === 'gravacoes') desenharTela();
  }
  /* O INTERVALO em voo ("3 de 10 minutos chegaram") tambem se atualiza sozinho ate' o terra juntar. */
  if (S.intervalo && !S.intervalo.pronto && !S.intervalo.erro) await atualizarIntervalo();
}, 15000);
/* O TRECHO ABERTO NÃO PODE PARECER TRAVADO (dono, 02/12/2026: "a tela continua da mesma forma e agora nem
   abrindo o player está mais"). Com o player ABERTO e um pedido vivo (o trecho que o bordo está mandando, ou
   o próximo que já foi pedido), o catálogo se atualiza a cada 3 s — o vídeo abre sozinho assim que o pedido
   vira `enviado`, sem o cliente ter de sair e voltar na tela. O relógio de 15 s continua para o resto. */
/* ESTA ESPERANDO ESTE TRECHO? (dono, 18/12/2026) - o pedido que o terra ainda nao devolveu na lista
   (`S.hd.pedidos` sem a chave) tambem mantem a tela buscando, ate' o pedido aparecer ou o teto vencer;
   era isto que faltava: o pedido fechou `enviado` em 4-6 s e a tela seguia "pedindo" para sempre. */
function estaEsperandoOTrecho() {
  const t = S.tocando;
  if (!t) return false;
  const t0 = (S.pedidoEm || {})[t.camera_id + '|' + t.arquivo];
  if (!t0) return false;
  if (pedidoDoTrecho(t.camera_id, t.arquivo)) return false;   // ja' apareceu
  return (Date.now() - t0) < 600000;
}
setInterval(async () => {
  if (S.tela !== 'gravacoes' || !S.tocando) return;
  const vivos = (((S.hd || {}).pedidos) || []).some((p) => p.estado === 'pedido' || p.estado === 'pedindo');
  if (!vivos && !estaEsperandoOTrecho()) return;
  await carregarHd();
  if (S.tela === 'gravacoes') desenharTela();
}, 3000);
/* fechou a aba/navegador: avisa na hora; desligar o computador fica por conta do batimento */
window.addEventListener('pagehide', () => {
  for (const id of (S.minhas || [])) {
    const bolo = new Blob([JSON.stringify({ pendente: true })], { type: 'application/json' });
    const url = '/api/transmissao/' + id + '/encerrar';
    if (!(navigator.sendBeacon && navigator.sendBeacon(url, bolo))) {
      fetch(url, { method: 'POST', body: '{"pendente":true}', keepalive: true, headers: { 'Content-Type': 'application/json' } });
    }
  }
  /* Feature 012, item 6 (dono, 02/12/2026): ao sair da tela de Gravações, cancela os pedidos de HD EM VOO
     (pedido/pedindo). É a mesma regra de parar transmissão do ao vivo. O trecho já recebido NÃO é apagado. */
  if (S.tela === 'gravacoes') {
    const pedidosEmVoo = ((S.hd || {}).pedidos || []).filter((p) => p.estado === 'pedido' || p.estado === 'pedindo');
    if (pedidosEmVoo.length) {
      const bolo = new Blob([JSON.stringify({})], { type: 'application/json' });
      if (!(navigator.sendBeacon && navigator.sendBeacon('/api/hd/cancelar', bolo))) {
        fetch('/api/hd/cancelar', { method: 'POST', body: '{}', keepalive: true, headers: { 'Content-Type': 'application/json' } });
      }
    }
  }
});
document.addEventListener('visibilitychange', () => {
  /* FORA DA ABA, O HD PARA (feature 024, 04/12/2026: "eu sai da tela e fiquei bastante tempo sem abri-la,
     e quando retornei, ainda estava transmitindo ... ela deveria ter parado apos 1 minuto fora da pagina,
     como na pagina de visualizacao, as regras devem ser as mesmas"). Escondida a aba, o player do HD para
     e o pedido em voo e' cancelado — e o terra cancela o que restar pelo batimento (60 s). */
  if (document.visibilityState === 'visible') { baterPonto(); retomarHd(); }
  else if (S.tela === 'gravacoes') pararOEencerrarHd();
});
abrir();
