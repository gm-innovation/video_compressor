#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.28.1 -> 0.29.0: nota de release, lista de versoes publicadas, `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

    python tools/_tmp_0290_bump.py              # aplica
    python tools/_tmp_0290_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.28.1"
DEPOIS = "0.29.0"

# ------------------------------------------------------------------------------- a nota (dono, 27/11/2026)
NOTA = (
    "**O gravador do HD do radar estava sendo MORTO pelo proprio app — e o vivo da mesma camera nao "
    "subia. Agora o gravador e' o dono da camera: ele publica o fluxo que ja' comprimiu e o vivo le' "
    "dali.**\n\n"
    "Palavras do dono no app de captura (27/11/2026): *\"radar - parado - 5 bloco(s) no HD - a gravacao "
    "full-time esta' ligada (desejo do admin), mas o gravador NAO esta' de pe'\"*.\n\n"
    "A causa foi fechada por MEDICAO, nos dois logs que ele mandou:\n\n"
    "```\n"
    "gravador.log     -> 5 execucoes do ffmpeg, as 5 terminando em: Exiting normally, received signal 15\n"
    "gravacao-continua -> o laco subiu 13:20:08 (pid 12096), reergueu o ffmpeg 5x em 19 s e MORREU CALADO\n"
    "```\n\n"
    "Quem matava era o proprio produto: `liberar_camera()` (`ground/ingestao.py`) derruba por `SIGTERM` "
    "(= signal 15) qualquer processo com `video=<camera>` na linha de comando — e o ffmpeg do gravador "
    "abre a MESMA camera do radar. As 5 mortes (16:20:11Z→16:20:31Z) aconteceram ANTES da primeira ordem "
    "do cliente (16:20:44Z): o app ja' derrubava o gravador tentando subir a camera sozinho, e cada morte "
    "deixava um bloco de ~1 s (5 blocos = 1 749 888 B, exatamente o retrato publicado).\n\n"
    "O que passa a valer: o GRAVADOR e' o dono unico da camera do radar (ele a segura 24h). O mesmo "
    "encode dele vai para DOIS destinos (muxer `tee`): o BLOCO no HD e o RELE' no mediamtx local "
    "(`gravador-<fluxo>`, SRT); quando o cliente pede o vivo da MESMA camera, o envio LE' o rele' por "
    "RTSP em vez de abrir o dispositivo. O caminho do rele' fica de FORA do repasse para terra — o "
    "gravador publica 24h por dia e repassar isso mandaria a banda embora sem ninguem pedindo. Um "
    "SUPERVISOR (`_gravador_em_loop`) reergue o laco sempre que ele morre com o desejo do admin ligado "
    "(foi o que faltou as 13:20:29), e o `liberar_camera` NAO encosta mais no gravador (exclui o laco, "
    "os filhos dele e o modulo de gravacao).\n\n"
    "**A mesma rodada fecha o defeito da qualidade (dono, 3ª vez):** \"em admin>empresas e configuracao, "
    "quando altero a qualidade e aplico, ela nao persiste, retorna a anterior\". Medido no banco de "
    "producao: a publicacao grava (`alvo_kbps` v7 = 500) e o bordo aplica (`config_aplicada_bordo` v7 = "
    "500), mas `cameras.alvo` do lado TERRA ficava VAZIO nas 9 cameras — quem escreve esse campo e' o "
    "`aplicar_config_local()` do PC de captura, e o unico caminho do bordo para o terra (o anuncio) nao "
    "levava o alvo. O menu caia no 1o item (\"3000 kbps (padrao do produto)\") e parecia que a escolha "
    "nao tinha sido guardada. Agora o bordo conta o `alvo` no estado real (e o terra guarda em "
    "`cameras.alvo`) e o menu do admin le' a config PUBLICADA.\n\n"
    "Provado: `tests/test-rele-do-gravador-e-supervisor.py` (o ffmpeg e o mediamtx DO PRODUTO com o spec "
    "DO PRODUTO: o bloco sai no HD **e** o rele' fica no ar sendo lido por RTSP ENQUANTO grava; o "
    "`mediamtx.yml` do produto nao repassa o caminho do rele'; o PowerShell da liberacao nao encosta no "
    "gravador; o supervisor reergue o laco e nao duplica o que ja' esta' de pe'), "
    "`tests/test-alvo-do-bordo-chega-no-terra.py`, a secao nova da "
    "`tests/e2e-qualidade-e-teto-em-empresas.py` (publica 3000 e o menu CONTINUA em 3000), a secao 10 da "
    "`tests/test-escolha-do-disco-e-cota-do-hd.py` (o bloco continua MP4 fragmentado e, com "
    "`LECSOR_HD_RELAY=0`, a forma antiga segue valendo) — mais `tools/regressao-0130.py` e "
    "`python -m unittest discover -s tests -p \"test_*.py\"`."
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
