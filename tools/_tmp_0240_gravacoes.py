"""0.24.0 — Fase 1/2: uma pagina so' "Gravacoes" no app do cliente (o dono aprovou em 26/11/2026).

Mexe em dois arquivos (os DOIS sao CRLF — ler e gravar com newline="" para nao traduzir):

  app/index.html — tira o item de menu `radar_hd` e ajusta o rotulo da faixa de filtro.
  app/app.js     — um item de menu, dois BLOCOS na mesma pagina (bordo + terra), o observador
                   vendo so' o bloco de bordo, e o desenho por blocos que nao pisca.

Cada troca confere a ancora (aborta se nao achar exatamente uma) e imprime o que fez.
"""
import io
import sys

RAIZ = "C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video"
HTML = RAIZ + "/app/index.html"
JS = RAIZ + "/app/app.js"


def ler(p):
    with io.open(p, "r", encoding="utf-8", newline="") as f:
        return f.read()


def gravar(p, t):
    with io.open(p, "w", encoding="utf-8", newline="") as f:
        f.write(t)


def troca(t, antes, depois, n=1, rotulo=""):
    achou = t.count(antes)
    if achou != n:
        print("ABORTA: ancora %r esperava %d, achei %d" % (rotulo or antes[:40], n, achou))
        sys.exit(2)
    print("  ok: %s" % (rotulo or antes[:60].replace("\r\n", " | ")))
    return t.replace(antes, depois)


# ---------------------------------------------------------------- app/index.html
h = ler(HTML)

h = troca(h,
          '    <button class="item" data-tela="radar_hd"><span class="ic">🛰</span>Imagens gravadas a bordo</button>\r\n',
          "",
          rotulo="index.html: sai o item de menu radar_hd")

h = troca(h,
          '      <span class="rotulo-hd">Procurar no HD do radar por data e hora:</span>',
          '      <span class="rotulo-hd">Procurar nos trechos gravados a bordo por data e hora:</span>',
          rotulo="index.html: rotulo da faixa de filtro")

gravar(HTML, h)

# ---------------------------------------------------------------- app/app.js
t = ler(JS)

# 1) o observador passa a ter "visualizar" + "gravacoes" (era "visualizar" + "radar_hd")
t = troca(t,
          "  for (const b of document.querySelectorAll('.lateral .item')) {\r\n"
          "    if (!['visualizar', 'radar_hd'].includes(b.dataset.tela)) b.classList.add('oculto');\r\n",
          "  for (const b of document.querySelectorAll('.lateral .item')) {\r\n"
          "    if (!['visualizar', 'gravacoes'].includes(b.dataset.tela)) b.classList.add('oculto');\r\n",
          rotulo="app.js: menu do observador")

# 2) o rotulo do menu nao muda mais sozinho: o item e' "Gravacoes" e o BLOCO da pagina e' que diz
#    "Radar de oleo (HD)" quando a embarcacao tem radar.
ANTES_HD = (
    "  /* O ACESSO AO GRAVADO A BORDO NÃO SE ESCONDE (plano único, 25/11/2026): na 0.19.0 o item sumia quando\r\n"
    "     a embarcação não tinha câmera de tipo 'radar' — e era justamente esse o acesso que o dono procurava\r\n"
    "     (\"onde eu consigo acessar as imagens gravadas a bordo?\"). O item fica SEMPRE no menu; quem explica\r\n"
    "     a ausência de blocos é a própria tela. O rótulo volta a ser \"Radar de óleo (HD)\" quando a\r\n"
    "     embarcação TEM radar de óleo — o nome antigo não se perde. */\r\n"
    "  const btHd = document.querySelector('button[data-tela=\"radar_hd\"]');\r\n"
    "  if (btHd) {\r\n"
    "    btHd.classList.remove('oculto');\r\n"
    "    const temRadar = (S.cameras || []).some((c) => c.tipo === 'radar');\r\n"
    "    btHd.innerHTML = '<span class=\"ic\">🛰</span>'\r\n"
    "      + (temRadar ? 'Radar de óleo (HD)' : 'Imagens gravadas a bordo');\r\n"
    "  }\r\n")
