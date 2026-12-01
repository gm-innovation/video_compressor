#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova do player — 007 (Fase 2): o <video> QUEBRADO se RECUPERA sozinho.

O erro de midia de um <video> e' PEGAJOSO: uma vez que ele entre em erro, fica em 0:00 para sempre. Aqui
o trecho ja' tem bytes, mas o arquivo em terra esta' PODRE (o bordo mandou o comeco corrompido); o app
monta, o Chrome ERRA a midia e — quando o arquivo bom chega — a tela tem de VOLTAR a tocar sem o cliente
sair e voltar nem recarregar a pagina.

    python tests/e2e-player-se-recupera-do-erro.py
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
import urllib.request

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SENHA = "senha-da-prova-recupera-040"
falhas: list[str] = []


def checar(texto, cond, detalhe=""):
    print(("OK   " if cond else "FALHA ") + texto + (f" — {detalhe}" if detalhe and not cond else ""))
    if not cond:
        falhas.append(texto)


def _chromium() -> str:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    for padrao in ("chromium-*/chrome-win64/chrome.exe", "chromium-*/chrome-linux/chrome"):
        achados = sorted(base.glob(padrao), reverse=True)
        if achados:
            return str(achados[0])
    return ""


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def bloco_de_verdade(destino: pathlib.Path) -> bool:
    ff = shutil.which("ffmpeg")
    if not ff:
        return False
    r = subprocess.run([ff, "-hide_banner", "-nostdin", "-loglevel", "error", "-f", "lavfi",
                        "-i", "testsrc=size=320x240:rate=30", "-t", "5", "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-b:v", "800k", "-g", "30",
                        "-pix_fmt", "yuv420p", "-flags", "+global_header",
                        "-f", "mp4", "-movflags", "+frag_keyframe+empty_moov+default_base_moof",
                        str(destino)], capture_output=True, text=True, timeout=180)
    return r.returncode == 0 and destino.exists() and destino.stat().st_size > 0


ESTADO = """() => { const v=document.querySelector('.video-trecho.na-tela') || document.querySelector('.video-trecho');
    return { src: v ? (v.currentSrc||'') : null, duration: v ? v.duration : null, ready: v ? v.readyState : null,
             erro: v && v.error ? v.error.code : null, w: v ? v.videoWidth : null,
             remontagens: (document.querySelectorAll('.video-trecho[data-url*="&t="]')||[]).length }; }"""


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-recupera-040-"))
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(tmp / "pipeline.db"), "LECSOR_SENHA_DEMO": SENHA,
                "LECSOR_GRAVACOES_DIR": str(tmp / "gravacoes"), "PYTHONIOENCODING": "utf-8"})
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_DESTINO_SRT", "LECSOR_EMBARCACAO"):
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

    hd = tmp / "gravacoes" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    try:
        agora = time.time()
        amin = time.localtime(agora).tm_min
        minuto = max(2, min(amin, 57))
        bt = agora - (amin - minuto) * 60
        nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(bt)) + ".mp4"
        inicio = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(bt))
        bom = tmp / "bom.mp4"
        if not bloco_de_verdade(bom):
            print("FALHA sem ffmpeg no PATH")
            api.terminate()
            return 1
        # O TRECHO JA' TEM BYTES, mas esta' PODRE: o "bordo" mandou lixo no comeco.
        parcial = hd / f"ped-0001-{nome}"
        parcial.write_bytes(b"ISTO-NAO-E-UM-MP4 " * 4000)

        con = sqlite3.connect(str(tmp / "pipeline.db"))
        con.row_factory = sqlite3.Row
        dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
        emb_id = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (dono["cliente_id"],)).fetchone()["id"]
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo)
                       VALUES ('radar-01',?,'Radar de oleo','',1,1,'','','dshow','','300k')""", (emb_id,))
        con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                       VALUES (?, 'radar-01', ?, ?, ?)""",
                    (emb_id, json.dumps({"ligada": True, "camera": "radar-01", "blocos": 1, "bytes": bom.stat().st_size}),
                     json.dumps([{"arquivo": nome, "inicio": inicio, "bytes": bom.stat().st_size}]),
                     time.strftime("%Y-%m-%dT%H:%M:%S")))
        ag = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "+00:00"
        con.execute("""INSERT OR REPLACE INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                       VALUES ('ped-0001',?,'radar-01',?,'cliente@lecsor.test','pedido','',0,'',?,NULL)""",
                    (emb_id, nome, ag))
        con.commit()
        con.close()

        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=_chromium() or None,
                                    args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
            pag = nav.new_page(viewport={"width": 1440, "height": 900})
            pag.goto(base + "/app/")
            pag.fill("#email", "cliente@lecsor.test")
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            pag.click('.item[data-tela="gravacoes"]')
            pag.wait_for_selector("#ldd-trilha", timeout=20000)
            campo = pag.locator("#ldd-campo")
            campo.scroll_into_view_if_needed()
            cx = campo.bounding_box()
            mm = int(inicio[11:13]) * 60 + int(inicio[14:16])
            # 0.41.0: a fita abre em 20 min; a fracao aqui e' do DIA inteiro — volta o zoom para 24h.
            pag.click('#ldd-zoom .pil[data-janela="1440"]')
            pag.wait_for_timeout(250)
            pag.mouse.click(cx["x"] + max(2, min(cx["width"] - 3, cx["width"] * (mm / 1440.0))),
                            cx["y"] + cx["height"] / 2)

            print()
            print("== 1. o trecho podre monstra: o <video> entra em ERRO (pegajoso)")
            try:
                pag.wait_for_function(
                    "() => { const v=document.querySelector('.video-trecho.na-tela'); return !!v && !!v.error; }",
                    timeout=30000)
                quebrou = True
            except Exception:
                quebrou = False
            e1 = pag.evaluate(ESTADO)
            print("     ", json.dumps(e1, ensure_ascii=False)[:200])
            checar("o <video> do trecho PODRE realmente quebra (o defeito medido)", quebrou, str(e1))

            print()
            print("== 2. o arquivo BOM chega por baixo (mesmo nome, bytes de verdade)")
            shutil.copyfile(bom, parcial)
            try:
                pag.wait_for_function(
                    "() => { const v=document.querySelector('.video-trecho.na-tela');"
                    " return !!v && v.readyState >= 2 && !v.error && v.videoWidth > 0; }", timeout=45000)
                voltou = True
            except Exception:
                voltou = False
            e2 = pag.evaluate(ESTADO)
            print("     ", json.dumps(e2, ensure_ascii=False)[:200])
            checar("o player se RECUPERA sozinho e volta a decodificar (a recuperacao da 007)", voltou, str(e2))
            checar("a recuperacao foi uma RE-MONTAGEM (cache-buster `&t=`)", "&t=" in (e2["src"] or ""), str(e2["src"]))
            pag.screenshot(path=str(tmp / "recupera.png"))
            nav.close()
        print()
        if falhas:
            print(f"FALHOU — {len(falhas)}:" + "".join(f"\n   - {f}" for f in falhas))
            return 1
        print("OK — o <video> quebrado se recupera sozinho (0.40.0)")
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
