// Servidor local dentro do aplicativo: o próprio app sobe API + mediamtx (+ agente de análise) a
// partir do código QUE VAI NO PACOTE (`resources/servidor`). Fora dos arquivos do app não roda nada.
const { spawn, spawnSync } = require('child_process');
const fs = require('fs');
const http = require('http');
const path = require('path');

let filhos = [];
let querendo = false;      // true enquanto o servidor DEVE estar no ar (liga o reinício automático)
let configAtual = null;

function raizRecursos() { return process.resourcesPath || path.join(__dirname, '..'); }

// O código do servidor embutido no instalador (extraResources -> resources/servidor).
function servidorEmbutido() {
  const pasta = path.join(raizRecursos(), 'servidor');
  return fs.existsSync(path.join(pasta, 'ground', 'api.py')) ? pasta : '';
}

// O repositório em uso: o do config.json (bancada/engenharia) ou o embutido no pacote (cliente).
function repoDe(config) {
  const pedido = String(((config || {}).servidorLocal || {}).repo || '').trim() || String(process.env.LECSOR_REPO || '').trim();
  if (pedido && fs.existsSync(path.join(pedido, 'ground', 'api.py'))) return pedido;
  return servidorEmbutido();
}

// O mesmo interpretador roda a API e o repasse do mediamtx (`runOnAvailable: python ground/repasse.py`).
function pythonDe(repo) {
  const candidatos = [
    process.env.LECSOR_PYTHON,
    repo ? path.join(repo, '.venv', 'Scripts', 'python.exe') : '',
    path.join(raizRecursos(), 'servidor', 'python', 'python.exe'),   // embutido no instalador
    path.join(__dirname, '..', 'tools', 'python', 'python.exe')      // bancada
  ];
  for (const c of candidatos) if (c && fs.existsSync(c)) return c;
  return 'python';
}

// O ffmpeg embutido no instalador (resources/ffmpeg/ffmpeg.exe). É ele que faz a máquina listar e
// capturar câmera SEM depender de instalação manual.
function ffmpegDe() {
  const exe = path.join(raizRecursos(), 'ffmpeg', process.platform === 'win32' ? 'ffmpeg.exe' : 'ffmpeg');
  return fs.existsSync(exe) ? exe : '';
}

// Ambiente gravado no pacote (perfil do papel): Supabase, token de ingestao e embarcacao. Fica
// FORA do git e DENTRO do instalador — e' o que faz o PC nascer configurado (plug & play), sem
// ninguem digitar chave nem endereco. Nenhum valor de segredo entra em log.
// O instalador grava em `ground/ambiente.json`; a leitura aceita as DUAS posicoes (raiz e ground/),
// porque ler so' a raiz deixava o PC de captura SEM token nem embarcacao — e o anuncio do cadastro
// ao lado terra falhava em silencio ("sem lado terra/token de ingestao"), com a camera fora da tela
// do cliente, do "Tempo real" e da "Producao" (medido 18/11/2026).
function ambienteDoPacote(repo) {
  if (!repo) return {};
  const juntar = (p) => {
    try {
      if (!fs.existsSync(p)) return {};
      const d = JSON.parse(fs.readFileSync(p, 'utf8'));
      return (d && typeof d === 'object' && !Array.isArray(d)) ? d : {};
    } catch (e) {
      return {};
    }
  };
  const deGround = juntar(path.join(repo, 'ground', 'ambiente.json'));
  const daRaiz = juntar(path.join(repo, 'ambiente.json'));
  return Object.assign({}, deGround, daRaiz);
}

// CHAVE DE LICENCA (dono, 19/11/2026): quando o PC foi ATIVADO com a chave, a embarcacao desta
// maquina vem do vinculo guardado (`<pasta de dados>\licenca.json`) e NAO do pacote — e' o que faz um
// instalador so' servir para qualquer barco. Instalacao antiga (sem licenca) segue pelo
// `ambiente.json`, sem quebrar nada. Nenhum valor de chave vai para log: aqui so' se le o arquivo.
function caminhoDaLicenca(env) {
  const direto = String((env || {}).LECSOR_LICENCA || '').trim();
  if (direto) return direto;
  const banco = String((env || {}).LECSOR_BANCO || '').trim();
  if (!banco) return '';
  return path.join(path.dirname(banco), 'licenca.json');
}