DEPOIS_HD = (
    "  /* O ACESSO AO GRAVADO A BORDO NÃO SE ESCONDE (plano único, 25/11/2026): o item fica SEMPRE no menu;\r\n"
    "     quem explica a ausência de blocos é a própria tela. Na 0.24.0 o item virou \"Gravações\" (dono,\r\n"
    "     26/11/2026) e quem diz \"Radar de óleo (HD)\" é o TÍTULO DO BLOCO dentro da página — o nome antigo\r\n"
    "     não se perde e o menu para de mudar de rótulo conforme a embarcação. */\r\n")
t = troca(t, ANTES_HD, DEPOIS_HD, rotulo="app.js: menu nao muda mais de rotulo")

# 3) carregar as DUAS origens quando a pagina e' "Gravacoes"
t = troca(t,
          "  if (S.tela === 'gravacoes' || S.tela === 'visualizar') await carregarTransmissao();\r\n"
          "  if (S.tela === 'radar_hd') await carregarHd();",
          "  if (S.tela === 'gravacoes' || S.tela === 'visualizar') await carregarTransmissao();\r\n"
          "  /* a página \"Gravações\" mostra as DUAS origens: o HD do bordo e o que já chegou em terra (0.24.0) */\r\n"
          "  if (S.tela === 'gravacoes') await carregarHd();",
          rotulo="app.js: carrega as duas origens")

# 4) TELAS: uma entrada so'
ANTES_TELAS = (
    "  gravacoes: ['Gravações', 'Trechos gravados pela operação (depende da retenção da embarcação).'],\r\n"
    "  /* O acesso às imagens GRAVADAS A BORDO (plano único, 25/11/2026): o HD do computador de captura,\r\n"
    "     gravando o tempo todo. O nome antigo (\"Radar de óleo (HD)\") ficou só como apelido quando a\r\n"
    "     embarcação TEM radar — o que o cliente procura é \"as imagens gravadas a bordo\". */\r\n"
    "  radar_hd: ['Imagens gravadas a bordo', 'As imagens ficam gravadas o tempo todo no computador de captura da embarcação. Procure por data e hora e peça o trecho que quiser ver.'],\r\n")
DEPOIS_TELAS = (
    "  /* PÁGINA ÚNICA (dono, 26/11/2026: \"as telas 'Gravações' e 'Radar de óleo (HD)' podem ser uma\r\n"
    "     página apenas 'Gravações'\"): o HD do computador de captura a bordo e o que já chegou em terra\r\n"
    "     ficam na MESMA página, em dois blocos. */\r\n"
    "  gravacoes: ['Gravações', 'O gravado a bordo (HD do computador de captura) e o que já chegou em terra.'],\r\n")
t = troca(t, ANTES_TELAS, DEPOIS_TELAS, rotulo="app.js: TELAS com uma entrada so'")

# 5) a faixa de filtro aparece na pagina "Gravacoes"
t = troca(t,
          "  $('hd-filtro').classList.toggle('oculto', S.tela !== 'radar_hd');",
          "  $('hd-filtro').classList.toggle('oculto', S.tela !== 'gravacoes');",
          rotulo="app.js: faixa de filtro na pagina Gravacoes")

# 6) o desenho: os dois ramos (gravacoes + radar_hd) viram UM, que monta os blocos
INICIO = "  } else if (t === 'gravacoes') {"
FIM = "  } else if (t === 'cameras') {"
i = t.index(INICIO)
j = t.index(FIM)
NOVO_RAMO = (
    "  } else if (t === 'gravacoes') {\r\n"
    "    /* Duas origens na mesma página: o HD do bordo e o que já chegou em terra. O observador\r\n"
    "       (Petrobras/IBAMA) não é dono das sessões de transmissão: para ele só existe o de bordo. */\r\n"
    "    const bs = [blocoDoHd()];\r\n"
    "    if (S.papel !== 'observador') bs.push(blocoDeTerra());\r\n"
    "    blocosEmPalco(bs);\r\n")
