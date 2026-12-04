#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.54.0 -> 0.55.0: A AGULHA VOLTA AO INICIO NO `ate` MARCADO (feature 022 — o pedido do dono de
03/12/2026: *"quando a agulha chega ao final do trecho marcado, ela deveria retornar ao início do trecho,
mas ela passa alguns segundos e somente depois retorna"*).

Mesmo desenho de `_tmp_0540_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape (quem
escapa para o arquivo e' o `json.dumps`).

    python tools/_tmp_0550_bump.py              # aplica
    python tools/_tmp_0550_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.54.0"
DEPOIS = "0.55.0"

# ------------------------------------------------------------------------------- a nota (dono, 03/12/2026)
NOTA = """**Ao chegar no fim do trecho, a agulha volta AO INICIO na hora.** O dono, 03/12/2026, sobre a 0.54.0 no ar: *"quando a agulha chega ao final do trecho marcado, ela deveria retornar ao início do trecho, mas ela passa alguns segundos e somente depois retorna ao início do trecho"*. Era **um defeito real**, **medido** na tela antes de corrigir (sonda 031f, na VPS).

**1) O player ignorava o `ate` marcado.** O retorno ao começo do trecho (o ciclo D-1: no fim, volta a tocar do `de`) era disparado pelo `aoTerminarSlot`, que só roda quando o **BLOCO** termina — e o `ate` marcado na fita quase nunca cai na borda de um bloco de 60 s. Resultado: o player tocava **além do trecho**, até o fim do último bloco, e só então voltava. Medido na sonda 031f (VPS, `ate`=11:48:49 marcado dentro do bloco de 11:48): a agulha ia até **11:48:59,85** — **10,6 s** de vídeo depois do fim do trecho.

**2) A correção — parar no `ate`.** Uma função `pararNoAte()` (chamada pelo `agulhaDoVideo()`, que o `animarAgulha` roda a cada quadro) detecta, no **último bloco do trecho**, o instante em que a agulha alcança o `ate` marcado e faz o ciclo D-1 na hora — o `<video>` troca para o **primeiro bloco do trecho** e busca o `de`. Roda **antes** da bandeira da agulha do usuário (feature 021): o fim do trecho manda, mesmo com a agulha posicionada por um clique. Sem trecho marcado, nada muda (o `pararNoAte()` sai cedo).

**3) O que a prova mede.** `tests/e2e-o-fim-do-trecho-no-ate.py`, na tela real (API + Chromium, com um trecho REAL de bytes e o `ate` no **meio** do último bloco): (a) ao tocar o último bloco, a agulha **não passa** do `ate`; (b) ao alcançá-lo, **volta ao primeiro bloco** do trecho. Contra a 0.54.0: a agulha ia **10,0 s** além do `ate` e **não** voltava (**2 falhas**). Depois: **TUDO VERDE**. A regressão vai de 97 para **98 provas**.

**4) O que NAO muda.** O app de captura segue **congelado** (só o lado terra mudou); o bordo continua mandando **blocos de 60 s**; o ciclo D-1 no fim do trecho (feature 020), o player só no trecho, a agulha onde o dono clica (021), a agulha e o recorte da fita (019), a janela congelada do arrasto (015) e a banda/"ninguém acompanhando" do HD (018) seguem valendo.

**Fonte:** feature Reversa `022-a-agulha-volta-no-ate` (o plano `.hermes/plans/2026-12-03-a-agulha-volta-no-ate.md`; as sondas 031f/031g em `scratch/`)."""


def ler(p: pathlib.Path) -> str:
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
