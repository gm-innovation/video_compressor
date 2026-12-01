#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PROBE 0203 — O GRAVADOR ADMITE MAIS DE UMA CAMERA? (feature 010, F4 — a prova vermelha).

O plano aprovado da 010, F4 item 1: *"O gravador vira N instancias (uma por dispositivo), cada uma com
o seu acervo, o seu indice e a sua fita"*. Item 2: *"Quais cameras gravam e o teto sao sempre do admin
(D-03)"* — o produto nao fixa 2, 4 ou 8 cameras.

Antes de mexer, MEDE-SE: das pecas que o gravador usa para se identificar, quais JA' sao por camera e
quais sao UNICAS (e portanto colidem quando a segunda camera liga). Roda o codigo DE VERDADE — nada e'
reimplementado aqui.

    python probe0203-cameras.py
"""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

AQUI = pathlib.Path(__file__).resolve()
RAIZ = AQUI.parents[2] / "lecsor-pipeline-video"
if not (RAIZ / "ground").is_dir():
    RAIZ = pathlib.Path(r"C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video")
GROUND = RAIZ / "ground"

tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-0203-"))
hd = tmp / "hd"
hd.mkdir(parents=True, exist_ok=True)
os.environ["LECSOR_HD_DIR"] = str(hd)
os.environ.pop("LECSOR_HD_CAMERA", None)
sys.path.insert(0, str(GROUND))

import gravacao_continua as g          # noqa: E402
import acervo_continuo as ac            # noqa: E402

g._modulo_da_api = lambda: None          # sem banco: a lei da bancada (o env) manda
g.CONFIG_DO_HD = tmp / "config.json"
g.RAIZ = tmp


def retrato(camera: str) -> dict:
    """Tudo o que o gravador usa para NAO se misturar com outro: mostrado por camera."""
    os.environ["LECSOR_HD_CAMERA"] = camera
    acervo = g.diretorio()
    return {
        "camera()": g.camera(),
        "pid": g._arquivo_do_pid(),
        "desejo": g._arquivo_do_desejo(),
        # `pasta_dos_blocos` e' a funcao da F4; antes dela o produto escrevia direto em `diretorio()` —
        # e' essa a colisao medida (o mesmo nome de bloco para duas cameras).
        "blocos_em": g.pasta_dos_blocos() if hasattr(g, "pasta_dos_blocos") else g.diretorio(),
        "acervo_em": ac.pasta(acervo, g.camera()),
        "fluxo_do_rele": g.fluxo_do_relay(),
        "rotulo": g.rotulo(),
    }


a = retrato("radar")
b = retrato("flir")

print("=" * 78)
print("PROBE 0203 — o que e' POR CAMERA e o que e' UNICO (medido no codigo do produto)")
print("=" * 78)
unico_ruins = []
for k in a:
    igual = a[k] == b[k]
    marca = "UNICO  (COLIDE)" if igual else "por camera  OK"
    if igual and k not in ("camera()", "blocos_em"):
        unico_ruins.append(k)
    if igual and k == "blocos_em":
        unico_ruins.append(k)
    print(f"  {k:14s} {marca:16s} radar={str(a[k])[-46:]!r}")
    if not igual:
        print(f"  {'':14s} {'':16s} flir ={str(b[k])[-46:]!r}")

print()
print("RESUMO:")
print(f"  por camera : {[k for k in a if a[k] != b[k]]}")
print(f"  UNICOS     : {[k for k in a if a[k] == b[k] and k != 'camera()']}")

VERDE = not unico_ruins
print()
print(("VERDE  — a segunda camera convive com a primeira: cada uma tem o seu estado."
       if VERDE else
       "VERMELHO — a segunda camera NAO convive: ela reusa o MESMO estado da primeira "
       f"({', '.join(unico_ruins)}). Ligar a flir desliga/mata o radar, e o bloco das duas nasce com o\n"
       "           mesmo nome no MESMO diretorio (uma escrita sobrescreve a outra)."))
print()
print(f"EVIDENCIA (arquivos reais da bancada): {a['pid']} == {b['pid']} -> {a['pid'] == b['pid']}")
print(f"                                       {a['desejo']} == {b['desejo']} -> {a['desejo'] == b['desejo']}")
print(f"  o acervo JA' e' por camera (bom):    {a['acervo_em'].name!r} != {b['acervo_em'].name!r} -> "
      f"{a['acervo_em'] != b['acervo_em']}")
raise SystemExit(0 if VERDE else 1)
