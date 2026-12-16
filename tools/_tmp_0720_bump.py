#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.71.0 -> 0.72.0: o BUG-20261216-PCAP — o bordo REABRE a placa de captura que dorme.

Medido no bordo (16/12/2026): o leitor do quadro preto (feature 023) morava so' no `__main__` do
`ground/enviar_para_vps.py` — script de BANCADA, que o PC de captura NAO sobe. O `blackdetect`
escreve o lateral `...quadro-preto` e ninguem le'; o `agente_de_ordens` so' reabria quando a path
sumia do mediamtx, e o preto mantem a path `ready` com bytes subindo.

    python tools/_tmp_0720_bump.py              # aplica
    python tools/_tmp_0720_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
if b"\r\n" in (RAIZ / "tools" / "publicar-releases.py").read_bytes():
    NL = "\r\n"  # o publicar-releases.py esta' em CRLF nesta maquina (medido 15/12/2026)
ANTES = "0.71.0"
DEPOIS = "0.72.0"

NOTA = """**O BUG-20261216-PCAP — a placa de captura que dorme e' REABERTA pelo agente do bordo.** Este pacote leva a correcao ao **PC de captura** (o `.exe`) e ao **lado terra** (os `.tar.gz` e o `.zip`).

**O defeito medido no bordo (16/12/2026).** A correcao da "tela preta" (feature 023) EXISTE, mas o leitor do quadro preto morava so' no `__main__` do `ground/enviar_para_vps.py` — o script de BANCADA, que o **PC de captura nunca sobe**. Medido: no bordo rodam `api.py`, `agente_de_ordens.py`, `gravacao_continua.py` (2x) e `repasse.py` (3x); **nenhum** `enviar_para_vps.py`. O `blackdetect` roda e escreve o lateral `...quadro-preto`, mas **ninguem le'**; o agente de ordens so' reabria quando a **path sumia** do `mediamtx` — e o quadro preto mantem a path `ready:true` com bytes subindo. Resultado: a placa dorme, a tela fica preta e o sistema nao reage. Codigo certo no processo errado e' codigo que nao existe.

**A correcao — o agente do bordo passa a LER o lateral e a reabrir (`ground/agente_de_ordens.py`).** Reusa o freio e a reconciliacao que ja' existem (`_deixo_reabrir` / `_reconciliar`, da 064): **nenhum** processo novo, **nenhum** estado novo em disco. As decisoes declaradas: **30 s CONTINUOS** de preto para reabrir (o 023 usava 2 s: curto demais para separar a placa dormindo de uma cena legitimamente escura); janela de **120 s** e so' o **INICIO** do preto reabre; `blackdetect` com **`pic_th=0.98`** (>=98% do quadro preto) e guarda do lateral **VELHO** (`mtime >= desde`): um `black_start` orfao de sessao anterior **NAO** reabre camera saudavel.

**O que a prova mede.** `tests/test-bug-pcap-a-placa-de-captura-dorme.py` — o teste nasce pelo **COMPORTAMENTO** (chama o `aplicar_flag` REAL, nao a assinatura) e cobre os 4 casos: preto continuo reabre; quadro normal nao reabre; **lateral de sessao anterior nao reabre** (o caso perigoso); cena escura longa nao reabre. Rodou VERMELHO antes do `CHG-001` e VERDE depois; o `e2e-a-camera-que-dorme-e-o-quadro-preto` tambem esta verde na suite curada (`tools/regressao-0130.py`).

**O aceite de campo.** Depois de instalar no bordo e provocar (ou esperar) o preto: a imagem volta em **ate' 60 s**; janela de observacao de **7 dias** sem tela preta presa e **zero** reaberturas por cena escura legitima.

**O que NAO muda.** Nada em `desktop/`, `entrada/` ou `portal/` (legado descontinuado — o conflito do `app.asar` do bordo ficou apenas DECLARADO no `bug.md`); o nome dos blocos e o acervo, o gravador, o painel do bordo e as telas do admin e do cliente. O sistema **NAO** usa LLM. O pacote anterior (**0.71.0**) continua publicado na lista de releases — e' o pacote de volta se algo aparecer em campo.

**Fonte:** bug `BUG-20261216-PCAP-a-placa-de-captura-dorme` (Reversa)."""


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
