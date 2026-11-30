#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.28.0 -> 0.28.1: nota de release, lista de versoes publicadas, `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

    python tools/_tmp_0281_bump.py              # aplica
    python tools/_tmp_0281_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.28.0"
DEPOIS = "0.28.1"

# ------------------------------------------------------------------------------- a nota (dono, 27/11/2026)
NOTA = (
    "**O MESMO disco aparecia duas vezes na lista do admin quando a pasta de gravacao ainda nao existia — "
    "achado na prova do deploy da 0.28.0, na VPS.**\n\n"
    "Medido (27/11/2026), no retrato que a VPS publica logo depois de subir a 0.28.0:\n\n"
    "```\n"
    "[{'nome': 'hd do radar', 'caminho': '/', 'livre_gb': 49.8, 'total_gb': 102.9, 'usado_pct': 51.6, "
    "'cota_gb': None},\n"
    " {'nome': 'aplicativo',  'caminho': '/', 'livre_gb': 49.8, 'total_gb': 102.9, 'usado_pct': 51.6, "
    "'cota_gb': None}]\n"
    "```\n\n"
    "Os dois apontam para o MESMO volume: a pasta de gravacao (`ground/hd`) nasce quando o produto grava o "
    "primeiro bloco, e **no Linux o `os.stat` de um caminho que ainda nao existe estoura** — a comparacao de "
    "volume devolvia \\\"volumes diferentes\\\" e o mesmo disco saia duas vezes, oferecendo ao admin dois discos "
    "iguais para escolher (e o cartao do bordo escolhia entre linhas do mesmo volume). A comparacao passou a "
    "ser entre **volumes que existem** (`_caminho_para_medir`), o mesmo caminho que ja' mede o disco.\n\n"
    "Provado: `_discos()` na VPS antes/depois (duas linhas do mesmo `/` na 0.28.0, **uma** linha na 0.28.1) e "
    "a secao 11 de `tests/test-escolha-do-disco-e-cota-do-hd.py` (pasta de gravacao que ainda nao nasceu nao "
    "inventa um segundo disco), mais `tools/regressao-0130.py` e "
    "`python -m unittest discover -s tests -p \\\"test_*.py\\\"`."
)


def ler(p: pathlib.Path) -> str:
    """Le' SEM traduzir fim de linha (CRLF tem de sobreviver)."""
    with open(p, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def escrever(p: pathlib.Path, texto: str) -> None:
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(texto)


def sanidade() -> bool:
    ok = True
    s = ler(RAIZ / "tools" / "publicar-releases.py")
    if f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"' not in s:
        print(f"FALTA: VERSOES_PUBLICADAS com {DEPOIS}")
        ok = False
    if f'"{DEPOIS}": "' not in s:
        print(f"FALTA: a nota {DEPOIS} em publicar-releases.py")
        ok = False
    if f'"version": "{DEPOIS}"' not in ler(RAIZ / "desktop" / "package.json"):
        print(f"FALTA: desktop/package.json em {DEPOIS}")
        ok = False
    if (RAIZ / "VERSION").read_text(encoding="utf-8").strip() != DEPOIS:
        print(f"FALTA: VERSION com {DEPOIS}")
        ok = False
    return ok


if "--verificar" in sys.argv:
    _ok = sanidade()
    print(f"CONFERIDO: {DEPOIS} no lugar" if _ok else "INCOMPLETO")
    raise SystemExit(0 if _ok else 1)

arq = RAIZ / "tools" / "publicar-releases.py"
src = ler(arq)
orig = src
escapada = json.dumps(NOTA, ensure_ascii=False)[1:-1]

anc = "NOTAS = {" + NL
if src.count(anc) != 1:
    print(f"ABORTA: ancora `NOTAS = {{` esperava 1, achei {src.count(anc)}")
    sys.exit(2)
if f'"{DEPOIS}": ' in src:
    print(f"ja' estava: a nota {DEPOIS}")
else:
    src = src.replace(anc, anc + f'    "{DEPOIS}": "{escapada}",{NL}', 1)

anc2 = f'VERSOES_PUBLICADAS = ("{ANTES}"'
if f'VERSOES_PUBLICADAS = ("{DEPOIS}"' in src:
    print(f"ja' estava: VERSOES_PUBLICADAS com {DEPOIS}")
elif src.count(anc2) == 1:
    src = src.replace(anc2, f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"', 1)
else:
    print(f"ABORTA: ancora VERSOES_PUBLICADAS esperava 1, achei {src.count(anc2)}")
    sys.exit(2)

if src != orig:
    escrever(arq, src)
    print(f"OK publicar-releases.py: nota {DEPOIS} + VERSOES_PUBLICADAS")
else:
    print("OK publicar-releases.py: ja' estava")

pkg = RAIZ / "desktop" / "package.json"
txt = pkg.read_text(encoding="utf-8")
if f'"version": "{DEPOIS}"' in txt:
    print(f"OK desktop/package.json: ja' estava {DEPOIS}")
else:
    alvo_ver = f'"version": "{ANTES}"'
    if txt.count(alvo_ver) != 1:
        print(f"ABORTA: version {ANTES} esperava 1, achei {txt.count(alvo_ver)}")
        sys.exit(2)
    escrever(pkg, txt.replace(alvo_ver, f'"version": "{DEPOIS}"', 1))
    print(f"OK desktop/package.json: {DEPOIS}")

ver = RAIZ / "VERSION"
if ver.exists() and ver.read_text(encoding="utf-8").strip() == DEPOIS:
    print(f"OK VERSION: ja' estava {DEPOIS}")
else:
    escrever(ver, DEPOIS + "\n")
    print(f"OK VERSION: {DEPOIS}")

import ast  # noqa: E402

ast.parse(arq.read_text(encoding="utf-8"))
json.loads(pkg.read_text(encoding="utf-8"))
print("OK ast.parse + json.loads")
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
