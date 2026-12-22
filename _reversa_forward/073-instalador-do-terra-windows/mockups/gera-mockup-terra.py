"""Mockup do FRONT PROPRIO do terra (073 D7) — tokens REAIS de `fronts/vms.css`.

Ficha da peca (skill contrato-de-marca-visual / mockup-de-tela-antes-do-codigo):
- tela: front proprio do terra (a que o dono ve ao ativar com a chave) — NAO e' o admin
- nivel: uma embarcacao (o terra e' de UMA embarcacao)
- blocos: 1 identidade · 2 bordo/ultimo sinal · 3 cameras/radar (sem video) · 4 conexao
  · 5 saude do terra · 6 erros e recusas
- tamanho: 1920 x full_page · tokens do app (nao a paleta institucional de marketing)
- criterio de aceite: o dono bate o olho e sabe de quem e' o terra, se o bordo responde e
  ha quanto tempo, o que esta gravando/transmitindo, por onde ele e' alcancado, a saude
  da maquina e os erros — e o estado ERRADO tem de ser obvio.
- dados: de EXEMPLO (mockup), declarados no rodape.
"""
import hashlib
import pathlib

SAIDA = pathlib.Path(__file__).parent
FONTE = "'Inter','DM Sans',system-ui,'Segoe UI',sans-serif"
MONO = "'JetBrains Mono',Consolas,monospace"