function licencaDaMaquina(env) {
  const arquivo = caminhoDaLicenca(env);
  if (!arquivo) return {};
  try {
    if (!fs.existsSync(arquivo)) return {};
    const d = JSON.parse(fs.readFileSync(arquivo, 'utf8'));
    if (!d || typeof d !== 'object' || !String(d.chave || '').trim()) return {};
    return Object.assign({}, d, { arquivo });
  } catch (e) {
    return {};
  }
}

// 075 F16 (dono, 30/12/2026 — *"por que o agente de ordens esta' sem sinal na 0.106.0"*): o AGENTE e o
// GRAVADOR nao dependem mais do token do pacote. A F15 tirou o token do instalador e passou a retoma-lo
// pela CHAVE (`retomar_token_da_licenca`, `ground/api.py`) — medido no bordo do notebook: `[api] bordo:
// token de ingestao retomado pela chave (... fonte diretorio)`. O portao que sobrava aqui exigia
// `LECSOR_TOKEN_INGESTAO` do pacote e por isso NADA subia alem do api.py (medido 30/12: nenhum
// `agente_de_ordens.py`, `repasse.py` ou `gravacao_continua.py` no ar). Criterio unico agora: esta
// maquina esta ATIVADA (tem licenca guardada) — o token se obtem pela retomada pela chave.
function licencaAtiva(env) {
  const lic = licencaDaMaquina(env);
  if (!String(lic.chave || '').trim()) return false;
  const st = String(lic.status || '').trim().toLowerCase();
  return !(st === 'revogada' || st === 'bloqueada' || st === 'vencida' || st === 'invalida');
}

// Ambiente dos processos filhos: destino do repasse, ffmpeg e python embutidos (o mediamtx chama
// `python ground/repasse.py`, então a pasta do python precisa estar no PATH dele também).
function amb(env, config, python) {
  // o que veio no pacote primeiro; o ambiente de quem já está rodando por cima (bancada manda)
  const saida = Object.assign({}, ambienteDoPacote(repoDe(config)), env || {});
  const destino = String(((config || {}).destinoSrt) || '').trim();
  if (destino) saida.LECSOR_DESTINO_SRT = destino;
  else delete saida.LECSOR_DESTINO_SRT;
  // Onde fica o lado terra: o servidor local serve a TELA do app (mesma origem das rotas de captura,
  // senao o navegador bloqueia o Admin de falar com 127.0.0.1) e encaminha para ca' tudo o que nao e'
  // captura. Ver `_encaminhar()` em `ground/api.py` (dono, 18/11/2026).
  const base = String(((config || {}).base) || '').trim();
  if (base) saida.LECSOR_LADO_TERRA_API = base;
  else delete saida.LECSOR_LADO_TERRA_API;
  // O PAPEL desta instalacao vai para o servidor local (073, Bloco B): e' com ele que o LADO TERRA se
  // reconhece (`sou_o_lado_terra()` em `ground/api.py`), dispensa a sessao SO' para o pedido de
  // loopback da propria maquina e anuncia o proprio endereco com a chave. Sem ele, o painel `/admin`
  // desta maquina respondia 401 e o app do terra ficava pedindo e-mail e senha.
  const papel = String(((config || {}).papel) || '').trim();
  if (papel) saida.LECSOR_PAPEL = papel;
  else delete saida.LECSOR_PAPEL;
  // A MAQUINA DE CAPTURA SE DECLARA (dono, 23/11/2026): "no pc de captura ninguém precisa abrir nada
  // ... o app de captura deve ser autônomo". E' este aviso que autoriza o servidor desta maquina a
  // varrer as cameras (POST /api/varredura) e a pedir a varredura SO' pelo loopback, SEM sessao de
  // usuario — a maquina que varre e' ela mesma, nunca uma maquina de fora.
  if ((config || {}).capturaLocal && ((config || {}).servidorLocal || {}).ligado) {
    saida.LECSOR_CAPTURA_LOCAL = '1';
  }
  // A LICENCA manda sobre o pacote: e' ela que diz de que embarcacao e' esta maquina.
  const lic = licencaDaMaquina(saida);
  if (lic.embarcacao_id) {
    saida.LECSOR_EMBARCACAO = String(lic.embarcacao_id);
    saida.LECSOR_LICENCA = lic.arquivo;
  }
  const sep = process.platform === 'win32' ? ';' : ':';
  const ff = ffmpegDe();
  if (ff) {
    saida.LECSOR_FFMPEG = ff;
    saida.LECSOR_FFPROBE = path.join(path.dirname(ff), 'ffprobe' + path.extname(ff));
    saida.PATH = path.dirname(ff) + sep + (saida.PATH || '');
  }
  if (python && python !== 'python') {
    saida.LECSOR_PYTHON = python;
    saida.PATH = path.dirname(python) + sep + (saida.PATH || '');
  }
  return saida;
}

