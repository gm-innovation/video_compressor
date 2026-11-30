#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.32.0 -> 0.33.0: nota de release, lista de versoes publicadas, `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

    python tools/_tmp_0330_bump.py              # aplica
    python tools/_tmp_0330_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.32.0"
DEPOIS = "0.33.0"

# ------------------------------------------------------------------------------- a nota (dono, 30/11/2026)
NOTA = (
    "**A tela de Gravacoes vira um DVR/NVR de verdade — e a regra J5 passa a valer.**\\n\\n"
    "Palavras do dono (30/11/2026, com a tela aberta): *\\\"essa tela de gravacoes nao e' o que buscamos, "
    "e o player nem funciona. o que precisamos e' de algo como um app de dvr ou nvr\\\"*. E o escopo que "
    "ele fixou na mesma conversa: *\\\"a visao de dvr/nvr e' apenas para o radar de oleo/flir, nao para "
    "cameras comuns\\\"* — o acervo de gravacoes e' do radar de oleo e da FLIR, ponto.\\n\\n"
    "**A linha do tempo (o que um NVR tem e a tela nao tinha).** Dois niveis, do jeito que o operador "
    "reconhece:\\n\\n"
    "- **o DIA:** as 24 horas numa regua; cada hora PREENCHE na proporcao dos minutos gravados daquela "
    "hora (a hora cheia e' uma barra cheia, a hora com poucos trechos e' uma barra curta) e a hora VAZIA "
    "fica visivelmente vazia. A hora de AGORA vem marcada. Ou seja: o olho ve' o buraco, nao so' o que "
    "existe;\\n"
    "- **os MINUTOS da hora escolhida:** 60 casas, uma por minuto. O minuto GRAVADO e' **clicavel** e "
    "**puxa aquele bloco do computador de captura** (a rota de sempre, `/api/hd/pedir`) e abre o player; "
    "o minuto sem gravacao e' **buraco** — esta' ali, marcado, e nao clica.\\n\\n"
    "O que alimenta a linha do tempo e' o catalogo que o bordo ja' publica (o `inicio` de cada bloco): "
    "**nada e' inventado** — hora sem bloco aparece como buraco e nao como \\\"gravado\\\". A prova olha a "
    "tela de verdade no Chromium (`tests/e2e-dvr-linha-do-tempo.py`): 24 barras, o \\\"agora\\\" marcado, 60 "
    "minutos, o minuto gravado clicavel, o buraco nao-clicavel, a troca de hora redesenha os minutos, o "
    "clique no minuto pede o trecho (POST de verdade, 201) e o player abre.\\n\\n"
    "**A regra J5 (a que o dono escreveu e o produto violava).** *\\\"só mantém na vps o que for gravado... "
    "quando ele desligar o sistema ou sair da tela os arquivos serão apagados\\\"*. A tela manda DUAS "
    "saidas no `pagehide` (a do \\\"encerrar\\\" da transmissao e a do \\\"sair\\\" da tela) e o lado terra guarda "
    "**uma por e-mail**; quando a que sobrevivia era a do \\\"encerrar\\\", o ramo fechava a transmissao e "
    "**nao apagava o arquivo gravado em terra** nem auditava `cliente_saiu_da_tela` — o arquivo do "
    "cliente ficava para tras na VPS. Agora os dois caminhos fazem o servico inteiro: apaga o que ele "
    "gravou, marca `gravacoes.apagada_em` (o HISTORICO fica — *\\\"sempre saber quais acoes foram tomadas e "
    "por quem\\\"*) e registra na trilha imutavel "
    "(`tests/test-j5-saida-da-tela-apaga-o-gravado.py`).\\n\\n"
    "**Metodo:** Reversa (padrao do dono, 30/11/2026) — prova vermelha antes do conserto. A prova do J5 "
    "foi rodada com a correcao **fora** do codigo: **4 de 5 checagens falham** (o arquivo nao e' apagado, "
    "`apagada_em` fica vazio e as duas auditorias nao existem) e **5 de 5 passam** com ela."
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