CSS = """
:root{
  --fundo:#0a0f1a;--painel:#111826;--painel2:#0d1420;--borda:#1e293b;--borda2:#243044;
  --texto:#e6edf7;--texto2:#94a3b8;--marca:#E2604A;--azul:#3b82f6;--ok:#22c55e;--ruim:#ef4444;--aviso:#f59e0b;
}
*{box-sizing:border-box}
body{margin:0;background:var(--fundo);color:var(--texto);font-family:%(FONTE)s;font-size:14px;-webkit-font-smoothing:antialiased}
.tela{width:1920px;padding:18px 22px 22px}
.barra{display:flex;align-items:center;gap:14px;background:var(--painel);border:1px solid var(--borda);border-radius:12px;padding:12px 16px}
.marca{display:flex;align-items:baseline;gap:10px}
.marca b{font-family:'Space Grotesk',sans-serif;font-size:19px;letter-spacing:.03em}
.marca span{font-family:%(MONO)s;font-size:12px;color:var(--texto2)}
.quem{flex:1;text-align:center;font-size:13.5px;color:var(--texto2)}
.quem b{color:var(--texto);font-weight:600}
.pilula{display:inline-flex;align-items:center;gap:7px;border-radius:999px;padding:5px 12px;font-size:12.5px;font-weight:600;white-space:nowrap}
.pilula .p{width:8px;height:8px;border-radius:50%%}
.ok{color:#bbf7d0;background:rgba(34,197,94,.12);border:1px solid rgba(34,197,94,.45)}
.ok .p{background:var(--ok)}
.ruim{color:#fecaca;background:rgba(239,68,68,.13);border:1px solid rgba(239,68,68,.5)}
.ruim .p{background:var(--ruim)}
.aviso{color:#fde68a;background:rgba(245,158,11,.13);border:1px solid rgba(245,158,11,.45)}
.aviso .p{background:var(--aviso)}
.bt{border:1px solid var(--borda2);background:var(--painel2);color:var(--texto);border-radius:8px;padding:8px 13px;font-size:12.5px;font-family:inherit;cursor:default;white-space:nowrap}
.grid{display:grid;grid-template-columns:1.05fr 1.25fr;gap:14px;margin-top:14px}
.largo{grid-column:1/3}
.cart{background:var(--painel);border:1px solid var(--borda);border-radius:12px;padding:13px 15px}
.cart h2{font-family:'Space Grotesk',sans-serif;font-size:12px;text-transform:uppercase;letter-spacing:.09em;color:var(--texto2);margin:0 0 10px;font-weight:600;display:flex;justify-content:space-between;align-items:center}
.cart h2 em{font-style:normal;font-family:%(MONO)s;font-size:11px;color:var(--texto2)}
.dl{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;margin:0}
.dl dt{color:var(--texto2);font-size:12.5px;white-space:nowrap}
.dl dd{margin:0;font-size:13.5px}
.dl dd b{font-weight:600}
.mono{font-family:%(MONO)s;font-size:12.5px}
.grande{font-family:'Space Grotesk',sans-serif;font-size:26px;font-weight:700;line-height:1.15}
.disc{display:flex;align-items:center;gap:10px;margin-top:2px}
.barra-disco{flex:1;height:9px;border-radius:999px;background:var(--painel2);border:1px solid var(--borda2);overflow:hidden}
.barra-disco i{display:block;height:100%%;background:var(--ok)}
.barra-disco.quase i{background:var(--aviso)}
.rotulo{color:var(--texto2);font-size:11.5px;text-transform:uppercase;letter-spacing:.05em}
table{width:100%%;border-collapse:collapse;table-layout:fixed;font-size:13px}
colgroup col.c1{width:26%%}col.c2{width:11%%}col.c3{width:13%%}col.c4{width:13%%}col.c5{width:37%%}
thead th{text-align:left;font-size:11.5px;text-transform:uppercase;letter-spacing:.06em;color:var(--texto2);font-weight:600;padding:0 8px 7px;border-bottom:1px solid var(--borda)}
tbody td{padding:8px;border-bottom:1px solid var(--painel2);vertical-align:middle}
tbody tr:last-child td{border-bottom:0}
td.nome b{font-weight:600}
td.nome span{display:block;color:var(--texto2);font-size:11.5px}
.selo{display:inline-block;border-radius:6px;padding:2px 8px;font-size:11.5px;font-weight:600;border:1px solid transparent;white-space:nowrap}
.s-ok{color:#bbf7d0;background:rgba(34,197,94,.12);border-color:rgba(34,197,94,.4)}
.s-ruim{color:#fecaca;background:rgba(239,68,68,.12);border-color:rgba(239,68,68,.45)}
.s-aviso{color:#fde68a;background:rgba(245,158,11,.12);border-color:rgba(245,158,11,.4)}
.s-neutro{color:var(--texto2);background:var(--painel2);border-color:var(--borda2)}
.recusa{display:flex;gap:10px;align-items:flex-start;padding:7px 0;border-bottom:1px solid var(--painel2);font-size:13px}
.recusa:last-child{border-bottom:0}
.recusa time{font-family:%(MONO)s;font-size:11.5px;color:var(--texto2);white-space:nowrap;padding-top:2px}
.nota{margin-top:14px;color:var(--texto2);font-size:11.5px;font-family:%(MONO)s}
.faixa{border-radius:12px;padding:12px 15px;border:1px solid rgba(239,68,68,.5);background:rgba(239,68,68,.09);display:flex;gap:12px;align-items:center;margin-top:14px}
.faixa b{font-family:'Space Grotesk',sans-serif;font-size:14px}
.faixa span{color:#fecaca;font-size:13px}
""" % {"FONTE": FONTE, "MONO": MONO}

CABECALHO = """<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>%(titulo)s</title><style>%(css)s</style></head><body><div class="tela">"""

RODAPE = """<div class="nota">mockup 073 D7 — dados de EXEMPLO (nenhum dado real de cliente ou embarcacao). Tela do produto, tokens de `fronts/vms.css`.</div>
</div></body></html>"""


def cabecalho(estado_pilula, estado_classe, quem, versao):
    return """
  <div class="barra">
    <div class="marca"><b>LECSOR · TERRA</b><span>v%(versao)s</span></div>
    <div class="quem">Este servidor é o <b>lado terra</b> de <b>%(quem)s</b></div>
    <div class="pilula %(classe)s"><span class="p"></span>%(estado)s</div>
    <button class="bt">Trocar chave</button>
  </div>""" % {"quem": quem, "estado": estado_pilula, "classe": estado_classe, "versao": versao}


