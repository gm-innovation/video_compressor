#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.63.0 -> 0.64.0: rodada 035/D4 — o rele' do gravador e' POR CAMERA.

Dono, 08/12/2026 (17:12): *"a cam 1 nao transmite mais no player de transmissao ao vivo"* — MEDIDO no
bordo: `envios_mortos` 457, "USB Video (1)", "a camera nao abriu: pode estar em uso".

    python tools/_tmp_035b_bump.py              # aplica
    python tools/_tmp_035b_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import ast
import importlib.util
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
ANTES = "0.63.0"
DEPOIS = "0.64.0"

NOTA = """**A rodada 035/D4 — o rele' do gravador passa a ser POR CAMERA.** Este e' o pacote para o PC de captura.

**O defeito (medido no bordo, 08/12/2026 17:26).** O dono: *"a cam 1 nao transmite mais no player de transmissao ao vivo"* e *"o usb video 1 parou de transmitir quando começou a gravar no hd, talvez esteja em conflito"*. O retrato do bordo (`saude_bordo` 40734) respondeu: `envios_mortos[0]` = ingestao **457**, rotulo **USB Video (1)**, motivo **"a camera nao abriu: pode estar em uso por outro envio ou desconectada"** (17:12:16) — e o `hd_cameras` tem DUAS cameras.

**A causa.** O rele' do gravador (`gravacao_continua.fluxo_do_relay`/`url_do_relay`/`dono_da_camera`), criado em 27/11/2026 para UMA camera, comparava o que o vivo pedia com a camera DO PROCESSO (`camera_id()`) — nunca com a lista de cameras que gravam. Como a 032 pos DUAS cameras no `hd_cameras`, a segunda (`...-37f`, USB Video (1)) nao era reconhecida como do gravador: o vivo **abria o `dshow` direto**, o dispositivo estava com o GRAVADOR, e o envio morria. O rotulo "o envio caiu quando o servico foi reiniciado" na tela e' registro VELHO (16:01/16:18) — a retomada da 0.63.0 funcionou (2 dos 4 fluxos voltaram); o que faltava era isto.

**O conserto.** `fluxo_do_relay(cam)`, `url_do_relay(cam)` e `destino_do_relay(cam)` passam a aceitar a camera (sem argumento, respondem como sempre: o bordo de UMA camera nao muda); `dono_da_camera(alvo)` percorre `cameras_de_gravacao()` e reconhece QUALQUER camera gravada — comparando id do cadastro, `fluxo_id`, nome interno e caminho do rele'; `gravador_de_pe(nome)` passa a medir o laco DAQUELA camera; e o vivo (`ingestao._args_fonte_viva` e `_rele_do_gravador`) le' o rele' **daquela** camera em vez de abrir o dispositivo.

**O que a prova mede.** `tests/test-o-do-gravador-e-por-camera.py` (blocos A-E): o rele' da segunda camera e' um caminho DIFERENTE (`gravador-usb-video-1` vs `gravador-radar-de-oleo`); o vivo da segunda le' o rele' dela; quem nao grava nao tem rele'; gravador daquela camera fora do ar = volta a abrir o dispositivo; e sem argumento tudo responde como antes. VERMELHO no codigo de ontem, verde agora. A prova do rele' original (`test-rele-do-gravador-e-supervisor.py`, com ffmpeg e mediamtx de verdade) continua verde.

**O que NAO muda.** O gravador (ele ja' roda uma instancia por camera e publica um rele' por instancia), o painel do bordo (033), o trecho por camera (034) e a retomada (035/D1-D3, na 0.63.0). O sistema NAO usa LLM. Nada de camera/DVR entra no admin.

**Aberto (P0, nao medido):** a "agulha da fita" instavel (D5) — a sonda no navegador real parou no login do app.

**Fonte:** feature Reversa `035-o-envio-que-volta-sozinho` (requirements revisado, roadmap e actions)."""


def ler(p):
    with open(p, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def escrever(p, t):
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(t)


def sanidade() -> bool:
    ok = True
    s = ler(RAIZ / "tools" / "publicar-releases.py")
    for cond, msg in ((f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"' in s, "VERSOES_PUBLICADAS"),
                      (f'"{DEPOIS}": "' in s, f"a nota {DEPOIS}"),
                      (f'"version": "{DEPOIS}"' in ler(RAIZ / "desktop" / "package.json"), "package.json"),
                      ((RAIZ / "VERSION").read_text(encoding="utf-8").strip() == DEPOIS, "VERSION")):
        if not cond:
            print("FALTA:", msg)
            ok = False
    return ok


if "--verificar" in sys.argv:
    print("CONFERIDO" if sanidade() else "INCOMPLETO")
    raise SystemExit(0 if sanidade() else 1)

arq = RAIZ / "tools" / "publicar-releases.py"
src = ler(arq)
escapada = json.dumps(NOTA, ensure_ascii=False)[1:-1]
anc = "NOTAS = {" + NL
assert src.count(anc) == 1, "ancora NOTAS"
if f'"{DEPOIS}": ' not in src:
    src = src.replace(anc, anc + f'    "{DEPOIS}": "{escapada}",{NL}', 1)
anc2 = f'VERSOES_PUBLICADAS = ("{ANTES}"'
assert src.count(anc2) == 1 or f'VERSOES_PUBLICADAS = ("{DEPOIS}"' in src, "ancora VERSOES"
if f'VERSOES_PUBLICADAS = ("{DEPOIS}"' not in src:
    src = src.replace(anc2, f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"', 1)
escrever(arq, src)
pkg = RAIZ / "desktop" / "package.json"
t = pkg.read_text(encoding="utf-8")
if f'"version": "{DEPOIS}"' not in t:
    assert t.count(f'"version": "{ANTES}"') == 1, "ancora version"
    escrever(pkg, t.replace(f'"version": "{ANTES}"', f'"version": "{DEPOIS}"', 1))
escrever(RAIZ / "VERSION", DEPOIS + "\n")
ast.parse(ler(arq))
json.loads(pkg.read_text(encoding="utf-8"))
spec = importlib.util.spec_from_file_location("pr_", arq)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
assert "\n" in m.NOTAS.get(DEPOIS, ""), "nota sem quebra real"
print(f"OK nota com {len(m.NOTAS[DEPOIS].splitlines())} linhas")
sys.exit(0 if sanidade() else 1)
