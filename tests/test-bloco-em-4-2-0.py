#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova do gravador — 007 (Fase 4): o bloco do bordo sai em H.264 **4:2:0**.

Achado novo da mesma jornada (01/12/2026), medido com o bloco REAL da VPS: o gravador de blocos nao fixava
o formato de pixel e o `libx264` mantinha o **4:2:2** que o `dshow` entrega (`pix_fmt=yuvj422p`, perfil
`High 4:2:2`). O Chrome tolera, mas **Firefox e Safari nao decodificam** — e no proprio Chrome o arquivo
servido cru reportou duracao ERRADA (2,2 s de 60 s).

O que se MEDE aqui (a bancada nao tem o dispositivo `dshow`):
  1) `comando_do_gravador()` — nos DOIS ramos (com e sem rele') — passa `-pix_fmt yuv420p`;
  2) os MESMOS flags de encoder, aplicados a um sinal 4:2:2, produzem um arquivo **4:2:0** (ffprobe).

    python tests/test-bloco-em-4-2-0.py
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
_EXE = ".exe" if os.name == "nt" else ""
FFMPEG = RAIZ / "tools" / "ffmpeg" / f"ffmpeg{_EXE}"
FFPROBE = RAIZ / "tools" / "ffmpeg" / f"ffprobe{_EXE}"
falhas: list[str] = []


def checar(texto, cond, detalhe=""):
    print(("OK   " if cond else "FALHA ") + texto + (f" — {detalhe}" if detalhe and not cond else ""))
    if not cond:
        falhas.append(texto)


def ff(nome: str) -> str:
    """O ffmpeg do PROPRIO produto; cai no PATH se a bancada nao tiver o pacote."""
    p = FFMPEG if nome == "ffmpeg" else FFPROBE
    return str(p) if p.exists() else (shutil.which(nome) or nome)


def flags_do_encoder(cmd: list[str]) -> list[str]:
    """Os flags de CODEC do comando, do `-c:v` ate' o muxer (segment/tee)."""
    i = cmd.index("-c:v")
    fim = len(cmd)
    for marca in ("-segment_format_options", "-movflags", "-f", "-map"):
        if marca in cmd[i:]:
            fim = min(fim, i + cmd[i:].index(marca))
    return cmd[i:fim]


def pix_fmt(caminho: pathlib.Path) -> str:
    r = subprocess.run([ff("ffprobe"), "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=pix_fmt", "-of", "json", str(caminho)],
                       capture_output=True, text=True, timeout=120)
    try:
        return json.loads(r.stdout)["streams"][0]["pix_fmt"]
    except Exception:  # noqa: BLE001
        return ""


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-bloco-420-"))
    os.environ.update({"LECSOR_HD_DISPOSITIVO": "prova-de-bancada", "LECSOR_HD_DIR": str(tmp),
                       "LECSOR_HD_FPS": "30", "LECSOR_HD_RESOLUCAO": "1280x720",
                       "LECSOR_HD_BITRATE": "800k", "LECSOR_SEM_AMBIENTE": "1"})
    sys.path.insert(0, str(GROUND))
    import gravacao_continua as gc  # noqa: E402

    try:
        print(f"ffmpeg: {ff('ffmpeg')}  (produto: {FFMPEG.exists()})\n")
        print("1. o comando do gravador fixa o formato de pixel — nos DOIS ramos")
        os.environ["LECSOR_HD_RELAY"] = "0"
        sem_rele = gc.comando_do_gravador()
        os.environ["LECSOR_HD_RELAY"] = "1"
        com_rele = gc.comando_do_gravador()
        for rotulo, cmd in (("sem rele'", sem_rele), ("com rele'", com_rele)):
            checar(f"[{rotulo}] o comando passa `-pix_fmt yuv420p`",
                   "-pix_fmt" in cmd and cmd[cmd.index("-pix_fmt") + 1] == "yuv420p",
                   " ".join(cmd[cmd.index("-c:v"):][:12]))

        print()
        print("2. os MESMOS flags de encoder convertem 4:2:2 -> 4:2:0 (ffprobe)")
        fonte = tmp / "fonte-422.mp4"
        saida = tmp / "saida-420.mp4"
        r1 = subprocess.run([ff("ffmpeg"), "-hide_banner", "-nostdin", "-loglevel", "error",
                             "-f", "lavfi", "-i", "testsrc=size=320x240:rate=30", "-t", "2",
                             "-pix_fmt", "yuv422p", "-c:v", "libx264", "-qp", "1", "-y", str(fonte)],
                            capture_output=True, text=True, timeout=180)
        checar("a bancada gerou um sinal de ENTRADA 4:2:2 (o que o dshow entrega)",
               r1.returncode == 0 and pix_fmt(fonte) in ("yuvj422p", "yuv422p"), pix_fmt(fonte))
        r2 = subprocess.run([ff("ffmpeg"), "-hide_banner", "-nostdin", "-loglevel", "error",
                             "-i", str(fonte)] + flags_do_encoder(sem_rele)
                            + ["-an", "-f", "mp4", "-y", str(saida)],
                            capture_output=True, text=True, timeout=180)
        checar("o ffmpeg rodou com os flags do gravador", r2.returncode == 0, r2.stderr[-160:])
        checar("a SAIDA e' 4:2:0 (abre em qualquer navegador)", pix_fmt(saida) == "yuv420p", pix_fmt(saida))

        print()
        if falhas:
            print(f"FALHOU — {len(falhas)}:" + "".join(f"\n   - {f}" for f in falhas))
            return 1
        print("OK — o bloco do bordo sai 4:2:0 (0.40.0)")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
