#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.36.0 -> 0.37.0: a nota de release, a lista de versoes publicadas, o `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

A NOTA e' escrita com UMA camada de escape (nova linha de verdade) — quem escapa para o arquivo e' o
`json.dumps`. E' o defeito que voltou DUAS vezes (0.34.0 e 0.36.0) e que a 0.36.0 passou a BARRAR
(`nota_esta_legivel` em `tools/publicar-releases.py`, rc 2 antes de falar com o GitHub).

    python tools/_tmp_0370_bump.py              # aplica
    python tools/_tmp_0370_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.36.0"
DEPOIS = "0.37.0"

# ------------------------------------------------------------------------------- a nota (dono, 30/11/2026)
NOTA = (
    "**No cliente, em Gravacoes: a linha do tempo vira um DVR/NVR de verdade, com a FITA CONTINUA.**\n\n"
    "Palavras do dono (30/11/2026, com tres modelos de linha do tempo na mao): *\"te enviei alguns modelos "
    "de linha do tempo, a que temos hoje nao e' o que quero\"*. Depois de escolher o **modelo 3** (o da "
    "Intelbras SIM Play): *\"modelo 3, mas a gravacao deve ser continua, mesmo que seja gravado em blocos, "
    "na linha do tempo nao deve ter a divisao dos blocos\"*.\n\n"
    "**O problema (medido no codigo).** A linha do tempo era uma GRADE DE BOTOES: `#ldd-horas` desenhava "
    "24 quadrados (um por hora) e `#ldd-minutos`, 60 quadradinhos (um por minuto). Nao e' um DVR: o "
    "cliente nao ve o trecho gravado como uma coisa so', ve dezenas de quadradinhos.\n\n"
    "**O que muda.** A grade sai e entra UMA FITA, com a regua de horas em cima e o zoom "
    "**24h / 2h / 1h / 30m**:\n\n"
    "- o trecho gravado vira **uma faixa continua**: os blocos de 60 s sao **costurados** e NAO aparecem "
    "como emenda (o pedido literal do dono). O buraco de UM bloco (a captura engasgou um minuto) **nao** "
    "abre vao: a fita so' abre um vao quando a gravacao para de verdade (a tolerancia e' de 90 s, 1,5 "
    "bloco) — e' `FAIXA_TOLERANCIA_SEGUNDOS` em `app/app.js`;\n"
    "- o **cursor** marca a posicao, com o horario escrito; o **clique** leva o cursor e assiste dali; o "
    "**arraste** MARCA o trecho (e o botao baixa o trecho marcado — reusa o intervalo continuo num arquivo "
    "so', que ja' entrou na 0.36.0);\n"
    "- o **\"agora\"** aparece marcado (no dia de hoje) e o que NAO existe no catalogo fica VAZIO — nada "
    "e' inventado.\n\n"
    "**Sobre o \\\"continuo\\\".** O bordo continua gravando em blocos de 60 s (a unidade de ARQUIVO nao "
    "muda). O \\\"continuo\\\" desta rodada e' a **leitura**: a fita e o download. Gravar num arquivo unico "
    "a bordo segue fora de escopo, declarado.\n\n"
    "**Provas:** `tests/test-fita-continua.py` (as funcoes REAIS da fita, recortadas de `app/app.js` e "
    "rodadas no Node: 120 blocos seguidos viram UMA faixa, o buraco de um bloco nao abre emenda, um vao de "
    "verdade abre duas — 8/8), `tests/e2e-dvr-linha-do-tempo.py` (a prova de TELA reescrita: as faixas "
    "costuradas, o zoom, o clique que puxa o trecho e o arraste que marca — 17/17), "
    "`tests/e2e-pagina-unica-de-gravacoes.py` (secoes 2 e 9) e `tests/e2e-observador-do-radar.py` (a fita "
    "com os trechos das DUAS empresas).\n\n"
    "**Fonte:** feature Reversa `004-linha-do-tempo-dvr-nvr` (`_reversa_forward/004-linha-do-tempo-dvr-nvr/`)."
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
