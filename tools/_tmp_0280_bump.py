#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.27.1 -> 0.28.0: nota de release, lista de versoes publicadas, `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

    python tools/_tmp_0280_bump.py              # aplica
    python tools/_tmp_0280_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.27.1"
DEPOIS = "0.28.0"

# ------------------------------------------------------------------------------- a nota (dono, 27/11/2026)
NOTA = (
    "**A telemetria do PC de captura aparece no dashboard do admin (disco e rede), o admin escolhe QUAL "
    "disco e QUANTO dele grava, e o trecho gravado da' play com barra de linha do tempo — sem digitar data "
    "e hora.**\n\n"
    "O dono, com a tela na mao (27/11/2026): \\\"a telemetria do pc de captura precisa estar evidente no "
    "dashboard do admin, note que nao tem disco e nem rede\\\", \\\"precisamos definir qual disco e quanto "
    "dele sera' utilizado para gravacao\\\", \\\"preciso poder selecionar data e hora, nao ter que digitar\\\" "
    "e \\\"nao aparece nada para dar play na gravacao, eu deveria poder dar play e ver em tempo real com "
    "barra de linha do tempo\\\".\n\n"
    "**1. Disco e rede no cartao.** A regua do \\\"HD do radar\\\" apontava para uma variavel de ambiente "
    "(`LECSOR_HD_DIR`) que **ninguem define no app instalado** — por isso o cartao do admin mostrava \\\"HD do "
    "radar —\\\". Agora a medida sai do diretorio de gravacao DE VERDADE "
    "(`gravacao_continua.diretorio()`, que ja' obedece a escolha do admin) e a linha do disco (livre/total/"
    "usado/cota) e a da rede (subindo/baixando agora) viajam no item da frota e aparecem no cartao da "
    "embarcacao.\n\n"
    "**2. Qual disco e quanto dele.** A escolha mora em **lugar fixo** (`ground/hd/config.json`) — se "
    "morasse no disco escolhido, trocar de disco apagaria a propria escolha. A cota entra em **GB** e vira "
    "um **segundo limite do anel** (alem da reserva de sistema): o bloco mais antigo sai primeiro. Com **um "
    "disco so'** nao ha' seletor (a tela diz que grava nele); com **dois ou mais** aparece a lista dos "
    "discos **medidos pelo PC de captura** (nada de digitar caminho) e a escolha vai para o bordo pelo mesmo "
    "caminho da gravacao continua — o lado terra **nunca** abre conexao para o bordo. Disco que nao existe "
    "nesta maquina e' RECUSADO, e **nada ja' gravado e' movido ou apagado**.\n\n"
    "**3. Data e hora sem digitar.** A faixa de periodo perdeu os dois `<input type=\\\"datetime-local\\\">` e "
    "ganhou **dia** por calendario, **hora** e **minuto** por lista, quatro **atalhos** (ultimos 30 min, "
    "ultimas 2 h, hoje, ontem) e \\\"ver tudo\\\".\n\n"
    "**4. Play do trecho, com linha do tempo.** Aqui ha' um achado que vale registrar: o bloco passou a sair "
    "**MP4 FRAGMENTADO**, e o `-movflags` colocado **antes** do `-f segment` **nao chega** ao muxer mp4 — "
    "medido, o arquivo saia `ftyp,free,mdat,moov` (indice no FIM) e o prefixo era **ilegivel** para o "
    "ffprobe; a forma que funciona e' `-segment_format_options movflags=+frag_keyframe+empty_moov+"
    "default_base_moof`, e entao o bloco sai `ftyp,moov,moof,mdat` e o ffprobe **le' 73 dos 120 quadros** do "
    "bloco cortado em 60% (o que ja' teria chegado do bordo) — e' o que faz existir o play \\\"enquanto "
    "chega\\\". A rota `/api/hd/tocar` serve o arquivo que **cresce**, com `Range`, e a tela mostra o "
    "`<video>` com **linha do tempo continua** (um segmento por bloco, buracos visiveis, fim = \\\"agora\\\", "
    "emenda no proximo trecho) sem recriar o player.\n\n"
    "Provado por `tests/e2e-saude-do-bordo-no-admin.py` (secoes 9 e 10: o cartao escreve o disco e a rede "
    "medidos e o admin escolhe a cota), `tests/test-escolha-do-disco-e-cota-do-hd.py` (**novo**: padrao, "
    "escolha do admin, disco inexistente recusado, cota fora da faixa recusada, o anel obedece a cota e a "
    "reserva, `LECSOR_HD_DIR` vencendo como override de bancada, a regua da saude e o resumo), "
    "`tests/e2e-play-do-trecho-e-seletor-sem-digitar.py` (**novo**: zero campo de digitacao na faixa, 2 "
    "calendarios + 4 listas, atalho preenchendo as duas pontas, linha do tempo com um segmento por bloco, o "
    "botao \\\"ver\\\" abrindo o player, 200 com o tamanho exato e `Range` 206) e "
    "`tests/e2e-tamanho-fixo-dashboards-e-telemetria.py` (os dois dashboards e os 4 cartoes do bordo), mais "
    "`tools/regressao-0130.py` e `python -m unittest discover -s tests -p \\\"test_*.py\\\"`."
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
