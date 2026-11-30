#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.35.0 -> 0.36.0: nota de release, lista de versoes publicadas, `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

A NOTA e' escrita com UMA camada de escape (nova linha de verdade): o `json.dumps` do arquivo de
publicacao cuida de escapar para o Python — a licao da 0.34.0 (as notas 0.22.0..0.33.0 sairam com `\\n`
como TEXTO e ficaram por corrigir).

    python tools/_tmp_0360_bump.py              # aplica
    python tools/_tmp_0360_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.35.0"
DEPOIS = "0.36.0"

# ------------------------------------------------------------------------------- a nota (dono, 30/11/2026)
NOTA = (
    "**No cliente, em Gravacoes: o intervalo continuo — o cliente pede o periodo e baixa UM arquivo.**\\n\\n"
    "Palavras do dono (30/11/2026, com a tela de gravacoes do cliente aberta): *\\\"no cliente, gravacoes, "
    "nao quero por blocos, preciso que seja continuo\\\"*.\\n\\n"
    "**O problema (medido no codigo).** O acervo do bordo e' feito de blocos de 60 s. Na tela do cliente, "
    "cada minuto da fita era UM pedido ao bordo (`POST /api/hd/pedir`) e cada trecho era UM MP4 de ~60 s: "
    "para ver 10 minutos, o cliente fazia 10 pedidos e recebia 10 arquivos. Nao existia nada que pedisse um "
    "periodo nem que juntasse trechos.\\n\\n"
    "**O que muda (o bordo NAO muda).** O bordo continua entregando um bloco por pedido. O que passa a "
    "existir e' o lado do terra:\\n\\n"
    "- a tela de Gravacoes ganha a faixa **\\\"Baixar o intervalo continuo a partir de HH:MM\\\"** dentro da "
    "hora escolhida na fita, com o seletor de **5/10/15/30/60 minutos**;\\n"
    "- o terra le' o catalogo (que ja' tem todos os blocos do dia), acha os blocos do periodo pedido e os "
    "**pede pelo canal que ja' existe** (`hd_pedidos`) — nenhuma porta nova em campo;\\n"
    "- quando os trechos chegam, o terra os **junta num MP4 so'** "
    "(`ffmpeg -f concat -c copy`, sem recodificar) e o cliente **baixa um arquivo**;\\n"
    "- enquanto nao chegam, a propria tela acompanha: **\\\"juntando: 3 de 10 minutos ja' chegaram do "
    "barco\\\"** — e, quando falta algum trecho, o intervalo **DIZ** o que faltou, em vez de entregar um "
    "arquivo silenciosamente furado;\\n"
    "- o intervalo tem teto de **120 minutos** (o limite e' dito quando se pede mais).\\n\\n"
    "**Provas:** `tests/test-intervalo-continuo.py` (a fronteira do intervalo nao entra, o terra junta 3 "
    "blocos num MP4 que ABRE — o ffprobe le' 6,0 s dos 3 blocos de 2 s —, faltando trecho o intervalo diz, "
    "e o teto e' recusado com o limite) e `tests/e2e-pagina-unica-de-gravacoes.py` na secao 9 (a faixa "
    "aparece na hora com bloco, o seletor tem as 5 opcoes, o clique leva o pedido ao bordo e a tela conta "
    "os minutos, sem erro de javascript).\\n\\n"
    "**Sobre o *\\\"continuo\\\"*:** o bloco de 60 s continua sendo a unidade de ARQUIVO do bordo — o "
    "\\\"continuo\\\" desta rodada e' a **leitura** (o cliente ve o periodo sem fatiar, num arquivo). "
    "Gravar num arquivo unico a bordo continua fora de escopo, declarado.\\n\\n"
    "**Fonte:** feature Reversa `003-intervalo-continuo` "
    "(`_reversa_forward/003-intervalo-continuo/`, estagios `requirements` -> `roadmap` -> `actions` -> "
    "`coding` -> `audit`)."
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
print("OK ast.parse + json.loads")
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
