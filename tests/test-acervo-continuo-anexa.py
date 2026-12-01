#!/usr/bin/env python3
"""PROVA: o acervo continuo — UM arquivo que cresce (feature 010, F2 — 01/12/2026).

O dono decidiu (D-01, 01/12/2026): *"D-01 tem que manter o mesmo arquivo"*. O bloco do ffmpeg continua
sendo a unidade de COMPRESSAO; o armazenamento e' UM arquivo, e cada bloco fechado e' ANEXADO e apagado.

Esta prova usa o ffmpeg de VERDADE e mede, sem supor:

  1. dois blocos com resolucoes DIFERENTES (1280x720 e 640x360) viram UM arquivo:
     o arquivo tem a duracao somada e as DUAS resolucoes dentro;
  2. o relogio NAO volta (o defeito medido na F1: o `cat` cru dava 20 s e o tempo voltava);
  3. o indice aponta o offset de cada trecho, e o bloco anexado foi APAGADO;
  4. `achar()` devolve o trecho de cada instante (e None fora do intervalo);
  5. `offset_ts()` diz onde o proximo processo continua (o proximo `-output_ts_offset`);
  6. o ANEL (`recortar`) solta o trecho da frente, compacta o arquivo e rebaseia o indice —
     e o arquivo continua tocavel;
  7. `anexar` recusa quando o arquivo e o indice estao fora de sincronia (nunca grava em cima).

    python tests/test-acervo-continuo-anexa.py
"""
from __future__ import annotations

import datetime as dt
import os
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))
# o modulo mede a duracao pelo ffprobe: aponta o do PRODUTO quando houver (o PATH pode nao ter)
for _c in (RAIZ / "tools" / "ffmpeg" / "ffprobe.exe", RAIZ / "tools" / "ffmpeg" / "ffprobe"):
    if _c.exists():
        os.environ.setdefault("LECSOR_FFPROBE", str(_c))
        break
import acervo_continuo as ac  # noqa: E402

falhas: list[str] = []
PASTA = pathlib.Path(tempfile.mkdtemp(prefix="acervo-continuo-"))


def exigir(cond, nome: str, detalhe: str = "") -> bool:
    if cond:
        print("  ok   " + nome)
        return True
    falhas.append(nome + ((" — " + detalhe) if detalhe else ""))
    print("  FALHA " + nome + ((" — " + detalhe) if detalhe else ""))
    return False


def ffmpeg() -> str:
    for c in (os.environ.get("LECSOR_FFMPEG"), str(RAIZ / "tools" / "ffmpeg" / "ffmpeg.exe"),
              str(RAIZ / "tools" / "ffmpeg" / "ffmpeg"), shutil.which("ffmpeg")):
        if c and pathlib.Path(c).exists():
            return c
    return "ffmpeg"


