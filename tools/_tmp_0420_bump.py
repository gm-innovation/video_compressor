#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.41.0 -> 0.42.0: a nota de release, a lista de versoes publicadas, o `desktop/package.json` e o
`VERSION` da raiz.

A NOTA e' escrita com UMA camada de escape (nova linha de verdade) — quem escapa para o arquivo e' o
`json.dumps`. E' o defeito que voltou DUAS vezes (0.34.0 e 0.36.0) e que a 0.36.0 passou a BARRAR
(`nota_esta_legivel` em `tools/publicar-releases.py`, rc 2 antes de falar com o GitHub).

    python tools/_tmp_0420_bump.py              # aplica
    python tools/_tmp_0420_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.41.0"
DEPOIS = "0.42.0"

# ------------------------------------------------------------------------------- a nota (dono, 01/12/2026)
NOTA = (
    "**No cliente, em Gravacoes: a tela INTEIRA passa a caber na janela — com o video tocando, o "
    "controle do player e a linha do tempo ficam a vista e a pagina NAO rola mais.**\n\n"
    "Palavras do dono (01/12/2026), com o player aberto: *\\\"precisa ajustar ao tamanho da tela, com o "
    "player tocando, nao tenho acesso ao controle, nem consigo ver a linha do tempo, o scroll nao "
    "funciona, mas o ideal e' que nem precisasse rolar a pagina\\\"*.\n\n"
    "**O problema (medido em producao).** Com o player aberto, o proprio player empurrava a tela para "
    "fora da janela: o documento ia a **1110 px** numa janela de **950** (160 px de transbordo) e a "
    "**1366x768** (a janela do notebook) o documento ia a **1011 px** — o topo da linha do tempo caia em "
    "**811 px**, ou seja **43 px ABAIXO da janela**, invisivel. O mesmo motivo fazia a tela parecer "
    "instavel: em 1600x950 a fita ainda aparecia (12 px), em 1366x768 nao aparecia de jeito nenhum. Nao "
    "era intermitencia de codigo — era o tamanho da janela somado a um teto fixo de **70 vh** no video.\n\n"
    "**O que muda.** A tela de Gravacoes vira uma coluna de altura fixa (= a janela): o **player cede a "
    "altura que sobra** (o teto de 70 vh sai; quem manda e' a caixa, com `object-fit:contain`, sem "
    "cortar a imagem), a **linha do tempo fica sempre inteira logo abaixo do player** e a tabela \\\"Suas "
    "gravacoes\\\" ganha **rolagem propria**. O <body> ganha `data-tela` para o CSS so' mexer nesta tela "
    "(a grade do Visualizar usa o mesmo palco).\n\n"
    "**Prova:** `tests/e2e-gravacoes-cabe-na-tela.py` (mede as duas janelas com o video TOCANDO: a "
    "pagina nao rola, a fita inteira dentro da janela, o controle do video a vista e o video dentro da "
    "caixa) — e a `tests/e2e-agulha-de-segundo-e-fita-abaixo-do-player.py`, que passa a cobrar a caixa no "
    "lugar do teto fixo.\n\n"
    "**Fonte:** feature Reversa `009-gravacoes-cabe-na-tela`."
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
    nota = json.loads('"' + json.dumps(NOTA, ensure_ascii=False)[1:-1] + '"')
    if "\n" not in nota:
        print("FALHA: a nota sairia SEM quebra real")
        raise SystemExit(1)
    _ok = sanidade()
    print(f"CONFERIDO: {DEPOIS} no lugar, nota com {len(nota.splitlines())} linhas" if _ok else "INCOMPLETO")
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
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("pr_", arq)
_m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_m)
if "\n" not in _m.NOTAS.get(DEPOIS, ""):
    print("ABORTA: a nota publicada nao tem quebra real")
    sys.exit(1)
print(f"OK ast.parse + json.loads + nota com {len(_m.NOTAS[DEPOIS].splitlines())} linhas")
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