// A analise local (detector ONNX) precisa de numpy/onnxruntime, que o Python embutido NAO traz.
// Sem eles o agente morre no import — melhor nao subir e dizer, do que reiniciar em loop.
// `windowsHide` (dono, 07/12/2026: "o terminal fica abrindo e fechando"): sem ele, esta chamada
// abria uma janela de console a cada subida do servico, junto com os 45 pontos do `ground/`.
function temAnalise(python) {
  const r = spawnSync(python, ['-c', 'import numpy, onnxruntime'],
                      { encoding: 'utf8', timeout: 60000, windowsHide: true });
  return !r.error && r.status === 0;
}

function faltando(repo, python) {
  const precisos = [
    ['ground/api.py', path.join(repo, 'ground', 'api.py')],
    ['ground/mediamtx.yml', path.join(repo, 'ground', 'mediamtx.yml')],
    ['ground/repasse.py', path.join(repo, 'ground', 'repasse.py')],
    ['tools/mediamtx/mediamtx.exe', path.join(repo, 'tools', 'mediamtx', 'mediamtx.exe')]
  ];
  const falta = precisos.filter(([, p]) => !fs.existsSync(p)).map(([n]) => n);
  if (python === 'python') falta.push('python (nem embutido no app, nem no PATH)');
  return falta;
}

let analiseAtual = '';

