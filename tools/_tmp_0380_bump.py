#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.37.0 -> 0.38.0: a nota de release, a lista de versoes publicadas, o `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

A NOTA e' escrita com UMA camada de escape (nova linha de verdade) — quem escapa para o arquivo e' o
`json.dumps`. E' o defeito que voltou DUAS vezes (0.34.0 e 0.36.0) e que a 0.36.0 passou a BARRAR
(`nota_esta_legivel` em `tools/publicar-releases.py`, rc 2 antes de falar com o GitHub).

    python tools/_tmp_0380_bump.py              # aplica
    python tools/_tmp_0380_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.37.0"
DEPOIS = "0.38.0"

# ------------------------------------------------------------------------------- a nota (dono, 30/11/2026)
NOTA = (
    "**No cliente, em Gravacoes: a reproducao emenda o bloco seguinte SEM parar para carregar.**\n\n"
    "Palavras do dono (30/11/2026): *\"quando passa para o outro bloco a imagem para pra carregar, o "
    "buffer tem que acontecer enquanto o bloco anterior esta' sendo transmitido\"*.\n\n"
    "**O problema (medido no codigo).** O player recriava o `<video>` a cada troca de bloco "
    "(`desenharTrecho()` chamava `limpar()` e montava um elemento NOVO) e so' pedia o trecho seguinte ao "
    "bordo no FIM do atual (o handler `ended`). O buffer do proximo comecava tarde e a troca destruia o "
    "player — a imagem parava \"para carregar\".\n\n"
    "**O que muda.** O player passa a ser **dois `<video>`** na mesma caixa: o que toca (a classe "
    "`na-tela`) e um **oculto** (o que pre-carrega). Enquanto o bloco atual toca, o **proximo e' baixado "
    "INTEIRO** (um blob) e fica pronto no oculto; quando o atual acaba, a emenda e' **troca de "
    "visibilidade** — o mesmo par de elementos, sem pedir `src` novo e sem recriar nada. O pedido do "
    "proximo bloco ao bordo tambem sai **cedo** (na abertura do atual), nao mais no fim.\n\n"
    "**Nao muda o bordo.** A gravacao continua em blocos de 60 s: a mudanca e' so' no player (terra).\n\n"
    "**Provas:** `tests/e2e-reproducao-continua-sem-travar.py` (novo: os dois `<video>`, o proximo ja' "
    "baixado inteiro no oculto enquanto o atual toca, e a emenda por visibilidade sem recriar elemento), "
    "`tests/e2e-play-do-trecho-e-seletor-sem-digitar.py` e `tests/e2e-tela-do-radar-hd-do-cliente.py` "
    "(passam a olhar o `<video>` ATIVO, `.video-trecho.na-tela`).\n\n"
    "**Fonte:** feature Reversa `005-reproducao-continua-sem-travar`."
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
