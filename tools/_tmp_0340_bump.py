#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.33.0 -> 0.34.0: nota de release, lista de versoes publicadas, `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

A NOTA e' escrita com UMA camada de escape (nova linha de verdade): o `json.dumps` do arquivo de
publicacao cuida de escapar para o Python. Ate' a 0.33.0 a nota tinha DUAS camadas e o GitHub recebia
`\\n` e `\\"` como TEXTO — as notas de release vinham saindo com os escapes aparecendo.

    python tools/_tmp_0340_bump.py              # aplica
    python tools/_tmp_0340_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.33.0"
DEPOIS = "0.34.0"

# ------------------------------------------------------------------------------- a nota (dono, 30/11/2026)
NOTA = (
    "**A tela de Gravacoes vira UM caminho so' — e o player finalmente toca.**\n\n"
    "Palavras do dono (30/11/2026, com a tela aberta): *\"isso esta' muito confuso, nao precisa tambem "
    "dessa lista no bloco abaixo 'Gravado a bordo...', e o player continua nao funcionando\"*.\n\n"
    "**O que sai: os TRES caminhos para a mesma coisa.** A tela tinha (a) a barra de filtro `de…ate'` com "
    "hora, minuto e 4 atalhos, (b) a lista \"Gravado a bordo\" — uma TABELA com os mesmos blocos que a "
    "linha do tempo ja' mostrava — e (c) a linha do tempo. Tres navegacoes para o mesmo acervo. O dono "
    "mandou enxugar (D1 = \"sai a barra de/ate' inteira\"; D2 = a tela mostra \"apenas gravacoes feitas "
    "pelo cliente\").\n\n"
    "**O que fica: UM caminho.**\n\n"
    "- **O DIA**, no cabecalho: um passo `‹`/`›`, o campo de data (calendario, nunca digitacao) e o botao "
    "**hoje**. Antes eram dois campos de data, duas listas e quatro atalhos para escolher a mesma coisa;\n"
    "- **a LINHA DO TEMPO (o DVR)** — e' ela que escolhe a HORA e o MINUTO do acervo do radar de oleo e da "
    "FLIR. O que existe (gravado) e' clicavel e puxa o trecho do PC de captura; o que nao existe e' "
    "buraco, marcado e nao-clicavel;\n"
    "- **\"Suas gravacoes\"** — embaixo, a UNICA tabela da pagina: o que o cliente gravou na transmissao "
    "dele (com o botao de baixar). A lista \"Gravado a bordo\" saiu porque era a linha do tempo escrita de "
    "novo.\n\n"
    "**O player que nao tocava: a causa NAO era a tela.** Medido nos blocos que estavam em disco na VPS: "
    "todos com a caixa `avcC` de **8 bytes** (vazia, sem SPS/PPS) — `ffprobe` responde *\"No start code is "
    "found\"* e o navegador toca PRETO. A causa ja' tinha sido consertada no bordo na 0.32.0 "
    "(`-flags +global_header` no gravador), mas a MAQUINA DE CAPTURA ainda estava com o app ANTIGO "
    "instalado: medido nesta instalacao, `global_header` aparece **0 vezes**. O gravado ANTIGO nao tem "
    "conserto — o SPS/PPS nao esta' no arquivo em lugar nenhum (o `h264_mp4toannexb` extrai e o decode "
    "falha com `non-existing PPS 34 referenced`; o remux nao gera arquivo). **A entrega e' instalar o "
    "instalador novo no PC de captura** — os blocos gravados a partir dai' tocam.\n\n"
    "**O bordo avisa sozinho (D4).** O `resumo()` do gravador passa a medir o `avcC` do ultimo bloco "
    "fechado (`bloco_ilegivel()`) e a linha do tempo escreve o aviso — *\"o bordo esta' gravando blocos "
    "que nao abrem\"* — ANTES de o cliente descobrir isso clicando no player. E \"pedir de novo\" nao mente: "
    "bloco sem SPS/PPS esta' perdido; a tela diz o motivo e nao oferece o botao de repetir.\n\n"
    "**O escopo NAO muda:** o acervo de gravacoes e' do **radar de oleo e da FLIR**, nunca de cameras "
    "comuns. O lado terra continua sem saber IP nem senha de camera — o cadastro e' so' no app de captura.\n\n"
    "**Provas (reescritas para a especificacao nova):** `tests/e2e-pagina-unica-de-gravacoes.py` (a pagina "
    "abre com o DIA e sem o filtro `de…ate'`, desenha UMA tabela — a do cliente — e o aviso de bloco "
    "ilegivel), `tests/e2e-tela-do-radar-hd-do-cliente.py` (o trecho do radar e' achado na linha do tempo, "
    "toca, BAIXA inteiro e o pedido novo chega ao lado terra) e "
    "`tests/e2e-play-do-trecho-e-seletor-sem-digitar.py` (o DIA sem digitar e o play: 200 + arquivo inteiro, "
    "`Range`, o `<video>` que nao reinicia e o trecho que ainda esta' chegando). Regressao curada e a "
    "prova de tela do DVR (`tests/e2e-dvr-linha-do-tempo.py`) seguem verdes.\n\n"
    "**Fonte:** plano aprovado `.hermes/plans/2026-11-30-tela-de-gravacoes-simples-e-o-player-que-nao-"
    "toca.md` (D1..D4 fechadas com o dono)."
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
