#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.64.0 -> 0.65.0: rodada 036 — a troca de camera avisa (e "camara" vira "camera").

    python tools/_tmp_036_bump.py              # aplica
    python tools/_tmp_036_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import ast
import importlib.util
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
ANTES = "0.64.0"
DEPOIS = "0.65.0"

NOTA = """**A rodada 036 — a troca de camera avisa (e "camara" vira "camera").** Este e' o pacote do lado TERRA (a tela do cliente e' servida pela VPS).

**O pedido (dono, 09/12/2026, com dois prints, verbatim).** *"quando eu seleciono uma camera (e e camera, nao camara), e depois seleciono outra, fica aparecendo ainda a primeira na tela sem nenhum aviso, entao parece que nao funcionou, mas demora um pouco pra outra entrar, dessa forma o usuario pensa que nao esta funcionando, precisa ter algo que mostre o usuario que o comando esta em execussao. corrija a grafia de camara para camera"*.

**A causa (medida no codigo).** O `change` do seletor `#hd-camera` (`app/app.js:3174` na 0.64.0) trocava `S.cameraDoHd` e redesenhava, mas **nao fechava o trecho aberto** — a troca de ABA ja fechava (a regra "o trecho pertence a fita", `:3184`). O player desenha a partir de `S.tocando`: o quadro da camera ANTERIOR ficava na tela, sem nenhum aviso. O unico texto de estado que existia (`pintaEstadoDoTrecho`) e' do trecho, nao da troca.

**O conserto.** Trocar de camera FECHA o trecho aberto (a mesma regra da troca de aba): o palco volta ao estado "clique na fita" e nenhum quadro da camera anterior sobra. Entra o **aviso de trabalho em andamento** (`mostrarTrabalhando`/`esconderTrabalhando`) no palco do trecho, com `role="status"` + `aria-live="polite"` (o leitor de tela anuncia), nomeando a camera escolhida e **sumindo sozinho** em 1,5 s — `app/app.js` + `fronts/vms.css`. Os controles de DIA (anterior/proximo/hoje/o campo) usam o mesmo aviso. O `.estado-trecho` ganha `role="status"`. E a grafia: `app/index.html:94`, `camara` -> `camera` (era a unica ocorrencia no repo).

**A prova.** `tests/test-a-troca-de-camera-avisa.py`, na tela real (Chromium + API local + DUAS cameras publicadas): a troca FECHA o trecho e nenhum `<video>` carregado da camera anterior sobra no palco; o aviso aparece VISIVEL nomeando a camera, com `role="status"`, e sai sozinho; a troca NAO faz requisicao (o catalogo e' do cliente); e o rotulo do seletor diz "camera". **VERMELHO** no codigo de 0.64.0 (12 falhas, incluindo "o trecho aberto FECHOU na troca: continuava aberto") e **verde** agora. Nao deixa erro de JavaScript.

**O que NAO muda.** Nada no bordo (esta rodada e' so tela). O catalogo, o pedido de trecho, as abas, a fita e o player seguem iguais. O sistema NAO usa LLM.

**Aberto (fora de escopo, declarado):** a "agulha da fita" (D5 da 035, ainda nao medida) e o NOME CRU que o seletor mostra quando o bordo publica o id da camera como `resumo.camera` (`cam-device-pnp-...`).

**Fonte:** feature Reversa `036-a-troca-de-camera-avisa` (requirements, roadmap, actions, audit)."""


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
