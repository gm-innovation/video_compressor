#!/usr/bin/env python3
"""074/F12.1+F12.2+F12.3 (prova) — a DUVIDA so' existe com processo MEDIDO; o IRMAO nunca e' orfao; o INCERTO
NAO e' terminal.

MEDIDO na bancada (Muse, aceite da 0.92.0 REPROVADO em 29/12/2026 09:49, confirmado nas fotos do dono):
o instalador encerrou 14 processos da arvore e os ffmpeg orfaos 40332/38332 sumiram — mas a operacao PIOROU na
camada seguinte: nenhum ffmpeg de pe' e o gravador NOVO NAO SUBIU; estado GRAVACAO INCERTA `orfaos-em-duvida`
com **pid VAZIO** no texto (duvida declarada sem processo nenhum segurando dispositivo); Cam1 e Radar parados na
API, so' um path no mediamtx, blocos novos irregulares so' da Cam1. "A duvida falsa travou a gravacao que os
orfaos mantinham."

CAUSA MEDIDA no proprio codigo (`$LOCALAPPDATA/hermes/cache/scratch/f12-diagnostico.py`, 29/12 09:56): o ffmpeg
do IRMAO da MESMA versao (o encoder da OUTRA camera desta instalacao) era classificado como prova e ENCERRADO —
`provados: [(62568, 62516, {pai_registrado: True, pasta_de_blocos: True})]`; NAO havia verificacao de versao em
ponto nenhum; `segura_o_dispositivo` ficava True por processo JA' ENCERRADO (o pid medido estava morto); e a pasta
PLANA do radar e' PREFIXO de `blocos/cam1`, entao o encoder de uma camera casava a pasta da outra.

Ordem do dono (29/12/2026), verificada aqui com processos de VERDADE:
  (F12.1) duvida so' com processo MEDIDO: pid, hora de criacao e o SINAL que gerou a duvida; sem processo NAO ha'
          duvida e o gravador sobe; duvida nascida de registro/marcador da instalacao ANTERIOR EXPIRA com a
          medicao de zero processo, declarado no log;
  (F12.2) o IRMAO da MESMA instalacao (criado depois do SELO da subida) NUNCA e' orfao nem duvida — sem isso o
          gravador de uma camera encerrava o encoder da outra;
  (F12.3) o INCERTO NAO e' terminal: re-medicao a cada 30 s e teto de 10 min SO' para escalar o alerta nomeado,
          nunca para desistir de subir o gravador — a transicao fica declarada.

Tem de FALHAR na 0.92.0 (la' o irmao era provado e encerrado e o incerto saia em `return 3`).
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

RAIZ = pathlib.Path(__file__).resolve().parents[1]
G = RAIZ / "ground" / "gravacao_continua.py"

falhas: list[str] = []
a_mat: list = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


try:
    import psutil as _ps
except Exception:  # noqa: BLE001
    _ps = None


def vivo(pid: int) -> bool:
    """Existe processo com este pid? (medido — `os.kill(pid, 0)` no Windows MATA o processo.)"""
    if not pid or _ps is None:
        return False
    try:
        return bool(_ps.pid_exists(int(pid)) and _ps.Process(int(pid)).status() != _ps.STATUS_ZOMBIE)
    except Exception:  # noqa: BLE001
        return False


def mata(proc) -> None:
    try:
        proc.kill()
        proc.wait(timeout=10)
    except Exception:  # noqa: BLE001
        pass


def criado_em(pid: int) -> float:
    try:
        return float(_ps.Process(int(pid)).create_time())
    except Exception:  # noqa: BLE001
        return 0.0


# ==================================================================================================================
# O AMBIENTE DA PROVA — acervo temporario, fora de qualquer instalacao de verdade
# ==================================================================================================================
base = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-f12-duvida-"))
HD = base / "hd"                    # o acervo (o radar grava na pasta PLANA; a cam1 em blocos/cam1)
USUARIO = base / "usuario"          # a pasta do usuario do produto (selo/versao anterior) — NUNCA a real
(HD / "blocos" / "cam1").mkdir(parents=True, exist_ok=True)
USUARIO.mkdir(parents=True, exist_ok=True)
CONFIG = base / "config.json"
CONFIG.write_text(json.dumps({"disco": str(HD), "pasta": str(HD), "cota_gb": 50.0, "origem": "admin",
                              "cameras": ["cam1", "radar"]}), encoding="utf-8")
os.environ["LECSOR_HD_DIR"] = str(HD)
os.environ["LECSOR_HD_CONFIG"] = str(CONFIG)
os.environ["LECSOR_HD_CAMERA"] = "cam1"
os.environ["LECSOR_HD_DISPOSITIVO"] = "USB Video (1)"
os.environ["LECSOR_GRAVACAO_CONTINUA"] = "1"
os.environ["LECSOR_ORFAOS_REMEDICAO_S"] = "1"      # o PADRAO do dono e' 30 s; aqui o ciclo e' curto
os.environ["LECSOR_ORFAOS_ALERTA_S"] = "3"         # o PADRAO do dono e' 600 s (10 min)
sys.path.insert(0, str(RAIZ / "ground"))
import gravacao_continua as g   # noqa: E402

g._pasta_do_usuario = lambda: USUARIO              # a pasta do usuario do produto, so' desta prova
(USUARIO / "versao-anterior.txt").write_text("0.91.0", encoding="utf-8")
VERSION = (RAIZ / "VERSION").read_text(encoding="utf-8").strip()

QUEM = os.environ.get("USERNAME") or os.environ.get("USER") or ""


def sobe_ffmpeg_bloco(pasta, com_dispositivo: bool = False, pai_registrado: bool = False):
    """Sobe um ffmpeg REAL de gravacao (o mesmo argv do produto) e, se pedido, mata o pai (orfao de verdade)."""
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / "bloco-%Y%m%d-%H%M%S.ts"
    args = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error"]
    if com_dispositivo:
        args += ["-f", "dshow", "-i", "video=USB Video (1)"]
    else:
        args += ["-re", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=5"]   # `-re`: sem ele o ffmpeg acaba em 0,2 s
    args += ["-f", "segment", "-segment_time", "2", "-strftime", "1", str(destino)]
    pai = subprocess.Popen([sys.executable, "-c", "import time;time.sleep(900)"])
    a_mat.append(pai)
    ff = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    a_mat.append(ff)
    time.sleep(1.5)
    if pai_registrado:
        # O pidfile do produto carrega (pid, hora de criacao) — e' o registro que o app confere depois.
        g._arquivo_do_pid().write_text(f"{pai.pid}\n{criado_em(pai.pid)}", encoding="utf-8")
    return pai, ff


# ==================================================================================================================
# PARTE A — o ORFAO da versao anterior (pai MORTO, citando a pasta de blocos de HOJE) e' provado e ENCERRADO
# ==================================================================================================================
print("(A) o orfao da versao anterior: pai MORTO citando a pasta de blocos desta instalacao")
pai_orfao, ff_orfao = sobe_ffmpeg_bloco(HD / "blocos" / "cam1", pai_registrado=True)
mata(pai_orfao)                                  # o defeito da F11: o ffmpeg sobrevive ao pai
ok(vivo(ff_orfao.pid) and not vivo(pai_orfao.pid),
   "montado o caso real: o ffmpeg VIVE com o pai MORTO, e o pidfile do pai registra (pid, hora)")
# A prova espera a FOLGA do selo passar: o que nasceu ate' 5 s antes do selo ainda e' desta subida (F12.2),
# entao a espera e' o que torna o orfao CLARAMENTE da versao anterior (a bancada tem orfaos de horas).
_TEM_SELO = hasattr(g, "FOLGA_DO_SELO_S") and hasattr(g, "_selo_da_subida")
if not _TEM_SELO:                                  # 0.92.0: sem o selo o irmao era PROVADO e encerrado (o defeito)
    print("  FALHA na 0.92.0 nao existe o SELO da subida (074/F12.2) — sem ele o IRMAO era provado e encerrado")
    falhas.append("0.92.0: sem selo da subida (o irmao era encerrado como orfao)")
_FOLGA = float(getattr(g, "FOLGA_DO_SELO_S", 0.0))
print("      (aguardando a folga do selo — %.0fs — para o orfao ficar do lado de tras da subida)" % (_FOLGA + 2))
time.sleep(_FOLGA + 2.0)

selo = g._selo_da_subida() if _TEM_SELO else {}                        # a versao nova SOBE: o selo nasce ao vivo, uma vez
ok(float(selo.get("quando") or 0.0) > 0.0 and str(selo.get("versao") or "") == VERSION,
   f"o SELO da subida nasce medido (versao instalada {VERSION or '?'}) — sem ele nao da' para separar orfao de irmao")

# ==================================================================================================================
# PARTE B — o IRMAO da MESMA instalacao (o encoder da OUTRA camera), criado DEPOIS do selo: NUNCA se toca
# ==================================================================================================================
print("(B) o irmao: o encoder da OUTRA camera desta instalacao (nasceu DEPOIS do selo)")
pai_irmao, ff_irmao = sobe_ffmpeg_bloco(HD, pai_registrado=False)     # o IRMAO grava na pasta PLANA (o radar)
# e o encoder da cam1 (o caso que a bancada mediu: casava pela pasta do radar, que e' PREFIXO de blocos/cam1)
pai_cam1, ff_cam1 = sobe_ffmpeg_bloco(HD / "blocos" / "cam1", pai_registrado=True)
for _p, _ff, _rot in ((pai_irmao, ff_irmao, "o encoder do IRMAO (radar)"),
                      (pai_cam1, ff_cam1, "o encoder da OUTRA camera (cam1)")):
    ok(vivo(_ff.pid), f"{_rot} esta' VIVO antes da medicao (a prova mede de verdade)")

# ==================================================================================================================
# PARTE C — as asserções do dono: provado x irmao x duvida, e o gravador SOBE
# ==================================================================================================================
print("(C) a medicao: o orfao e' provado, o irmao nao e' tocado, a duvida so' existe com processo medido")
achado = g.orfaos_de_ffmpeg()
pids_provados = [int(x["pid"]) for x in achado.get("orfaos") or []]
pids_irmaos = [int(x["pid"]) for x in achado.get("irmaos") or []]
pids_duvidas = [int(x["pid"]) for x in achado.get("duvidas") or []]
print("      provados:", pids_provados, "| irmaos:", pids_irmaos, "| duvidas:", pids_duvidas)
ok(int(ff_orfao.pid) in pids_provados, "o ffmpeg ORFAO (pai morto, antes do selo) e' PROVADO — da' para encerrar")
ok(int(ff_irmao.pid) not in pids_provados,
   "o encoder do radar NAO entra em `provados` sob a visao da cam1 (nao cita nada desta camera: nem se declara)")
os.environ["LECSOR_HD_CAMERA"] = "radar"          # a visao do RADAR: a pasta PLANA e' PREFIXO de blocos/cam1
achado_radar = g.orfaos_de_ffmpeg()
os.environ["LECSOR_HD_CAMERA"] = "cam1"
_pir = [int(x["pid"]) for x in achado_radar.get("irmaos") or []]
_ppr = [int(x["pid"]) for x in achado_radar.get("orfaos") or []]
print("      sob a visao do radar -> provados:", _ppr, "| irmaos:", _pir)
ok(int(ff_cam1.pid) in _pir and int(ff_cam1.pid) not in _ppr,
   "o encoder da OUTRA camera casa a pasta PLANA do radar por PREFIXO — e' IRMAO, nunca provado (o defeito medido)")
ok(int(ff_cam1.pid) in pids_irmaos,
   "o encoder da OUTRA camera (cam1, depois do selo) tambem e' IRMAO — o caso que a bancada mediu encerrado")
ok(int(ff_cam1.pid) not in pids_provados,
   "e o encoder da cam1 NAO entra em `provados` (era este o defeito: o gravador de uma camera encerrava a outra)")
for x in (achado.get("orfaos") or []) + (achado.get("duvidas") or []):
    ok(int(x.get("pid") or 0) > 0 and float(x.get("criado_em") or 0.0) > 0.0 and bool(x.get("sinais")),
       f"todo item de orfao/duvida carrega pid + hora de criacao + o SINAL medido (pid {x.get('pid')})")
ok(all(str(x.get("motivo") or "").strip() for x in achado.get("irmaos") or []),
   "todo IRMAO diz POR QUE nao e' orfao (o registro fica auditavel)")

res = g.encerrar_orfaos_de_outra_versao()
print("      resumo:", json.dumps({k: res.get(k) for k in
                                    ("encerrados", "duvidas", "irmaos", "registros_mortos",
                                     "segura_o_dispositivo", "texto")}, ensure_ascii=False)[:400])
time.sleep(1.0)
ok(not vivo(ff_orfao.pid), "o ORFAO da versao anterior foi ENCERRADO (o defeito da F11 segue corrigido)")
ok(vivo(ff_irmao.pid), "o encoder do IRMAO continua VIVO (nunca se toca)")
ok(vivo(ff_cam1.pid), "o encoder da OUTRA camera continua VIVO (era encerrado na 0.92.0)")
ok(vivo(pai_irmao.pid) and vivo(pai_cam1.pid), "os gravadores IRMAOS continuam VIVOS (nada de 'todo python')")
ok(res.get("segura_o_dispositivo") is False and not (res.get("duvidas") or []),
   "medido 0 processo segurando o dispositivo: `segura_o_dispositivo` falso e nenhuma duvida -> O GRAVADOR SOBE")
texto = str(res.get("texto") or "")
ok("pid  )" not in texto and "pid )" not in texto and "(pid )" not in texto and ", )" not in texto,
   "o texto do painel NAO declara pid VAZIO (era o 'pid ' em branco da 0.92.0)")
ok(not any(not str(x.get("pid") or "") for x in (res.get("duvidas") or [])),
   "nenhuma duvida sem pid medido (duvida so' com processo: pid + hora + sinal)")
ok(int(res.get("registros_mortos") or 0) == 0,
   "o pidfile agora carrega um pid VIVO (o irmao): nao ha' registro velho a expirar nesta rodada — medido, nao presumido")
ok(str(res.get("texto") or "") and "0.91.0" in str(g._versao_anterior() or ""),
   "a versao ANTERIOR vem do registro do instalador (nao inventada pelo app)")

# ==================================================================================================================
# PARTE D — registro/marcador SEM processo: EXPIRA declarado, e o gravador sobe
# ==================================================================================================================
print("(D) a duvida de registro (sem processo VIVO) expira: zero processo medido -> o gravador sobe")
registro = HD / "orfaos-da-atualizacao.json"
registro.write_text(json.dumps({"quando": time.time() - 3600, "segura_o_dispositivo": True,
                                "duvidas": [{"pid": 999999, "motivo": "marcador da instalacao anterior"}]}),
                    encoding="utf-8")
g._arquivo_do_pid().write_text(f"999998\n{criado_em(os.getpid())}", encoding="utf-8")   # pid que NAO existe
sem_proc = g.encerrar_orfaos_de_outra_versao()
ok(int(sem_proc.get("registros_mortos") or 0) >= 1, "o pid registrado sem processo VIVO e' contado como registro VELHO (expira)")
ok(not (sem_proc.get("duvidas") or []), "registro sem processo NAO vira duvida (o dono: 'sem processo, nao ha' duvida')")
ok(sem_proc.get("segura_o_dispositivo") is False, "e `segura_o_dispositivo` falso -> o gravador novo sobe")
log_do_acervo = (HD / "log")
texto_log = ""
for arq in sorted(log_do_acervo.glob("*.log")) if log_do_acervo.exists() else []:
    texto_log += arq.read_text(encoding="utf-8", errors="replace")
ok(("expirad" in texto_log.lower()) or bool(g.orfaos_de_outra_versao().get("motivo") is not None),
   "a expiracao do registro fica DECLARADA (log do acervo/medicao) — nao e' silencio")

# ==================================================================================================================
# PARTE E — o INCERTO nao e' terminal: re-medicao e transicao declarada (074/F12.3)
# ==================================================================================================================
if not hasattr(g, "esperar_o_dispositivo_livre"):
    print("  FALHA na 0.92.0 o INCERTO era TERMINAL: nao existe `esperar_o_dispositivo_livre` (074/F12.3)")
    print("        (a prova segue com o que a versao antiga tem — o resto da prova acusa o vermelho)")
    falhas.append("0.92.0: o incerto e' terminal (sem re-medicao)")
else:
    print("(E) o INCERTO nao e' terminal: re-mede em ciclo curto e declara a transicao quando o dispositivo fica livre")
    chamadas = []
    real = g.encerrar_orfaos_de_outra_versao


    def falso(segurando: list):
        def _f():
            chamadas.append(segurando.pop(0) if segurando else False)
            return {"encerrados": [], "provados": [], "duvidas": [{"pid": os.getpid() + 1, "motivo": "x"}]
                    if chamadas[-1] else [], "irmaos": [], "mortos": 0,
                    "segura_o_dispositivo": bool(chamadas[-1]), "texto": "orfaos-em-duvida (pid medido)",
                    "presos": [os.getpid() + 1] if chamadas[-1] else []}
        return _f


    g.encerrar_orfaos_de_outra_versao = falso([True, True, False])
    t0 = time.time()
    saida = g.esperar_o_dispositivo_livre({"segura_o_dispositivo": True, "presos": [os.getpid() + 1]})
    durou = time.time() - t0
    g.encerrar_orfaos_de_outra_versao = real
    est = g.estado_do_gravador()
    print("      ciclos:", len(chamadas), "| durou: %.1fs" % durou, "| estado final:", est.get("estado"),
          "| motivo:", str(est.get("motivo") or "")[:110])
    ok(len(chamadas) >= 3, "o incerto RE-MEDIU de verdade a cada ciclo (nao declarou duvida e desistiu)")
    ok(durou >= 2.0, "respeitou o ciclo curto entre as medicoes (nada de sair seco)")
    ok(bool(saida) and saida.get("segura_o_dispositivo") is False, "saiu quando a medicao deu 0 processo segurando (sobe)")
    ok(str(est.get("estado") or "") == "no ar", "declarou a TRANSICAO para `no ar` (o estado nao fica incerto sem fim)")
    ok("transicao declarada" in str(est.get("motivo") or ""), "a transicao fica DECLARADA no estado (motivo nomeado)")
    ok(str(est.get("motivo") or "").find("orfaos-em-duvida") >= 0 or "transicao" in str(est.get("motivo")),
       "e o motivo nomeia a rodada (`orfaos-em-duvida` -> gravacao ao vivo)")

    # os numeros do dono (verbatim: "re-medicao a cada 30 s ... teto de 10 min ... nunca para desistir")
    fonte_g = G.read_text(encoding="utf-8")
    ok("ORFAOS_REMEDICAO_S = float(os.environ.get(\"LECSOR_ORFAOS_REMEDICAO_S\") or 30.0)" in fonte_g,
       "o PADRAO da re-medicao e' 30 s (o numero do dono; o ambiente so' encurta em prova)")
    ok("ORFAOS_ALERTA_S = float(os.environ.get(\"LECSOR_ORFAOS_ALERTA_S\") or 600.0)" in fonte_g,
       "o PADRAO do teto e' 600 s = 10 min (o numero do dono)")
    ok("def esperar_o_dispositivo_livre(" in fonte_g and "ALERTA NOMEADO" in fonte_g,
       "o teto SO' escala o alerta nomeado — ha' uma funcao de espera com o alerta, e ela nao desiste")
    i_espera = fonte_g.find("def esperar_o_dispositivo_livre(")
    ok(i_espera > 0 and "return 3" not in fonte_g[i_espera:i_espera + 3500],
       "no caminho do orfao NAO existe mais saida seca (`return 3`): o incerto nunca e' terminal")
    i_sinal = fonte_g.find("def orfaos_de_ffmpeg(")
    _trecho_med = fonte_g[i_sinal:i_sinal + 6000] if i_sinal > 0 else ""
    ok("irmaos" in _trecho_med and "_do_selo_para_tras" in _trecho_med and "criado depois do selo" in _trecho_med,
       "a medicao separa `irmaos` pelo SELO da subida (o defeito medido: irmão encerrado como prova)")
    ok("def _do_selo_para_tras(" in fonte_g, "o criterio do selo e' uma funcao unica (fonte unica, nao copia)")

# ==================================================================================================================
# PARTE F — os cards na grade: sem estouro de texto (074/F12.4)
# ==================================================================================================================
print("(F) os cards na grade: o pe' longo nao estoura a coluna (medido arquivo:linha)")
css = (RAIZ / "fronts" / "dashboard.css").read_text(encoding="utf-8")
i_kpi = css.find(".dash-kpi{")
trecho_kpi = css[i_kpi:i_kpi + 400] if i_kpi > 0 else ""
ok("min-width:0" in trecho_kpi, "o item de grade encolhe (`min-width:0` no `.dash-kpi`) — sem isso o texto estoura")
ok("overflow-wrap:anywhere" in css, "o texto longo QUEBRA dentro do card (`overflow-wrap:anywhere`)")
ok(".dash-kpi .pe{" in css, "ha' uma classe propria para o pe' LONGO (caminho/pid), separada do rotulo curto")
html = (RAIZ / "bordo" / "index.html").read_text(encoding="utf-8")
ok("pe_longo" in html and "p.className = pe_longo ? 'pe' : 'rot'" in html,
   "os cards longos (acervo/incerto/orfaos) pedem `pe_longo` — o pe' curto dos outros cards nao muda")
ok(html.count("undefined, true)") >= 3, "os TRES cards do defeito passam `pe_longo` (acervo, incerto, orfaos)")

# ==================================================================================================================
for p in a_mat:
    if p.poll() is None:
        mata(p)
shutil.rmtree(base, ignore_errors=True)

print()
if falhas:
    print(f"PROVA: VERMELHA — {len(falhas)} falha(s): " + " | ".join(falhas[:8]))
    sys.exit(1)
print("PROVA: VERDE — a duvida so' existe com processo medido; o irmao nunca e' orfao; o incerto nao e' terminal")
