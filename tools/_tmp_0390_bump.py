#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.38.0 -> 0.39.0: a nota de release, a lista de versoes publicadas, o `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

A NOTA e' escrita com UMA camada de escape (nova linha de verdade) — quem escapa para o arquivo e' o
`json.dumps`. E' o defeito que voltou DUAS vezes (0.34.0 e 0.36.0) e que a 0.36.0 passou a BARRAR
(`nota_esta_legivel` em `tools/publicar-releases.py`, rc 2 antes de falar com o GitHub).

    python tools/_tmp_0390_bump.py              # aplica
    python tools/_tmp_0390_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.38.0"
DEPOIS = "0.39.0"

# ------------------------------------------------------------------------------- a nota (dono, 30/11/2026)
NOTA = (
    "**No cliente, em Gravacoes: o player nao vaza mais para a tela de Visualizar — e a agulha acompanha o "
    "video.**\n\n"
    "Palavras do dono (30/11/2026), com a tela aberta: *\"quando retorno da pagina 'Gravacoes' e vou para "
    "'Visualizar', as paginas sao 'misturadas'\"* e *\"a agulha precisa movimentar para acompanhar o andamento "
    "do video\"*.\n\n"
    "**O problema (medido no codigo).** O player (`#hd-trecho`) e IRMAO do `#palco` — fica FORA dos "
    "conteineres de tela. O `desenharTela()` escondia o `#hd-filtro` e o `#hd-linha-do-dia` fora de "
    "\"Gravacoes\", mas NAO o player: quem o ligava era SO' o `desenharTrecho()`, que roda apenas no ramo de "
    "gravacoes. Indo para Visualizar, o player ficava a vista e o `<video>` continuava tocando escondido. E a "
    "agulha (o cursor da fita, `#ldd-cursor`) ficava parada: ninguem a ligava ao `currentTime` do video.\n\n"
    "**O que muda.** O `desenharTela()` passa a esconder o player fora de \"Gravacoes\" — o MESMO mecanismo "
    "do filtro e da linha do dia. Ao sair da tela os dois `<video>` PAUSAM (nada de tocar escondido); ao "
    "voltar, o trecho RETOMA de onde estava. E o `timeupdate` do `<video>` ativo leva a agulha junto: o "
    "minuto dela = inicio do bloco que toca + `currentTime`. Com zoom (2h/1h/30m), se a agulha sai da janela, "
    "a fita recentraliza.\n\n"
    "**Nao muda o bordo.** A gravacao continua em blocos de 60 s: a mudanca e' so' no player (terra).\n\n"
    "**Provas:** `tests/e2e-o-player-nao-vaza-de-tela.py` (novo: o player some em Visualizar e em Cameras, o "
    "`<video>` pausa ao sair e retoma ao voltar, e a agulha anda acompanhando o `currentTime`).\n\n"
    "**Fonte:** feature Reversa `006-player-nao-vaza-de-tela`."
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
    # a nota tem de sair com QUEBRA DE LINHA REAL (nao `\n` escapado) — o defeito que a 0.36.0 barra.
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
# a nota publicada TEM de ter quebra real (o defeito `\n` literal que a 0.36.0 barra)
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
