#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.26.0 -> 0.27.0: nota de release, lista de versoes publicadas, `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

Nada aqui e' "mecanico": o script confere cada ancoragem e ABORTA se achar diferente do esperado.

    python tools/_tmp_0270_bump.py              # aplica
    python tools/_tmp_0270_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.26.0"
DEPOIS = "0.27.0"

# ---------------------------------------------------------------- a nota (pedido do dono, 26/11/2026)
NOTA = (
    "**O produto DENUNCIA o app de captura antigo — e o CPU, a memoria e a rede param de sair como "
    "\\\"nao medido\\\".**\\n\\n"
    "Duas cobranças do dono (26/11/2026): \\\"gravação contínua: publicada LIGADA — o bordo: ligada (ligada, "
    "mas esta maquina nao tem dispositivo de video configurado (LECSOR_HD_DISPOSITIVO): nada sera' "
    "gravado) ... precisamos resolver isso, as imagens do radar de óleo precisam ser gravadas a bordo\\\" e "
    "\\\"para termos as informações de cpu, memória e rede, precisamos instalar o psutil\\\".\\\\n\\\\n"
    "**1. O PC de captura estava com app ANTIGO — e nada dizia isso.** Medido na VPS: o bordo "
    "(`DESKTOP-78DSH57`) reporta **`versao_app: 0.25.0`** a cada minuto, e o texto que o dono viu "
    "(\\\"...`LECSOR_HD_DISPOSITIVO`... nada sera' gravado\\\") **nao existe mais no codigo** — e' da versao "
    "antiga; a 0.26.0 diz \\\"nada sera' gravado: <motivo medido>\\\". Ou seja: o defeito nao estava na "
    "gravacao, e sim em o produto **nao avisar que a maquina esta' desatualizada**. Agora: a tela do admin "
    "mostra **\\\"⚠ o PC de captura esta' na vX e a publicada e' a vY — atualizar o app de captura\\\"** (no "
    "cartao da gravacao continua e na ficha de saude), o painel do bordo mostra **\\\"App deste PC: vX\\\"**, e "
    "**versao desconhecida NUNCA vira \\\"esta' tudo certo\\\"**: a comparacao devolve `null` (nao se sabe) com "
    "o motivo. A versao do lado terra virou **fonte unica**: o arquivo **`VERSION`** na raiz (que o deploy "
    "leva junto), com `LECSOR_VERSAO_APP` do Electron na frente quando existe.\\\\n\\\\n"
    "**2. psutil DENTRO do pacote (CPU, memoria e rede de verdade).** O retrato de saude "
    "(`ground/saude_do_bordo.py`) ja' media por psutil e dizia `nao_medido` sem ele — honesto, porem mudo: "
    "o retrato real do bordo subia `{\\\"cpu_memoria\\\": \\\"sem psutil neste Windows (instalar psutil para "
    "medir)\\\", \\\"rede\\\": \\\"sem psutil: rede nao medida\\\"}`. A causa: o Python portatil do pacote e' o "
    "**embeddable 3.12.7**, que **nao tem `Lib/site-packages`** nem `import site` no `python312._pth` — "
    "`import psutil` nunca funcionava no PC de captura. Agora a wheel fixada (`psutil 7.2.2`, sha256 "
    "conferido) entra em `tools/python/Lib/site-packages`, o `_pth` passa a enxerga-la, e **o build PARA** "
    "se o Python do pacote nao importar psutil (`tools/psutil_no_portatil.py --somente-conferir` tambem "
    "roda no `construir-instaladores.sh`) — instalador que sai sem medir e' instalador quebrado.\\\\n\\\\n"
    "Provado por `tests/test-versao-do-bordo-e-publicada.py` (o bordo antigo e' denunciado nomeando as duas "
    "versoes · igual/mais nova nao vira alarme · versao desconhecida NUNCA vira \\\"em dia\\\" · o `VERSION` e' "
    "a fonte da versao do terra · HTTP `/api/config` entrega os campos · no lado bordo a \\\"publicada\\\" nao "
    "e' inventada) e `tests/test-psutil-no-portatil.py` (a wheel esta' no pacote · o `_pth` aponta para "
    "ela · o **Python do pacote** mede CPU/memoria/rede · o **retrato de saude sai sem `nao_medido`** · e "
    "os dois scripts de build nao deixam isso cair), mais `tools/regressao-0130.py` e "
    "`python -m unittest discover -s tests -p \\\"test_*.py\\\"`."
)


