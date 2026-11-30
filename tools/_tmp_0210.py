"""Rodada 0.21.0 — edicoes mecanicas no admin (Fase 1 lista unica + Fase 2 tira a tela
"Configuracao do bordo"). Cada passo confere a contagem ANTES de escrever: se nao casar
exatamente uma vez, aborta sem tocar no arquivo."""
import io
import sys

CAMINHO = r"C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video/admin/admin.js"
HTML = r"C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video/admin/index.html"

with io.open(CAMINHO, 'r', encoding='utf-8', newline='') as f:
    bruto = f.read()
original = bruto
relatorio = []
NL = '\r\n' if '\r\n' in bruto else '\n'


def P(s):
    """padrao com o fim de linha do arquivo (o admin.js e' CRLF)"""
    return s.replace('\n', NL)


def troca(rotulo, antes, depois, quantos=1):
    global bruto
    antes = P(antes)
    depois = P(depois)
    n = bruto.count(antes)
    if n != quantos:
        print("ABORTA: %s — esperava %d ocorrencia(s), achei %d" % (rotulo, quantos, n))
        sys.exit(1)
    bruto = bruto.replace(antes, depois)
    relatorio.append("%-46s ok (%d)" % (rotulo, quantos))


# ---------------------------------------------------------------- Fase 1: fonte unica da lista
FONTE = (
    "const esc = (s) => String(s === null || s === undefined ? '' : s);\n"
    "\n"
    "/* LISTA FECHADA de qualidade de envio — UMA fonte so (dono, 26/11/2026). E' o espelho de\n"
    "   `VALORES_DE_ALVO` em `ground/api.py`: o servidor RECUSA valor fora dela, entao as duas listas tem\n"
    "   de andar juntas — o teste `tests/test-lista-de-alvos-igual-ao-servidor.py` compara as duas.\n"
    "   Ordem: do MAIOR para o MENOR (3,0 / 2,5 / 2,0 Mbps entraram nesta rodada). */\n"
    "const ALVOS_DE_ENVIO = ['3000', '2500', '2000', '1500', '1200', '1000', '800', '500', '300'];\n"
    "const ALVOS_DE_ENVIO_K = ALVOS_DE_ENVIO.map((v) => v + 'k');\n"
)
troca("Fase1: fonte unica da lista (topo do admin.js)",
      "const esc = (s) => String(s === null || s === undefined ? '' : s);\n", FONTE)

troca("Fase1: LISTA_ALVO passa a derivar",
      "  const LISTA_ALVO = ['', '1500k', '1200k', '1000k', '800k', '500k', '300k'];\n",
      "  const LISTA_ALVO = ['', ...ALVOS_DE_ENVIO_K];\n")

troca("Fase1: seletor do 'Enviar video' (opcoes)",
      "        for (const op of ['', '1500k', '1200k', '1000k', '800k', '500k', '300k']) {\n",
      "        for (const op of ['', ...ALVOS_DE_ENVIO_K]) {\n")

troca("Fase1: seletor do 'Enviar video' (valor antigo)",
      "        if (c.alvo && !['', '1500k', '1200k', '1000k', '800k', '500k', '300k'].includes(c.alvo)) {\n",
      "        if (c.alvo && !['', ...ALVOS_DE_ENVIO_K].includes(c.alvo)) {\n")

troca("Fase1: alvo do radar (opcoes)",
      "  for (const v of ['1500k', '1200k', '1000k', '800k', '500k', '300k']) {\n",
      "  for (const v of ALVOS_DE_ENVIO_K) {\n")

# ALVOS_DA_BANDA (morto) e ALVOS_DE_ENVIO (agora no topo) — o primeiro sai, o segundo tambem.
troca("Fase1: ALVOS_DA_BANDA morto",
      "const ALVOS_DA_BANDA = ['1500', '1200', '1000', '800', '500', '300'];\n\n", "")
troca("Fase1: ALVOS_DE_ENVIO duplicado (meio do arquivo)",
      "const ALVOS_DE_ENVIO = ['1500', '1200', '1000', '800', '500', '300'];\n\n", "")

# ---------------------------------------------------------------- Fase 2: a tela sai
troca("Fase2: SUBS da tela", 
      "  config_bordo: ['Configuração do bordo', 'Você publica aqui e o computador de captura busca: o TETO de tempo da embarcação. O ajuste por câmera (qualidade de envio, ligar/desligar) mora no cartão da câmera, em \"Empresas e configuração\" — aqui não se repete. O bordo confirma o que aplicou — ou o motivo da recusa.'],\n", "")
troca("Fase2: despacho da tela",
      "    config_bordo: telaConfigDoBordo, saude_bordo: telaSaudeDoBordo, saude: telaSaude,\n",
      "    saude_bordo: telaSaudeDoBordo, saude: telaSaude,\n")

# o corpo inteiro da tela (do comentario dela ate' o comentario da tela seguinte)
INICIO = P("/* ------------------------------------------------------------------ configuração do bordo (0.8.0)")
FIM = P("/* --------------------------------------------------- saude do bordo (0.8.0, Fase 5)")
i = bruto.find(INICIO)
j = bruto.find(FIM)
if i < 0 or j < 0 or j <= i:
    print("ABORTA: nao achei o bloco da tela (i=%d j=%d)" % (i, j))
    sys.exit(1)
print("Fase2: bloco da tela = %d bytes (linhas %d..%d)" % (j - i, bruto[:i].count("\n") + 1, bruto[:j].count("\n") + 1))
bruto = bruto[:i] + bruto[j:]
relatorio.append("%-46s ok" % "Fase2: corpo de telaConfigDoBordo removido")

# rede de seguranca: nao pode sobrar nada da tela
for resto in ("telaConfigDoBordo", "ALVOS_DA_BANDA", "config_bordo:'", "RECUSADO"):
    if resto in bruto:
        print("ABORTA: sobrou %r no admin.js" % resto)
        sys.exit(1)
if bruto.count("const ALVOS_DE_ENVIO = ") != 1:
    print("ABORTA: ALVOS_DE_ENVIO deveria ter 1 declaracao")
    sys.exit(1)

if bruto == original:
    print("ABORTA: nada mudou")
    sys.exit(1)
with io.open(CAMINHO, 'w', encoding='utf-8', newline='') as f:
    f.write(bruto)
print("\n".join(relatorio))
print("admin.js: %d -> %d bytes" % (len(original), len(bruto)))

# ---------------------------------------------------------------- menu do index.html
with io.open(HTML, 'r', encoding='utf-8', newline='') as f:
    h = f.read()
LINHA = P('    <button class="item" data-tela="config_bordo"><span class="ic">🎛</span>Configuração do bordo</button>\n')
if h.count(LINHA) != 1:
    print("ABORTA: linha do menu nao casou (%d)" % h.count(LINHA))
    sys.exit(1)
h = h.replace(LINHA, "")
with io.open(HTML, 'w', encoding='utf-8', newline='') as f:
    f.write(h)
print("index.html: menu 'Configuracao do bordo' removido")
