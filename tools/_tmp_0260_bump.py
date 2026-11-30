#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.25.0 -> 0.26.0: nota de release, lista de versoes publicadas e desktop/package.json.

Nada aqui e' "mecanico": o script confere cada ancoragem e ABORTA se achar diferente do esperado.

    python tools/_tmp_0260_bump.py              # aplica
    python tools/_tmp_0260_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.25.0"
DEPOIS = "0.26.0"

# ---------------------------------------------------------------- a nota (pedido do dono, 26/11/2026)
NOTA = (
    "**O HD full-time do radar acha o dispositivo sozinho — pelo TIPO que o admin escolheu ou pelo NOME "
    "que ele criou em terra — e, quando nao acha, diz o MOTIVO nas duas telas.**\\n\\n"
    "Pedido do dono (26/11/2026): \\\"está gravando o radar de óleo a bordo ou não? consigo ou não visualizar "
    "as gravações em terra?\\\" e, em seguida, \\\"tem dispositivo sim, ele precisa detectar pelo nome que eu "
    "crio em terra ou pelo tipo que é selecionado do app do admin\\\". Decisoes dele: **(1)** o TIPO que "
    "escolho no admin (radar de oleo) manda — o bordo acha o dispositivo sozinho; **(2)** se houver mais de "
    "um, vence a UNICA camera marcada como radar de oleo; **(3)** se nada casar, NAO gravar e mostrar o "
    "motivo na tela (bordo e terra).\\n\\n"
    "**1. Fim do `LECSOR_HD_DISPOSITIVO` (o gravador nao dependia de ninguem).** O gravador continuo "
    "exigia uma variavel de ambiente que NINGUEM definia: a tela do bordo ficava \\\"Gravação full-time: "
    "ligada — radar, 0 bloco(s)\\\" para sempre e nao havia pista nenhuma do porque. Agora o bordo resolve o "
    "dispositivo em tres passos, na ordem das decisoes do dono: **(1)** o **tipo** — a camera marcada como "
    "`radar` no cadastro decide o dispositivo, casando pelo **id estavel** do aparelho (o mesmo que a "
    "varredura usa, o `@device_pnp_...`); **(2)** o **nome** — sem casar pelo id (placa nova), vale o nome "
    "que o admin deu a camera em terra; **(3)** nada casou → **nao ha' dispositivo** e a resposta carrega o "
    "**motivo** (nomeia a camera e lista o que o bordo viu naquela maquina). O `LECSOR_HD_DISPOSITIVO` "
    "continua valendo, mas agora e' o que sempre devia ter sido: **ajuste de bancada/tecnico** (origem "
    "`env`), nunca um pre-requisito escondido.\\n\\n"
    "**2. O motivo aparece nas DUAS telas (bordo e terra).** A pagina do bordo ganhou a linha "
    "**\\\"Dispositivo do HD\\\"** dizendo qual aparelho serve o HD e **por onde ele foi achado** (o tipo, o "
    "nome, o cadastro ou o ajuste de bancada) — e, quando nao ha' nenhum, escreve o **motivo** em vez de "
    "mostrar \\\"ligada\\\" como se estivesse gravando; a linha da gravacao full-time tambem passou a dizer "
    "**desde quando** e' o ultimo bloco (\\\"nenhum bloco ainda\\\" quando nao ha' nenhum). Na tela do "
    "cliente, o catalogo do HD que o bordo publica carrega o **motivo medido a bordo**, e o bloco de "
    "gravacoes escreve ele — o cliente para de ler um \\\"nenhum trecho\\\" que nao explica nada.\\n\\n"
    "**3. A escolha do admin aplicada a mao vence o palpite da varredura.** Se o aparelho deste HD ja' foi "
    "apontado nesta maquina (`config_local`), esse apontamento e' respeitado (origem `cadastro`) — a "
    "varredura nao briga com a decisao tomada.\\n\\n"
    "Provado por `tests/test-o-hd-acha-o-dispositivo-do-radar.py` (o tipo manda · o nome resolve · nada "
    "casa -> motivo · sem radar no cadastro -> motivo · o apontamento a mao vence · a variavel de bancada "
    "ainda vale · e o motivo medido a bordo chega inteiro no catalogo do cliente), mais "
    "`tests/e2e-pagina-unica-de-gravacoes.py` (a tela de terra escreve o motivo quando o catalogo vem sem "
    "trecho nenhum), `tools/regressao-0130.py` e `python -m unittest discover -s tests -p \\\"test_*.py\\\"`."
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
