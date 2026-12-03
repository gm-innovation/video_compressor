#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.51.0 -> 0.52.0: A AGULHA E A SELECAO DA FITA (a feature 019 — o pedido do dono de 03/12/2026:
*"a selecao de localizacao da agulha nao esta' precisa, eu clico em uma posicao e a agulha fica ao lado, nao
onde eu cliquei, da mesma forma que a selecao do recorte do video, tentei varias vezes, o tamanho da tela fica
variando quando tento fazer a selecao, o que atrapalha"*).

Mesmo desenho de `_tmp_0510_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape
(quem escapa para o arquivo e' o `json.dumps`).

    python tools/_tmp_0520_bump.py              # aplica
    python tools/_tmp_0520_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.51.0"
DEPOIS = "0.52.0"

# ------------------------------------------------------------------------------- a nota (dono, 03/12/2026)
NOTA = """**A agulha e o recorte da fita caem ONDE o cliente clica.** O dono, 03/12/2026, sobre a 0.51.0 no ar: *"a selecao de localizacao da agulha nao esta' precisa, eu clico em uma posicao e a agulha fica ao lado, nao onde eu cliquei, da mesma forma que a selecao do recorte do video, tentei varias vezes, o tamanho da tela fica variando quando tento fazer a selecao, o que atrapalha"*. Eram **tres defeitos** na mesma fita, todos **medidos** na tela real antes de corrigir (sondas 022/023/024).

**1) A agulha arredondava para o minuto cheio.** O clique jogava o cursor no **minuto inteiro** (`Math.round`), mas a agulha do video sempre foi **fracionaria** (e' por isso que ela mostra `11:47:07`). Com o zoom padrao de 20 min num campo de 1084 px, **1 minuto = 54 px**: a agulha caia **22 px ao lado** do dedo — e ate **148 px** no zoom de 5 min. Agora o clique leva a agulha ao ponto **no segundo**.

**2) O recorte marcava as duas bordas no minuto.** As pontas da faixa tambem eram arredondadas, e o limiar de "arrastei de verdade" era de **1 minuto (54 px)** — um arrasto curto nao marcava nada e parecia *"nao funciona"*. Agora as bordas caem onde o dedo passou (no segundo) e o limiar e' de **4 px** de dedo.

**3) A fita pulava 475 px quando o trecho abria.** Medido: a fita estava no topo (154 px) e, no instante em que o trecho abria, ela **descia para 629 px** — o palco do player nascia por cima e empurrava. Por isso o arrasto seguinte caia **fora da trilha** e nao marcava nada: o *"tentei varias vezes"* do dono. Agora o palco do player **sempre** ocupa o lugar dele (vazio, ele instrui; com trecho, ele toca): a fita fica **na mesma posicao** e o gesto nunca erra o alvo.

**4) A prova (vermelha antes, verde depois).** `tests/e2e-a-agulha-e-a-selecao-da-fita.py`, com a tela real (API + Chromium), no zoom padrao (20 min) e no mais apertado (5 min), em 1366x768 e 1920x1080: a agulha a **<= 4 px** do clique, as duas bordas da faixa a **<= 4 px** de x1/x2 e o `top` da fita **sem mudar** (0,0 px) quando o trecho abre. Contra a 0.51.0: **18 falhas** (a agulha ate 148 px ao lado; a faixa ate 146 px; o arrasto com o trecho aberto nao marcava). Depois: **TUDO VERDE** — pior erro da agulha **0,8 px**, da faixa **0,6 px**, delta da fita **0,0 px**. A regressao vai de 94 para **95 provas**.

**5) O que NAO muda.** O app de captura segue **congelado** (so' o lado terra mudou); o bordo continua mandando **blocos de 60 s** (o que o cliente baixa e' o dos blocos que cobrem a marcacao); a agulha continua acompanhando o video (007); a janela congelada do arrasto (015) e a banda/"ninguem acompanhando" do HD (018) seguem valendo.

**Fonte:** feature Reversa `019-a-agulha-e-a-selecao-da-fita` (o plano `.hermes/plans/2026-12-03-a-agulha-e-a-selecao-da-fita.md`, 5 fases P0/P1; as sondas 022/023/024 em `scratch/`)."""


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
