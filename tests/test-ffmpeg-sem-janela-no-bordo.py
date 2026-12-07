#!/usr/bin/env python3
"""NENHUMA JANELA DE CONSOLE NO WINDOWS (dono, 07/12/2026) — a prova.

Dono: *"a última versão está causando um problema, o terminal fica abrindo e fechando… desinstalei o app
e parou"*. Medido: em `ground/` são 45 chamadas `subprocess.Popen/run/check_output` e só UMA escondia a
janela (`creationflags=CREATE_NO_WINDOW`, em `ground/gravacao.py`). No Windows, cada chamada sem essa
flag abre e fecha uma janela de console — e o `ffmpeg`/`ffprobe` são chamados o tempo todo (a saúde do
bordo roda `ffmpeg -version` a cada retrato).

O que esta prova trava:
  1) TODO módulo de `ground/` que chama `subprocess` importa `sem_janela` (a varredura estática);
  2) `no Windows`, o `sem_janela` troca o `subprocess.Popen` por um que injeta
     `creationflags=CREATE_NO_WINDOW` + `startupinfo` escondido — e o `run`/`check_output` passam por ele;
  3) `fora do Windows` (a VPS) NADA muda — o `subprocess` fica intocado;
  4) o `desktop/servidor.js` não deixa o `spawnSync` do `temAnalise` abrir janela (`windowsHide: true`).

    python tests/test-ffmpeg-sem-janela-no-bordo.py
"""
from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
falhas: list[str] = []
CHAMADA = re.compile(r"subprocess\.(Popen|run|check_output|check_call|call)\(")


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def varredura_dos_modulos() -> None:
    """1) todo módulo do ground que chama subprocess tem que carregar o `sem_janela`."""
    print("== 1. a varredura: quem chama subprocess carrega o sem_janela")
    modulos = [f for f in sorted(GROUND.glob("*.py")) if f.name != "sem_janela.py"]
    sem_import: list[str] = []
    com_chamada = 0
    for f in modulos:
        txt = f.read_text(encoding="utf-8")
        if not CHAMADA.search(txt):
            continue
        com_chamada += 1
        if not re.search(r"^import sem_janela\b", txt, re.M):
            sem_import.append(f.name)
    exigir(com_chamada > 0, f"há módulos de ground/ chamando subprocess ({com_chamada} deles)")
    exigir(not sem_import, f"todos carregam o `sem_janela` — faltam: {sem_import}")
    # o defeito que o dono viu: 45 chamadas e 1 escondida
    escondidas = sum(1 for f in modulos if "CREATE_NO_WINDOW" in f.read_text(encoding="utf-8"))
    print(f"     (módulos com subprocess: {com_chamada}; com a flag na mão: {escondidas} — os demais ficam "
          f"cobertos pelo `sem_janela`)")

    # o próprio sem_janela tem que injetar as duas coisas
    fonte = (GROUND / "sem_janela.py").read_text(encoding="utf-8")
    exigir("CREATE_NO_WINDOW" in fonte and "STARTF_USESHOWWINDOW" in fonte and "SW_HIDE" in fonte,
           "o sem_janela injeta `CREATE_NO_WINDOW` + `startupinfo` com `SW_HIDE`")
    exigir('if os.name != "nt":' in fonte and "return False" in fonte,
           "fora do Windows o sem_janela não faz nada (a VPS não muda)")


def comportamento_do_esconderijo() -> None:
    """2 e 3) um intérprete NOVO: o Popen recebe as flags no Windows, e nada muda fora dele."""
    print("== 2. o comportamento: o Popen nasce escondido (só no Windows)")
    codigo = (
        "import importlib, os, subprocess, sys\n"
        f"sys.path.insert(0, r'{GROUND}')\n"
        "import sem_janela\n"
        "visto = {}\n"
        "subprocess.Popen = lambda *a, **kw: visto.update(kw)\n"
        "if hasattr(subprocess, '_lecsor_sem_janela'):\n"
        "    delattr(subprocess, '_lecsor_sem_janela')\n"
        "importlib.reload(sem_janela)\n"
        "sem_janela.subprocess.Popen('qualquer-coisa')\n"
        "print('FLAGS', int('creationflags' in visto), int('startupinfo' in visto))\n"
    )
    r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, timeout=60,
                       cwd=str(RAIZ))
    saida = (r.stdout or "").strip().splitlines()
    linha = next((l for l in saida if l.startswith("FLAGS")), "")
    exigir(bool(linha), f"o teste de comportamento rodou ({r.stderr.strip()[-160:] if not linha else 'ok'})")
    if not linha:
        return
    _, criacao, inicio = linha.split()
    if os.name == "nt":
        exigir(criacao == "1", "no Windows o `creationflags` (CREATE_NO_WINDOW) vai para o Popen")
        exigir(inicio == "1", "no Windows o `startupinfo` com `SW_HIDE` vai para o Popen")
    else:
        exigir(criacao == "0" and inicio == "0",
               "fora do Windows o Popen fica intocado (nada de janela para esconder)")
    # e o esconderijo é idempotente: importar duas vezes não empilha wrapper
    r2 = subprocess.run(
        [sys.executable, "-c",
         "import sys; sys.path.insert(0, r'%s'); import sem_janela, subprocess\n"
         "antes = subprocess.Popen\n"
         "print('IDEMPOTENTE', int(sem_janela.esconder() is False), int(subprocess.Popen is antes))"
         % GROUND],
        capture_output=True, text=True, timeout=60, cwd=str(RAIZ))
    exigir("IDEMPOTENTE 1 1" in (r2.stdout or ""),
           f"o esconderijo é idempotente ({ (r2.stdout or '').strip() or r2.stderr.strip()[-140:] })")


def servidor_do_app() -> None:
    """4) o app não abre janela ao checar a análise local."""
    print("== 3. o app (desktop/servidor.js)")
    txt = (RAIZ / "desktop" / "servidor.js").read_text(encoding="utf-8")
    m = re.search(r"function temAnalise\([\s\S]{0,400}?\n\}", txt)
    exigir(bool(m), "achei a função `temAnalise` no servidor.js")
    if m:
        exigir("windowsHide: true" in m.group(0),
               "o `spawnSync` do `temAnalise` usa `windowsHide: true` (o terminal não pisca ao subir)")


def main() -> int:
    print("a janela de console que abre e fecha no PC de captura (dono, 07/12/2026)")
    print()
    varredura_dos_modulos()
    print()
    comportamento_do_esconderijo()
    print()
    servidor_do_app()
    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} verificação(ões):")
        for f in falhas:
            print("   - " + f)
        return 1
    print("TUDO VERDE — nenhum processo do bordo abre janela de console no Windows.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
