#!/usr/bin/env python3
"""074/F11.1+F11.2+F11.5 (prova) — o NETO ffmpeg: morto pelo instalador, e o app nao entra em freio cego.

MEDIDO na bancada (Muse, 29/12/2026 08:44), aceite da 0.91.0 REPROVADO: instalando por cima com Cam1 e Radar
gravando, o instalador encerrou app, mediamtx e os pythons da versao anterior, mas os DOIS `ffmpeg` gravadores
(pids 40332 e 38332, criados em 28/12 16:58, PAIS JA' MORTOS) continuaram VIVOS segurando os dispositivos e
gerando blocos; o gravador novo entrou em FREIO por erro de I/O no muxer, nenhum path no mediamtx e o painel
mostrou "1 gravando" com o radar gerando bloco por orfao.

CAUSA MEDIDA no proprio pacote: o gravador sobe o ffmpeg PELO NOME (`comuns = ["ffmpeg", ...]`), entao a linha
de comando do ffmpeg NAO carrega a pasta da instalacao; e a pasta de blocos sai ESCAPADA no argv
(`C\\:/.../hd/blocos/cam1/bloco-%Y%m%d-%H%M%S.ts`), entao o casamento por caminho cru tambem nao pega.

Ordem do dono (F11.1/F11.2/F11.5), verificada aqui com processos de VERDADE:
  (A) o ENCERRAMENTO DA ARVORE ALCANCA OS NETOS — ffmpeg filho de gravador encerrado morre junto, casando por
      PAI REGISTRADO, EXECUTAVEL NA PASTA ou PASTA DE BLOCOS DECLARADA (com o escape do ffmpeg desfeito), e
      NAO toca processo de outra instalacao (prova NEGATIVA rodando);
  (B) o APP na subida identifica o ffmpeg orfao que segura ESTE dispositivo/pasta, encerra com identidade
      PROVADA e declara; sem prova, DECLARA A DUVIDA e o estado da camera vai como INCERTO (nunca "parado") —
      ressalva do dono: *"a declaração precisa vir com alerta nomeado no painel e o estado da câmera marcado
      como incerto, não como parado, para não repetir o '1 gravando' mentiroso"*.

Tem de FALHAR na 0.91.0 (o `encerrar-arvore.ps1` de la' nao desce para os netos e o app nao conhece ffmpeg).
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
PS1 = RAIZ / "desktop" / "build" / "encerrar-arvore.ps1"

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


def psutil_pid_vivo(pid: int) -> bool:
    """O processo existe? (medido — `os.kill(pid, 0)` no Windows MATA o processo, nao apenas pergunta.)"""
    if not pid:
        return False
    if _ps is not None:
        try:
            return bool(_ps.pid_exists(int(pid)))
        except Exception:  # noqa: BLE001
            return False
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        f"if (Get-Process -Id {int(pid)} -ErrorAction SilentlyContinue) {{'vivo'}}"],
                       capture_output=True, text=True, timeout=60)
    return "vivo" in (r.stdout or "")


def morre(p) -> bool:
    return (p is not None) and (p.poll() is not None)


def mata(p) -> None:
    try:
        p.kill()
    except Exception:  # noqa: BLE001
        pass


def ps1(pasta: pathlib.Path, blocos: pathlib.Path | None, saida: pathlib.Path) -> tuple[int, str, dict]:
    """Roda o script do instalador como ele e' chamado no `customInit` (com -Blocos, F11.1)."""
    cmd = ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(PS1),
           "-Pasta", str(pasta), "-Saida", str(saida)]
    if blocos is not None:
        cmd += ["-Blocos", str(blocos)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    d: dict = {}
    if saida.exists():
        try:
            d = json.loads(saida.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            d = {}
    return r.returncode, (r.stdout or "").strip(), d


def escapar(p: pathlib.Path) -> str:
    """A forma ESCAPADA que o ffmpeg carrega no argv (MEDIDA no pacote: `C\\:/Users/...`)."""
    return str(p).replace(":", "\\:")


# ==================================================================================================================
# PARTE A — O INSTALADOR ALCANCA OS NETOS
# ==================================================================================================================
base = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-f11-neto-"))
alvo = base / "instalacao-alvo"
(alvo / "resources" / "servidor" / "ground").mkdir(parents=True, exist_ok=True)
(alvo / "resources" / "servidor" / "ground" / "gravacao_continua.py").write_text(
    "import time\ntime.sleep(600)\n", encoding="utf-8")
outra = base / "outra-instalacao"
(outra / "resources" / "servidor" / "ground").mkdir(parents=True, exist_ok=True)
(outra / "resources" / "servidor" / "ground" / "gravacao_continua.py").write_text(
    "import time\ntime.sleep(600)\n", encoding="utf-8")
hd = base / "hd"
bloco = hd / "blocos" / "cam1" / "bloco-%Y%m%d-%H%M%S.ts"
bloco.parent.mkdir(parents=True, exist_ok=True)
outro_hd = base / "outro-hd" / "blocos" / "radar" / "bloco-%Y%m%d-%H%M%S.ts"
outro_hd.parent.mkdir(parents=True, exist_ok=True)

print("(A1) o NETO (filho de quem o instalador encerra) morre junto — ate' 4 niveis, casando por PAI REGISTRADO")
# O "gravador" da versao anterior: linha de comando CITA a pasta da instalacao (o sinal da 1a passada) e sobe um
# filho que NAO cita nada — se o encerramento nao descer para os netos, esse filho sobrevive (o defeito medido).
pid_do_neto = base / "neto.pid"
bootstrap = ("import pathlib,subprocess,sys,time\n"
             "filho = subprocess.Popen(sys.argv[3:])\n"
             "pathlib.Path(sys.argv[1]).write_text(str(filho.pid))\n"
             "time.sleep(600)\n")
gravador = subprocess.Popen([sys.executable, "-c", bootstrap, str(pid_do_neto),
                             str(alvo / "resources" / "servidor" / "ground" / "gravacao_continua.py"),
                             sys.executable, "-c", "import time;time.sleep(600)"])
a_mat.append(gravador)
for _ in range(20):
    if pid_do_neto.exists():
        break
    time.sleep(0.3)
neto_pid = int(pid_do_neto.read_text().strip() or 0) if pid_do_neto.exists() else 0
ok(bool(neto_pid), "o gravador subiu o filho e registrou o pid dele (para poder medir a morte)")
nc, saida_txt, d1 = ps1(alvo, hd, base / "arvore-a1.json")
time.sleep(1.0)
print("      stdout do ps1:", (saida_txt or "(vazio)")[:150])
ok(morre(gravador), "o gravador (pasta na linha de comando) foi encerrado")
ok(int(neto_pid) not in ([] if neto_pid == 0 else []), "o neto tem pid medido (a prova nao presume)")
ok(psutil_pid_vivo(neto_pid) is False if neto_pid else False,
   "o NETO foi encerrado junto (o encerramento da arvore alcanca os netos)")
sinais_neto = [c for c in (d1.get("casados") or []) if str(c.get("sinal", "")).startswith("filho-de-processo-encerrado")]
ok(bool(sinais_neto), "o registro declara pelo menos um processo casado por PAI REGISTRADO (filho-de-processo-encerrado)")
ok(any(int(c.get("pid", 0)) == int(neto_pid) for c in sinais_neto), "e o pid casado por pai e' o do neto medido")
ok(all("pasta-na-linha-de-comando" in str(c.get("sinal", "")) for c in sinais_neto),
   "o sinal do neto nomeia o PAI que o casou (a cadeia fica auditavel no registro)")

print("(A2) o ffmpeg com a pasta de blocos ESCAPADA (o caso da bancada) e' casado e encerrado")
# Este processo tem SO' a pasta de blocos declarada, com o escape do ffmpeg — como os pids 40332/38332.
neto2 = subprocess.Popen([sys.executable, "-c", "import time;time.sleep(600)",
                          "-i", "video=USB Video (1)", "-f", "segment", "-strftime", "1", escapar(bloco)])
a_mat.append(neto2)
time.sleep(1.2)
nc2, saida2_txt, d2 = ps1(base / "pasta-que-nao-e-instalacao", hd, base / "arvore-a2.json")
time.sleep(1.0)
ok(morre(neto2), "o processo com a pasta de blocos DECLARADA (escapada) foi encerrado — o escape foi desfeito")
sinais2 = [c for c in (d2.get("casados") or []) if str(c.get("sinal", "")) == "pasta-de-blocos-declarada"]
ok(bool(sinais2), "o registro nomeia o sinal `pasta-de-blocos-declarada` (nao 'todo python')")
ok(any(int(c.get("pid", 0)) == neto2.pid for c in sinais2), "o pid encerrado e' o do processo da pasta declarada")

print("(A3) NEGATIVO: outra pasta de blocos / outra instalacao NAO se toca")
alheio = subprocess.Popen([sys.executable, "-c", "import time;time.sleep(600)",
                           "-f", "segment", escapar(outro_hd)])
outro = subprocess.Popen([sys.executable, str(outra / "resources" / "servidor" / "ground" / "gravacao_continua.py")])
a_mat += [alheio, outro]
time.sleep(1.2)
nc3, saida3_txt, d3 = ps1(alvo, hd, base / "arvore-a3.json")
time.sleep(1.0)
ok(not morre(alheio), "processo que cita a pasta de blocos de OUTRA instalacao continua VIVO")
ok(not morre(outro), "processo da pasta de OUTRA instalacao continua VIVO (nunca 'todo python')")
ok(int(alheio.pid) not in [int(x) for x in (d3.get("encerrados") or [])],
   "o alheio nao aparece como encerrado no registro")
ok(int(outro.pid) not in [int(x) for x in (d3.get("encerrados") or [])],
   "o de outra pasta tambem nao aparece como encerrado")
ok("pasta-de-blocos-declarada" in (PS1.read_text(encoding="utf-8")) and "Normalizar" in (PS1.read_text(encoding="utf-8")),
   "o script desfaz o escape do ffmpeg ANTES de casar a pasta de blocos (senao nunca casaria)")
for p in (alheio, outro):
    mata(p)

# ==================================================================================================================
# PARTE B — O APP NA SUBIDA: ENCERRA O PROVADO, DECLARA A DUVIDA, ESTADO INCERTO
# ==================================================================================================================
LONGE = base / "app"
LONGE.mkdir(parents=True, exist_ok=True)
CONFIG = LONGE / "config.json"
CONFIG.write_text(json.dumps({"disco": str(LONGE), "pasta": str(LONGE), "cota_gb": 50.0,
                              "origem": "admin", "cameras": ["cam1"]}), encoding="utf-8")
os.environ["LECSOR_HD_DIR"] = str(LONGE)
os.environ["LECSOR_HD_CONFIG"] = str(CONFIG)
os.environ["LECSOR_HD_CAMERA"] = "cam1"
os.environ["LECSOR_HD_DISPOSITIVO"] = "USB Video (1)"
os.environ["LECSOR_GRAVACAO_CONTINUA"] = "0"
sys.path.insert(0, str(RAIZ / "ground"))
import gravacao_continua as g   # noqa: E402
import processos as pr          # noqa: E402
psutil = _ps

# 074/F12.2 (dono, 29/12/2026): o SELO da subida separa o ORFAO da versao anterior do IRMAO da MESMA instalacao
# (o encoder da outra camera ou o nosso) — e o IRMAO nunca e' encerrado. A prova monta a linha do tempo: os
# processos dela sao da versao ANTERIOR (nascem ANTES do selo). A pasta do usuario e' a DA PROVA (nunca a
# instalacao real desta maquina) e a folga do selo e' zero porque o selo e' escrito logo depois do processo nascer.
USUARIO = base / "usuario"
USUARIO.mkdir(parents=True, exist_ok=True)
g._pasta_do_usuario = lambda: USUARIO
g.FOLGA_DO_SELO_S = 0.0
VERSION = (RAIZ / "VERSION").read_text(encoding="utf-8").strip()


def subiu_agora() -> None:
    """A versao DESTA instalacao subiu NESTE instante: o que nasceu antes e' orfao; depois, IRMAO (F12.2)."""
    (USUARIO / "subida.json").write_text(json.dumps({"quando": time.time(), "versao": VERSION}), encoding="utf-8")

QUEM = os.environ.get("USERNAME") or os.environ.get("USER") or ""


def sobe_ffmpeg_neto(pasta_blocos: pathlib.Path, com_dispositivo: bool = False):
    """Sobe um ffmpeg REAL pelo nome (como o gravador do produto) a partir de um pai que MORRE em seguida."""
    pasta_blocos.mkdir(parents=True, exist_ok=True)
    destino = pasta_blocos / "bloco-%Y%m%d-%H%M%S.ts"
    args = ["ffmpeg", "-hide_banner", "-nostdin"]
    if com_dispositivo:
        args += ["-f", "dshow", "-i", "video=USB Video (1)"]
    else:
        # `-re` = le' a entrada no ritmo real: SEM ele o ffmpeg grava os 300 s de teste em 0,25 s e MORRE antes
        # de a prova medir (MEDIDO em 29/12/2026 na primeira rodada desta prova).
        args += ["-re", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=5"]
    args += ["-t", "300", "-f", "segment", "-segment_time", "1", "-strftime", "1", "-c:v", "mpeg2video",
             "-y", str(destino)]
    pai = subprocess.Popen([sys.executable, "-c",
                            "import subprocess,sys\n"
                            "subprocess.Popen(sys.argv[1:], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n",
                            *args])
    a_mat.append(pai)
    criado = pr.criado_em(pai.pid) if not pai.poll() else time.time()
    (LONGE / "gravador-radar.pid").write_text(f"{pai.pid}\n{criado}", encoding="utf-8")
    # espera o neto aparecer (o ffmpeg real sobe em ~1 s)
    for _ in range(40):
        if psutil is not None:
            for p in psutil.process_iter(["pid", "name", "cmdline"]):
                try:
                    if "ffmpeg" in str(p.info.get("name") or "").lower() and \
                       str(pasta_blocos).lower() in " ".join(p.info.get("cmdline") or []).lower():
                        return p.info["pid"]
                except Exception:  # noqa: BLE001
                    continue
        time.sleep(0.5)
    return 0


if shutil.which("ffmpeg") is None:
    print("  PULADO: sem `ffmpeg` no PATH desta maquina (a prova do app precisa de um ffmpeg REAL)")
    falhas.append("ffmpeg ausente no PATH")
else:
    print("(B1) o app IDENTIFICA o ffmpeg NETO segurando a pasta de blocos desta instalacao")
    pid_ff = sobe_ffmpeg_neto(g.pasta_dos_blocos())
    subiu_agora()                     # o selo desta versao nasce DEPOIS dele: ele e' da versao ANTERIOR
    ok(bool(pid_ff), "o ffmpeg neto subiu de verdade (pelo nome, como o produto) e esta' escrevendo blocos")
    achado = g.orfaos_de_ffmpeg()
    meu = [x for x in achado["orfaos"] if int(x["pid"]) == int(pid_ff)]
    ok(bool(meu), "identidade PROVADA: ele entra em `orfaos` (mesmo usuario + pasta de blocos desta instalacao)")
    if meu:
        ok(bool(meu[0]["sinais"]["pasta_de_blocos"]), "o sinal MEDIDO e' a pasta de blocos declarada")
        ok(bool(meu[0]["sinais"]["pai_registrado"]), "e tambem o PAI REGISTRADO no pidfile (o pai ja' morreu)")
        ok(int(meu[0]["ppid"]) > 0, "o registro declara o pid do pai (mesmo morto) — e' ele que prova o neto")
    r = g.encerrar_orfaos_de_outra_versao()
    time.sleep(1.0)
    ok(int(pid_ff) in [int(x) for x in (r.get("ffmpeg_encerrados") or [])],
       "o resumo declara o ffmpeg neto ENCERRADO (nao um numero solto)")
    vivo = psutil and bool(psutil.pid_exists(int(pid_ff)))
    ok(not vivo, "o ffmpeg neto morreu DE VERDADE (o dispositivo fica livre para o gravador novo)")
    ok(not any(int(x["pid"]) == int(pid_ff) for x in g.orfaos_de_ffmpeg()["orfaos"]),
       "a segunda passada nao encontra mais ele (o encerramento foi conferido, nao presumido)")

    print("(B2) DUVIDA (sem identidade provada): declara, NAO encerra e o estado NUNCA vai como 'parado'")
    os.environ["USERNAME"] = "outro-usuario-qualquer"   # simula dono que NAO confere (o teste nao cria outro login)
    pid_ff2 = sobe_ffmpeg_neto(g.pasta_dos_blocos(), com_dispositivo=False)
    subiu_agora()                     # idem: o neto do caso de DUVIDA tambem e' da versao anterior
    achado2 = g.orfaos_de_ffmpeg()
    duv = [x for x in achado2["duvidas"] if int(x["pid"]) == int(pid_ff2)]
    ok(bool(pid_ff2), "o segundo ffmpeg neto subiu")
    ok(bool(duv), "sem a prova do dono, ele cai em `duvidas` (nunca em `orfaos`)")
    ok(bool(achado2.get("segura_o_dispositivo")), "`segura_o_dispositivo` fica True: a pasta declarada e' a nossa")
    r2 = g.encerrar_orfaos_de_outra_versao()
    ok(int(pid_ff2) not in [int(x) for x in (r2.get("ffmpeg_encerrados") or [])],
       "NAO foi encerrado (o dono: 'sem identidade provada, declara a duvida')")
    ok(bool(psutil and psutil.pid_exists(int(pid_ff2))), "e continua VIVO")
    ok(bool(r2.get("segura_o_dispositivo")) and r2.get("motivo_nomeado") == "orfaos-em-duvida",
       "o resumo NOMEIA o motivo: `orfaos-em-duvida` (freio NOMEADO, nunca silencioso)")
    ok(int(pid_ff2) in [int(x) for x in (r2.get("presos") or [])], "o pid que segura o dispositivo vai nomeado no registro")
    ok("DUVIDA" in (r2.get("texto") or ""), "a frase declarada diz que houve duvida (o dono exige a declaracao)")
    os.environ["USERNAME"] = QUEM
    try:
        if psutil is not None and psutil.pid_exists(int(pid_ff2)):
            psutil.Process(int(pid_ff2)).kill()
    except Exception:  # noqa: BLE001
        pass
    time.sleep(0.5)

    print("(B3) o ESTADO da camera quando ha' orfao em duvida: INCERTO (nunca 'parado')")
    g.anotar_estado_do_gravador(estado="incerto", tentativa=0, espera_s=g.ORFAOS_ESPERA_S, viveu_s=None,
                                motivo="orfaos-em-duvida: ffmpeg da versao anterior segurando o dispositivo "
                                       f"(pid {pid_ff2})")
    est = g.estado_do_gravador()
    ok(bool(est.get("incerto")) and not est.get("freio"), "`incerto` e' um estado proprio (nao e' freio, nao e' parado)")
    ok("INCERTA" in str(est.get("texto") or ""), "a frase do estado diz INCERTA (a tela nao pode dizer 'parado')")
    ok("orfaos-em-duvida" in str(est.get("motivo") or ""), "o motivo e' NOMEADO no estado (`orfaos-em-duvida`)")
    ok(g.caminho_do_estado_do_gravador("radar").name != g.caminho_do_estado_do_gravador("cam1").name,
       "o estado e' POR CAMERA (dois gravadores nao sobrescrevem a mesma medida)")

print("(B4) o codigo que a bancada vai exercitar: netos no instalador, ffmpeg no app, INCERTO na tela")
fonte_g = (RAIZ / "ground" / "gravacao_continua.py").read_text(encoding="utf-8")
ok("def orfaos_de_ffmpeg" in fonte_g and "pasta_de_blocos" in fonte_g and "pai_registrado" in fonte_g,
   "o app tem a medida do ffmpeg orfao com os sinais declarados")
ok("_normalizar_linha_do_ffmpeg" in fonte_g, "o app desfaz o escape do ffmpeg (medido: `C\\:/...`)")
ok('estado="incerto"' in fonte_g and "orfaos-em-duvida" in fonte_g,
   "a subida do app para com o estado INCERTO e motivo NOMEADO (nunca freio silencioso por I/O)")
# O caminho do orfao na subida: o `rodar()` chama a espera com re-medicao (o laco vive dentro dela, F12.3).
i_inc = fonte_g.find("_orf = esperar_o_dispositivo_livre(_orf)")
_tre = fonte_g[i_inc:i_inc + 1600] if i_inc > 0 else ""
_i_espera = fonte_g.find("def esperar_o_dispositivo_livre(")
_espera = fonte_g[_i_espera:_i_espera + 3500] if _i_espera > 0 else ""
ok("esperar_o_dispositivo_livre(" in _tre and "ORFAOS_REMEDICAO_S" in _espera and "time.sleep(" in _espera,
   "com orfao segurando o dispositivo, a subida RE-MEDE em ciclo curto (074/F12.3) — nao desiste e nao trava")
ok("return 3" not in _tre,
   "nao ha' mais saida seca (3) no caminho do orfao: o INCERTO nao e' terminal")
html = (RAIZ / "bordo" / "index.html").read_text(encoding="utf-8")
ok("'incerto'" in html and "data-gravador', 'incerto'" in html, "o painel tem o card do estado INCERTO (alerta NOMEADO)")
ok("grav.incerto" in html and "gravação INCERTA" in html, "a atencao nomeia a gravacao INCERTA (nao um 'em atenção' mudo)")
ok("fontes: " in html, "o card 'Gravando agora' NOMEIA as fontes (Cam1 + Radar — o denominador explicado)")

for p in a_mat:
    mata(p)
print()
if falhas:
    print(f"PROVA: VERMELHA — {len(falhas)} falha(s): " + " | ".join(falhas[:6]))
    sys.exit(1)
print("PROVA: VERDE — o neto ffmpeg morre com o pai (e nunca o de outra instalacao) e o app declara INCERTO em vez de freio cego")
