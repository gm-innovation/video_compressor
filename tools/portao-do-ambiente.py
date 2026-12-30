#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PORTÃO DO AMBIENTE DO PACOTE — o instalador não distribui credencial de bordo (075 D15/RN-35).

Ordem do dono (29/12/2026): *"instalador sai sem token e sem embarcação embutidos, com portão no build …
porque quem baixa o instalador leva essa credencial"*.

Dois modos:

    python tools/portao-do-ambiente.py --filtrar <origem.json> <destino.json>
        Escreve o ambiente do pacote SEM `LECSOR_TOKEN_INGESTAO` e SEM `LECSOR_EMBARCACAO` (o resto —
        Supabase, lado terra — passa, porque não é credencial de bordo). O token nasce na ATIVAÇÃO pela
        chave (`/api/diretorio/token`).

    python tools/portao-do-ambiente.py <arquivo.json>
        Confere o que o build VAI empacotar: **rc=1** (e a mensagem escrita) se o arquivo levar token de
        ingestão ou embarcação. É o portão: o build para em vez de distribuir a credencial.

Nenhum VALOR de token é impresso — só os nomes das chaves, quando presente.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

CREDENCIAIS = ("LECSOR_TOKEN_INGESTAO", "LECSOR_EMBARCACAO", "LECSOR_TOKEN_ORIGEM")


def filtrar(origem: Path, destino: Path) -> int:
    try:
        dados = json.loads(origem.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"portao do ambiente: nao consegui ler {origem} ({type(e).__name__}: {e})")
        return 1
    if not isinstance(dados, dict):
        print(f"portao do ambiente: {origem} nao e' um objeto JSON")
        return 1
    fora = [k for k in CREDENCIAIS if k in dados]
    for k in fora:
        dados.pop(k, None)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"portao do ambiente: {destino.name} escrito sem {', '.join(fora) if fora else 'nada a tirar'} "
          f"({len(dados)} chave(s) de infraestrutura preservada(s))")
    return 0


def conferir(arquivo: Path) -> int:
    if not arquivo.exists():
        print(f"portao do ambiente: {arquivo} nao existe (nada empacotado — ok)")
        return 0
    if arquivo.stat().st_size == 0:
        return 0
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"portao do ambiente: {arquivo} nao e' JSON valido ({type(e).__name__}: {e})")
        return 1
    if not isinstance(dados, dict):
        return 0
    dentro = [k for k in CREDENCIAIS if str(dados.get(k) or "").strip()]
    if dentro:
        print(f"portao do ambiente: RECUSADO — {arquivo} leva {', '.join(dentro)} (credencial de bordo). "
              f"O pacote nao pode distribuir isto: quem baixa o instalador levaria a credencial.")
        return 1
    print(f"portao do ambiente: {arquivo.name} sem credencial de bordo — pode empacotar")
    return 0


def principal(argv: list[str]) -> int:
    if len(argv) >= 4 and argv[1] == "--filtrar":
        return filtrar(Path(argv[2]), Path(argv[3]))
    if len(argv) >= 2 and argv[1] != "--filtrar":
        return conferir(Path(argv[1]))
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(principal(sys.argv))
