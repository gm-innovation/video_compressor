#!/usr/bin/env python3
"""PRINTS da 0.20.0 para o dono ver: menu do cliente, cartao da camera no admin e o HD do admin.

Sobe a API de verdade com --semear-demo (senha conhecida pelo LECSOR_SENHA_DEMO), semeia a bancada
(uma embarcacao, camera comum + radar de oleo, catalogo do HD com 3 blocos) e fotografa:
  print-cliente.png      -> tela do cliente (menu enxuto + embaracao no card)
  print-admin-empresas.png -> cartao da camera no admin (Editar/Renomear + Tipo)
  print-admin-hd.png     -> Imagens gravadas a bordo no admin (catalogo do bordo)
  print-admin-frota.png  -> dashboard do admin (padrao Dock Check)
"""
from __future__ import annotations

import json
import os
import pathlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SENHA = "senha-dos-prints-0020"
SAIDA = pathlib.Path(os.environ["LOCALAPPDATA"]) / "hermes" / "cache" / "scratch"
SAIDA.mkdir(parents=True, exist_ok=True)


def _chromium() -> str:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    achados = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(achados[0]) if achados else ""


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def entrar(pag, base: str, raiz: str, email: str) -> None:
    pag.goto(base + raiz)
    pag.fill("#email", email)
    pag.fill("#senha", SENHA)
    pag.click("form#form-entrar button[type=submit]")
    pag.wait_for_selector("#sistema:not(.oculto)", timeout=25000)


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-prints-"))
    banco = tmp / "pipeline.db"
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SENHA_DEMO": SENHA,
                "LECSOR_GRAVACOES_DIR": str(tmp / "gravacoes"), "PYTHONIOENCODING": "utf-8"})
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_DESTINO_SRT", "LECSOR_EMBARCACAO", "LECSOR_TOKEN_INGESTAO"):
        env.pop(k, None)
    porta = porta_livre()
    api = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta), "--semear-demo"],
                           cwd=str(RAIZ), env=env, stdout=(tmp / "api.log").open("wb"),
                           stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{porta}"
    for _ in range(80):
        try:
            with urllib.request.urlopen(base + "/api/saude", timeout=3):
                break
        except Exception:
            time.sleep(0.5)

    hd = tmp / "gravacoes" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(banco))
    con.row_factory = sqlite3.Row
    dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
    emb = con.execute("SELECT id, nome FROM embarcacoes WHERE cliente_id=? LIMIT 1", (dono["cliente_id"],)).fetchone()
    emb_id = emb["id"]
    con.execute("""INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo)
                   VALUES ('cam-proa',?,'Proa (camera 1)','',1,1,'','','dshow','','500k','camera')""", (emb_id,))
    con.execute("""INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo)
                   VALUES ('radar-01',?,'Radar de oleo','',1,1,'','','dshow','','300k','radar')""", (emb_id,))
    agora = time.time()
    blocos = []
    for k in (0, 1, 2):
        nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(agora - k * 60)) + ".mp4"
        (hd / nome).write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"radar" * (3000 + k))
        blocos.append({"arquivo": nome,
                       "inicio": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(agora - k * 60)),
                       "bytes": (hd / nome).stat().st_size, "fim": ""})
    resumo = {"ligada": True, "camera": "radar-01", "blocos": len(blocos), "bytes": sum(b["bytes"] for b in blocos)}
    con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                   VALUES (?, 'radar-01', ?, ?, ?)""",
                (emb_id, json.dumps(resumo), json.dumps(blocos), time.strftime("%Y-%m-%dT%H:%M:%S")))
    con.commit()
    con.close()

    alvos = []
    try:
        with sync_playwright() as pw:
            nav = pw.chromium.launch(executable_path=_chromium() or None)

            pag = nav.new_context(viewport={"width": 1500, "height": 980}).new_page()
            entrar(pag, base, "/app/", "cliente@lecsor.test")
            pag.wait_for_timeout(2500)
            caminho = SAIDA / "print-cliente.png"
            pag.screenshot(path=str(caminho), full_page=True)
            alvos.append(str(caminho))

            adm = nav.new_context(viewport={"width": 1500, "height": 980}).new_page()
            entrar(adm, base, "/admin/", "admin@lecsor.test")
            for tela, arquivo in (("empresas", "print-admin-empresas.png"),
                                  ("hd_bordo", "print-admin-hd.png"),
                                  ("frota", "print-admin-frota.png")):
                adm.click('[data-tela="%s"]' % tela)
                adm.wait_for_timeout(3500)
                caminho = SAIDA / arquivo
                adm.screenshot(path=str(caminho), full_page=(tela != "frota"))
                alvos.append(str(caminho))
            nav.close()
    finally:
        api.terminate()

    for a in alvos:
        print(a, pathlib.Path(a).stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