def gera_bloco(destino: pathlib.Path, tamanho: str, segundos: float, offset: float | None = None) -> None:
    """Um bloco TS de verdade, com o ffmpeg (a mesma forma que o gravador vai produzir)."""
    cmd = [ffmpeg(), "-hide_banner", "-y", "-f", "lavfi", "-i",
           "testsrc=size=%s:rate=30" % tamanho, "-t", "%.3f" % segundos,
           "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-g", "30", "-an"]
    if offset is not None:
        cmd += ["-output_ts_offset", "%.3f" % offset]
    cmd += ["-f", "mpegts", str(destino)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg falhou: " + (r.stderr or "")[-600:])


def _ffprobe() -> str:
    for c in (os.environ.get("LECSOR_FFPROBE"), str(RAIZ / "tools" / "ffmpeg" / "ffprobe.exe"),
              str(RAIZ / "tools" / "ffmpeg" / "ffprobe"), shutil.which("ffprobe")):
        if c and pathlib.Path(c).exists():
            return c
    return "ffprobe"


def ffprobe(*args) -> str:
    r = subprocess.run([_ffprobe(), "-v", "error", *args], capture_output=True, text=True)
    return r.stdout or ""


def duracao(arquivo) -> float:
    try:
        return float(ffprobe("-select_streams", "v", "-show_entries", "format=duration",
                             "-of", "default=nw=1:nk=1", str(arquivo)).strip().splitlines()[0])
    except Exception:
        return -1.0


def pts(arquivo) -> list[float]:
    bruto = ffprobe("-select_streams", "v", "-show_entries", "packet=pts_time",
                    "-of", "csv=p=0", str(arquivo))
    saida = []
    for linha in bruto.replace("\r", "").split("\n"):
        linha = linha.strip().strip(",")
        if linha and linha != "N/A":
            try:
                saida.append(float(linha))
            except ValueError:
                pass
    return saida


def resolucoes(arquivo) -> list[tuple]:
    bruto = ffprobe("-select_streams", "v", "-show_entries", "frame=width,height",
                    "-of", "csv=p=0", str(arquivo))
    vistas = []
    for linha in bruto.replace("\r", "").split("\n"):
        linha = linha.strip().rstrip(",")
        if not linha or linha == "N/A":
            continue
        par = tuple(linha.split(",")[:2])
        if par not in vistas:
            vistas.append(par)
    return vistas


def main() -> int:
    print("=== o acervo continuo: um arquivo que cresce ===")
    acervo = PASTA / "hd"
    camera = "radar"
    acervo.mkdir(parents=True, exist_ok=True)

    b1 = PASTA / "bloco-1.ts"
    gera_bloco(b1, "1280x720", 2.0)
    dur1 = ac.duracao_segundos(b1)
    exigir(1.5 < dur1 < 2.5, "o bloco 1 e' medivel (%.2f s)" % dur1)

    # o bloco 2 nasce com a resolucao trocada e o relogio CONTINUANDO (o que o gravador tera' de fazer)
    b2 = PASTA / "bloco-2.ts"
    gera_bloco(b2, "640x360", 2.0, offset=dur1)
    dur2 = ac.duracao_segundos(b2)
    exigir(1.5 < dur2 < 2.5, "o bloco 2 e' medivel (%.2f s)" % dur2)

    t1 = dt.datetime(2026, 12, 1, 10, 0, 0)
    t2 = t1 + dt.timedelta(seconds=dur1)
    it1 = ac.anexar(acervo, camera, b1, t1.isoformat(timespec="seconds"), segundos=dur1)
    it2 = ac.anexar(acervo, camera, b2, t2.isoformat(timespec="seconds"), segundos=dur2)

    arq = ac.caminho(acervo, camera)
    exigir(arq.exists(), "o arquivo do acervo existe (um so')")
    exigir(not b1.exists() and not b2.exists(), "os dois blocos foram ANEXADOS e apagados")
    exigir(it1["offset"] == 0, "o 1o trecho comeca no offset 0")
    exigir(it2["offset"] == it1["bytes"], "o 2o trecho comeca onde o 1o terminou (%d)" % it2["offset"])
    exigir(arq.stat().st_size == it1["bytes"] + it2["bytes"], "o arquivo e' a soma dos dois blocos")

    d = duracao(arq)
    exigir(abs(d - (dur1 + dur2)) < 0.4, "o arquivo tem a duracao somada (%.2f s)" % d)
    p = pts(arq)
    exigir(bool(p) and p == sorted(p), "o relogio NAO volta (%d pacotes, %.2f -> %.2f)"
           % (len(p), p[0] if p else -1, p[-1] if p else -1))
    exigir(resolucoes(arq) == [("1280", "720"), ("640", "360")],
           "as DUAS resolucoes no mesmo arquivo: %s" % resolucoes(arq))
    r = subprocess.run([ffmpeg(), "-v", "error", "-i", str(arq), "-f", "null", "-"], capture_output=True)
    exigir(r.returncode == 0 and not (r.stderr or b"").strip(), "o arquivo decodifica inteiro, sem erro")

    print("\n=== o indice, o instante e o relogio do proximo processo ===")
    itens = ac.ler_indice(acervo, camera)
    exigir(len(itens) == 2, "o indice tem 2 trechos")
    achado = ac.achar(acervo, camera, (t2 + dt.timedelta(seconds=0.2)).isoformat(timespec="seconds"))
    exigir(achado is not None and achado["offset"] == it2["offset"], "achar() devolve o trecho do meio")
    exigir(ac.achar(acervo, camera, (t1 - dt.timedelta(hours=1)).isoformat()) is None,
           "achar() devolve None fora do intervalo")
    exigir(abs(float(ac.offset_ts(acervo, camera)) - (dur1 + dur2)) < 0.2,
           "offset_ts() diz onde o proximo processo continua (%s)" % ac.offset_ts(acervo, camera))

    print("\n=== o anel: solta a frente, compacta e rebaseia ===")
    antes = ac.resumo(acervo, camera)
    r1 = ac.recortar(acervo, camera, manter_bytes=antes["bytes"] + 10)
    exigir(r1["soltos"] == 0 and antes["bytes"] == ac.caminho(acervo, camera).stat().st_size,
           "com espaco de sobra o anel NAO mexe em nada")
    r2 = ac.recortar(acervo, camera, manter_bytes=it2["bytes"] + 10)
    depois = ac.resumo(acervo, camera)
    exigir(r2["soltos"] == 1, "o anel soltou o trecho mais antigo")
    exigir(r2["compactou"] and depois["bytes"] < antes["bytes"],
           "o arquivo foi compactado (%d -> %d bytes)" % (antes["bytes"], depois["bytes"]))
    ix = ac.ler_indice(acervo, camera)
    exigir(len(ix) == 1 and ix[0]["offset"] == 0, "o indice ficou rebaseado (1 trecho no offset 0)")
    d2 = duracao(ac.caminho(acervo, camera))
    exigir(abs(d2 - dur2) < 0.4, "o arquivo que sobrou ainda toca (%.2f s)" % d2)

    print("\n=== a guarda: nunca gravar em cima de um acervo fora de sincronia ===")
    b3 = PASTA / "bloco-3.ts"
    gera_bloco(b3, "1280x720", 1.0)
    with ac.caminho(acervo, camera).open("ab") as f:
        f.write(b"\x00" * 4096)          # alguem escreveu por fora: o arquivo nao bate com o indice
    recusou = False
    try:
        ac.anexar(acervo, camera, b3, t2.isoformat(timespec="seconds"))
    except ValueError:
        recusou = True
    except Exception as e:  # noqa: BLE001
        falhas.append("a guarda estourou errado: %r" % e)
    exigir(recusou, "anexar recusou o acervo fora de sincronia (nao gravou em cima)")

    if falhas:
        print("\nRESULTADO: %d falha(s):" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("\nRESULTADO: tudo passou — dois blocos de resolucoes diferentes viraram UM arquivo que toca "
          "inteiro, com o relogio continuo, indice por offset e o anel soltando pela frente.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
