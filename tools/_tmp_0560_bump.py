#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.55.0 -> 0.56.0: A CAMERA QUE "DORME" (feature 023 — o pedido do dono de 04/12/2026:
*"quando as cameras ficam muito tempo sem transmitir e eu as ligo na tela de transmissao, as telas ficam
pretas, eu desligo e ligo novamente a energia das cameras e as imagens retornam. haveria alguma forma de
corrigirmos isso com software?"*).

Mesmo desenho de `_tmp_0550_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape.

    python tools/_tmp_0560_bump.py              # aplica
    python tools/_tmp_0560_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.55.0"
DEPOIS = "0.56.0"

# ------------------------------------------------------------------------------- a nota (dono, 04/12/2026)
NOTA = """**A camera que "dorme" e volta sozinha (o quadro preto).** O dono, 04/12/2026: *"quando as cameras ficam muito tempo sem transmitir e eu as ligo na tela de transmissao, as telas ficam pretas, eu desligo e ligo novamente a energia das cameras e as imagens retornam. haveria alguma forma de corrigirmos isso com software?"*. **Sim** — e a correcao e' no bordo (o computador de captura).

**1) A causa, medida antes de corrigir.** Depois de muito tempo ociosa a camera passa a entregar um **quadro preto** — e o vigia do bordo so' olhava **BYTES**. So' que o preto **continua subindo bytes**: medido na bancada (sonda 032) o quadro preto gera **52.264 B a cada 5 s (~83 kbps) continuos**, contra 697.480 B do quadro normal. Como o vigia so' reabre quando os bytes **param** (`SEM_BYTES_S=30`), ele nunca via o preto — e a tela ficava preta ate' alguem **desligar e ligar a energia da camera** na mao.

**2) A correcao — olhar o CONTEUDO, nao so' os bytes.** O comando da camera ao vivo ganha `blackdetect` (o preto continuo >= 2 s) e `metadata=print`, que anota o inicio do preto num arquivo **lateral** (o caminho sai da propria linha de `ingestoes`, sem schema novo; vai **relativo** porque o `:` de `C:\\` quebraria o filtro). O vigia do remetente (`enviar_para_vps.py`) le' esse arquivo: com o quadro preto de pe', ele **derruba e reabre a camera sozinho** — o *"desliga e liga a energia"* feito em software. Um piscar de menos de 2 s **nao** reabre (o proprio `blackdetect` so' reporta a partir de 2 s).

**3) O que a prova mede.** `tests/e2e-a-camera-que-dorme-e-o-quadro-preto.py`: (a) o comando da camera ao vivo leva o `blackdetect` com o caminho **relativo**; (b) um quadro **normal** (testsrc2) **nao** conta como preto; (c) um quadro **preto** de verdade e' detectado pela mecanica ponta a ponta (`blackdetect` -> arquivo lateral -> `quadro_preto`). Sem o fix o codigo nem existe (a prova falha). A regressao vai de 98 para **99 provas**.

**4) O que NAO muda.** O app de captura a bordo segue **congelado** — esta correcao entra na **mesma ida presencial** (build novo + pen drive), como as demais do bordo; o lado terra segue pelo fluxo normal. O vigia de bytes do link (link caiu), o vigia do gravador do HD, o relê do gravador e o formato de bloco de 60 s seguem valendo.

**Fonte:** feature Reversa `023-a-camera-que-dorme` (o plano `.hermes/plans/2026-12-04-camera-dorme-e-tela-preta.md`; a sonda 032 em `scratch/`)."""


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