def ler(p: pathlib.Path) -> str:
    """Le' SEM traduzir fim de linha (CRLF tem de sobreviver)."""
    with open(p, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def sanidade() -> bool:
    _ok = True
    _s = ler(RAIZ / "tools" / "publicar-releases.py")
    if f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"' not in _s:
        print(f"FALTA: VERSOES_PUBLICADAS com {DEPOIS}")
        _ok = False
    if f'"{DEPOIS}": "' not in _s:
        print(f"FALTA: a nota {DEPOIS} em publicar-releases.py")
        _ok = False
    if f'"version": "{DEPOIS}"' not in ler(RAIZ / "desktop" / "package.json"):
        print(f"FALTA: desktop/package.json em {DEPOIS}")
        _ok = False
    if (RAIZ / "VERSION").read_text(encoding="utf-8").strip() != DEPOIS:
        print(f"FALTA: VERSION com {DEPOIS}")
        _ok = False
    return _ok


if "--verificar" in sys.argv:
    _ok = sanidade()
    print(f"CONFERIDO: {DEPOIS} no lugar" if _ok else "INCOMPLETO")
    raise SystemExit(0 if _ok else 1)

arq = RAIZ / "tools" / "publicar-releases.py"
src = ler(arq)
orig = src

# IDEMPOTENTE DE PROPOSITO: rodar de novo (mesmo comando) nao pode estragar nada.
anc = "NOTAS = {" + NL
if src.count(anc) != 1:
    print(f"ABORTA: ancora `NOTAS = {{` esperava 1, achei {src.count(anc)}")
    sys.exit(2)
if f'"{DEPOIS}": ' in src:
    print(f"ja' estava: a nota {DEPOIS}")
else:
    src = src.replace(anc, anc + f'    "{DEPOIS}": "{NOTA}",{NL}', 1)

anc2 = f'VERSOES_PUBLICADAS = ("{ANTES}"'
if f'VERSOES_PUBLICADAS = ("{DEPOIS}"' in src:
    print(f"ja' estava: VERSOES_PUBLICADAS com {DEPOIS}")
elif src.count(anc2) == 1:
    src = src.replace(anc2, f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"', 1)
else:
    print(f"ABORTA: ancora VERSOES_PUBLICADAS esperava 1, achei {src.count(anc2)}")
    sys.exit(2)

if src != orig:
    with open(arq, "w", encoding="utf-8", newline="") as fh:
        fh.write(src)
    print(f"OK publicar-releases.py: nota {DEPOIS} + VERSOES_PUBLICADAS")
else:
    print("OK publicar-releases.py: ja' estava")

# ---------------------------------------------------------------- desktop/package.json
pkg = RAIZ / "desktop" / "package.json"
txt = pkg.read_text(encoding="utf-8")
if f'"version": "{DEPOIS}"' in txt:
    print(f"OK desktop/package.json: ja' estava {DEPOIS}")
else:
    alvo_ver = f'"version": "{ANTES}"'
    if txt.count(alvo_ver) != 1:
        print(f"ABORTA: version {ANTES} esperava 1, achei {txt.count(alvo_ver)}")
        sys.exit(2)
    txt = txt.replace(alvo_ver, f'"version": "{DEPOIS}"', 1)
    with open(pkg, "w", encoding="utf-8", newline="") as fh:
        fh.write(txt)
    print(f"OK desktop/package.json: {DEPOIS}")

# ---------------------------------------------------------------- VERSION (a versao do lado terra)
ver = RAIZ / "VERSION"
if ver.exists() and ver.read_text(encoding="utf-8").strip() == DEPOIS:
    print(f"OK VERSION: ja' estava {DEPOIS}")
else:
    with open(ver, "w", encoding="utf-8", newline="") as fh:
        fh.write(DEPOIS + "\n")
    print(f"OK VERSION: {DEPOIS}")

# ---------------------------------------------------------------- sanidade
import ast  # noqa: E402

ast.parse(arq.read_text(encoding="utf-8"))
import json  # noqa: E402

json.loads(pkg.read_text(encoding="utf-8"))
print("OK ast.parse + json.loads")
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