function subir(config) {
  configAtual = config || configAtual || {};
  const repo = repoDe(configAtual);
  if (!repo) {
    return { erro: 'não achei o código do servidor: nem a pasta embutida no aplicativo (resources/servidor) nem a pasta indicada em servidorLocal.repo' };
  }
  const python = pythonDe(repo);
  const falta = faltando(repo, python);
  if (falta.length) return { erro: 'faltando no servidor: ' + falta.join(', ') };
  parar();
  const logs = path.join(repo, 'desktop-logs');
  fs.mkdirSync(logs, { recursive: true });
  const env = amb(process.env, configAtual, python);
  analiseAtual = '';
  const item = (nome, comando, args, cwd, envDoItem) => {
    const p = spawn(comando, args, { cwd, env: envDoItem || env, shell: false, windowsHide: true });
    p.stdout.pipe(fs.createWriteStream(path.join(logs, nome + '.log'), { flags: 'a' }));
    p.stderr.pipe(fs.createWriteStream(path.join(logs, nome + '-erro.log'), { flags: 'a' }));
    const registro = { nome, comando, args, cwd, p, tentativas: 0 };
    filhos.push(registro);
    // Reinício automático: o servidor do PC de captura não pode morrer sozinho no meio do turno.
    // Com limite: processo que morre sempre (dependência ausente, porta tomada) para de ser
    // ressuscitado e fica registrado no log, em vez de girar para sempre.
    p.on('exit', (codigo) => {
      if (!querendo || !filhos.includes(registro)) return;
      if (registro.tentativas >= 3) {
        fs.appendFileSync(path.join(logs, nome + '-erro.log'),
          `[app] ${nome} desligado depois de 3 tentativas (codigo ${codigo})\n`);
        return;
      }
      registro.tentativas += 1;
      fs.appendFileSync(path.join(logs, nome + '-erro.log'),
        `[app] ${nome} saiu (codigo ${codigo}) — subindo de novo (${registro.tentativas}/3)\n`);
      setTimeout(() => {
        if (!querendo || !filhos.includes(registro)) return;
        const novo = spawn(comando, args, { cwd, env: envDoItem || env, shell: false, windowsHide: true });
        novo.stdout.pipe(fs.createWriteStream(path.join(logs, nome + '.log'), { flags: 'a' }));
        novo.stderr.pipe(fs.createWriteStream(path.join(logs, nome + '-erro.log'), { flags: 'a' }));
        registro.p = novo;
      }, 3000);
    });
  };
  let analise = '';
  let ordens = '';
  // `hd` PRECISA nascer aqui, fora do try: ele e' devolvido no fim da funcao (linha do return), e
  // declarado dentro do try virava `ReferenceError: hd is not defined` em TODA chamada de subir() —
  // e como o unico chamador e' o `app.whenReady()` do main.js, o app NAO abria (nenhum PC abria o
  // app instalado, 19/11/2026). `node --check` nao pega (erro de escopo, nao de sintaxe).
  let hd = '';
  try {
    item('mediamtx', path.join(repo, 'tools', 'mediamtx', process.platform === 'win32' ? 'mediamtx.exe' : 'mediamtx'),
         [path.join(repo, 'ground', 'mediamtx.yml')], repo);
    item('api', python, [path.join(repo, 'ground', 'api.py'), String((configAtual.servidorLocal || {}).portaApi || 8765)], repo);
    // A captura e o repasse NAO dependem da analise local: ela so entra se o Python tiver as
    // dependencias (numpy/onnxruntime). Fica escrito no log o que foi decidido e por que.
    const agente = path.join(repo, 'analytics', 'agente.py');
    if (!fs.existsSync(agente)) {
      analise = 'analise local: não vem neste pacote';
    } else if (temAnalise(python)) {
      item('agente-analise', python, ['-u', agente, '--perfil', path.join(repo, 'analytics', 'perfis', 'cam-03.json')], repo);
      analise = 'analise local: no ar';
    } else {
      analise = 'analise local: desligada (o Python em uso não tem numpy/onnxruntime) — captura e repasse seguem normais';
    }
    if (analise) fs.appendFileSync(path.join(logs, 'agente-analise.log'), `[app] ${analise}\n`);
    // Agente de ORDENS do bordo: e' ele que liga e desliga a camera quando o CLIENTE ativa no painel web.
    // Sem ele o lado terra manda a ordem e ninguem obedece (medido 19/11/2026: nada no app o subia — o
    // plano do stand-by so' funcionava na mao de quem sabia rodar o script no servidor de captura).
    const agenteOrdens = path.join(repo, 'ground', 'agente_de_ordens.py');
    if (!(configAtual.capturaLocal && configAtual.servidorLocal && configAtual.servidorLocal.ligado)) {
      ordens = 'agente de ordens: nao (esta maquina nao e a de captura)';
    } else if (!fs.existsSync(agenteOrdens)) {
      ordens = 'agente de ordens: nao vem neste pacote';
    } else if (!licencaAtiva(env) && !String(env.LECSOR_TOKEN_INGESTAO || '').trim()) {
      // A EMBARCACAO vem da LICENCA, nao do ambiente (dono, 23/11/2026: "o token continua no
      // instalador" e a chave e' quem diz o barco): o proprio agente le a licenca
      // (`licenca.embarcacao()`). Desde a F15 (30/12/2026) o TOKEN tambem nao vem mais do pacote —
      // ele e' RETOMADO pela chave no diretorio —, entao o requisito daqui e' a maquina estar
      // ATIVADA; sem licenca E sem token do pacote (instalacao nova, sem chave) nada sobe, e o
      // cliente ve por que na tela.
      ordens = ('agente de ordens: DESLIGADO — esta maquina ainda nao esta ativada (sem licenca) e o '
        + 'pacote nao traz token: ative a chave de licenca no aplicativo e o agente sobe sozinho');
    } else {
      item('agente-ordens', python, ['-u', agenteOrdens], repo,
        Object.assign({}, env, { LECSOR_PORTA_LOCAL: String((configAtual.servidorLocal || {}).portaApi || 8765) }));
      ordens = 'agente de ordens: no ar (obedece o cliente: liga e desliga a camera)';
    }
    if (ordens) fs.appendFileSync(path.join(logs, 'agente-ordens.log'), `[app] ${ordens}\n`);
    // GRAVACAO CONTINUA do radar de oleo (dono, 19/11/2026): memoria LOCAL do radar no PC de captura,
    // independente do streaming. Nasce DESLIGADA — quem liga e' o admin (env do pacote/servidor).
    const gravador = path.join(repo, 'ground', 'gravacao_continua.py');
    if (!(configAtual.capturaLocal && configAtual.servidorLocal && configAtual.servidorLocal.ligado)) {
      hd = 'gravacao continua do radar: nao (esta maquina nao e a de captura)';
    } else if (!fs.existsSync(gravador)) {
      hd = 'gravacao continua do radar: nao vem neste pacote';
    } else if (!String(env.LECSOR_GRAVACAO_CONTINUA || '').trim()) {
      hd = 'gravacao continua do radar: DESLIGADA (o admin liga com LECSOR_GRAVACAO_CONTINUA=1)';
    } else {
      // O DISPOSITIVO quem acha e' o proprio gravador: a camera que o admin marcou como radar de oleo no
      // cadastro (dono, 26/11/2026 — "detectar pelo nome que eu crio em terra ou pelo tipo do admin").
      // Nao ha' mais variavel de ambiente a exigir aqui: sem dispositivo, o proprio gravador DIZ o motivo.
      item('gravacao-continua', python, ['-u', gravador], repo, env);
      hd = `gravacao continua do radar: no ar (blocos de ${String(env.LECSOR_BLOCO_SEGUNDOS || '60')}s em ${String(env.LECSOR_HD_DIR || 'ground/hd')})`;
    }
    if (hd) fs.appendFileSync(path.join(logs, 'gravacao-continua.log'), `[app] ${hd}\n`);
  } catch (e) { querendo = false; return { erro: e.message }; }
  querendo = true;
  analiseAtual = analise ? 'servidor: ' + analise : '';
  return { ok: true, subiu: filhos.length, repo, python, analise, ordens, hd };
}

