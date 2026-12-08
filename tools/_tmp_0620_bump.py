#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.61.0 -> 0.62.0: a rodada 034 — o trecho do HD vem da camera do pedido.

Dono, 08/12/2026: *"selecionei a outra câmera na tela app>Gravações e abre o radar de óleo, não a imagem
da outra câmera"*. O nome do bloco e' o relogio e existe nas duas cameras; o bordo procurava na pasta
PLANA (a do radar) e mandava o bloco do radar no pedido da 2a.

    python tools/_tmp_0620_bump.py              # aplica
    python tools/_tmp_0620_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
ANTES = "0.61.0"
DEPOIS = "0.62.0"

NOTA = """**A rodada 034 — o trecho do HD vem da CAMERA do pedido.** Este e' o pacote para o PC de captura.

**O defeito.** O dono selecionou a outra camera na tela `app>Gravações` e o player abriu o radar de óleo. A medicao do lado terra mostrou o porque: o NOME do bloco e' o relogio e existe nas DUAS cameras — `bloco-20261208-153900.mp4` = 11.203.013 bytes no radar e 3.771.680 bytes na `USB Video (1)`. O pedido na fila estava CERTO (`camera_id` da `USB Video (1)`, estado `enviado`); quem errava era o bordo.

**A causa.** `ground/agente_de_ordens.py` resolvia o arquivo pedido em `g.diretorio()/nome` — a pasta PLANA, a do radar — sem olhar a camera do pedido. Os blocos das cameras novas nascem em `blocos/<camera>/` (a propria funcao avisa: "duas cameras no MESMO diretorio escreveriam o mesmo nome e uma sobrescreveria a outra"), entao o bordo encontrava o arquivo de mesmo nome do radar e mandava os bytes dele.

**O conserto.** O bloco passou a ser resolvido pela pasta da CAMERA do pedido — a MESMA funcao que o escreve (`pasta_dos_blocos(camera)`), com o id do cadastro traduzido para o nome interno (o radar volta a ser `radar`, a pasta plana de sempre — o acervo instalado e a linha do tempo do cliente NAO mudam). `bloco_fechado` e `pedaco_do_acervo` tambem passaram a aceitar a camera (vazio = a de sempre, sem quebrar chamador antigo).

**O que a prova mede.** `tests/test-o-trecho-vem-da-camera-certa.py` (11 provas) — com o MESMO nome nas duas pastas e conteudos diferentes (2048 B no radar, 777 B na 2a), o pedido da 2a camera tem de levar os 777 B. VERMELHO antes (levava os 2048 B do radar) e verde depois.

**O que NAO muda.** O nome dos blocos (mudar quebraria o acervo e a linha do tempo), o gravador (032), o painel do bordo (033), o player e a tela do cliente. O sistema NAO usa LLM. Nada de camera/DVR entra no admin: IP e senha de camera IP so' existem no app de captura — e a aquisicao de video nunca sai por porta publicada, so' por dentro da VPN.

**Fonte:** feature Reversa `034-o-trecho-vem-da-camera-certa`."""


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