def bloco_identidade(empresa, embarcacao, chave4, anuncio, anuncio_classe):
    return """
  <div class="cart">
    <h2>1 · Identidade deste terra <em>papel: lado terra</em></h2>
    <dl class="dl">
      <dt>Empresa</dt><dd><b>%(empresa)s</b></dd>
      <dt>Embarcação</dt><dd><b>%(embarcacao)s</b></dd>
      <dt>Chave da licença</dt><dd class="mono">•••• •••• •••• %(chave4)s</dd>
      <dt>Anúncio no diretório</dt><dd><span class="selo %(anuncio_classe)s">%(anuncio)s</span></dd>
    </dl>
  </div>""" % {"empresa": empresa, "embarcacao": embarcacao, "chave4": chave4,
               "anuncio": anuncio, "anuncio_classe": anuncio_classe}


def bloco_bordo(estado, classe, equipamento, sinal, desde, detalhe):
    return """
  <div class="cart">
    <h2>2 · Bordo desta embarcação <em>último sinal</em></h2>
    <div style="display:flex;align-items:center;gap:14px">
      <div class="grande" style="color:%(cor)s">%(estado)s</div>
      <span class="selo %(classe)s">%(detalhe)s</span>
    </div>
    <dl class="dl" style="margin-top:10px">
      <dt>Equipamento</dt><dd class="mono">%(equipamento)s</dd>
      <dt>Último sinal de vida</dt><dd><b>%(sinal)s</b> · %(desde)s</dd>
    </dl>
  </div>""" % {"estado": estado, "classe": classe, "equipamento": equipamento,
               "sinal": sinal, "desde": desde, "detalhe": detalhe,
               "cor": "#22c55e" if classe == "s-ok" else "#ef4444"}


def bloco_cameras(linhas, nota=False):
    corpo = "".join("""
      <tr>
        <td class="nome"><b>%(nome)s</b><span>%(onde)s</span></td>
        <td><span class="selo %(grav_classe)s">%(gravando)s</span></td>
        <td><span class="selo %(trans_classe)s">%(transmitindo)s</span></td>
        <td><span class="selo %(est_classe)s">%(estado)s</span></td>
      </tr>""" % l for l in linhas)
    aviso = "" if not nota else ('<div style="margin:0 0 9px;color:#fde68a;font-size:12.5px">'
                                 'O bordo não responde desde <b>14:26</b>: a coluna <b>Gravando</b> é o '
                                 '<b>último retrato recebido</b> (o terra não sabe o que acontece agora) e '
                                 '<b>Transmitindo</b> é o que o terra MEDE — não chega vídeo aqui.</div>')
    return """
  <div class="cart largo">
    <h2>3 · Câmeras e radar desta embarcação <em>sem abrir vídeo</em></h2>
    %(aviso)s
    <table>
      <colgroup><col class="c1"><col class="c2"><col class="c3"><col class="c4"></colgroup>
      <thead><tr><th>Equipamento</th><th>Gravando (bordo)</th><th>Transmitindo (medido aqui)</th><th>O que o terra vê</th></tr></thead>
      <tbody>%(corpo)s</tbody>
    </table>
  </div>""" % {"corpo": corpo, "aviso": aviso}


def bloco_conexao(endereco, caminho, caminho_classe, texto, vps):
    return """
  <div class="cart">
    <h2>4 · Como este terra é alcançado <em>direto · VPS · túnel</em></h2>
    <dl class="dl">
      <dt>Endereço anunciado</dt><dd class="mono">%(endereco)s</dd>
      <dt>Caminho em uso</dt><dd><span class="selo %(classe)s">%(caminho)s</span></dd>
      <dt>Em linguagem simples</dt><dd>%(texto)s</dd>
      <dt>Encontro via VPS</dt><dd>%(vps)s</dd>
    </dl>
  </div>""" % {"endereco": endereco, "caminho": caminho, "classe": caminho_classe,
               "texto": texto, "vps": vps}