function ffmpegInfo() {
  const embutido = ffmpegDe();
  const comando = embutido || 'ffmpeg';
  const r = spawnSync(comando, ['-hide_banner', '-version'],
                      { encoding: 'utf8', timeout: 15000, windowsHide: true });
  if (r.error || r.status !== 0) {
    return 'ffmpeg: NAO ENCONTRADO' + (embutido ? ' (o embutido nao executou)' : ' — nem embutido, nem no PATH') +
      ': sem ele a lista de cameras fica vazia e a captura nao roda';
  }
  const linha = String(r.stdout || '').split('\n')[0].trim();
  return `ffmpeg: ${embutido ? 'embutido no app' : 'do PATH da maquina'} — ${comando} (${linha})`;
}

function parar() {
  querendo = false;
  analiseAtual = '';
  for (const { p } of filhos) { try { p.kill(); } catch (e) {} }
  filhos = [];
}
// Vivo = processo disparado que ainda nao saiu. Contar processo "subido" nao basta: com a porta
// ocupada o mediamtx morre logo depois e a tela dizia "no ar" enquanto nada servia.
function vivos() { return filhos.filter((f) => f.p && f.p.exitCode === null && !f.p.killed); }
function estado() {
  if (!filhos.length) return 'servidor local parado';
  const v = vivos();
  if (!v.length) return 'servidor local PARADO (os processos morreram — veja desktop-logs/*-erro.log)';
  return `servidor local no ar (${v.length} de ${filhos.length} processos)`;
}
// Sonda as portas do servidor local: contar processo vivo nao basta (no Windows duas instancias
// conseguem subir na mesma porta e uma serve nada). Isto diz o que REALMENTE responde.
function sondar(url, ms = 1500) {
  return new Promise((resolve) => {
    const req = http.get(url, (r) => { r.resume(); resolve(r.statusCode || 0); });
    req.on('error', () => resolve(0));
    req.setTimeout(ms, () => { req.destroy(); resolve(0); });
  });
}
async function sondagem(config) {
  const c = config || configAtual || {};
  const porta = (c.servidorLocal || {}).portaApi || 8765;
  const api = await sondar(`http://127.0.0.1:${porta}/api/eu`);
  const mtx = await sondar('http://127.0.0.1:9997/v3/paths/list');
  const linhas = [
    `API local (127.0.0.1:${porta}): ${api ? 'respondeu HTTP ' + api : 'NAO respondeu'}`,
    `mediamtx (127.0.0.1:9997): ${mtx ? 'respondeu HTTP ' + mtx : 'NAO respondeu'}`,
  ];
  const mortos = filhos.filter((f) => !(f.p && f.p.exitCode === null && !f.p.killed));
  if ((api || mtx) && mortos.length) {
    linhas.push('atencao: algo ja responde nessas portas enquanto ' + mortos.map((f) => f.nome).join('/') +
      ' morreu — provavelmente OUTRA instancia deste servidor ja esta rodando nesta maquina.');
  }
  if (!api && !mtx && mortos.length) linhas.push('o servidor NAO subiu de verdade: veja o motivo acima.');
  return { api, mtx, linhas };
}

