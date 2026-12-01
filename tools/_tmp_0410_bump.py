#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.40.0 -> 0.41.0: a nota de release, a lista de versoes publicadas, o `desktop/package.json` e o
`VERSION` da raiz.

A NOTA e' escrita com UMA camada de escape (nova linha de verdade) — quem escapa para o arquivo e' o
`json.dumps`. E' o defeito que voltou DUAS vezes (0.34.0 e 0.36.0) e que a 0.36.0 passou a BARRAR
(`nota_esta_legivel` em `tools/publicar-releases.py`, rc 2 antes de falar com o GitHub).

    python tools/_tmp_0410_bump.py              # aplica
    python tools/_tmp_0410_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.40.0"
DEPOIS = "0.41.0"

# ------------------------------------------------------------------------------- a nota (dono, 01/12/2026)
NOTA = (
    "**No cliente, em Gravacoes: a linha do tempo desce para BAIXO do player e a agulha passa a andar "
    "de segundo a segundo.**\n\n"
    "Palavras do dono (01/12/2026), com o video tocando: *\"o video esta rodando e a agulha da linha do "
    "tempo continua parada\"* — e, em seguida: *\"na verdade esta se movendo sim, mas minuto a minuto, "
    "deve ser segundo a segundo\"*; *\"a linha do tempo deve ficar abaixo do player, o player deve ter um "
    "pouco mais de zoom para que a agulha se mova por segundos, nao por minutos\"*.\n\n"
    "**O problema (medido em producao).** Nao era o player: a agulha estava presa a **escala da fita**. "
    "Medido com sonda no Chrome real (sessao de cliente): a fita tem **1316 px** e a janela padrao era o "
    "**dia inteiro (1440 min)** — **1 px = 65,7 s**. O navegador pinta o marcador em pixel inteiro, entao "
    "a agulha so' podia mudar de lugar de **minuto em minuto**. Para 1 px valer ~1 s, a janela precisa "
    "ter ~22 min — nada de codigo resolveria isso com a fita no dia inteiro.\n\n"
    "**O que muda.** A fita passa a abrir em **20 min** (1 px ~ 0,9 s) e ganha os degraus 20m e 5m "
    "(24h/2h/1h/30m seguem); a regua ganha marca de minuto nos degraus finos; o relogio passa a "
    "**HH:MM:SS**; e, enquanto o video toca, a agulha e' movida por passo proprio (nao mais so' pelo "
    "`timeupdate`, que o navegador segura com o video fora de foco). No dia de hoje a fita termina no "
    "\"agora\" (nao abre metade vazia a' direita). A linha do tempo vai para **abaixo** do player e o "
    "player fica **maior** (teto de 60 vh para 70 vh).\n\n"
    "**Prova:** `tests/e2e-agulha-de-segundo-e-fita-abaixo-do-player.py` (mede a ordem no DOM, o zoom "
    "padrao, o teto do player e a agulha em px/s: **0,96 px/s** nesta versao contra **0,015 px/s** na "
    "0.40.0).\n\n"
    "**Fonte:** feature Reversa `008-linha-do-tempo-abaixo-do-player-e-agulha-por-segundo`."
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
