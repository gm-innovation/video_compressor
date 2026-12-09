#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.65.0 -> 0.66.0: rodada 037 — o nome da camera no seletor e a agulha da fita (medida).

    python tools/_tmp_037_bump.py              # aplica
    python tools/_tmp_037_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import ast
import importlib.util
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
ANTES = "0.65.0"
DEPOIS = "0.66.0"

NOTA = """**A rodada 037 — o nome da camera no seletor e a agulha da fita (medida).** Este e' o pacote do lado TERRA (a tela do cliente e' servida pela VPS).

**O pedido (dono, 09/12/2026, verbatim).** *"'a unica lacuna segue declarada: a agulha da fita (D5/035) e o nome cru no seletor.' trabalhe nisso agora"* — as DUAS lacunas que a rodada 036 declarou fora de escopo.

**O nome da camera no seletor (L1).** O seletor da tela de Gravacoes mostrava o ID DO DISPOSITIVO: `cam-device-pnp-usb-vid-534d-pid-2109-mi-00-6-37f` — o dono nao reconhece a camera por esse texto. A causa (medida no codigo): o id `cam-<slug>` nasce da VARREDURA do bordo (`ground/varredura_do_bordo.py`, o `seletor` do DirectShow). O bordo JA publica o rotulo amigavel no catalogo (`resumo.camera_rotulo`, "USB Video (1)") e o app JA o usava nas LISTAS (`rotuloDe`, `app/app.js:42`); o SELETOR e' que montava o texto pelo mapa de TIPOS (`NOMES_DE_TIPO[k] || k`) — e, quando o bordo publica o id do dispositivo como tipo, o `|| k` mostrava o id. Agora o seletor le' o NOME do catalogo (`nomeDoCatalogo`, a mesma fonte da lista). O VALOR da opcao continua o tipo (o filtro do cliente nao muda). Uma fonte de nome so' para a tela toda.

**A agulha da fita (L2) — agora MEDIDA.** A agulha nunca tinha sido medida na tela real (a sonda parou no login). A prova a mede nos DOIS regimes, na tela real: **B1** — um clique na fita poe a agulha na mao do usuario e o filme NAO a puxa de volta (desvio maximo medido em 4 s: **0,000 s** de fita, contra o pulo de um quadro de antes da 021); **B2** — com o bloco na tela e o `<video>` tocando, a agulha ACOMPANHA o video (medido apenas quando o navegador realmente toca; sem tocar, a medida sai como "NAO MEDIDA" — nunca "OK", regra dura do repo).

**A prova.** `tests/test-o-nome-da-camera-e-a-agulha.py`, na tela real (Chromium + API local + SQLite, 2 cameras com `camera_rotulo` e 241 blocos cada): **VERMELHO** no codigo de 0.65.0 (o seletor lia `usb-video-1` / `Radar de oleo` do mapa de tipos) e **verde** agora. Deixa a MEDICAO da agulha impressa. Nao deixa erro de JavaScript.

**O que NAO muda.** Nada no bordo (esta rodada e' so a tela). O catalogo, o pedido de trecho, as abas, a fita e o player seguem iguais. O sistema NAO usa LLM.

**Fonte:** feature Reversa `037-o-nome-da-camera-e-a-agulha` (requirements, roadmap, actions, audit)."""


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