// Ultima linha de erro do processo — para o estado dizer O MOTIVO, nao so que morreu.
function ultimaLinhaErro(nome, repo) {
  try {
    const linhas = fs.readFileSync(path.join(repo, 'desktop-logs', nome + '-erro.log'), 'utf8')
      .split('\n').filter((l) => l.trim());
    return linhas.length ? linhas[linhas.length - 1].slice(0, 200) : '';
  } catch (e) { return ''; }
}
function detalhe(config) {
  const c = config || configAtual || {};
  const destino = String(c.destinoSrt || '').trim();
  const repo = repoDe(c);
  const python = repo ? pythonDe(repo) : '(sem repo)';
  const linhas = [
    `esta maquina: ${require('os').hostname()}`,
    `endereco em uso (base): ${c.base || '(nao definido)'}`,
    `servidor: ${repo ? repo + (repo === servidorEmbutido() ? ' (embutido no aplicativo)' : ' (do config.json)') : 'NAO ENCONTRADO'}`,
    `python: ${python}`
  ];
  for (const f of filhos) {
    const vivo = f.p && f.p.exitCode === null && !f.p.killed;
    if (vivo) { linhas.push(`${f.nome}: pid ${f.p.pid} (vivo)`); continue; }
    const motivo = ultimaLinhaErro(f.nome, repo) || 'sem linha no log de erro';
    linhas.push(`${f.nome}: MORREU (codigo ${f.p && f.p.exitCode}) — ${motivo}`);
  }
  linhas.push(ffmpegInfo());
  linhas.push(`repasse para o lado terra: ${destino || '(nada — so esta maquina)'}`);
  return linhas.join('\n');
}

module.exports = { subir, parar, estado, detalhe, vivos, sondagem, sondar, amb, pythonDe, ffmpegDe, repoDe, servidorEmbutido, raizRecursos };
