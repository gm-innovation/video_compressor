"""074 F1 (prova) — a COTA e' do TOTAL da pasta escolhida, somando TODAS as cameras.

Medido na maquina real (Muse por SSH, 28/12/2026): com a cota de 50 GB o produto gravou **95,82 GB** —
45,3 GB na pasta plana do radar + 50,54 GB em `blocos/cam-...37f` — porque a cota era cobrada POR CAMERA
(`gravacao_continua.manter_anel`, `sum(b["bytes"] for b in blocos())` = a camera corrente, e
`resumo()`/`cota_usada_pct` idem). O disco C ficou a 99,6% com a tela dizendo "45,4 GB de 50 GB".

Esta prova reproduz o defeito NA BANCADA, com duas cameras e uma cota que o TOTAL estoura mas nenhuma
camera sozinha estoura:

  (1) o TOTAL gravado somando as duas cameras e' medido, com o percentual da cota sobre o TOTAL;
  (2) `manter_anel()` leva o TOTAL para dentro da cota — apagando o bloco mais antigo de QUALQUER camera
      (antes: nao apagava nada, porque a camera do radar estava "dentro da cota");
  (3) apaga VARIOS no mesmo passo (nao um bloco por chamada — a escrita e' mais rapida que isso);
  (4) o alerta de disco existe por FAIXAS (90% aviso / 97% critico) e NOMEIA o que ocupa;
  (5) o painel do bordo mostra o TOTAL contra a cota, com o alerta marcado.

Tem de FALHAR antes do conserto e passar depois (o A/B vermelho roda numa copia da base `HEAD`).
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sys
import tempfile
import types

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-cota-"))
CONFIG = LONGE / "config.json"
COTA_GB = 0.2                      # 214.748.364 bytes
MB = 1024 * 1024
falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


CONFIG.write_text(json.dumps({"disco": str(LONGE), "pasta": str(LONGE), "cota_gb": COTA_GB,
                              "origem": "admin", "cameras": ["radar", "cam-2"]}), encoding="utf-8")
os.environ["LECSOR_HD_DIR"] = str(LONGE)
os.environ["LECSOR_HD_CONFIG"] = str(CONFIG)
os.environ["LECSOR_GRAVACAO_CONTINUA"] = "0"      # bloco a bloco (acervo continuo desligado)

import gravacao_continua as g  # noqa: E402


def bloco(pasta: pathlib.Path, dia: str, hhmmss: str, tamanho: int) -> pathlib.Path:
    """Cria um bloco com o tamanho pedido SEM escrever os bytes (arquivo esparso)."""
    pasta.mkdir(parents=True, exist_ok=True)
    p = pasta / f"bloco-{dia}-{hhmmss}.mp4"
    with open(p, "wb") as f:
        f.truncate(tamanho)
    return p


def total_em_disco() -> int:
    soma = 0
    for raiz, _, arquivos in os.walk(LONGE):
        for a in arquivos:
            if a.startswith("bloco-"):
                soma += (pathlib.Path(raiz) / a).stat().st_size
    return soma


pasta_radar = g.pasta_dos_blocos("radar")
pasta_cam2 = g.pasta_dos_blocos("cam-2")
print(f"pasta do radar: {pasta_radar}")
print(f"pasta da cam-2: {pasta_cam2}")
# o radar e' o MAIS ANTIGO (sai primeiro) e a cam-2 vem depois — o anel tem de atravessar as cameras
for i, h in enumerate(("080000", "080100", "080200")):
    bloco(pasta_radar, "20261226", h, 100 * MB)
for i, h in enumerate(("080300", "080400", "080500")):
    bloco(pasta_cam2, "20261226", h, 100 * MB)
print(f"acervo de prova: 2 cameras x 3 blocos de 100 MB = {total_em_disco() / MB:.0f} MB; "
      f"cota = {COTA_GB} GB ({int(COTA_GB * 1024 ** 3) / MB:.0f} MB)\n")

print("(1) o TOTAL e' a soma das cameras, com o percentual da cota sobre o total")
try:
    tot = g.total_gravado()
except AttributeError as e:
    print(f"  ...  MEDIDO: o codigo NAO tem `total_gravado` ({e})")
    tot = {}
    falhas.append("o codigo nao mede o TOTAL gravado (sumindo com a regua da cota)")
print(f"  ...  total_gravado() -> bytes={tot.get('bytes')} blocos={tot.get('blocos')} "
      f"cota_pct={tot.get('cota_pct')} excedeu={tot.get('excedeu')} cameras={list((tot.get('cameras') or {}).keys())}")
ok(tot.get("bytes") == 600 * MB, f"o total soma as DUAS cameras (veio {tot.get('bytes')}, esperado {600 * MB})")
ok(len(tot.get("cameras") or {}) == 2, f"as duas cameras entram na conta (veio {list((tot.get('cameras') or {}).keys())})")
ok(tot.get("excedeu") is True, "o total ACIMA da cota e' declarado (excedeu=True)")
esperado_pct = round(100.0 * 600 * MB / int(COTA_GB * 1024 ** 3), 1)
ok(tot.get("cota_pct") == esperado_pct,
   f"o percentual e' sobre o TOTAL (veio {tot.get('cota_pct')}, esperado {esperado_pct})")

print("\n(2)+(3) o anel leva o TOTAL para dentro da cota, apagando de QUALQUER camera, em varios no passo")
print(f"  ...  antes: {total_em_disco() / MB:.0f} MB no disco (cada camera sozinha: 300 MB <= cota)")
saiu = g.manter_anel()
depois = total_em_disco()
print(f"  ...  manter_anel() apagou {len(saiu)} bloco(s): {', '.join(saiu)}")
print(f"  ...  depois: {depois / MB:.0f} MB no disco")
ok(len(saiu) > 0, "o anel apagou (antes nao apagava NADA, porque cada camera cabia na cota)")
ok(depois <= int(COTA_GB * 1024 ** 3),
   f"o TOTAL ficou dentro da cota ({depois} <= {int(COTA_GB * 1024 ** 3)})")
ok(len(saiu) >= 2, f"apagou MAIS DE UM no mesmo passo (veio {len(saiu)} — 'apagar um por chamada nao basta')")
sobrou_radar = len(list(pasta_radar.glob("bloco-*.mp4")))
sobrou_cam2 = len(list(pasta_cam2.glob("bloco-*.mp4")))
print(f"  ...  sobrou: radar={sobrou_radar} cam-2={sobrou_cam2}")
ok(sobrou_cam2 < 3, f"o anel atravessou as cameras: apagou tambem da cam-2 (sobraram {sobrou_cam2} de 3)")

print("\n(4) o alerta de disco por FAIXAS, nomeando o que ocupa")
real = g.shutil.disk_usage
try:
    TOTAL_FAKE = 1000 * 10 ** 9

    def fake(p, *, pct):
        usado = int(TOTAL_FAKE * pct / 100.0)
        return types.SimpleNamespace(total=TOTAL_FAKE, used=usado, free=TOTAL_FAKE - usado)
    for pct, esperado in ((50.0, "ok"), (91.0, "aviso"), (98.0, "critico")):
        g.shutil.disk_usage = lambda p, pct=pct: fake(p, pct=pct)
        try:
            a = g.alerta_de_disco()
        except AttributeError as e:
            print(f"  ...  MEDIDO: o codigo NAO tem `alerta_de_disco` ({e})")
            falhas.append("o codigo nao tem alerta de disco por faixas")
            break
        print(f"  ...  {pct}% -> nivel={a.get('nivel')!r} texto={str(a.get('texto'))[:90]!r}")
        ok(a.get("nivel") == esperado, f"disco em {pct}% da' {esperado!r} (veio {a.get('nivel')!r})")
        ok(bool(a.get("texto")) and ("GB" in str(a.get("texto"))),
           f"o alerta NOMEIA o que ocupa ({str(a.get('texto'))[:60]!r})")
        ok(a.get("fora_da_gravacao_gb") is not None, "o alerta separa o que e' de fora da gravacao")
finally:
    g.shutil.disk_usage = real

print("\n(5) o painel do bordo mostra o TOTAL contra a cota e marca o alerta")
front = (RAIZ / "bordo" / "index.html").read_text(encoding="utf-8")
ok("gravacao_total" in front, "o front le o TOTAL (`gravacao_total`)")
ok("cota " in front and "ACIMA da cota" in front, "o front mostra total x cota (e o ACIMA da cota)")
ok("data-alerta-disco" in front, "o front marca o alerta de disco (data-alerta-disco)")
api = (RAIZ / "ground" / "api.py").read_text(encoding="utf-8")
ok("gravacao_total" in api and "cota_detalhe" in api,
   "o `/api/bordo` leva o total e marca a cota por camera como DETALHE")

shutil.rmtree(LONGE, ignore_errors=True)
print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — a cota e' do TOTAL da pasta escolhida (soma de todas as cameras), o anel "
      "apaga de qualquer camera e em varios no mesmo passo, o alerta de disco existe por faixas e o painel "
      "mostra total x cota")
