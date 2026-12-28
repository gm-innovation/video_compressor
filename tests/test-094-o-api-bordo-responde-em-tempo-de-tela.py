"""074 F4 (prova) — o `/api/bordo` responde em tempo de tela mesmo com o acervo grande.

MEDIDO (Muse, 28/12/2026): `/api/bordo` estourou **90 s** na maquina real e **11,86 s** com um acervo
simulado, porque CADA requisicao varre a pasta de blocos varias vezes — 3 `resumo()` por requisicao e
4 `blocos()` por `resumo`. A lentidao ja' derrubou comando de verdade: as **09:47 o RADAR nao ligou**
porque "ligar a camera estourou timeout na API local" (o mesmo caminho desta rota).

A prova monta o acervo GRANDE DE VERDADE (24.012 fragmentos + 2.400 blocos, como medido na bancada) e
cronometra o caminho completo de UMA requisicao: `_processos_do_bordo` + `_gravacao_do_bordo` +
`_gravacoes_do_bordo`. Meta do dono: **menos de 2 s nesta maquina com o acervo atual**.

Tem de FALHAR antes do conserto (na base `HEAD` nao ha' cache: 12 varreduras por requisicao).
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sys
import tempfile
import time

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-f4-"))
CONFIG = LONGE / "config.json"
CONFIG.write_text(json.dumps({"disco": str(LONGE), "pasta": str(LONGE), "cota_gb": 0.05, "origem": "admin",
                              "cameras": ["radar", "cam-2"]}), encoding="utf-8")
os.environ["LECSOR_HD_DIR"] = str(LONGE)
os.environ["LECSOR_HD_CONFIG"] = str(CONFIG)
os.environ["LECSOR_GRAVACAO_CONTINUA"] = "0"

import gravacao_continua as g  # noqa: E402
import api as _api  # noqa: E402

PLANA = g.pasta_dos_blocos("radar")
CAM2 = g.pasta_dos_blocos("cam-2")
PLANA.mkdir(parents=True, exist_ok=True)
CAM2.mkdir(parents=True, exist_ok=True)

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def nome_do_bloco(i: int, ext: str) -> str:
    """Um nome de bloco UNICO e no formato do produto (`bloco-AAAAMMDD-HHMMSS.ext`) — o nome E' o relogio."""
    hh = (i // 3600) % 24
    mm = (i // 60) % 60
    ss = i % 60
    return f"bloco-20261226-{hh:02d}{mm:02d}{ss:02d}.{ext}"


print("montando o acervo grande (24.012 fragmentos + 2.400 blocos, como medido na bancada)...")
t0 = time.time()
for i in range(24012):                                     # os fragmentozinhos do incidente (< 100 KB)
    (PLANA / nome_do_bloco(i, "ts")).write_bytes(b"")
for i in range(2400):                                      # os blocos de verdade (100 KB, esparsos)
    alvo = PLANA if i % 2 else CAM2
    with open(alvo / nome_do_bloco(i, "mp4"), "wb") as f:
        f.truncate(100 * 1024)
print(f"  ...  acervo montado em {time.time() - t0:.1f}s "
      f"({len(list(PLANA.iterdir()))} na pasta plana + {len(list(CAM2.iterdir()))} na cam-2)")

chamadas = {"blocos": 0}
_blocos_real = g.blocos


def blocos_conta(nome=""):
    chamadas["blocos"] += 1
    return _blocos_real(nome)


g.blocos = blocos_conta


class Stub:
    def _no_ar_do_bordo(self):
        return []

    def _ler_json_do_bordo(self, *a, **k):
        return {}

    def _caminho_do_estado_do_agente(self, *a, **k):
        return LONGE / "nao-existe.json"


H = None
for nome in dir(_api):
    o = getattr(_api, nome)
    if isinstance(o, type) and hasattr(o, "_resumo_do_bordo"):
        H = o
        break
if H is None:
    print("FALHA nao achei o handler com _resumo_do_bordo")
    sys.exit(1)


def uma_requisicao():
    st = Stub()
    t = time.perf_counter()
    H._processos_do_bordo(st)
    H._gravacao_do_bordo(st)
    H._gravacoes_do_bordo(st)
    return time.perf_counter() - t


try:
    g.estatisticas_do_acervo()
    tem_cache = True
except AttributeError as e:
    tem_cache = False
    print(f"  ...  MEDIDO: o codigo NAO tem cache do acervo ({e})")

print("\n(1) a PRIMEIRA requisicao (paga a varredura) responde em tempo de tela")
antes = dict(chamadas)
t1 = uma_requisicao()
estat = g.estatisticas_do_acervo() if tem_cache else {"varreduras": "SEM CACHE"}
print(f"  ...  1a requisicao: {t1:.2f}s · blocos() chamado {chamadas['blocos'] - antes['blocos']}x · "
      f"varreduras da pasta: {estat['varreduras']}")
ok(t1 < 2.0, f"a requisicao respondeu em menos de 2 s (veio {t1:.2f}s — o dono pediu < 2 s com o acervo atual)")

print("\n(2) a SEGUNDA requisicao na mesma janela NAO varre a pasta de novo")
b2 = dict(chamadas)
t2 = uma_requisicao()
depois = g.estatisticas_do_acervo()["varreduras"] if tem_cache else "SEM CACHE"
print(f"  ...  2a requisicao: {t2:.2f}s · blocos() {chamadas['blocos'] - b2['blocos']}x · varreduras: {depois}")
if tem_cache:
    ok(depois == estat["varreduras"], f"a 2a requisicao leu do cache, sem varrer de novo ({depois} varreduras)")
    ok(t2 <= t1, f"a 2a foi mais rapida que a 1a ({t2:.2f}s <= {t1:.2f}s)")
else:
    falhas.append("o codigo nao tem cache do acervo (a 2a requisicao varre a pasta inteira de novo)")
ok(t2 < 2.0, f"a 2a requisicao respondeu em menos de 2 s (veio {t2:.2f}s)")

print("\n(3) a conta e' a MESMA com cache e sem cache (o cache nao inventa numero)")
tot = g.total_gravado()
direto = 0
for nome in ("radar", "cam-2"):
    direto += sum(int(b.get("bytes") or 0) for b in g.blocos(nome))
print(f"  ...  total_gravado() -> {tot.get('bytes')} bytes / {tot.get('blocos')} blocos "
      f"(2 cameras, {tot.get('n_cameras')} na conta)")
ok(tot.get("blocos") == 24012 + 2400, f"o total conta TODOS os blocos (veio {tot.get('blocos')}, esperado {24012 + 2400})")
ok(tot.get("bytes") == direto, f"a conta bate com a soma direta das pastas ({tot.get('bytes')} vs {direto})")
ok(tot.get("cota_pct") is not None and tot.get("excedeu") is True,
   f"o percentual e a marca de cota estourada sao do TOTAL (cota_pct={tot.get('cota_pct')}, excedeu={tot.get('excedeu')})")

print("\n(4) o anel invalida o cache (apagar bloco nao pode deixar numero velho na tela)")
if tem_cache:
    g.blocos("radar")
    antes_b = g.total_gravado()["blocos"]
    apagados = g.manter_anel(quantos=50)   # cota de prova = 0,05 GB (o acervo tem ~234 MB) -> o anel apaga
    depois_b = g.total_gravado()["blocos"]
    print(f"  ...  o anel apagou {len(apagados)} bloco(s) · blocos {antes_b} -> {depois_b}")
    ok(len(apagados) > 0, f"o anel apagou blocos de verdade (veio {len(apagados)})")
    ok(depois_b < antes_b, f"o total caiu depois do anel ({antes_b} -> {depois_b}) — o cache foi invalidado")
else:
    falhas.append("sem cache: nao ha' o que invalidar (o anel ja' varre a pasta a cada chamada)")

shutil.rmtree(LONGE, ignore_errors=True)
print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — o caminho de UMA requisicao /api/bordo responde em menos de 2 s com o "
      "acervo grande, a varredura da pasta e' UMA por janela (nao 12), e o anel invalida o cache")
