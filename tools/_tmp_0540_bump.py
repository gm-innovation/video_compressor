#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.53.0 -> 0.54.0: A AGULHA FICA ONDE O DONO CLICA (feature 021 — o pedido do dono de 03/12/2026:
*"clico em varios lugares da fita a agulha nunca fica no lugar onde eu clico"*).

Mesmo desenho de `_tmp_0530_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape (quem
escapa para o arquivo e' o `json.dumps`).

    python tools/_tmp_0540_bump.py              # aplica
    python tools/_tmp_0540_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.53.0"
DEPOIS = "0.54.0"

# ------------------------------------------------------------------------------- a nota (dono, 03/12/2026)
NOTA = """**A agulha fica ONDE o dono clica.** O dono, 03/12/2026, sobre a 0.53.0 no ar: *"além de a agulha não ficar dentro da área selecionada e clico em vários lugares da fita a agulha nunca fica no lugar onde eu clico"*. Era **um defeito real**, **medido** na tela antes de corrigir (sondas 030b e 030c, na VPS).

**1) O clique "durava um quadro".** Um clique na fita quase sempre cai num bloco que **ainda nao tem bytes**; o app esta' certo em **nao** trocar o player para esse bloco (a imagem nao abriria) — mas o `agulhaDoVideo()`, chamado **a cada quadro** enquanto o `<video>` que esta' tocando nao esta' pausado, reescrevia `S.cursor` com o minuto do **bloco do video**, entao a agulha voltava para onde o video estava **no quadro seguinte** e o dono nunca via a agulha onde clicou. Medido na sonda 030b (zoom de 20 m): cliques em 1033/1036/1039 minutos deixavam a agulha **parada em 1030** (o bloco do video) — erro de ate' **-488 px**.

**2) A correcao — a agulha e' do usuario ate' o video trocar de bloco.** Um `pointerdown` na fita marca `S.agulhaDoUsuario`; o `agulhaDoVideo()` deixa o cursor quieto enquanto a bandeira estiver de pe'; o `usarSlot()` **baixa a bandeira** quando o `<video>` troca de verdade o bloco (o dono clicou num bloco com bytes, ou o `aoTerminarSlot` do ciclo avancou). Assim a agulha fica onde o dono apontou **e** volta a acompanhar o filme (o pedido da 007) assim que o video muda de bloco.

**3) A agulha dentro do trecho.** O mesmo defeito explicava a outra queixa: depois de marcar um trecho, o video podia estar segurando outro bloco e puxava a agulha para **fora** da marcacao. Com a bandeira, o cursor fica no **comeco do trecho** ate' o video abrir o bloco do trecho.

**4) A prova (vermelha antes, verde depois).** `tests/e2e-a-agulha-onde-eu-clico.py`, na tela real (API + Chromium, com um trecho REAL de bytes para o video tocar), mede: (a) depois de o `<video>` tocar o bloco A, um **clique** num bloco B (longe, **sem** bytes) poe a agulha em **B** e ela **fica**; (b) depois do **arraste**, a agulha fica **dentro** do trecho. Contra a 0.53.0: **2 falhas** (cursor **1032,04** num clique de **1043,00**). Depois: **TUDO VERDE**. A regressao vai de 96 para **97 provas**.

**5) O que NAO muda.** O app de captura segue **congelado** (so' o lado terra mudou); o bordo continua mandando **blocos de 60 s**; o marcador do "agora" no relogio e o player so' no trecho (feature 020), a agulha e o recorte da fita (019), a janela congelada do arrasto (015) e a banda/"ninguem acompanhando" do HD (018) seguem valendo.

**Fonte:** feature Reversa `021-a-agulha-onde-eu-clico` (o plano `.hermes/plans/2026-12-03-a-agulha-onde-eu-clico.md`; as sondas 030b/030c em `scratch/`)."""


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
