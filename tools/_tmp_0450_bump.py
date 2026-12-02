#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.44.0 -> 0.45.0: a tela de Gravacoes do cliente (a feature 012, os seis ajustes).

Mesmo desenho do `_tmp_0440_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape
(quem escapa para o arquivo e' o `json.dumps`) — o defeito que a 0.36.0 passou a BARRAR (`nota_esta_legivel`).

    python tools/_tmp_0450_bump.py              # aplica
    python tools/_tmp_0450_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.44.0"
DEPOIS = "0.45.0"

# ------------------------------------------------------------------------------- a nota (dono, 02/12/2026)
NOTA = """**A tela de Gravacoes do cliente vira um NVR: duas abas acima do player, cada uma com a SUA lista, e a tela cheia que leva o video, a fita e os controles juntos.** O dono, 02/12/2026: *\\\"essa tela de gravacoes nao e' o que buscamos, e o player nem funciona. o que precisamos e' de algo como um app de dvr ou nvr\\\"*.

**1) As abas (item 5).** \\\"Gravado do HD\\\" e \\\"Gravado ao Vivo\\\" ficam ACIMA do player e cada uma leva a sua lista; nada de lista abaixo do player (o dono: *\\\"sem lista abaixo do player! as listas entram nas abas\\\"*). Na aba do HD, cada trecho mostra o \\\"guarda ate'\\\" (7 dias ou ate' o download — RF-09).

**2) O seletor (item 1).** A caixa de camera passa a mostrar o NOME do catalogo (\\\"Radar de oleo\\\", \\\"FLIR\\\"), nao o tipo cru.

**3) Os controles (item 2).** Play/pausa e tela cheia passam a ser botoes NOSSOS na barra do player: a barra nativa do navegador some na tela cheia (o dono: *\\\"nao tenho acesso ao controle\\\"*).

**4) A tela cheia e' a JANELA (item 4).** Entra a janela inteira — video, fita e controles —, nao o `<video>` sozinho, que esconde o card e os avisos.

**5) Sair da tela para a TRANSMISSAO do HD (item 6).** `POST /api/hd/cancelar`: o pedido EM VOO do cliente que sai da tela vira `cancelado` — a mesma regra do ao vivo — e o trecho ja' em terra NAO e' apagado (o dono: *\\\"apagar o que? a questao e' a transmissao... so' mantem o streaming enquanto o cliente estiver acompanhando\\\"*).

**Provas:** `tests/e2e-os-seis-ajustes-da-tela-de-gravacoes.py` — a prova vermelha (14 de 17 falhando), publicada em `e3fb4e0`, agora 17/17 —, mais `e2e-gravacoes-cabe-na-tela.py`, `test-camera-na-fita.py`, `test-catalogo-por-camera.py`, `test-qualidade-na-fita.py` e `e2e-play-do-trecho-e-seletor-sem-digitar.py` verdes, e a regressao inteira.

**Fonte:** feature Reversa `012-tela-de-gravacoes-os-seis-ajustes`."""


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
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
