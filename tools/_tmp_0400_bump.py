#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.39.0 -> 0.40.0: a nota de release, a lista de versoes publicadas, o `desktop/package.json` e o
`VERSION` da raiz.

A NOTA e' escrita com UMA camada de escape (nova linha de verdade) — quem escapa para o arquivo e' o
`json.dumps`. E' o defeito que voltou DUAS vezes (0.34.0 e 0.36.0) e que a 0.36.0 passou a BARRAR
(`nota_esta_legivel` em `tools/publicar-releases.py`, rc 2 antes de falar com o GitHub).

    python tools/_tmp_0400_bump.py              # aplica
    python tools/_tmp_0400_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.39.0"
DEPOIS = "0.40.0"

# ------------------------------------------------------------------------------- a nota (dono, 01/12/2026)
NOTA = (
    "**No cliente, em Gravacoes: o trecho que CHEGA depois do seu clique agora toca sozinho.**\n\n"
    "Palavras do dono (01/12/2026), com o print da tela: *\"o player nao esta funcionando\"* — "
    "`Reproducao do trecho · 01/12/2026 00:57:00`, `0:00`, sem imagem, com o texto \"trecho completo em "
    "terra · 10,7 MB\".\n\n"
    "**O problema (medido com o bloco real).** O cliente clicou num bloco que AINDA nao tinha chegado em "
    "terra. O player montava o `<video>` na hora, com um arquivo de **0 byte**, e o Chrome devolvia "
    "`Format error`. Esse erro do `<video>` e PEGAJOSO: quando o bloco chegava (o pedido virava "
    "\"enviado\"), o texto mudava para \"trecho completo em terra\", mas o elemento NAO era refeito — "
    "ficava em 0:00 para sempre. O bloco E' tocavel: servido em terra, ele abre com 59,99 s e a imagem "
    "renderiza.\n\n"
    "**O que muda.** O player so' monta o `<video>` quando ja' existe byte em terra; enquanto o bordo "
    "esta' mandando, a tela diz isso e abre sozinha assim que os primeiros bytes chegam. E, se um "
    "`<video>` entrar em erro de midia, o app o refaz para o trecho tocar — sem sair e voltar da tela e "
    "sem recarregar a pagina. No lado terra, a rota do trecho nunca mais entrega um corpo vazio: enquanto "
    "nao houver byte, ela responde \"ainda chegando\".\n\n"
    "**No bordo, uma correcao de codec.** O gravador de blocos passa a gravar em **4:2:0**: o `dshow` "
    "entrega 4:2:2 e o encoder mantinha o perfil `High 4:2:2`, que Firefox e Safari NAO decodificam (e o "
    "proprio Chrome errava a duracao do arquivo servido cru). Os blocos NOVOS passam a abrir em qualquer "
    "navegador; os antigos continuam como estao e ja' tocam.\n\n"
    "**Provas:** `tests/e2e-trecho-que-chega-depois.py` (novo: o trecho que chega depois do clique toca "
    "sozinho), `tests/e2e-player-se-recupera-do-erro.py`, `tests/test-tocar-sem-bytes.py` e "
    "`tests/test-bloco-em-4-2-0.py`.\n\n"
    "**Fonte:** feature Reversa `007-player-nao-carrega-trecho`."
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
