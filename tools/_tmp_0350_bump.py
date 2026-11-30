#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.34.0 -> 0.35.0: nota de release, lista de versoes publicadas, `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

A NOTA e' escrita com UMA camada de escape (nova linha de verdade): o `json.dumps` do arquivo de
publicacao cuida de escapar para o Python — a licao da 0.34.0 (as notas 0.22.0..0.33.0 sairam com `\\n`
como TEXTO e ficaram por corrigir).

    python tools/_tmp_0350_bump.py              # aplica
    python tools/_tmp_0350_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.34.0"
DEPOIS = "0.35.0"

# ------------------------------------------------------------------------------- a nota (dono, 30/11/2026)
NOTA = (
    "**O acervo do radar sai de dentro do aplicativo — as gravacoes anteriores param de sumir.**\n\n"
    "Palavras do dono (30/11/2026, com a tela do cliente aberta): *\"no cliente, gravacoes, nao quero por "
    "blocos, preciso que seja continuo, e onde estao as gravacoes anteriores? ficou o final de semana "
    "inteiro gravando e nao posso ver nada\"*.\n\n"
    "**O diagnostico (medido, nao suposto).** O fim de semana FOI gravado. O banco do bordo "
    "(`saude_bordo`, embarcacao de bancada `DESKTOP-78DSH57`) tem **3.998 blocos** de 27/11 16:25 ate' "
    "30/11 10:46 — ~66 h sem interrupcao. O acervo zerou DUAS vezes naquele dia: **3.998 -> 3** as "
    "10:46:51 (subida 0.30.0 -> 0.31.0) e **148 -> 2** as 13:13:07 (subida 0.31.0 -> 0.34.0). A causa: o "
    "acervo morava DENTRO da pasta do aplicativo (`resources\\servidor\\ground\\hd`) e o instalador "
    "substitui essa pasta a cada atualizacao. Nao foi o disco (206 GB livres) nem o anel de retencao.\n\n"
    "**O que muda.**\n\n"
    "- **O acervo passa a morar FORA do aplicativo** — na pasta do usuario "
    "(`%LOCALAPPDATA%\\LECSOR\\hd`), a mesma base do banco e da configuracao do HD, que a atualizacao "
    "nunca toca. A escolha do admin (disco e cota) continua vencendo o padrao;\n"
    "- **nada e' apagado:** na primeira subida depois de atualizar, o acervo que ainda esta' na pasta "
    "antiga e' MOVIDO para o lugar novo (idempotente — rodar de novo nao move nada);\n"
    "- **o catalogo leva o acervo, nao a cauda:** o bordo publica um INDICE POR DIA (quantos blocos, "
    "quanto ocupam, do primeiro ao ultimo) — o fim de semana passa a aparecer na tela mesmo com meses de "
    "gravacao. A lista de blocos recentes subiu de 500 para 2.000;\n"
    "- **o corte da lista deixou de quebrar o JSON:** o corte por CARACTERE (que truncava o JSON e "
    "impedia a tela de abrir) virou corte por ITEM;\n"
    "- **a tela diz o acervo:** o dia escolhido mostra *\"o HD do barco tem N bloco(s) em D dia(s)\"* — e "
    "um dia que existe no HD mas nao na janela recente nao fica mais mudo;\n"
    "- **a coluna nova entra sozinha** (migracao no boot): instalacao que ATUALIZA se conserta sem passo "
    "manual no cliente.\n\n"
    "**Sobre o *\"nao por blocos\"*:** o bloco de 60 s e' a unidade de ARQUIVO, nao o que o cliente ve'. O "
    "player ja' emenda um bloco no seguinte e a linha do tempo (DVR) mostra o dia em horas e minutos, "
    "continua. O que faltava era o que esta' aqui: o acervo sobreviver a atualizacao e a tela mostrar tudo "
    "o que existe no HD. **O escopo do acervo NAO muda** — e' do radar de oleo e da FLIR, nunca de "
    "cameras comuns.\n\n"
    "**Provas:** `tests/test-acervo-fora-do-app.py` (o padrao novo esta' fora do aplicativo, a migracao "
    "move sem apagar e o indice agrupa por dia) e `tests/test-catalogo-do-hd-guarda-o-acervo.py` (o terra "
    "guarda e devolve o `indice`, o corte por item nunca quebra o JSON e a migracao cria a coluna numa "
    "instalacao que ATUALIZA). A prova da escolha do disco "
    "(`tests/test-escolha-do-disco-e-cota-do-hd.py`) foi atualizada para a especificacao nova.\n\n"
    "**Fonte:** feature Reversa `002-acervo-do-radar-fora-do-app` "
    "(`_reversa_forward/002-acervo-do-radar-fora-do-app/`, estagios `requirements` -> `roadmap` -> "
    "`actions` -> `coding`)."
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
