#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.57.0 -> 0.58.0: A AGULHA QUE VOLTA AO INICIO DO TRECHO (feature 025 — o pedido do dono de 04/12/2026:
*"pra que 2 botoes para baixar o arquivo? ... deveria ser apenas um botao"* · *"eu selecionei um trecho, o
video esta' rodando, mas a agulha esta' parada"* · *"eu sai da tela ... e quando retornei, ainda estava
transmitindo ... ela deveria ter parado apos 1 minuto fora da pagina, como na pagina de visualizacao"*).

Mesmo desenho de `_tmp_0560_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape.

    python tools/_tmp_0580_bump.py              # aplica
    python tools/_tmp_0580_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.57.0"
DEPOIS = "0.58.0"

# ------------------------------------------------------------------------------- a nota (dono, 04/12/2026)
NOTA = """**A agulha volta AO INICIO do trecho quando ele finaliza (o ciclo).** O dono, 04/12/2026: *\"a agulha continua retornando fora do trecho selecionado quando o finaliza\"*.

**A causa medida (prova 025, vermelha antes do conserto).** O ciclo D-1 (feature 022) faz o `pararNoAte` -> `aoTerminarSlot` apontar o player de volta para o PRIMEIRO bloco do trecho. Quem busca o `de` dentro do bloco e' o `usarSlot()` -- mas SO' quando ELE poe o bloco no `<video>`, e com o guarda `v.currentTime < off - 0.5` (que existe para a PRIMEIRA entrada, o video abrindo em 0). No ciclo isso falha dos dois lados: (a) num trecho que cabe em UM BLOCO SO', o `desenharTrecho` ve o MESMO `arquivo` ja' carregado (`P.arq === t.arquivo`) e nem chama o `usarSlot`; (b) mesmo quando chama, o `<video>` ja' PASSOU do `de`, entao o guarda e' falso e o seek nao acontece. Resultado medido: `de`=904,70, o `<video>` parado no FIM do bloco (60 s) e a agulha em 904,87 -- FORA do trecho marcado, exatamente o que o dono via.

**O conserto.** No `aoTerminarSlot`, quando o proximo bloco e' o PRIMEIRO do trecho (a volta do ciclo), o player chama `voltarAoInicioDoTrecho()`: posiciona o `<video>` que esta' na tela no `off` do `de` e o poe tocando de novo (esperando o `loadedmetadata` quando o bloco acabou de carregar). O seek roda SO' na volta do ciclo -- um re-render do mesmo bloco NO MEIO do trecho continua sem arrastar o video de volta ao `de` (regra da feature 020, preservada).

**O que a prova mede.** `tests/e2e-a-agulha-no-inicio-do-trecho-ao-ciclar.py` sobe o **terra de verdade** (processo, banco e HD proprios) e um **Chromium de verdade** com blocos semeados, o `de` NO MEIO do bloco (o caso do dono) e mede, no instante do ciclo, a AGULHA (`S.cursor`) e o MINUTO DO VIDEO (`bloco.inicio + currentTime/60`): os dois tem de voltar ao `de` (tolerancia de 0,1 min) e a agulha nunca pode passar do `ate`. Dois casos: (A) o trecho dentro de UM bloco so', (B) cruzando DOIS blocos. **Vermelho** antes do conserto: em A a agulha parava em 904,87 (o `de` era 904,70) e o video ficava parado no fim do bloco; em B, idem. **Verde** com ele: A em 906,7018 e B em 909,6015, com o video tocando. A regressao vai de 100 para **101 provas**.

**O que NAO muda.** O app de captura a bordo segue **congelado** -- esta rodada e' toda do **lado terra e da tela** (nenhuma linha do bordo muda). Nada do pedido ao bordo, da banda ou da auditoria e' tocado.

**Fonte:** feature Reversa `025-a-agulha-no-inicio-do-trecho` (o plano `.hermes/plans/2026-12-04-agulha-fora-do-trecho.md`)."""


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