t = t[:i] + NOVO_RAMO + t[j:]
print("  ok: app.js: os dois ramos viraram um (blocos)")

# 7) trocarTela: carrega as duas origens tambem na entrada pela lateral
t = troca(t,
          "  if (tela === 'gravacoes') { carregarTransmissao().then(desenharTela); }",
          "  if (tela === 'gravacoes') { Promise.all([carregarTransmissao(), carregarHd()]).then(desenharTela); }",
          rotulo="app.js: trocarTela carrega as duas origens")

# 8) o montador de tabela vira funcao reutilizavel + o desenho por BLOCOS + os dois blocos
ANTES_TABELA = (
    "function tabelaEmPalco(colunas, linhas, vazio) {\r\n"
    "  const palco = $('palco');\r\n")
DEPOIS_TABELA = (
    "/* Monta só a tabela — usada pela página de uma tabela e pelos BLOCOS da página \"Gravações\"\r\n"
    "   (0.24.0). Ficou separada para os dois caminhos desenharem a MESMA tabela. */\r\n"
    "function montarTabela(colunas, linhas, vazio) {\r\n"
    "  const t = document.createElement('table'); t.style.width = '100%'; t.style.borderCollapse = 'collapse';\r\n"
    "  t.style.fontSize = '13px'; t.style.background = 'var(--painel)';\r\n"
    "  const th = document.createElement('thead'); const tr = document.createElement('tr');\r\n"
    "  for (const c of colunas) { const e = document.createElement('th'); e.textContent = c.rotulo;\r\n"
    "    e.style.cssText = 'text-align:left;padding:8px 10px;border-bottom:1px solid #1e293b;color:#94a3b8;font-weight:600'; tr.appendChild(e); }\r\n"
    "  th.appendChild(tr); t.appendChild(th);\r\n"
    "  const tb = document.createElement('tbody');\r\n"
    "  if (!linhas.length) {\r\n"
    "    const tr2 = document.createElement('tr'); const td = document.createElement('td');\r\n"
    "    td.colSpan = colunas.length; td.textContent = vazio; td.style.cssText = 'padding:16px 10px;color:#94a3b8';\r\n"
    "    tr2.appendChild(td); tb.appendChild(tr2);\r\n"
    "  }\r\n"
    "  for (const l of linhas) {\r\n"
    "    const tr2 = document.createElement('tr');\r\n"
    "    for (const c of colunas) { const td = document.createElement('td');\r\n"
    "      td.style.cssText = 'padding:8px 10px;border-bottom:1px solid #16202f';\r\n"
    "      const v = c.valor ? c.valor(l) : l[c.campo];\r\n"
    "      if (v instanceof Node) td.appendChild(v); else td.textContent = esc(v);\r\n"
    "      tr2.appendChild(td); }\r\n"
    "    tb.appendChild(tr2);\r\n"
    "  }\r\n"
    "  t.appendChild(tb);\r\n"
    "  return t;\r\n"
    "}\r\n"
    "\r\n"
    "/* ---------------------------------------------------------- página \"Gravações\" em BLOCOS (0.24.0)\r\n"
    "   `tabelaEmPalco` LIMPA o palco, então dois blocos na mesma página precisam de um desenho próprio:\r\n"
    "   cada bloco é título + explicação + tabela, e o palco só é remontado quando a IMPRESSÃO DIGITAL do\r\n"
    "   que está na tela muda. Remontar a cada ciclo de 5 s era o \"piscar\" corrigido na 0.22.0. */\r\n"
    "function impressaoDosBlocos(blocos) {\r\n"
    "  return JSON.stringify(blocos.map((b) => [b.titulo, b.sub, b.colunas.map((c) => c.rotulo),\r\n"
    "    b.linhas.map((l) => b.colunas.map((c) => {\r\n"
    "      const v = c.valor ? c.valor(l) : l[c.campo];\r\n"
    "      return v instanceof Node ? String(v.textContent) : String(v == null ? '' : v);\r\n"
    "    }))]));\r\n"
    "}\r\n"
    "\r\n"
    "function blocoEmPalco(b) {\r\n"
    "  const sec = document.createElement('section'); sec.className = 'bloco-gravacao';\r\n"
    "  const h = document.createElement('h2'); h.textContent = b.titulo;\r\n"
    "  h.style.cssText = 'margin:14px 10px 2px;font-size:14px;color:#e2e8f0';\r\n"
    "  const p = document.createElement('div'); p.textContent = b.sub;\r\n"
    "  p.style.cssText = 'margin:0 10px 8px;font-size:12px;color:#94a3b8';\r\n"
    "  sec.appendChild(h); sec.appendChild(p); sec.appendChild(montarTabela(b.colunas, b.linhas, b.vazio));\r\n"
    "  return sec;\r\n"
    "}\r\n"
    "\r\n"
    "function blocosEmPalco(blocos) {\r\n"
    "  const palco = $('palco');\r\n"
    "  const impressao = impressaoDosBlocos(blocos);\r\n"
    "  /* nada mudou de verdade: não encosta no DOM (é isto que evita a tela piscar) */\r\n"
    "  if (palco.dataset.blocos === impressao && palco.querySelectorAll('table').length === blocos.length) return;\r\n"
    "  limpar(palco); palco.dataset.montado = ''; palco.dataset.colunas = ''; palco.dataset.linhas = '';\r\n"
    "  for (const b of blocos) palco.appendChild(blocoEmPalco(b));\r\n"
    "  palco.dataset.blocos = impressao;\r\n"
    "}\r\n"
    "\r\n"
    "/* BLOCO 1 — o HD do computador de captura a bordo: o radar de óleo, gravando o tempo todo. O cliente\r\n"
    "   procura por data e hora, PEDE o trecho e baixa quando chegar (dono, 19/11/2026). */\r\n"
    "function blocoDoHd() {\r\n"
    "  const cat = S.hd || { catalogos: [], pedidos: [] };\r\n"
    "  const trechos = [];\r\n"
    "  for (const c of (cat.catalogos || [])) {\r\n"
    "    for (const b of (c.blocos || [])) {\r\n"
    "      trechos.push({ camera_id: c.camera_id, arquivo: b.arquivo, inicio: String(b.inicio || ''),\r\n"
    "                     bytes: b.bytes || 0, embarcacao: c.embarcacao_nome || c.embarcacao_id || '' });\r\n"
    "    }\r\n"
    "  }\r\n"
    "  trechos.sort((a, b) => String(b.inicio).localeCompare(String(a.inicio)));\r\n"
    "  const de = ($('hd-de') || {}).value || '';\r\n"
    "  const ate = ($('hd-ate') || {}).value || '';\r\n"
    "  const mostrados = trechos.filter((b) => (!de || b.inicio >= de) && (!ate || b.inicio <= ate + ':59'));\r\n"
    "  const resumo = $('hd-resumo');\r\n"
    "  if (resumo) {\r\n"
    "    const total = trechos.reduce((s, b) => s + (b.bytes || 0), 0);\r\n"
    "    resumo.textContent = trechos.length\r\n"
    "      ? `${trechos.length} trecho(s) · ${emMB(total)} · de ${trechos[trechos.length - 1].inicio.replace('T', ' ').slice(0, 16)} até ${trechos[0].inicio.replace('T', ' ').slice(0, 16)}`\r\n"
    "      : 'o computador de captura ainda não publicou blocos: a gravação contínua a bordo nasce desligada '\r\n"
    "        + 'e quem liga é o próprio PC de captura (o lado terra nunca abre conexão para o bordo)';\r\n"
    "  }\r\n"
    "  const jaPedido = {};\r\n"
    "  for (const p of (cat.pedidos || [])) jaPedido[p.camera_id + '|' + p.arquivo] = p;\r\n"
    "  const colunas = [];\r\n"
    "  /* o observador salta entre embarcações de empresas diferentes: a coluna diz onde ele está */\r\n"
    "  if (S.papel === 'observador') colunas.push({ rotulo: 'Embarcação', campo: 'embarcacao' });\r\n"
    "  colunas.push({ rotulo: 'Quando (início do trecho)', campo: 'quando' },\r\n"
    "               { rotulo: 'Tamanho', campo: 'tamanho' },\r\n"
    "               { rotulo: 'Situação', campo: 'situacao' },\r\n"
    "               { rotulo: 'Trecho', valor: (l) => l.acao });\r\n"
    "  const temRadar = (S.cameras || []).some((c) => c.tipo === 'radar');\r\n"
    "  return {\r\n"
    "    titulo: temRadar ? 'Gravado a bordo · Radar de óleo (HD)' : 'Gravado a bordo · imagens do computador de captura',\r\n"
    "    sub: 'As imagens ficam gravadas o tempo todo no computador de captura da embarcação. '\r\n"
    "         + 'Procure por data e hora e peça o trecho que quiser ver.',\r\n"
    "    colunas,\r\n"
    "    linhas: mostrados.slice(0, 300).map((b) => {\r\n"
    "      const p = jaPedido[b.camera_id + '|' + b.arquivo];\r\n"
    "      let acao;\r\n"
    "      let situacao = 'no HD do barco';\r\n"
    "      if (p && p.estado === 'enviado') {\r\n"
    "        acao = document.createElement('a');\r\n"
    "        acao.href = '/api/hd/baixar?id=' + encodeURIComponent(p.id);\r\n"
    "        acao.textContent = 'baixar';\r\n"
    "        situacao = 'pronto em terra';\r\n"
    "      } else if (p && p.estado === 'pedido') {\r\n"
    "        acao = document.createElement('button'); acao.className = 'pil'; acao.disabled = true;\r\n"
    "        acao.textContent = 'chegando…'; situacao = 'pedido enviado ao barco';\r\n"
    "      } else if (p && p.estado === 'erro') {\r\n"
    "        acao = document.createElement('button'); acao.className = 'pil'; acao.disabled = true;\r\n"
    "        acao.textContent = 'indisponível'; situacao = 'saiu do HD (' + (p.motivo || 'erro') + ')';\r\n"
    "      } else {\r\n"
    "        acao = document.createElement('button'); acao.className = 'pil'; acao.textContent = 'pedir';\r\n"
    "        acao.addEventListener('click', () => pedirTrechoDoHd(b.camera_id, b.arquivo, acao));\r\n"
    "      }\r\n"
    "      return { embarcacao: b.embarcacao, quando: b.inicio.replace('T', ' ').slice(0, 19),\r\n"
    "               tamanho: emMB(b.bytes), situacao, acao };\r\n"
    "    }),\r\n"
    "    vazio: S.hd\r\n"
    "      ? 'Nenhum trecho neste horário — tente um intervalo maior (as imagens ficam guardadas no computador de captura e o mais antigo gira quando o disco enche).'\r\n"
    "      : 'Carregando as imagens do radar…',\r\n"
    "  };\r\n"
    "}\r\n"
    "\r\n"
    "/* BLOCO 2 — o que já chegou EM TERRA nas transmissões (o vídeo que passou pela rede). Nada é apagado\r\n"
    "   do histórico; o cliente baixa o arquivo que sobrou de cada sessão. */\r\n"
    "function blocoDeTerra() {\r\n"
    "  const feitas = (((S.transmissao || {}).historico) || []).filter((x) => x.gravacao && x.gravacao.tem);\r\n"
    "  const eu = (S.usuario || {}).email;\r\n"
    "  return {\r\n"
    "    titulo: 'Gravado em terra · trechos das transmissões',\r\n"
    "    sub: 'A gravação fica no lado terra. Aqui você vê o que ficou gravado nas transmissões da sua '\r\n"
    "         + 'embarcação e baixa — nada é apagado do histórico.',\r\n"
    "    colunas: [\r\n"
    "      { rotulo: 'Quando', campo: 'quando' },\r\n"
    "      { rotulo: 'Câmera', campo: 'camera' },\r\n"
    "      { rotulo: 'Quem', campo: 'quem' },\r\n"
    "      { rotulo: 'Durou', campo: 'durou' },\r\n"
    "      { rotulo: 'Tamanho', campo: 'tamanho' },\r\n"
    "      /* o ESTADO de cada sessao era a coluna da tela \"Transmitir\" (que saiu do cliente na 0.20.0):\r\n"
    "         a informacao nao se perde — ela entra aqui, junto do arquivo que sobrou dela. */\r\n"
    "      { rotulo: 'Estado', campo: 'estado' },\r\n"
    "      { rotulo: 'Gravação', valor: (l) => l.baixar },\r\n"
    "    ],\r\n"
    "    linhas: feitas.map((x) => ({\r\n"
    "      quando: (x.criada_em || '').replace('T', ' ').slice(0, 19),\r\n"
    "      camera: rotuloDe(x.camera_id),\r\n"
    "      quem: x.usuario_email || '',\r\n"
    "      durou: duracaoDa(x),\r\n"
    "      tamanho: emMB((x.gravacao || {}).bytes),\r\n"
    "      estado: textoDaSessao(x, eu),\r\n"
    "      baixar: (() => {\r\n"
    "        const a = document.createElement('a');\r\n"
    "        a.href = '/api/gravacoes/' + encodeURIComponent(x.id);\r\n"
    "        a.textContent = 'baixar';\r\n"
    "        return a;\r\n"
    "      })(),\r\n"
    "    })),\r\n"
    "    vazio: 'Nenhuma gravação ainda. Grave pelo quadro da câmera na tela ao vivo — a gravação fica no lado terra e não é apagada.',\r\n"
    "  };\r\n"
    "}\r\n"
    "\r\n"
    "function tabelaEmPalco(colunas, linhas, vazio) {\r\n"
    "  const palco = $('palco');\r\n")
