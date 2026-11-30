#!/usr/bin/env python3
"""Sonda: quantas vezes a tela e' remontada no fluxo do botao 'refazer varredura'."""
from __future__ import annotations

import hashlib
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
SENHA = "senha-do-admin-de-teste"
EMPRESA, EMB = "petrobras", "emb-1"


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-sonda-marcas-"))
    banco = tmp / "pipeline.db"
    porta = porta_livre()
    base = f"http://127.0.0.1:{porta}"
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_PORTA_API": str(porta), "LECSOR_SEM_AMBIENTE": "1",
                "LECSOR_EMBARCACAO": "bancada", "LECSOR_SENHA_DEMO": "x", "PYTHONIOENCODING": "utf-8"})
    log = (tmp / "api.log").open("wb")
    api = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                           cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(base + "/api/saude", timeout=3)
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.5)
        con = sqlite3.connect(str(banco))
        salt = os.urandom(16).hex()
        senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
        con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,senha_hash,salt,interacoes,ativo)
                       VALUES ('admin','admin@lecsor.test','admin','admin',?,?,200000,1)""", (senha, salt))
        con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,?)", (EMPRESA, "Petrobras"))
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,?,?)", (EMB, EMPRESA, "PSV I"))
        for cid in ("cam-01", "cam-02"):
            con.execute("""INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,alvo,tipo)
                           VALUES (?,?,?,?,'bordo',1,'800k','camera')""", (cid, EMB, cid, cid))
        con.commit()
        con.close()
        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=str(sorted(
                (pathlib.Path(os.environ["LOCALAPPDATA"]) / "ms-playwright").glob("chromium-*/chrome-win64/chrome.exe"),
                reverse=True)[0]))
            pag = nav.new_context().new_page()
            pag.on("dialog", lambda d: d.accept())
            pag.on("pageerror", lambda e: print("  ERRO JS:", e))
            pag.goto(base + "/entrada/")
            pag.fill("#email", "admin@lecsor.test")
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("button[data-tela=empresas]", timeout=20000)
            pag.locator(".cartao-empresa").filter(has_text="Petrobras").locator("text=Abrir").first.click()
            pag.wait_for_selector(".cartao-camera", timeout=20000)
            pag.wait_for_timeout(1500)

            # conta remontagens: vigia se os nos sao trocados
            pag.evaluate("""() => {
                window.__remontou = 0;
                const alvo = document.getElementById('tela');
                new MutationObserver((ms) => {
                    for (const m of ms) {
                        for (const n of m.removedNodes) {
                            if (n.nodeType === 1 && n.classList && n.classList.contains('cartao-camera')) window.__remontou++;
                        }
                    }
                }).observe(alvo, { childList: true, subtree: true });
                window.__marca = () => {
                    const ns = Array.from(document.querySelectorAll('.cartao-camera'));
                    return ns.map((n) => (n.__x = n.__x || Math.random().toString(36).slice(2, 6)));
                };
            }""")
            print("marcas:", pag.evaluate("window.__marca()"))
            pag.locator(".cartao-embarcacao").filter(has_text="PSV I").locator("text=refazer varredura").first.click()
            pag.wait_for_function("document.querySelector('#tela').innerText.includes('varredura pedida')", timeout=20000)
            print("depois do clique -> cartoes removidos:", pag.evaluate("window.__remontou"))
            print("marcas vivas:", pag.evaluate("""() => Array.from(document.querySelectorAll('.cartao-camera'))
                .map((n) => n.__x || 'NOVO')"""))
            print("status:", pag.inner_text("#status-atualizar"))
            print("esperando 20s (timer)…")
            pag.wait_for_timeout(20000)
            print("depois do timer -> removidos:", pag.evaluate("window.__remontou"),
                  "| marcas:", pag.evaluate("""() => Array.from(document.querySelectorAll('.cartao-camera'))
                      .map((n) => n.__x || 'NOVO')"""), "| status:", pag.inner_text("#status-atualizar"))
            nav.close()
    finally:
        api.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
