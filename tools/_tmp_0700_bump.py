#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.69.0 -> 0.70.0: a rodada 064 — o vivo que cai e se reabre sozinho.

Dono, 15/12/2026: *"voltar a funcionar normalmente, sem desconectar camera fora das regras"*.

    python tools/_tmp_0700_bump.py              # aplica
    python tools/_tmp_0700_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
if b"\r\n" in (RAIZ / "tools" / "publicar-releases.py").read_bytes():
    NL = "\r\n"  # o publicar-releases.py esta' em CRLF nesta maquina (medido 15/12/2026)
ANTES = "0.69.0"
DEPOIS = "0.70.0"

NOTA = """**A rodada 064 — o vivo que cai e se reabre sozinho (e o terra que encerrava fora da regra).** Este pacote leva a mudanca ao **PC de captura** (o `.exe`) e ao **lado terra** (os `.tar.gz` e o `.zip`).

**O pedido (dono, 15/12/2026, verbatim).** *"voltar a funcionar normalmente, sem desconectar camera fora das regras"*.

**O que a medicao provou no bordo.** O `ground/ordens/ligados.json` marcava a camera como **aberta**, mas o `mediamtx` (127.0.0.1:9997) so tinha as paths `gravador-...`; o log do bordo trazia `aviso: nao consegui medir o fluxo ... (TimeoutError: timed out)`. A medicao custava ate **~21,5 s por chamada** (2 tentativas x `timeout=10` + espera), dois numeros que nao cabem no alvo de 30 s.

**O conserto — quatro pontos.**
(1) **Medicao em 3 estados** (`ground/agente_de_ordens.py`): o timeout ("nao medi") **nunca** vira queda; a ausencia so confirma depois de **3 medicoes seguidas** (1 por ciclo) e o timeout local caiu de 10 s para **2 s**.
(2) **Reconciliacao com freio**: espera de **5 -> 15 -> 30 -> 60 s**, **teto de 5 reaberturas por camera em 10 min** e depois cooldown, com **log de cada reabertura e o motivo**; reabre so' se o desejo continua `ligar` e a sessao continua valida pelas regras.
(3) **O terra nao encerra mais fora da regra** (`ground/api.py`): o bloco `sem_resp` do vigia isenta a sessao dentro da janela de **180 s** — a prova de vida e' a **publicacao**, nao o batimento — e, fora dela, encerra pela regra e **registra qual regra disparou**; `_fluxo_no_ar_neste_lado` passa a 3 estados ("nao medi" != "nao esta no ar").
(4) **Cada queda do `ffmpeg` deixa registro** (`ground/ingestao.py`): quem morreu (fluxo), quando (carimbo) e o ultimo erro — e o registro **sobrevive** a morte do thread do acompanhamento.

**O que a prova mede.** `tests/test-064-o-vivo-que-se-reabre-sozinho.py` (**18 verificacoes**, exit 0): a ausencia so' confirma na 3a medicao seguida, o timeout zera a serie, a espera progressiva segura a reabertura e o teto de 5 em 10 min entra em cooldown. **Sem regressao:** `test-062`, `test-063` e `test-065` verdes e `py_compile` OK nos tres arquivos.

**O que NAO muda.** O nome dos blocos e o acervo, o gravador, o painel do bordo e as telas do admin e do cliente. O sistema **NAO** usa LLM. A versao anterior (**0.69.0**) continua publicada na lista de releases — e' o pacote de volta se algo aparecer em campo.

**Fonte:** feature Reversa `064-a-queda-do-ao-vivo`."""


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
