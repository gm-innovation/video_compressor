#!/usr/bin/env python3
"""Regressao do BUG-20261215-EXPA: o vivo publica SEMPRE no mediamtx local.

O caso que importa e' o que o defeito mostrou no bordo (15/12): o ULTIMO ENVIO ja' tem o IP do terra
GRAVADO (`srt_host = 187.127.60.250`), entao trocar o PADRAO nao resolve nada — o alvo do vivo tem de
ser INVARIANTE. Das duas metades do aceite, as duas precisam passar:

  A) o ALVO e' INVARIANTE — com o registro apontando para o terra, o comando do vivo ainda sai para
     `127.0.0.1:8890` nos tipos camera/rede/sintetica (e no radar), e a recusa do alvo externo fica
     registrada em `destino-recusado-<fluxo>.log`; o alvo local NAO gera recusa.
  B) a PATH NASCE no mediamtx — com um mediamtx de verdade no ar, o vivo e' publicado e a path
     aparece `ready` no `/v3/paths/list`. O teste NAO passa so' por conter a string do comando.

A prova de campo (A1-A5 do plano) e' no bordo; aqui e' a prova de bancada do MESMO caminho.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MEDIAMTX = RAIZ / "tools" / "mediamtx" / "mediamtx.exe"
TERRA = "187.127.60.250"

RTSP, SRT, API = 8556, 8892, 9971
RTP, RTCP = 8100, 8101


def _porta_livre(porta: int) -> bool:
    import socket
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", porta))
            return True
        except OSError:
            return False


# O banco tem de ser isolado ANTES do import do `ingestao` (ele resolve `BANCO` no import).
TMP = Path(tempfile.mkdtemp(prefix="expa-"))
os.environ["LECSOR_BANCO"] = str(TMP / "pipeline.db")
sys.path.insert(0, str(RAIZ / "ground"))

import ingestao  # noqa: E402
import segredo_camera  # noqa: E402

ingestao.LOG_DIR = TMP / "log"          # o `destino-recusado` sai aqui, nunca no repositorio
ingestao.LOG_DIR.mkdir(parents=True, exist_ok=True)

falhas: list[str] = []
processos: list[subprocess.Popen] = []


def checar(nome: str, condicao: bool, detalhe: str = "") -> None:
    print(("ok    " if condicao else "FALHA ") + nome + (f" — {detalhe}" if detalhe else ""))
    if not condicao:
        falhas.append(nome)


def _recusados() -> list[Path]:
    return sorted(ingestao.LOG_DIR.glob("destino-recusado-*.log"))


# --------------------------------------------------------------------------- A) o alvo e' invariante
def parte_a() -> None:
    print("\n-- A) o alvo do vivo e' INVARIANTE, nao um default --")
    # a camera de REDE exige credencial local; o que este teste prova e' o ALVO, nao a credencial
    segredo_camera.url_com_segredo = lambda endereco, camera_id: "rtsp://u:p@10.0.0.7:554/1"

    casos = [
        ("camera", dict(fonte="dshow:video=Teste", dispositivo="Teste")),
        ("rede", dict(fonte="rtsp://10.0.0.7:554/1", dispositivo="10.0.0.7:554/1", camera_id="rede-1")),
        ("sintetica", dict(fonte="live:sintetica")),
        ("radar", dict(fonte="radar:drq")),
    ]
    for tipo, kw in casos:
        fonte = kw.pop("fonte")
        cmd = ingestao._comando(fonte, f"cam-{tipo}", "800k", "libx264", False, tipo,
                                TERRA, 8890, fps=15, **kw)
        linha = " ".join(cmd)
        checar(f"[{tipo}] o alvo saiu para o mediamtx local (127.0.0.1:8890)",
               "srt://127.0.0.1:8890" in linha, linha[-120:])
        checar(f"[{tipo}] o IP do terra NAO ficou no alvo do vivo",
               TERRA not in linha, "o comando ainda mira o terra")

    checar("a recusa do alvo externo ficou registrada (4 tipos)", len(_recusados()) == 4,
           f"{len(_recusados())} arquivo(s)")

    antes = len(_recusados())
    ingestao._comando("live:sintetica", "cam-ok", "800k", "libx264", False, "sintetica",
                      "127.0.0.1", 8890, fps=15)
    checar("o alvo local NAO gera recusa (o caso bom nao regride)", len(_recusados()) == antes)


# ------------------------------------------------------------------- B) a path nasce no mediamtx
def _config() -> str:
    return (f"logLevel: error\nlogDestinations: [stdout]\n"
            f"rtsp: yes\nrtspAddress: 127.0.0.1:{RTSP}\nrtpAddress: 127.0.0.1:{RTP}\n"
            f"rtcpAddress: 127.0.0.1:{RTCP}\n"
            f"rtmp: no\nhls: no\nwebrtc: no\nmoq: no\n"
            f"srt: yes\nsrtAddress: 127.0.0.1:{SRT}\n"
            f"api: yes\napiAddress: 127.0.0.1:{API}\n"
            f"paths:\n  all_others:\n")


def _espera_api(segundos: int = 20) -> bool:
    limite = time.time() + segundos
    while time.time() < limite:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{API}/v3/paths/list", timeout=2) as r:
                json.loads(r.read().decode())
                return True
        except Exception:
            time.sleep(0.3)
    return False


def _fluxo_em(nome: str, segundos: int = 45) -> dict | None:
    limite = time.time() + segundos
    while time.time() < limite:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{API}/v3/paths/list", timeout=2) as r:
                itens = json.loads(r.read().decode()).get("items", [])
        except Exception:
            itens = []
        for it in itens:
            if it.get("name") == nome and it.get("ready"):
                return it
        time.sleep(0.5)
    return None


def parte_b() -> None:
    print("\n-- B) a path NASCE no mediamtx (nao e' so' string de comando) --")
    if not MEDIAMTX.exists():
        print(f"sem {MEDIAMTX} — parte B PULADA (bancada sem o mediamtx)")
        return
    if not all(_porta_livre(p) for p in (RTSP, SRT, API, RTP, RTCP)):
        checar("portas do mediamtx de teste livres", False,
               f"{RTSP}/{SRT}/{API}/{RTP}/{RTCP} ocupada — nenhuma prova de path foi feita")
        return

    cfg = TMP / "mediamtx.yml"
    cfg.write_text(_config(), encoding="utf-8")
    processos.append(subprocess.Popen([str(MEDIAMTX), str(cfg)], cwd=str(RAIZ),
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    checar("o mediamtx de teste subiu", _espera_api())

    # o invariante tem de valer sobre a porta do mediamtx NO AR (nao so' no default 8890)
    ingestao.MEDIAMTX_SRT_HOST, ingestao.MEDIAMTX_SRT_PORT = "127.0.0.1", SRT
    cmd = ingestao._comando("live:sintetica", "cam-expa", "800k", "libx264", False, "sintetica",
                            TERRA, 8890, fps=15)
    checar("o comando do vivo mira o mediamtx do teste", f"srt://127.0.0.1:{SRT}" in " ".join(cmd))

    processos.append(subprocess.Popen(cmd, cwd=str(RAIZ),
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    recebido = _fluxo_em("cam-expa")
    checar("a path cam-... NASCEU e esta' `ready` no mediamtx", recebido is not None,
           "a path nao apareceu em 45 s" if recebido is None else "")
    if recebido:
        faixa = (recebido.get("tracks2") or [{}])[0]
        checar("a path tem video (o vivo esta' publicando de verdade)", faixa.get("codec") == "H264",
               f"codec={faixa.get('codec')}")


def main() -> int:
    print("== BUG-20261215-EXPA: o vivo tem de publicar no mediamtx local ==")
    checar("a bancada tem o ffmpeg no PATH", shutil.which("ffmpeg") is not None)
    parte_a()
    parte_b()
    return 1 if falhas else 0


if __name__ == "__main__":
    try:
        codigo = main()
    finally:
        for p in processos:
            try:
                p.kill()
            except Exception:
                pass
        shutil.rmtree(TMP, ignore_errors=True)
    print("\n" + ("EXPA OK — o vivo publica no mediamtx local" if codigo == 0
                  else f"EXPA COM FALHA: {', '.join(falhas)}"))
    raise SystemExit(codigo)
