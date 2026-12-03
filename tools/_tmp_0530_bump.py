#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.52.0 -> 0.53.0: A AGULHA NO TRECHO E O MARCADOR DO "AGORA" (a feature 020 — o pedido do dono de
03/12/2026: *"quando eu seleciono um trecho, a agulha precisa ir para esse trecho e ficar mostrando só esse
trecho no player"* e *"como o marcador amarelo mostra o momento atual se não está em sincronia com o horário
do computador e está 1 minuto antes do final da gravação?"*).

Mesmo desenho de `_tmp_0520_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape
(quem escapa para o arquivo e' o `json.dumps`).

    python tools/_tmp_0530_bump.py              # aplica
    python tools/_tmp_0530_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.52.0"
DEPOIS = "0.53.0"

# ------------------------------------------------------------------------------- a nota (dono, 03/12/2026)
NOTA = """**A agulha vai para o trecho, o player fica SO' no trecho e o marcador do "agora" anda no relogio.** O dono, 03/12/2026, sobre a 0.52.0 no ar: *"quando eu seleciono um trecho, a agulha precisa ir para esse trecho e ficar mostrando só esse trecho no player"* e *"como o marcador amarelo mostra o momento atual se não está em sincronia com o horário do computador e está 1 minuto antes do final da gravação?"*. Eram **tres defeitos**, todos **medidos** na tela real antes de corrigir (sonda 025).

**1) O marcador do "agora" CONGELAVA e nascia 1 minuto atras.** A sonda 025 mediu, na tela real: o `#ldd-agora` ficou em **814,01** enquanto o relogio andou **0,70 min** em 45 s — o marcador andou **0,00 min** e a defasagem contra o relogio cresceu de **0,42** para **1,17 min**. A causa: o "agora" era `getHours()*60 + getMinutes()` (o **minuto cheio, sem os segundos**) e so' era lido dentro do `desenharLinhaDoDia()`, que roda quando a **tela e' redesenhada**. Como o acervo termina no bloco do minuto corrente, ele aparecia *"1 minuto antes do final da gravacao"*. Agora o "agora" carrega a fracao (`minutosDoAgora()`) e um **tique de 1 s** move so' o marcador (sem redesenhar a fita, sem pedir nada ao bordo): medido, o marcador anda e a defasagem fica **<= 0,8 s**.

**2) O player VAZAVA do trecho marcado.** O `aoTerminarSlot()` (app.js) terminava um bloco e ia para o **proximo do catalogo** (`proximoBlocoDe`), **sem consultar a selecao** — o video seguia para os blocos seguintes ao trecho. Agora existe o **teto do trecho** (`limitesDoTrecho`): o proximo bloco e' o proximo **do trecho** e, no ultimo, o player **volta ao primeiro** — D-1 (dono, 03/12/2026: *"repete o trecho"*). Sem marcacao, o comportamento de sempre (tocar o acervo em sequencia) nao muda.

**3) A agulha vai para o trecho.** O arraste agora leva a agulha ao **comeco do trecho** (`S.cursor = S.selecao.de`) e **abre o player no bloco que cobre o `de`** — antes o arraste marcava o trecho mas o player ficava no bloco anterior. O bloco do "primeiro do trecho" usa o **mesmo criterio** dos blocos que o terra pede ao bordo (`floor(de)` a `ceil(ate)-1`, o da feature 019), e nao mais uma tolerancia larga que elegia **um bloco a mais** (o `de` exato de 13:46 puxava o bloco das 13:45 — o defeito que a propria prova da 020 pegou).

**4) A prova (vermelha antes, verde depois).** `tests/e2e-a-agulha-no-trecho-e-o-marcador-do-agora.py`, na tela real (API + Chromium, blocos semeados **em volta do agora**), mede: (a) o marcador **andando** (>= 0,05 min em 10 s, defasagem <= 5 s); (b) a agulha no **comeco do trecho** depois do arraste; (c) o player **dentro do trecho ate' o ultimo** e, no `ended` do ultimo, **voltando ao primeiro** (o caminho real do `aoTerminarSlot`). Contra a 0.52.0: **3 falhas** (o marcador parado em 0,00 min; o `S.tocando` nulo; o ciclo do trecho imediatamente nao mensuravel). Depois: **TUDO VERDE**. A regressao vai de 95 para **96 provas**.

**5) O que NAO muda.** O app de captura segue **congelado** (so' o lado terra mudou); o bordo continua mandando **blocos de 60 s**; a agulha e o recorte da fita da 0.52.0 (feature 019), a agulha que acompanha o video (007), a janela congelada do arrasto (015) e a banda/"ninguem acompanhando" do HD (018) seguem valendo.

**Fonte:** feature Reversa `020-a-agulha-no-trecho-e-o-marcador-do-agora` (o plano `.hermes/plans/2026-12-03-a-agulha-no-trecho-e-o-marcador-do-agora.md`, 5 fases P0; a sonda 025 em `scratch/`)."""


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
print("NOTA[:160] =", repr(_m.NOTAS[DEPOIS][:160]))
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
