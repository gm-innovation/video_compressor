#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.31.0 -> 0.32.0: nota de release, lista de versoes publicadas, `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

    python tools/_tmp_0320_bump.py              # aplica
    python tools/_tmp_0320_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.31.0"
DEPOIS = "0.32.0"

# ------------------------------------------------------------------------------- a nota (dono, 30/11/2026)
NOTA = (
    "**O player nao abria por causa do `avcC` VAZIO — e o bloco do bordo volta a abrir.**\\n\\n"
    "Palavras do dono (30/11/2026, com o player aberto na tela): *\\\"essa tela de gravacoes nao e' o que "
    "buscamos, e o player nem funciona\\\"*. O player preto **nao era a tela: era o ARQUIVO**.\\n\\n"
    "Medido no bloco real que o bordo gravou (na VPS, sem chutar):\\n\\n"
    "```\\n"
    "xxd      -> ftyp(28) -> moov(708) -> moof/mdat (x13) ... e a caixa `avcC` DENTRO do moov com\\n"
    "            8 bytes, VAZIA: `00 00 00 08 61 76 63 43` (sem SPS/PPS)\\n"
    "ffprobe  -> could not find codec parameters / No start code is found (nenhum decodificador abre)\\n"
    "navegador-> toca PRETO com a duracao certa (0:14), porque a duracao vem do `mvhd` e o quadro nao existe\\n"
    "```\\n\\n"
    "A causa: o gravador usa o muxer `tee` (para tambem alimentar o rele' do ao vivo, 0.29.0) e o `tee` "
    "**nao pede o cabecalho global ao encoder** — o SPS/PPS fica FORA do `avcC` do mp4. Reproduzido na "
    "bancada com o ffmpeg do PROPRIO produto: sem a flag o `avcC` sai com 8 bytes e o decode **FALHA**; "
    "com `-flags +global_header` o `avcC` sai com 52 bytes de SPS/PPS e o decode **passa**. A prova "
    "(`tests/test-bloco-do-bordo-toca.py`) roda o comando do app e tem um CONTROLE sem a flag que "
    "reproduz o defeito — ela pega a regressao.\\n\\n"
    "**Segunda causa, do mesmo sintoma: o trecho chegava CORTADO.** No banco real da VPS o pedido do "
    "bloco `bloco-20261130-105100.mp4` foi criado as 10:51:15 — o MESMO minuto do bloco, ainda aberto. O "
    "bordo lia o arquivo no instante do pedido e mandava o que existia: **2.621.468 B** de um bloco que o "
    "catalogo do proprio bordo dizia ter **11.136.572 B** (4,2x menos). Agora: bloco ABERTO nao e' acervo "
    "(o bordo responde *\\\"bloco ainda em gravacao\\\"* e nao manda pedaco) e o lado terra **valida** o que "
    "chega — caixa do mp4 que passa do fim do arquivo = cortado; `avcC` vazio = sem SPS/PPS. Em qualquer "
    "dos dois casos o pedido fica em **erro, com o motivo na tela**, em vez de virar \\\"pronto em terra\\\" "
    "e abrir o player preto (`tests/test-trecho-cortado-nao-vira-historico.py`).\\n\\n"
    "**A tela de DVR/NVR (linha do tempo do radar de oleo e da FLIR) e' a rodada seguinte** — o pedido "
    "inteiro esta no plano aprovado, com o escopo que o dono fixou: *\\\"a visao de dvr/nvr e' apenas para "
    "o radar de oleo/flir, nao para cameras comuns\\\"*.\\n\\n"
    "**Metodo:** a partir desta rodada o projeto segue o **Reversa** (padrao do dono): requirements -> "
    "plano -> prova vermelha -> codigo -> prova verde, com os artefatos em `_reversa_forward/`."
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
