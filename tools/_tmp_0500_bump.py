#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.49.0 -> 0.50.0: O PLAYER NO PALCO da tela de Gravacoes (a feature 017 — o pedido do dono de
02/12/2026: *"pra mim nao mudou nada na tela de gravacoes, a tela esta' com pouco espaco para a imagem,
parece que ela e' o que menos importa na tela, quando e' o contrario"*).

Mesmo desenho de `_tmp_0490_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape
(quem escapa para o arquivo e' o `json.dumps`).

    python tools/_tmp_0500_bump.py              # aplica
    python tools/_tmp_0500_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.49.0"
DEPOIS = "0.50.0"

# ------------------------------------------------------------------------------- a nota (dono, 03/12/2026)
NOTA = """**O player passa a dominar a tela de Gravacoes: a imagem do radar mais que DOBRA.** O dono, 02/12/2026, sobre a 0.49.0 no ar, com o print da tela: *"pra mim nao mudou nada na tela de gravacoes, a tela esta' com pouco espaco para a imagem, parece que ela e' o que menos importa na tela, quando e' o contrario"*.

MEDIDO na tela real, com o trecho tocando (1366x768): a imagem entregava **391x220 px = 8,2% da area da tela** (28,6% da altura da caixa) e sobravam **346 px de preto de cada lado**; o topo gastava 160 px e a fita 168 px. A causa era uma so': num video 16:9 dentro de uma caixa larga, a imagem e' limitada pela ALTURA da caixa — e a caixa tinha 220 px porque o topo, a fita e as linhas de comando comiam 486 dos 768 px.

**1) O espaco saiu de onde o dono mandou.** O dono recortou a imagem do que devia sair: a **barra de reproducao** do player (⏸, −10 s, a barra de progresso, +10 s, os tempos, o volume) e a **linha da nota** do trecho marcado ("... guardado no lado terra · o streaming so' se mantem enquanto voce esta' acompanhando"). As duas sairam do rodape do cartao. O espaco tambem veio do **topo** (160 -> 115 px: titulo e subtitulo na mesma linha, o filtro e as abas mais juntos) e da **fita** (168 -> 136 px, com o mesmo conteudo: o campo, a regua minuto a minuto e o trecho marcado continuam inteiros). A **fita NAO saiu** e a **regua da fita NAO saiu** — ela e' o gesto de marcar o trecho.

**2) Os mesmos comandos voltaram para as LATERAIS PRETAS.** Como o preto que sobra e' grande, os comandos que sairam do rodape viraram **duas colunas dentro das faixas pretas ao lado da imagem** — a medida da sobra e' feita no app (`--barra-lateral`) e refeita a cada redimensionamento. Coluna da ESQUERDA: pausa, −10 s, +10 s e volume. Coluna da DIREITA: tela cheia, baixar o trecho e voltar para a lista. **Cada comando aparece UMA unica vez** (o dono tinha reclamado: *"esta' colocando duas vezes os mesmos botoes"*) e **nenhum botao cobre a imagem** — as duas coisas sao medidas pela prova. Quando a faixa preta fica estreita (janela estreita ou vertical), os botoes descem para uma faixa translucida sobre a base da imagem, nunca por cima da parte util.

**3) A tela nao mente no estado do trecho.** O aviso "guardado no lado terra · o streaming so' se mantem enquanto voce esta' acompanhando" saiu da tela do trecho pronto (ele so' aparece quando o trecho **ainda nao** chegou — chegando ou enviando, que e' quando ele e' informacao).

**4) O que NAO muda.** A fita e o gesto de marcar o trecho, o bordo (congelado ate' a ida presencial), o admin, a fila de pedidos do HD e a regra do streaming.

**5) A prova.** `tests/e2e-o-player-no-palco-da-tela-de-gravacoes.py` mede, em 1366x768 e 1920x1080: a imagem >= 50% / >= 55% da ALTURA da janela, o preto <= 25% de cada lado, a caixa >= 320 px, o topo <= 120 px, a tela sem rolagem, a fita inteira na janela, a barra e a nota FORA do cartao, os 5 comandos uma vez cada (e o play/volume), as duas colunas, **nenhum botao sobre a imagem** e o trecho marcado ainda funcionando. Vermelho na 0.49.0 (14 falhas: a imagem em 28,6%/49,3%) -> **TUDO VERDE** depois: imagem **52,6%** (1366x768) e **66,3%** (1920x1080), preto 16,8%/11,1%, topo 115 px. A regressao vai de 92 para 93 provas.

**Fonte:** feature Reversa `017-o-player-no-palco-da-tela-de-gravacoes` (o plano `.hermes/plans/2026-12-03-o-player-no-palco-da-tela-de-gravacoes.md`, 5 fases P0/P1)."""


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
