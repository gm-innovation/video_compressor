#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.62.0 -> 0.63.0: rodada 035 — o envio que caiu com o reinicio volta sozinho.

Dono, 08/12/2026: *"a cam 1 nao transmite mais no player de transmissao ao vivo"*. O servico do bordo
subia, marcava os fluxos cujo ffmpeg morreu (o reinicio do app) e NAO os religava.

    python tools/_tmp_035.py              # aplica
    python tools/_tmp_035.py --verificar  # so' confere
"""
from __future__ import annotations

import ast
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
ANTES = "0.62.0"
DEPOIS = "0.63.0"

NOTA = """**A rodada 035 — o envio que caiu com o reinicio volta sozinho.** Este e' o pacote para o PC de captura.

**O defeito.** O dono: *"a cam 1 nao transmite mais no player de transmissao ao vivo"*. A medicao do lado terra (`ingestoes`, 16:26:45) mostrou os QUATRO fluxos da `bancada` em `parado` com o erro "o envio caiu quando o servico foi reiniciado" — a `USB Video (1)` (a cam 1) inclusive, e era a unica que nunca tinha medido bitrate/fps.

**A causa.** `ground/ingestao.py::limpar_vivos_mortos()`, que roda quando o servico do bordo sobe, encontra o ffmpeg morto (o reinicio do app) e **so marca** o fluxo como parado — nao existe passada que o **retome**. O que o admin tinha no ar nao voltava sozinho.

**O conserto.** Na mesma subida, o MESMO fluxo e' religado pela receita guardada na propria linha: a `fonte` (`dshow:<dispositivo>` / `rtsp:<endereco>` / `radar:<arquivo>:<modo>:<taxa>`), o alvo, o rotulo, a camera e o fps — a MESMA chamada do `ao_vivo`. Quem o usuario PAROU na mao fica parado (`parar()` grava `parado`, e a passada so' olha `no_ar`/`iniciando`); linha sem receita so' avisa no log e nao derruba as outras. A retomada roda em segundo plano no boot (ela mede SSIM de cada fluxo e nao pode atrasar a tela).

**O que a prova mede.** `tests/test-o-envio-que-volta-sozinho.py` (16 provas): com uma `ingestoes` de verdade, o fluxo que estava no ar com processo morto e' retomado com a fonte/o alvo/o rotulo da linha; o parado na mao e o que esta vivo NAO sao tocados. VERMELHO antes (a retomada nao acontecia) e verde depois.

**O que NAO muda.** O gravador (032), o painel do bordo (033) e o trecho por camera (034). Nao ha' conflito de dispositivo com a gravacao: o vivo ja' le' o rele' do gravador (`_rele_do_gravador`) em vez de abrir o `dshow`. O sistema NAO usa LLM. Nada de camera/DVR entra no admin.

**Aberto (P0, nao medido):** a "agulha da fita" instavel, que pede sonda no navegador real antes de mexer.

**Fonte:** feature Reversa `035-o-envio-que-volta-sozinho`."""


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
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("pr_", arq)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
assert "\n" in m.NOTAS.get(DEPOIS, ""), "nota sem quebra real"
print(f"OK nota com {len(m.NOTAS[DEPOIS].splitlines())} linhas")
sys.exit(0 if sanidade() else 1)
