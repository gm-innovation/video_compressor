#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.27.0 -> 0.27.1: nota de release, lista de versoes publicadas, `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

    python tools/_tmp_0271_bump.py              # aplica
    python tools/_tmp_0271_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.27.0"
DEPOIS = "0.27.1"

# ------------------------------------------------------------------------------- a nota (dono, 27/11/2026)
NOTA = (
    "**O HD de bordo do radar volta a gravar: o gravador nao conseguia ler o cadastro no Python do proprio "
    "pacote — e a tela parava de dizer \"gravando\" com o HD parado.**\n\n"
    "O dono, com a tela na mao (27/11/2026): \"no sistema do admin: 'o hd de bordo continua nao gravando as "
    "imagens do radar de oleo'\" e \"no app de bordo: 'radar - gravando - 0 bloco(s) no HD'\". O log do "
    "gravador que ele mandou tinha a resposta em duas linhas: `gravador subido pelo desejo do admin (pid "
    "4908)` e `gravacao continua ligada mas SEM dispositivo de video: nao consegui ler o cadastro desta "
    "maquina (ModuleNotFoundError: No module named 'api') — nada a fazer`.\n\n"
    "**1. A causa: o `import api` do gravador dentro do Python EMBUTIDO do pacote.** O gravador vive num "
    "processo separado (o desenho e' esse: ele nao pode depender do servidor de captura) e sobe com o "
    "`python.exe` do pacote — o **embeddable 3.12.7**. O `python312._pth` monta o `sys.path` so' com "
    "`python312.zip`, `.` e `Lib\\site-packages`: **a pasta do script NAO entra** (ao contrario do Python do "
    "sistema, que poe o diretorio do arquivo). Entao o `import api` — que le o cadastro desta maquina para "
    "saber QUAL dispositivo e' o radar de oleo — explodia com `ModuleNotFoundError` e o laco saia **na "
    "primeira linha**: 0 blocos, e o `log/gravador.log` do ffmpeg, que so' nasce dentro do `gravar()`, nunca "
    "existia (foi o que o dono viu: \"so' tem um arquivo\"). A correcao poe a pasta do proprio arquivo no "
    "`sys.path` antes do `import api`.\n\n"
    "**2. A tela parava de contar a verdade.** A linha de processos do bordo escrevia \"radar — gravando - 0 "
    "bloco(s) no HD\" e a ficha dizia \"ligada\" porque as duas liam o **DESEJO** publicado pelo admin, nao a "
    "medida. Agora o `gravacao_continua.resumo()` carrega o `gravando` MEDIDO (`gravando_agora()`: ligada + "
    "gravador de pe' + bloco recente), o `/api/bordo` usa essa medida (no processo do radar e no bloco de "
    "gravacao) e a tela do bordo escreve \"**ligada, mas NADA esta' sendo gravado — o gravador nao esta' de "
    "pe'**\" (com o motivo) quando for o caso. O catalogo que sobe para terra leva o mesmo `gravando`.\n\n"
    "Provado por `tests/test-o-gravador-fala-com-o-cadastro-no-python-embutido.py` (**novo**: roda o laco com "
    "o **Python do pacote** e exige que o `--estado` devolva o motivo REAL — nunca o erro de import — e que o "
    "laco suba e chegue a gravar) e pela secao nova `6a` de "
    "`tests/e2e-dashboard-de-verdade-e-card-compacto.py` (a tela do bordo nos DOIS estados: ligada sem "
    "gravador diz que NADA esta' sendo gravado; com gravador de pe' e bloco novo diz ligada), mais "
    "`tools/regressao-0130.py` e `python -m unittest discover -s tests -p \"test_*.py\"`."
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
