#!/usr/bin/env python3
"""O BLOCO DO BORDO TEM DE ABRIR — o `avcC` sem SPS/PPS era o "player preto".

Medido em 30/11/2026 (pedido do dono: *"essa tela de gravacoes nao e' o que buscamos, e o player nem
funciona"*):

  * o bloco real gravado pelo bordo, na VPS, tem o `moov` com a caixa `avcC` de **8 bytes** — VAZIA, sem
    SPS/PPS: `xxd` em `/opt/pipeline/app/ground/gravacoes/hd/` (`ftyp`(28) -> `moov`(708), `avcC` em
    `0x1fc` = `00 00 00 08 61 76 63 43`);
  * consequencia: o navegador toca preto (com a duracao vinda do `mvhd`) e o `ffprobe` responde
    *"could not find codec parameters"* / *"No start code is found"* — o trecho que o cliente baixou
    **nao abre em decodificador nenhum**.

A causa: o gravador usa o muxer `tee` (para tambem alimentar o rele' do ao vivo) e o `tee` **nao pede o
cabecalho global ao encoder** — o SPS/PPS fica FORA do `avcC` do mp4. A correcao e' `-flags +global_header`
no comando do gravador (`ground/gravacao_continua.py`).

    python tests/test-bloco-do-bordo-toca.py

Provas (o ffmpeg do PROPRIO produto, entrada sintetica — a bancada nao tem o dispositivo `dshow`):
  1) o comando que o app monta — com o rele' ligado E desligado — pede o cabecalho global;
  2) rodando esse comando, o bloco gerado tem `avcC` com SPS/PPS e decodifica;
  3) CONTROLE: o mesmo comando SEM a flag gera bloco com `avcC` vazio que NAO decodifica — e' o defeito
     de campo reproduzido na bancada (a prova pega a regressao).
"""
from __future__ import annotations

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


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def _preparar_ambiente(base: pathlib.Path) -> None:
    """Ambiente de bancada ANTES de importar o modulo (ele le' env no import)."""
    os.environ["LECSOR_HD_DIR"] = str(base)
    os.environ["LECSOR_HD_CONFIG"] = str(base / "hd-escolha.json")
    os.environ["LECSOR_HD_DISPOSITIVO"] = "bancada-fake"
    os.environ["LECSOR_HD_CAMERA"] = "radar"
    os.environ["LECSOR_BLOCO_SEGUNDOS"] = "2"
    os.environ["LECSOR_HD_FPS"] = "30"
    os.environ["LECSOR_HD_RESOLUCAO"] = "640x360"
    os.environ["LECSOR_HD_BITRATE"] = "500k"
    os.environ["LECSOR_SEM_AMBIENTE"] = "1"


def _com_entrada_sintetica(com: list) -> list:
    """Troca a entrada `dshow` (que a bancada nao tem) por um video sintetico, mantendo a SAIDA do app."""
    out = list(com)
    if "-f" in out:
        i = out.index("-f")
        if out[i + 1] == "dshow":
            j = out.index("-i", i)
            out[i:j + 2] = ["-f", "lavfi", "-i", "testsrc=size=640x360:rate=30", "-t", "4",
                            "-pix_fmt", "yuv420p"]
    out[0] = str(FFMPEG)
    return out


def _sem_rele(com: list) -> list:
    """Tira o SEGUNDO destino do `tee` (o rele' SRT nao existe na bancada)."""
    out = list(com)
    for i, a in enumerate(out):
        if isinstance(a, str) and a.startswith("[f=segment:") and "|" in a:
            out[i] = a.split("|")[0]
    return out


def _sem_flag(com: list) -> list:
    out = list(com)
    if "-flags" in out:
        i = out.index("-flags")
        del out[i:i + 2]
    return out


def _avcc(arquivo: pathlib.Path):
    """Tamanho da caixa `avcC` do bloco; 8 = vazia (sem SPS/PPS). None = ausente."""
    b = arquivo.open("rb").read(16384)
    i = b.find(b"avcC")
    if i < 4:
        return None
    return int.from_bytes(b[i - 4:i], "big")


def _decodifica(arquivo: pathlib.Path, quadros: int = 5):
    r = subprocess.run([str(FFMPEG), "-v", "error", "-i", str(arquivo),
                        "-frames:v", str(quadros), "-f", "null", "-"],
                       capture_output=True, text=True)
    erro = (r.stderr or "").strip().splitlines()
    return (r.returncode == 0 and not erro), (erro[0][:90] if erro else "sem erro")


def _rodar(com: list, pasta: pathlib.Path):
    pasta.mkdir(parents=True, exist_ok=True)
    subprocess.run(com, cwd=str(RAIZ), capture_output=True, text=True, timeout=180)
    return sorted(pasta.glob("bloco-*.mp4"))


def main() -> int:
    base = pathlib.Path(tempfile.mkdtemp(prefix="bloco-bordo-"))
    _preparar_ambiente(base)
    sys.path.insert(0, str(GROUND))
    import gravacao_continua as g  # noqa: E402

    print(f"ffmpeg do produto: {FFMPEG}  (existe: {FFMPEG.exists()})")
    print(f"bancada: {base}\n")

    # 1) O comando do app pede o cabecalho global — com e sem o rele'
    for rele in ("1", "0"):
        os.environ["LECSOR_HD_RELAY"] = rele
        com = g.comando_do_gravador()
        tem = "-flags" in com and com[com.index("-flags") + 1] == "+global_header"
        exigir(tem, f"comando do gravador (rele'={rele}) pede o cabecalho global (SPS/PPS no avcC)")

    # 2) Rodando o comando do app (rele' ligado, entrada sintetica): o bloco ABRE
    os.environ["LECSOR_HD_RELAY"] = "1"
    saida_ok = base / "com-flag"
    os.environ["LECSOR_HD_DIR"] = str(saida_ok)
    de_fabrica = _sem_rele(_com_entrada_sintetica(g.comando_do_gravador()))
    blocos = _rodar(de_fabrica, saida_ok)
    exigir(bool(blocos), "o comando do app gerou bloco no HD")
    if blocos:
        b = blocos[-1]
        tam = _avcc(b)
        exigir(tam is not None and tam > 8,
               f"o avcC do bloco tem SPS/PPS (caixa de {tam} bytes; vazia seria 8)")
        ok, msg = _decodifica(b)
        exigir(ok, f"o bloco do app decodifica ({b.name}): {msg}")

    # 3) CONTROLE: sem a flag o bloco sai ILEGIVEL — o defeito de campo, reproduzido
    saida_ruim = base / "sem-flag"
    os.environ["LECSOR_HD_DIR"] = str(saida_ruim)
    sem_flag = _sem_flag(_sem_rele(_com_entrada_sintetica(g.comando_do_gravador())))
    assert "-flags" not in sem_flag
    blocos2 = _rodar(sem_flag, saida_ruim)
    exigir(bool(blocos2), "o controle (sem a flag) tambem gerou bloco")
    if blocos2:
        b2 = blocos2[-1]
        tam2 = _avcc(b2)
        abre2, _ = _decodifica(b2)
        exigir(not abre2,
               f"CONTROLE: sem a flag o bloco NAO decodifica (avcC={tam2} bytes) — a prova pega a regressao")

    print()
    if falhas:
        print(f"FALHOU: {len(falhas)} prova(s): " + " | ".join(falhas))
        shutil.rmtree(base, ignore_errors=True)
        return 1
    print("TUDO VERDE — o bloco do bordo nasce tocavel e a prova pega a regressao")
    shutil.rmtree(base, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
