#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.23.0 -> 0.24.0: nota de release, lista de versoes publicadas e desktop/package.json.

Nada aqui e' "mecanico": o script confere cada ancoragem e ABORTA se achar diferente do esperado.

    python tools/_tmp_0240_bump.py              # aplica
    python tools/_tmp_0240_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.23.0"
DEPOIS = "0.24.0"

# ---------------------------------------------------------------- a nota (texto do dono)
NOTA = (
    "**\"Gravações\" é uma página só (o gravado a bordo em cima, o gravado em terra embaixo) e os quatro "
    "tipos de cliente viram usuários de teste na VPS.**\\n\\n"
    "Pedido do dono (26/11/2026): \\\"as telas 'Gravações' e 'Radar de óleo (HD)' podem ser uma página "
    "apenas 'Gravações'\\\" · \\\"preciso de usuários de todos os tipos de clientes para testar, essa que "
    "estamos utilizando aparentemente é de clientes que têm acesso a apenas uma embarcação\\\". Decisões "
    "dele: **D1** dois blocos na mesma página · **D2** criar os dados/usuários na VPS (onde ele testa) · "
    "**D3** sim, com \\\"TESTE\\\" no nome · **D4** senha só pelo painel (nada passa por chat).\\n\\n"
    "**1. Uma página, dois blocos.** O cliente tinha dois itens de menu ([2] \\\"Gravações\\\" = o que já "
    "chegou em terra; [3] \\\"Radar de óleo (HD)\\\" = o HD do computador de captura). Viraram UM item: "
    "\\\"Gravações\\\" abre com a faixa de filtro (data e hora) valendo para os dois, o bloco do bordo em "
    "cima (título \\\"Gravado a bordo · Radar de óleo (HD)\\\" quando a embarcação tem radar) e o bloco de "
    "terra embaixo. O observador (Petrobras/IBAMA) vê SÓ o bloco do bordo — o gravado em terra é do "
    "cliente. Nada de rota nova: as mesmas `/api/hd/*` e `/api/gravacoes/*`. A tela não pisca: o ciclo de "
    "5 s redesenha os blocos no lugar, sem remontar o palco.\\n\\n"
    "**2. Os quatro tipos de cliente.** O tipo NÃO é um campo: é DERIVADO dos vínculos "
    "(`escopo_do_cliente`). Sem vínculo = todas as embarcações da empresa; 1 vínculo = uma; 2+ = algumas; "
    "papel observador = todas as empresas. O que faltava era ESTRUTURA, não código — a instalação tinha "
    "uma embarcação por empresa e ZERO vínculos, então os quatro tipos davam no mesmo. Agora existe uma "
    "semente idempotente (`tools/seed-usuarios-de-teste.py`, com `--limpar`) que cria, na VPS, tudo com "
    "\\\"TESTE\\\" no nome: uma segunda e uma terceira embarcação na empresa de exemplo, radar de óleo em "
    "duas delas, uma embarcação de teste na outra empresa (para o observador ter duas empresas de "
    "verdade), blocos no catálogo do HD, uma gravação em terra e os quatro usuários — "
    "`cliente-1-embarcacao@demo.test` (uma), `cliente-2-embarcacoes@demo.test` (algumas), "
    "`cliente-todas-da-empresa@demo.test` (todas da empresa) e `observador@demo.test` (todas as "
    "empresas). A senha é redefinida no painel, uma vez, na tela do admin.\\n\\n"
    "**3. Achado e corrigido na prova dos quatro tipos:** o catálogo do HD (`GET /api/hd/catalogo`) para o "
    "papel `cliente` filtrava só pelo `cliente_id` — um usuário de UMA embarcação enxergava o HD das "
    "OUTRAS embarcações da mesma empresa. Passou a usar a regra única `pode_ver_embarcacao`, a mesma que "
    "vale para câmeras e transmissões.\\n\\n"
    "**4. O que não muda:** o lado terra continua sem saber IP nem senha de câmera; o bordo só "
    "detecta/comprime/envia; as rotas `/api/hd/*` seguem iguais para cliente e observador; a regra de "
    "encerramento continua valendo.\\n\\n"
    "Provas: `tests/e2e-pagina-unica-de-gravacoes.py` (**novo** — tela: um item de menu, dois blocos, "
    "filtro nos dois, o palco sobrevive ao ciclo de 5 s, PEDIR cria o pedido no lado terra, BAIXAR entrega "
    "o arquivo inteiro, as outras telas seguem funcionando, sem erro de javascript) e "
    "`tests/test-os-4-tipos-de-cliente.py` (**novo** — servidor de verdade: cada um dos 4 usuários entra e "
    "o que ele enxerga é medido — 1 / 2 / 3 embarcações, o observador com as embarcações de duas empresas "
    "e só radar/FLIR, e o HD do bordo escopado pelo vínculo), mais "
    "`tests/e2e-observador-do-radar.py`, `tests/e2e-tela-do-radar-hd-do-cliente.py`, "
    "`tools/regressao-0130.py` e `python -m unittest discover -s tests -p \\\"test_*.py\\\"`."
)


def ler(p: pathlib.Path) -> str:
    """Le' SEM traduzir fim de linha (CRLF tem de sobreviver)."""
    with open(p, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def sanidade() -> bool:
    _ok = True
    _s = ler(RAIZ / "tools" / "publicar-releases.py")
    for _precisa in (f'"{DEPOIS}": "**\\"Gravações\\" é uma página só',
                     f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"'):
        if _precisa not in _s:
            print("FALTA: " + _precisa[:60])
            _ok = False
    if f'"version": "{DEPOIS}"' not in ler(RAIZ / "desktop" / "package.json"):
        print(f"FALTA: desktop/package.json em {DEPOIS}")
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

# ---------------------------------------------------------------- sanidade
import ast  # noqa: E402

ast.parse(arq.read_text(encoding="utf-8"))
import json  # noqa: E402

json.loads(pkg.read_text(encoding="utf-8"))
print("OK ast.parse + json.loads")
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
