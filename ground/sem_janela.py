#!/usr/bin/env python3
"""Nenhuma janela de console no Windows (dono, 07/12/2026).

O dono: *"a última versão está causando um problema, o terminal fica abrindo e fechando… desinstalei o
app e parou"*. Medido nesta bancada: em `ground/` são **45** chamadas `subprocess.Popen/run/check_output`
e **1 só** escondia a janela (`creationflags=CREATE_NO_WINDOW`, em `ground/gravacao.py:189`). No Windows,
cada chamada SEM essa flag abre e fecha uma janela de console — e o `ffmpeg`/`ffprobe` são chamados o
tempo todo (a saúde do bordo, por exemplo, roda `ffmpeg -version` a cada retrato).

Aqui o esconderijo é aplicado UMA vez, no `subprocess.Popen` DESTE processo. Como o `subprocess.run` e o
`subprocess.check_output` passam pelo `Popen` do módulo, os 45 pontos ficam cobertos sem tocar em cada
chamada — e qualquer chamada nova já nasce escondida.

Uso: `import sem_janela` (o próprio import já aplica). Fora do Windows não faz nada — nunca altera o
comportamento do Linux (a VPS).
"""
from __future__ import annotations

import os
import subprocess

MARCA = "_lecsor_sem_janela"


def _startupinfo():
    """O `STARTUPINFO` que pede janela escondida (só existe no Windows)."""
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    return si


def esconder() -> bool:
    """Troca o `subprocess.Popen` deste processo por um que não abre janela de console.

    Devolve True quando aplicou agora; False quando não é Windows ou quando já estava aplicado.
    O que o chamador passou manda: se ele já veio com `creationflags` ou `startupinfo`, não mexo.
    """
    if os.name != "nt":
        return False
    if getattr(subprocess, MARCA, False):
        return False
    original = subprocess.Popen

    def Popen(*args, **kw):  # noqa: N802 — o nome é o do subprocess
        kw.setdefault("creationflags", subprocess.CREATE_NO_WINDOW)
        if kw.get("startupinfo") is None:
            kw["startupinfo"] = _startupinfo()
        return original(*args, **kw)

    Popen.__doc__ = "Popen que não abre janela de console (ver ground/sem_janela.py)."
    Popen.original = original  # type: ignore[attr-defined]
    subprocess.Popen = Popen
    setattr(subprocess, MARCA, True)
    return True


# O import já resolve: quem precisa do esconderijo só precisa dizer `import sem_janela`.
esconder()
