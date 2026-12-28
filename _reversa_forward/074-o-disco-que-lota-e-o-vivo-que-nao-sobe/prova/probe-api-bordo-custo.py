# -*- coding: utf-8 -*-
"""MEDE o custo do /api/bordo com acervo grande SIMULADO (nao pasta vazia).

Cria um acervo do tamanho do incidente (24.012 fragmentos na pasta plana do radar +
blocos/cam-2) e mede, com numero:
  * blocos()  — glob + stat por arquivo (chamado 2x por resumo: direto e dentro de indice())
  * indice()
  * resumo(nome)  — por camera
  * quantas vezes blocos() roda e quanto tempo leva o conjunto de chamadas que o
    /api/bordo faz hoje: _processos_do_bordo + _gravacao_do_bordo + _gravacoes_do_bordo
"""
import os
import pathlib
import shutil
import sys
import tempfile
import time

RAIZ = pathlib.Path(r"C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video/ground")
sys.path.insert(0, str(RAIZ))

N_RADAR = 24012          # os fragmentos medidos por Muse no incidente
N_CAM2 = 1200            # a 2a camera (blocos/cam-37f)

tmp = pathlib.Path(tempfile.mkdtemp(prefix="acervo-sim-"))
os.environ["LECSOR_HD_DIR"] = str(tmp)
os.environ["LECSOR_GRAVACAO_CONTINUA"] = "0"   # sem acervo continuo (o caso do incidente)
os.environ["LECSOR_HD_CAMERAS"] = "radar,cam-37f"
os.environ.pop("LECSOR_HD_CONFIG", None)


def cria(pasta, n, tam=1024):
    pasta.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    base = 20261226000000  # nome no FORMATO esperado: bloco-YYYYmmdd-HHMMSS
    for i in range(n):
        s = 20261226000000 + i
        nome = "bloco-%04d%02d%02d-%02d%02d%02d.mp4" % (2026, 12, 26, (i // 3600) % 24, (i // 60) % 60, i % 60)
        (pasta / nome).write_bytes(b"x" * tam)
    return time.time() - t0


t_cria = cria(tmp, N_RADAR)
t_cria2 = cria(tmp / "blocos" / "cam-37f", N_CAM2)
print("acervo criado: radar=%d  cam-37f=%d  em %.1f s (%.1f s)" % (N_RADAR, N_CAM2, t_cria, t_cria2))
print("pasta do radar: %s" % tmp)

(tmp / "ligada.txt").write_text("1", encoding="utf-8")
(tmp / "ligada-cam-37f.txt").write_text("1", encoding="utf-8")
import gravacao_continua as g  # noqa: E402

cont = {"blocos": 0, "resumo": 0}
_blocos = g.blocos
_resumo = g.resumo


def blocos_conta(nome=""):
    cont["blocos"] += 1
    return _blocos(nome)


def resumo_conta(nome=""):
    cont["resumo"] += 1
    return _resumo(nome)


g.blocos = blocos_conta
g.resumo = resumo_conta


def cronometra(rotulo, fn, rep=3):
    ts = []
    for _ in range(rep):
        c0 = dict(cont)
        t0 = time.perf_counter()
        r = fn()
        dt = time.perf_counter() - t0
        ts.append(dt)
        print("  %-28s %7.3f s   (blocos()+%d  resumo()+%d)" %
              (rotulo, dt, cont["blocos"] - c0["blocos"], cont["resumo"] - c0["resumo"]))
        ultimo = r
    return min(ts), ultimo


print("\n== por funcao (melhor de 3):")
t_b, bs = cronometra("blocos('radar')", lambda: g.blocos("radar"))
t_b2, bs2 = cronometra("blocos('cam-37f')", lambda: g.blocos("cam-37f"))
t_i, ind = cronometra("indice('radar')", lambda: g.indice("radar"))
t_r, res = cronometra("resumo('radar')", lambda: g.resumo("radar"))
t_r2, res2 = cronometra("resumo('cam-37f')", lambda: g.resumo("cam-37f"))
print("  (blocos('radar') devolveu %d itens · indice %d dias · resumo.blocos=%s)" %
      (len(bs), len(ind), res.get("blocos")))

# ---- o conjunto que o /api/bordo dispara: _processos_do_bordo (-> _gravacoes_do_bordo)
#      + _gravacao_do_bordo + _gravacoes_do_bordo, tudo na MESMA requisicao
print("\n== conjunto de UMA requisicao /api/bordo (caminho do codigo atual):")
c0 = dict(cont)
t0 = time.perf_counter()
_processos = None
try:
    import api as _api  # noqa: E402

    class Stub:
        def _no_ar_do_bordo(self):
            return []

        def _ler_json_do_bordo(self, *a, **k):
            return {}

        def _caminho_do_estado_do_agente(self, *a, **k):
            return tmp / "nao-existe.json"

    H = None
    for nome in dir(_api):
        o = getattr(_api, nome)
        if isinstance(o, type) and hasattr(o, "_resumo_do_bordo"):
            H = o
            break
    st = Stub()
    if H is None:
        raise RuntimeError("nao achei o handler com _resumo_do_bordo")
    a = H._processos_do_bordo(st)
    b = H._gravacao_do_bordo(st)
    c = H._gravacoes_do_bordo(st)
    dt = time.perf_counter() - t0
    print("  _processos_do_bordo()      %d processo(s)" % len(a))
    print("  _gravacao_do_bordo()       radar: gravando=%s" % b.get("gravando"))
    print("  _gravacoes_do_bordo()      %d camera(s)" % len(c))
    print("  TOTAL das tres (1 requisicao): %.3f s  ·  resumo() chamado %d x  ·  blocos() %d x"
          % (dt, cont["resumo"] - c0["resumo"], cont["blocos"] - c0["blocos"]))
except Exception as e:  # noqa: BLE001
    print("  (nao consegui importar ground/api.py: %s: %s)" % (type(e).__name__, e))
    print("  contagem pelo codigo: _gravacoes_do_bordo=%d resumo + _gravacao_do_bordo=1 + "
          "_gravacoes_do_bordo=%d = %d resumo por requisicao" % (2, 2, 5))

print("\nresumo por camera (o que a tela mostra hoje): cota_usada_pct=%s sobre %s bytes"
      % (res.get("cota_usada_pct"), res.get("bytes")))
print("acervo temporario: %s (apagar depois)" % tmp)
if os.environ.get("PROBE_LIMPAR") == "1":
    shutil.rmtree(tmp, ignore_errors=True)
    print("limpo.")