def bloco_saude(servico, uptime, disco_txt, disco_pct, disco_classe, versao, atualizacao, atual_classe, livre_txt="128 GB"):
    return """
  <div class="cart">
    <h2>5 · Saúde deste terra <em>serviço · disco · versão</em></h2>
    <dl class="dl">
      <dt>Serviço</dt><dd><span class="selo s-ok">%(servico)s</span> · %(uptime)s</dd>
      <dt>Disco</dt><dd>%(disco_txt)s
        <div class="disc"><span class="mono rotulo">usado</span><div class="barra-disco %(disco_classe)s"><i style="width:%(pct)s%%"></i></div><span class="mono"><b>%(pct)s%% usado</b> · %(livre_txt)s livre</span></div></dd>
      <dt>Versão instalada</dt><dd class="mono">%(versao)s</dd>
      <dt>Atualização</dt><dd><span class="selo %(atual_classe)s">%(atualizacao)s</span></dd>
    </dl>
  </div>""" % {"servico": servico, "uptime": uptime, "disco_txt": disco_txt, "pct": disco_pct,
               "disco_classe": disco_classe, "versao": versao, "atualizacao": atualizacao,
               "atual_classe": atual_classe, "livre_txt": livre_txt}


def bloco_recusas(itens):
    corpo = "".join("""
      <div class="recusa"><time>%(quando)s</time><div><b>%(titulo)s</b><br><span style="color:var(--texto2)">%(texto)s</span></div></div>""" % i for i in itens)
    return """
  <div class="cart largo">
    <h2>6 · Erros e recusas recentes <em>em linguagem humana</em></h2>
    %s
  </div>""" % corpo


# ---------------------------------------------------------------- variante A: tudo certo
a_cam = [
    {"nome": "Câmera 1 · proa", "onde": "captura local · 1920×1080 · 25 fps", "gravando": "gravando", "grav_classe": "s-ok",
     "transmitindo": "transmitindo", "trans_classe": "s-ok", "estado": "no ar (300 kbps)", "est_classe": "s-ok"},
    {"nome": "Câmera 2 · popa", "onde": "captura local · 1920×1080 · 25 fps", "gravando": "gravando", "grav_classe": "s-ok",
     "transmitindo": "em espera", "trans_classe": "s-neutro", "estado": "gravando, sem ninguém vendo", "est_classe": "s-ok"},
    {"nome": "Radar · banda X", "onde": "HD full-time · 30 fps", "gravando": "gravando", "grav_classe": "s-ok",
     "transmitindo": "em espera", "trans_classe": "s-neutro", "estado": "gravando, sem ninguém vendo", "est_classe": "s-ok"},
]
a_rec = [
    {"quando": "14:12", "titulo": "Chave de outra embarcação recusada",
     "texto": "quem tentou ativar com uma chave de outra embarcação foi recusado — nada foi gravado nesta máquina."},
    {"quando": "12:40", "titulo": "Sessão local dispensada",
     "texto": "o painel desta máquina abriu pela própria chave (acesso de outra máquina continuaria pedindo login)."},
]
A = (CABECALHO % {"titulo": "073 D7 — front do terra (estado bom)", "css": CSS}
     + cabecalho("BORDO CONECTADO · há 18 s", "ok", "Empresa Exemplo · OSV Exemplo I", "0.84.0")
     + '<div class="grid">'
     + bloco_identidade("Empresa Exemplo", "OSV Exemplo I", "7UBN", "anunciado · porta liberada", "s-ok")
     + bloco_bordo("CONECTADO", "s-ok", "PC de captura · DESKTOP-EXEMPLO", "14:38:02", "há 18 segundos", "respondendo")
     + bloco_cameras(a_cam)
     + bloco_conexao("http://10.10.100.63:8085", "direto, porta liberada", "s-ok",
                     "o bordo entrega o vídeo direto neste terra, sem passar por servidor de fora.", "também disponível (reserva)")
     + bloco_saude("de pé", "desde 22/12 09:12", "384 GB em uso de 512 GB", 75, "quase", "0.84.0", "em dia", "s-ok", livre_txt="128 GB")
     + bloco_recusas(a_rec)
     + '</div>' + RODAPE)

