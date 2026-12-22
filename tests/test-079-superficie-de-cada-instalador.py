#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""079 — a superficie de cada instalador existe no mapa do app (o defeito "nao esta abrindo o app terra").

MEDIDO em 22/12/2026, rodando o `LECSOR-Terra-0.79.0-x64.exe` (dono: "nao esta abrindo o app terra"):

    (node:...) UnhandledPromiseRejectionWarning: TypeError: Cannot read properties of undefined
    (reading 'titulo')   at abrir (…\\app.asar\\main.js:300:40)

O `construir-instaladores.sh` grava a superficie no pacote (`--config.extraMetadata.superficie`), o
`main.js:131` faz `config.abrirAoIniciar = [SUPERFICIE]` e o `abrir()` le `SUPERFICIES[nome].titulo`. Com a
superficie `terra` FORA do mapa, `SUPERFICIES['terra']` e' `undefined` e nenhuma janela abre — em silencio.

Esta prova le' os DOIS lados e cobra que casem, para nenhum instalador voltar a nascer mudo:
  (1) as superficies que o build usa (o 2o argumento de `construir "<nome>" <superficie> <papel> <id> <leva>`);
  (2) as superficies do mapa `SUPERFICIES` do `main.js`;
  (3) os papeis do `papeis.json`.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
MAIN = (RAIZ / "desktop" / "main.js").read_text(encoding="utf-8")
BUILD = (RAIZ / "desktop" / "construir-instaladores.sh").read_text(encoding="utf-8")
PAPEIS = json.loads((RAIZ / "desktop" / "papeis.json").read_text(encoding="utf-8"))

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


# (2) as superficies do mapa
bloco = re.search(r"const SUPERFICIES = \{(.*?)\n\};", MAIN, re.S)
if not bloco:
    print("  FALHA nao achei o mapa SUPERFICIES no main.js")
    sys.exit(1)
no_mapa = set(re.findall(r"^\s{2}(\w+):\s*\{", bloco.group(1), re.M))

# (1) as superficies que o build grava nos pacotes
no_build = set(re.findall(r'construir\s+"[^"]+"\s+(\w+)\s+(\w+)\s+(\w+)\s+(\w+)', BUILD))
linhas_build = re.findall(r'construir\s+"([^"]+)"\s+(\w+)\s+(\w+)\s+(\w+)\s+(\w+)', BUILD)
print(f"  build monta: {[(n, s, p) for n, s, p, _i, _a in linhas_build]}")
print(f"  mapa SUPERFICIES: {sorted(no_mapa)}")
print(f"  papeis.json: {sorted(PAPEIS)}")

for nome, superficie, papel, _id, _leva in linhas_build:
    ok(superficie in no_mapa, f'instalador "{nome}": superficie `{superficie}` existe no mapa SUPERFICIES')
    ok(papel in PAPEIS, f'instalador "{nome}": papel `{papel}` existe no papeis.json')

# o caso do defeito, nomeado: o executavel do terra tem de ter com quem abrir
ok("terra" in no_mapa, "a superficie `terra` (a do instalador do lado terra) esta no mapa")
t = re.search(r"^\s{2}terra:\s*\{[^}]*rota:\s*'([^']+)'", bloco.group(1), re.M)
ok(bool(t), "a superficie `terra` declara uma rota")
if t:
    # 073 Bloco B (22/12/2026): o app do lado terra NAO abre mais a entrada (e-mail/senha) nem pede IP —
    # ele abre a TELA DA CHAVE. A entrada do terra passa a ser o painel desta maquina depois de ativada.
    ok(t.group(1) == "/licenca",
       f"a superficie `terra` abre a TELA DA CHAVE (rota medida: {t.group(1)})")

# e o guard de verdade: a superficie do build nunca pode faltar no mapa
faltando = {s for _n, s, _p, _i, _a in linhas_build} - no_mapa
ok(not faltando, f"nenhuma superficie do build ficou de fora do mapa (faltando: {sorted(faltando) or 'nenhuma'})")

print("\nRESULTADO:", "tudo passou" if not falhas else f"{len(falhas)} falha(s): " + " | ".join(falhas))
sys.exit(1 if falhas else 0)
