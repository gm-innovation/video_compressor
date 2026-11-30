#!/usr/bin/env python3
"""SONDA (26/11/2026): o dono diz que nao consegue editar camera ("nao tem nada disso, so' da' pra editar
o nome da embarcacao"). Esta sonda abre a empresa no admin (botao "Abrir") e CONTA na tela o que aparece
de edicao por camera: cartao da camera, campo do nome, select do tipo e select da qualidade. Nao julga o
desenho: devolve numeros e um print.

Uso: python tools/_sonda_abrir_empresa.py
"""
from __future__ import annotations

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


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-sonda-"))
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

    # tres cameras como as do dono: uma comum, um radar e a FLIR (e' o que decide o observador)
    con = sqlite3.connect(str(banco))
    con.row_factory = sqlite3.Row
    dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
    emb = con.execute("SELECT id, nome FROM embarcacoes WHERE cliente_id=? LIMIT 1", (dono["cliente_id"],)).fetchone()
    empresa = dono["cliente_id"]
    for cid, rot, tipo in (("cam-proa", "Proa (camera 1)", "camera"),
                           ("radar-01", "Radar de oleo", "radar"),
                           ("flir-01", "FLIR (termica)", "flir")):
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo)
                       VALUES (?,?,?,'',1,1,'','','dshow','','500k',?)""", (cid, emb["id"], rot, tipo))
    con.commit()
    con.close()

    linhas = []
    try:
        with sync_playwright() as pw:
            nav = pw.chromium.launch(executable_path=_chromium() or None)
            adm = nav.new_context(viewport={"width": 1500, "height": 980}).new_page()
            adm.goto(base + "/admin/")
            adm.fill("#email", "admin@lecsor.test")
            adm.fill("#senha", SENHA)
            adm.click("form#form-entrar button[type=submit]")
            adm.wait_for_selector("#sistema:not(.oculto)", timeout=25000)
            adm.click('[data-tela="empresas"]')
            adm.wait_for_timeout(2500)
            linhas.append(("lista de empresas: botoes 'Abrir'", adm.locator("button.marca").count()))
            adm.locator("button.marca", has_text="Abrir").first.click()
            adm.wait_for_timeout(3000)
            for rotulo, sel in (("cartao da embarcacao", ".cartao-embarcacao"),
                                ("cartao da camera", ".cartao-camera, .cartes-cameras > *"),
                                ("campo do NOME (input.nome-camera)", "input.nome-camera"),
                                ("select do TIPO (data-papel=tipo)", 'select[data-papel="tipo"]'),
                                ("select da QUALIDADE (data-papel=alvo)", 'select[data-papel="alvo"]'),
                                ("botao 'editar embarcacao'", "button:has-text('editar embarcação')"),
                                ("botao de excluir camera", "button:has-text('excluir')")):
                linhas.append((rotulo, adm.locator(sel).count()))
            caminho = SAIDA / "print-abrir-empresa.png"
            adm.screenshot(path=str(caminho), full_page=True)
            linhas.append(("print", str(caminho)))
            nav.close()
    finally:
        api.terminate()

    print("empresa aberta:", empresa, "| embarcacao:", emb["id"])
    for rotulo, n in linhas:
        print(f"  {n:>4}  {rotulo}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
