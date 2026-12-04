"""Prova da feature 023 — a CAMERA QUE "DORME" (quadro preto) e o vigia que a reabre.

Dono (04/12/2026): "quando as cameras ficam muito tempo sem transmitir e eu as ligo na tela de
transmissao, as telas ficam pretas, eu desligo e ligo novamente a energia das cameras e as imagens
retornam. haveria alguma forma de corrigirmos isso com software?"

Causa medida (sonda 032): o preto CONTINUA subindo bytes (52.264 B/5 s ~ 83 kbps), entao o vigia de
BYTES do bordo (`SEM_BYTES_S=30`) nunca dispara. A correcao olha o CONTEUDO: `blackdetect` anota o
inicio do preto num arquivo lateral e o vigia REABRE a camera (o "desliga e liga" em software).

Prova, sem camera fisica:
  A) o comando da camera da ao vivo leva o `blackdetect` + o caminho RELATIVO do sidecar;
  B) um quadro NORMAL -> NAO e' preto;
  C) um quadro PRETO   -> E' preto (a mecanica `blackdetect` -> sidecar -> `quadro_preto`).
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ground"))

import ingestao  # noqa: E402
from ingestao import _comando, quadro_preto  # noqa: E402

FF = ingestao.caminho_ffmpeg()
LOGDIR = RAIZ / "ground" / "envios" / "log"
LOGDIR.mkdir(parents=True, exist_ok=True)
FALHAS: list[str] = []


def checa(ok: bool, rotulo: str) -> None:
    print(f"  [{'OK ' if ok else 'FALHA'}] {rotulo}")
    if not ok:
        FALHAS.append(rotulo)


print("A) o comando da camera ao vivo leva o blackdetect + o sidecar (caminho RELATIVO)")
sidecar = LOGDIR / "prova023.quadro-preto"
cmd = _comando("", "prova023", "800k", "libx264", False, "sintetica", "127.0.0.1", 8890,
               sidecar_preto=str(sidecar))
vf = cmd[cmd.index("-vf") + 1] if "-vf" in cmd else ""
checa("blackdetect" in vf and "metadata=print:file=" in vf, f"o filtro entrou no comando: {vf!r}")
checa(":" not in vf.split("file=", 1)[-1], "o caminho do filtro e' RELATIVO (o ':' de C: quebraria)")


def _roda(src: str, dur: int = 8) -> subprocess.Popen:
    """Roda o ffmpeg com o MESMO filtro do bordo, escrevendo o sidecar (caminho relativo ao RAIZ)."""
    rel = sidecar.relative_to(RAIZ).as_posix()
    return subprocess.Popen(
        [FF, "-hide_banner", "-loglevel", "warning", "-f", "lavfi", "-i", src, "-t", str(dur),
         "-vf", f"blackdetect=d=2:pic_th=0.98,metadata=print:file={rel}", "-an", "-f", "null", "-"],
        cwd=str(RAIZ), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _limpa() -> None:
    try:
        sidecar.unlink()
    except OSError:
        pass


print("B) um quadro NORMAL (testsrc2) NAO e' preto")
_limpa()
p = _roda("testsrc2=s=640x360:r=25")
time.sleep(6)
checa(quadro_preto(str(sidecar), 2.0) is False, "quadro normal -> nao e' preto (nao reabre a camera)")
p.terminate()

print("C) um quadro PRETO E' detectado (a mecanica ponta a ponta)")
_limpa()
p = _roda("color=c=black:s=640x360:r=25")
time.sleep(6)
checa(quadro_preto(str(sidecar), 2.0) is True, "quadro preto -> e' preto (o vigia reabre a camera)")
p.terminate()

_limpa()
print()
if FALHAS:
    print(f"FALHOU ({len(FALHAS)}): " + "; ".join(FALHAS))
    sys.exit(1)
print("TUDO VERDE — a camera que dorme (quadro preto) e' detectavel e o bordo a reabre.")
