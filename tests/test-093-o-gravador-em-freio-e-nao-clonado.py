"""074 F3 (prova) — o gravador nao gera milhares de fragmentos nem morre calado: FREIO com backoff.

MEDIDO na maquina real (Muse por SSH, 28/12/2026): **24.012 blocozinhos menores que 100 KB** na pasta
plana do radar entre 26 e 28/12, com I/O error no muxer tee e o ffmpeg morto sem alerta. A causa: o laco do
gravador reerguia o ffmpeg **sem espera nenhuma** (`ground/gravacao_continua.py`, laco de `rodar()`), entao
cada subida doente deixava um fragmento e o morrer nao aparecia em lugar nenhum.

O que esta prova mede (com o gravador morrendo na hora, de proposito):
  (1) o laco NAO reergue em rajada — com freio, poucas subidas na janela (sem ele, um fragmento por subida);
  (2) o estado do gravador DECLARA o freio: tentativa, motivo NOMEADO e a espera do backoff;
  (3) o motivo e' lido do log do ffmpeg (disco cheio, I/O error, SRT recusando...) — nada de "morreu calado";
  (4) o freio espera de verdade antes de subir de novo (a espera cresce a cada tentativa);
  (5) a falha do rele' do tee NAO mata a gravacao local (ramo com `onfail=ignore`);
  (6) a tela do bordo mostra o gravador em freio e o `/api/bordo` publica o estado.

Tem de FALHAR antes do conserto (na base `HEAD` nao ha' freio, nem estado, nem `onfail=ignore`).
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import time
import types

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-freio-"))
CONFIG = LONGE / "config.json"
CONFIG.write_text(json.dumps({"disco": str(LONGE), "pasta": str(LONGE), "cota_gb": 50.0,
                              "origem": "admin", "cameras": ["radar"]}), encoding="utf-8")
os.environ["LECSOR_HD_DIR"] = str(LONGE)
os.environ["LECSOR_HD_CONFIG"] = str(CONFIG)
os.environ["LECSOR_GRAVACAO_CONTINUA"] = "0"

import gravacao_continua as g  # noqa: E402

falhas: list[str] = []
PARAR = threading.Event()


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


# --- o log do gravador com um erro REAL e nomeado (e' ele que o freio tem de ler) ---
(LONGE / "log").mkdir(parents=True, exist_ok=True)
(LONGE / "log" / "gravador.log").write_text(
    "frame= 12 fps=0.0 q=0.0 size=0kB time=00:00:00.40 bitrate=0.0kbits/s speed=1x\n"
    "[tee @ 000001] Slave muxer #1 failed: Connection refused\n"
    "[out#0/segment @ 000002] Error writing trailer: I/O error\n"
    "[mpegts @ 000003] No space left on device\n", encoding="utf-8")

print("(1)+(2)+(4) o gravador morre na hora: o laco FREIA, declara o motivo e ESPERA")
subidas: list[float] = []


class FalsoProc:
    pid = 4242

    def poll(self):
        return 1          # MORTO na hora — e' o caso do incidente

    def terminate(self):
        pass


DURANTE: dict = {}


def gravar_falso(*a, **k):
    """A 3a subida tira um RETRATO do estado em freio (antes de o desejo desligar) e manda parar.

    O retrato e' necessario porque o desligar escreve "parado" por cima — o freio tem de ser lido enquanto
    ele esta' acontecendo.
    """
    subidas.append(time.time())
    if len(subidas) >= 3:
        try:
            p = g.caminho_do_estado_do_gravador()
            DURANTE.update(json.loads(p.read_text(encoding="utf-8") or "{}"))
        except Exception as e:  # noqa: BLE001
            DURANTE["erro"] = f"{type(e).__name__}: {e}"
        PARAR.set()
    return FalsoProc()


# patch do que o laco usa, sem tocar em ffmpeg/disco de verdade
g.gravar = gravar_falso
g.manter_anel = lambda *a, **k: []
g.anexar_fechados = lambda *a, **k: []
g.ligada = lambda: not PARAR.is_set()
g.dispositivo = lambda: "video=teste"
g.resolucao = lambda *a, **k: {"nome": "teste"}
g._arquivo_do_pid = lambda: LONGE / "gravador.pid"
g.ESPERAS_DO_FREIO = (0.4, 0.8, 1.2)      # a prova nao espera 2/5/15 s de verdade
_sleep_real = time.sleep
g.time.sleep = lambda s: _sleep_real(min(float(s), 0.05))   # acelera a batida do laco, sem tirar o freio

t0 = time.time()
rc = g.rodar(uma_vez=False)
dur = time.time() - t0
print(f"  ...  {len(subidas)} subida(s) em {dur:.2f}s (com o freio) — o laco saiu com rc={rc}")
ok(len(subidas) <= 4, f"o laco NAO reergueu em rajada (veio {len(subidas)} subidas — sem freio sao centenas)")
# A MEDIDA QUE SEPARA COM FREIO DE SEM FREIO e' a ESPERA entre subidas: com o freio ela cresce (backoff);
# sem ele, a subida seguinte vem na batida seguinte do laco.
_d2 = (subidas[2] - subidas[1]) if len(subidas) >= 3 else 0.0
_d1 = (subidas[1] - subidas[0]) if len(subidas) >= 2 else 0.0
print(f"  ...  espera entre subidas: {_d1:.2f}s e {_d2:.2f}s (o backoff de prova e' 0.4/0.8/1.2)")
ok(_d2 >= 0.4, f"o freio ESPERA antes de subir de novo ({_d2:.2f}s >= 0.4s — na base vem em ~0.05s)")
ok(_d2 >= _d1, f"a espera CRESCE (backoff: {_d1:.2f}s -> {_d2:.2f}s)")
try:
    est = g.estado_do_gravador()
except AttributeError as e:
    print(f"  ...  MEDIDO: o codigo NAO tem `estado_do_gravador` ({e})")
    est = {}
    falhas.append("o codigo nao declara o estado do gravador (nem o freio)")
print(f"  ...  estado DURANTE o freio -> "
      f"{json.dumps({k: DURANTE.get(k) for k in ('estado', 'tentativa', 'motivo', 'espera_s', 'viveu_s')}, ensure_ascii=False)}")
ok(DURANTE.get("estado") == "freio", f"o estado declara o FREIO enquanto ele acontece (veio {DURANTE.get('estado')!r})")
ok(int(DURANTE.get("tentativa") or 0) >= 1, f"conta as tentativas do freio (veio {DURANTE.get('tentativa')})")
ok(float(DURANTE.get("espera_s") or 0) > 0, f"declara a espera do backoff (veio {DURANTE.get('espera_s')})")
ok("freio" in str(est.get("texto", "")) or DURANTE.get("estado") == "freio",
   "o estado tem texto para a tela (o freio e' declarado)")

print("\n(3) o motivo e' NOMEADO, lido do log do ffmpeg")
try:
    nomeado = g._erro_nomeado_no_log()
except AttributeError as e:
    nomeado = ""
    falhas.append(f"o codigo nao le' o motivo nomeado do log ({e})")
print(f"  ...  motivo lido do log: {nomeado!r}")
ok(bool(nomeado) and "disco" in nomeado.lower(), f"nomeia o erro real do log (veio {nomeado!r})")
ok("Connection refused" in open(LONGE / "log" / "gravador.log").read(), "o log de prova tem o SRT recusando")

print("\n(5) falha do rele' do tee nao mata a gravacao local")
try:
    spec = g.especificacao_do_tee(LONGE, relay=True)
except TypeError:
    spec = g.especificacao_do_tee(LONGE)
print(f"  ...  spec do tee: {spec[:150]!r}")
ok("onfail=ignore" in spec, "o ramo do RELE' leva `onfail=ignore` (o local segue gravando)")
ok("|" in spec, "o tee continua com DOIS destinos (bloco local + rele')")

print("\n(6) a tela e o /api/bordo declaram o gravador")
front = (RAIZ / "bordo" / "index.html").read_text(encoding="utf-8")
ok("data-gravador" in front, "o painel do bordo marca o gravador em freio (data-gravador)")
api = (RAIZ / "ground" / "api.py").read_text(encoding="utf-8")
ok("_gravador_do_bordo" in api and '"gravador":' in api, "o `/api/bordo` publica o estado do gravador")
ok("estado_do_gravador" in api, "o `/api/bordo` le' o estado do produto")

for f in ("gravador-estado.json", "gravador.pid"):
    try:
        (LONGE / f).unlink()
    except OSError:
        pass
shutil.rmtree(LONGE, ignore_errors=True)
print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — o gravador que morre cedo entra em FREIO com backoff, o motivo e' nomeado "
      "do log do ffmpeg, a falha do rele' nao mata o local e o estado aparece na tela e no /api/bordo")