t = troca(t, ANTES_TABELA, DEPOIS_TABELA, rotulo="app.js: montarTabela + blocos + os dois blocos")

# 9) o corpo de tabelaEmPalco passa a usar montarTabela (sem construir a tabela duas vezes)
INICIO_B = (
    "  limpar(palco); palco.dataset.montado = '';\r\n"
    "  const t = document.createElement('table'); t.style.width = '100%'; t.style.borderCollapse = 'collapse';")
FIM_B = (
    "  palco.dataset.colunas = assinaturaCols; palco.dataset.linhas = String(linhas.length);\r\n"
    "}")
ib = t.index(INICIO_B)
jb = t.index(FIM_B, ib) + len(FIM_B)
t = t[:ib] + (
    "  limpar(palco); palco.dataset.montado = ''; palco.dataset.blocos = '';\r\n"
    "  palco.appendChild(montarTabela(colunas, linhas, vazio));\r\n"
    "  palco.dataset.colunas = assinaturaCols; palco.dataset.linhas = String(linhas.length);\r\n"
    "}") + t[jb:]
print("  ok: tabelaEmPalco usa montarTabela (uma construcao so')")

gravar(JS, t)

# ---------------------------------------------------------------- conferencia final
sobra = [p for p in ("radar_hd",) if p in ler(JS) or p in ler(HTML)]
print("sobras de 'radar_hd':", sobra or "nenhuma")
print("app.js:  %d bytes" % len(ler(JS)))
print("index:   %d bytes" % len(ler(HTML)))
print("OK_0240_FASE1")