# ---------------------------------------------------------------- variante B: estado errado
b_cam = [
    {"nome": "Câmera 1 · proa", "onde": "captura local", "gravando": "último retrato 14:26: gravando", "grav_classe": "s-aviso",
     "transmitindo": "não chega vídeo", "trans_classe": "s-ruim", "estado": "sem sinal há 12 min", "est_classe": "s-ruim"},
    {"nome": "Câmera 2 · popa", "onde": "captura local", "gravando": "último retrato 14:26: gravando", "grav_classe": "s-aviso",
     "transmitindo": "não chega vídeo", "trans_classe": "s-ruim", "estado": "sem sinal há 12 min", "est_classe": "s-ruim"},
    {"nome": "Radar · banda X", "onde": "HD full-time", "gravando": "último retrato 14:26: gravando", "grav_classe": "s-aviso",
     "transmitindo": "não chega vídeo", "trans_classe": "s-ruim", "estado": "sem sinal há 12 min", "est_classe": "s-ruim"},
]
b_rec = [
    {"quando": "14:26", "titulo": "Chave de outra embarcação recusada",
     "texto": "esta chave é de outra embarcação (esperada: OSV Exemplo II) — nada foi gravado nesta máquina."},
    {"quando": "14:26", "titulo": "Este terra está pendente",
     "texto": "sem licença ativa: ative com a chave desta embarcação para este servidor assumir o papel de lado terra."},
    {"quando": "14:25", "titulo": "Anúncio retirado do diretório",
     "texto": "o bordo desta embarcação não encontra este terra — ninguém está entregando vídeo aqui."},
]
B = (CABECALHO % {"titulo": "073 D7 — front do terra (estado errado: obvio)", "css": CSS}
     + cabecalho("SEM SINAL DO BORDO · há 12 min", "ruim", "Empresa Exemplo · OSV Exemplo II", "0.84.0")
     + '<div class="faixa"><b>O QUE ESTÁ ERRADO:</b><span>o bordo desta embarcação não responde há 12 minutos e as câmeras estão sem sinal — não é falha do seu computador.</span></div>'
     + '<div class="grid">'
     + bloco_identidade("Empresa Exemplo", "OSV Exemplo II", "Q4MD", "NÃO anunciado no diretório", "s-ruim")
     + bloco_bordo("SEM SINAL", "s-ruim", "PC de captura · DESKTOP-EXEMPLO", "14:26:11", "há 12 minutos", "não responde")
     + bloco_cameras(b_cam, nota=True)
     + bloco_conexao("— (nada anunciado)", "nenhum caminho em uso", "s-ruim",
                     "o bordo não sabe onde entregar o vídeo: este terra não está anunciado no diretório.", "indisponível")
     + bloco_saude("de pé", "desde 22/12 09:12", "384 GB em uso de 512 GB", 75, "quase", "0.84.0", "há atualização 0.85.0", "s-aviso", livre_txt="128 GB")
     + bloco_recusas(b_rec)
     + '</div>' + RODAPE)


def gravar(nome, html):
    p = SAIDA / nome
    p.write_text(html, encoding="utf-8")
    print(f"{nome}: {p.stat().st_size} B  md5={hashlib.md5(p.read_bytes()).hexdigest()}")


gravar("mockup-terra-front-A.html", A)
gravar("mockup-terra-front-B.html", B)
