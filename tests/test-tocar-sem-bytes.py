#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova do endpoint — 007 (Fase 3): `/api/hd/tocar` NUNCA serve um arquivo de 0 byte.

O defeito medido (01/12/2026): o cliente clica num bloco que ainda nao chegou em terra e o app monta o
`<video>` com `/api/hd/tocar?id=…`. O arquivo existe em terra com **0 byte**, o handler respondia 416/206
com corpo vazio e o Chrome devolvia `MEDIA_ELEMENT_ERROR: Format error` — erro PEGAJOSO, 0:00 para sempre.

A rota passa a devolver **409 `{estado: "pedindo"}`** enquanto nao ha' nenhum byte — o `<video>` do cliente
nunca recebe um corpo invalido. Assim que o primeiro byte chega, a rota volta a servir o mp4 (com Range).

    python tests/test-tocar-sem-bytes.py
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SENHA = "senha-da-prova-sem-bytes-040"
falhas: list[str] = []


def checar(texto, cond, detalhe=""):
    print(("OK   " if cond else "FALHA ") + texto + (f" — {detalhe}" if detalhe and not cond else ""))
    if not cond:
        falhas.append(texto)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def bloco_de_verdade(destino: pathlib.Path) -> bool:
    ff = shutil.which("ffmpeg")
    if not ff:
        return False
    r = subprocess.run([ff, "-hide_banner", "-nostdin", "-loglevel", "error", "-f", "lavfi",
                        "-i", "testsrc=size=320x240:rate=30", "-t", "3", "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                        "-flags", "+global_header", "-f", "mp4",
                        "-movflags", "+frag_keyframe+empty_moov+default_base_moof", "-y", str(destino)],
                       capture_output=True, text=True, timeout=180)
    return r.returncode == 0 and destino.exists() and destino.stat().st_size > 0


def pedir(url: str, cookie: str = "") -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"Cookie": cookie} if cookie else {})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, (r.headers.get("Content-Range") or r.headers.get("Content-Type") or "")
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:160].decode("utf-8", "replace")


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-sem-bytes-040-"))
    hd = tmp / "gravacoes" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(tmp / "pipeline.db"), "LECSOR_SENHA_DEMO": SENHA,
                "LECSOR_GRAVACOES_DIR": str(tmp / "gravacoes"), "PYTHONIOENCODING": "utf-8"})
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_LADO_TERRA_API", "LECSOR_DESTINO_SRT"):
        env.pop(k, None)
    porta = porta_livre()
    api = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta), "--semear-demo"],
                           cwd=str(RAIZ), env=env, stdout=(tmp / "api.log").open("wb"), stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{porta}"
    for _ in range(80):
        try:
            with urllib.request.urlopen(base + "/api/saude", timeout=3):
                break
        except Exception:
            time.sleep(0.5)
    try:
        req = urllib.request.Request(base + "/api/entrar",
                                     data=json.dumps({"email": "cliente@lecsor.test", "senha": SENHA}).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=20) as r:
            cookie = (r.headers.get("Set-Cookie") or "").split(";")[0]
        checar("o cliente entrou (sessao obtida)", cookie.startswith("sessao="), cookie)

        con = sqlite3.connect(str(tmp / "pipeline.db"))
        con.row_factory = sqlite3.Row
        dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
        emb_id = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1",
                             (dono["cliente_id"],)).fetchone()["id"]
        nome = "bloco-20261201-005700.mp4"
        trecho = f"ped-0000-{nome}"
        # O ARQUIVO EXISTE EM TERRA COM 0 BYTE (o bordo ainda nao comecou a mandar).
        (hd / trecho).write_bytes(b"")
        con.execute("""INSERT OR REPLACE INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                       VALUES ('ped-0000',?,'radar-01',?,'cliente@lecsor.test','pedido',?,0,'',?,NULL)""",
                    (emb_id, nome, trecho, time.strftime("%Y-%m-%dT%H:%M:%S") + "+00:00"))
        con.commit()
        con.close()

        print()
        print("== 1. arquivo de 0 byte em terra: a rota NAO serve um corpo vazio")
        cod, corpo = pedir(base + "/api/hd/tocar?id=ped-0000", cookie)
        checar("responde 409 (nao 416/206 vazio)", cod == 409, f"veio {cod}: {corpo}")
        checar("diz que ainda esta' chegando", "chegando" in corpo.lower() or "pedindo" in corpo.lower(), corpo)

        print()
        print("== 2. o primeiro byte chega: a rota volta a servir o mp4")
        bom = tmp / "bom.mp4"
        if not bloco_de_verdade(bom):
            print("FALHA sem ffmpeg no PATH")
            return 1
        shutil.copyfile(bom, hd / trecho)
        cod2, detalhe = pedir(base + "/api/hd/tocar?id=ped-0000", cookie)
        checar("responde 200 com o mp4", cod2 == 200, f"veio {cod2}: {detalhe}")
        # Range: a barra de linha do tempo precisa poder avancar
        req = urllib.request.Request(base + "/api/hd/tocar?id=ped-0000",
                                     headers={"Cookie": cookie, "Range": "bytes=0-"})
        with urllib.request.urlopen(req, timeout=20) as r:
            checar("com Range devolve 206 e o trecho tem conteudo",
                   r.status == 206 and (int(r.headers.get("Content-Length") or 0) > 0),
                   f"{r.status} len={r.headers.get('Content-Length')}")
        print()
        if falhas:
            print(f"FALHOU — {len(falhas)}:" + "".join(f"\n   - {f}" for f in falhas))
            return 1
        print("OK — a rota nunca entrega um corpo vazio (0.40.0)")
        return 0
    finally:
        api.terminate()
        try:
            api.wait(timeout=10)
        except Exception:
            api.kill()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
