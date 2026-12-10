#!/usr/bin/env python3
"""Prova de TELA: o painel de saude da embarcacao se ATUALIZA SOZINHO (60 s) e o JSON do bordo e' visivel
(rodada 047 — aprovada com "prossiga" em 10/12/2026).

Pedido do dono, verbatim: *"preciso que essas informacoes sejam atualizadas automaticamente a cada 60s, e
tambem preciso poder visualizar o json enviado pelo bordo com essas informacoes"*.

O DEFEITO (medido na sonda `scratch/sonda-047-painel.py` antes do conserto): a tela
"Empresas e configuracao" esta' em `TELAS_DE_FORMULARIO`, entao o auto-refresh de 15 s NAO a repinta e o
painel ficava congelado ate' alguem apertar "Atualizar" — o dado chegava (a rota devolvia o retrato novo), a
TELA e' que nao se atualizava.

O que esta prova mede, com a API de verdade (banco proprio) e um Chromium de verdade:

  A) o painel MUDA SOZINHO quando chega retrato novo (o timer real de 60 s) — o inverso exato do defeito;
  B) esse mesmo refresco NAO apaga o que o admin digitou num campo do cartao (so' o painel e' trocado) —
     e o nome NAO e' salvo/esvaziado sozinho;
  C) o botao "ver o JSON do bordo" abre com o retrato CRU, identico ao que o bordo mandou (o `retrato`
     gravado em `saude_bordo`);
  D) sem erro de javascript.

    python tests/e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo.py
"""
from __future__ import annotations

import datetime as dt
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
falhas: list[str] = []
SENHA = "senha-do-painel-ao-vivo"
EMPRESA, EMB, EMAIL = "petrobras", "emb-1", "admin@lecsor.test"
ESPERA = 20000
ESPERA_TIMER_MS = 65000          # o timer do painel e' de 60 s; espera um pouco mais


def checar(nome: str, cond: bool, detalhe: str = "") -> None:
    print(("  OK   " if cond else "  FALHA") + f" {nome}" + (f" — {detalhe}" if detalhe else ""))
    if not cond:
        falhas.append(nome)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _chromium() -> str | None:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    achados = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(achados[0]) if achados else None


def retrato(cpu: int) -> dict:
    """O retrato EXATO que o bordo manda (`enviar_saude`). E' ele que tem de sair na janela do JSON."""
    return {"maquina": "PC-SONDA", "versao_app": "0.66.0", "so": "Windows 11", "cpu_pct": cpu,
            "memoria_pct": 20, "uptime_s": 100, "gerado_em": "2026-12-10T13:00:00+00:00",
            "ffmpeg": {"presente": True}, "mediamtx": {"ativo": True},
            "dispositivos_video": {"quantos": 2, "nomes": ["A", "B"]},
            "discos": [{"nome": "hd do radar", "livre_gb": 10, "total_gb": 100, "usado_pct": 90,
                        "bytes": 0, "cota_gb": 50, "caminho": "D:", "gravando": True}],
            "rede": {"total": {"subida_mbps": 1.0, "descida_mbps": 2.0}},
            "varredura": {"vistos": 2, "ok": True}}


def gravar_retrato(banco: pathlib.Path, cpu: int) -> dict:
    r = retrato(cpu)
    iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    con = sqlite3.connect(str(banco))
    con.execute("""INSERT INTO saude_bordo (embarcacao_id,recebido_em,maquina,versao_app,estado,retrato)
                   VALUES (?,?,?,?,?,?)""", (EMB, iso, "PC-SONDA", "0.66.0", "ok",
                                             json.dumps(r, ensure_ascii=False)))
    con.commit()
    con.close()
    return r


def semear(banco: pathlib.Path) -> None:
    con = sqlite3.connect(str(banco))
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,
                     interacoes,ativo) VALUES ('admin',?,?,'admin',NULL,?,?,200000,1)""",
                (EMAIL, "Admin", senha, salt))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,'Petrobras')", (EMPRESA,))
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,?,'PSV LECSOR I')",
                (EMB, EMPRESA))
    con.execute("""INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,alvo)
                   VALUES ('cam-01',?,'Proa','cam-01','bordo',1,'800k')""", (EMB,))
    con.commit()
    con.close()


def entrar(pag, base: str) -> None:
    pag.goto(base + "/entrada/")
    pag.fill("#email", EMAIL)
    pag.fill("#senha", SENHA)
    pag.click("form#form-entrar button[type=submit]")
    pag.wait_for_selector("button[data-tela=empresas]", timeout=ESPERA)
    pag.wait_for_load_state("networkidle")


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-painel-047-"))
    banco = tmp / "pipeline.db"
    porta = porta_livre()
    base = f"http://127.0.0.1:{porta}"
    env = dict(os.environ)
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_DESTINO_SRT", "LECSOR_TOKEN_INGESTAO", "LECSOR_LICENCA"):
        env.pop(k, None)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SEM_AMBIENTE": "1", "LECSOR_EMBARCACAO": "bancada",
                "LECSOR_SENHA_DEMO": "nao-usada", "PYTHONIOENCODING": "utf-8"})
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
        else:
            raise RuntimeError("a API nao subiu; log em %s" % (tmp / "api.log"))

        semear(banco)
        retrato_velho = gravar_retrato(banco, cpu=10)

        erros: list[str] = []
        with sync_playwright() as p:
            navegador = p.chromium.launch(executable_path=_chromium())
            pag = navegador.new_page()
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.on("dialog", lambda d: d.accept())

            print("\n== 1. abrir a empresa -> o cartao da embarcacao com o painel de saude ==")
            entrar(pag, base)
            pag.locator(".cartao-empresa").filter(has_text="Petrobras").locator("text=Abrir").first.click()
            pag.wait_for_selector(".saude-emb", timeout=ESPERA)
            painel = pag.locator(".saude-emb").first
            texto_antes = painel.inner_text()
            checar("o painel mostra o retrato que ja' existia (CPU 10%)",
                   "CPU 10%" in texto_antes, texto_antes[:180].replace("\n", " | "))
            checar("e o painel diz a IDADE do retrato (nunca deixa o numero parecer novo)",
                   "último retrato" in texto_antes and "há " in texto_antes,
                   texto_antes[:250].replace("\n", " | "))
            checar("o botao do JSON esta' no painel",
                   pag.locator(".saude-emb button", has_text="ver o JSON do bordo").count() == 1)

            print("\n== 2. o admin comeca a digitar no cartao (sem salvar) e o bordo manda retrato novo ==")
            # RODADA 049: o cartao da embarcacao ficou COMPACTO (foto + nome + saude), entao o campo de
            # digitar (o nome da camera) mudou para a TELA da embarcacao. A garantia da 047 e' a mesma —
            # e agora e' mais forte: o timer de 60 s nao pode apagar o que o admin digita NA TELA.
            pag.locator(".cartes-embarcacoes .cartao-embarcacao").first.click()
            pag.wait_for_selector("button:has-text('voltar')", timeout=ESPERA)
            campo_nome = pag.locator("input.nome-camera").first
            campo_nome.fill("Proa de teste (nao salva)")
            campo_nome.blur()
            pag.wait_for_timeout(500)
            retrato_novo = gravar_retrato(banco, cpu=90)
            print(f"    o bordo mandou um retrato novo (CPU 90). Esperando {ESPERA_TIMER_MS // 1000} s, "
                  "sem tocar na tela ...")
            pag.wait_for_timeout(ESPERA_TIMER_MS)
            texto_depois = pag.locator(".saude-emb").first.inner_text()

            print("\n== 3. A) o painel se atualizou SOZINHO ==")
            checar("o painel passou a mostrar o retrato NOVO sem ninguem clicar em Atualizar",
                   "CPU 90%" in texto_depois, texto_depois[:180].replace("\n", " | "))
            checar("e a CPU antiga saiu do painel", "CPU 10%" not in texto_depois)

            print("\n== 4. B) o refresco NAO apagou o que o admin digitou ==")
            valor = pag.locator("input.nome-camera").first.input_value()
            checar("o texto digitado no campo continua la' (o painel troca, o cartao nao)",
                   valor == "Proa de teste (nao salva)", f"{valor!r}")
            con = sqlite3.connect(str(banco))
            gravado = con.execute("SELECT rotulo FROM cameras WHERE id='cam-01'").fetchone()
            con.close()
            checar("e o nome NAO foi salvo/esvaziado sozinho pelo refresco",
                   bool(gravado) and gravado[0] == "Proa", f"{gravado}")

            print("\n== 5. C) o JSON do bordo e' o retrato CRU ==")
            pag.locator(".saude-emb button", has_text="ver o JSON do bordo").first.click()
            pag.wait_for_selector("dialog.json-bordo pre.json-do-bordo", timeout=ESPERA)
            mostrado = json.loads(pag.locator("dialog.json-bordo pre.json-do-bordo").inner_text())
            checar("a janela abre com o JSON que o bordo mandou (identico, campo a campo)",
                   mostrado == retrato_novo,
                   f"cpu={mostrado.get('cpu_pct')} vs {retrato_novo.get('cpu_pct')}")
            checar("e a janela diz de quem e' e quando chegou",
                   "PC-SONDA" in pag.locator("dialog.json-bordo").inner_text())
            checar("a janela tem o botao de copiar",
                   pag.locator("dialog.json-bordo button", has_text="copiar").count() == 1)
            pag.locator("dialog.json-bordo button", has_text="fechar").click()
            pag.wait_for_timeout(400)
            checar("e ela fecha", pag.locator("dialog.json-bordo").count() == 0)

            print("\n== 6. D) sem erro de javascript ==")
            checar("nenhum erro de JS na jornada inteira", not erros, "; ".join(erros[:3]))
            navegador.close()
    finally:
        api.terminate()
        try:
            api.wait(timeout=10)
        except Exception:  # noqa: BLE001
            api.kill()
        log.close()

    print()
    if falhas:
        print(f"RESULTADO: {len(falhas)} falha(s): " + "; ".join(falhas))
        return 1
    print("RESULTADO: tudo passou — o painel de saude se atualiza sozinho a cada 60 s (sem apagar o que o "
          "admin digita) e o JSON cru do bordo fica visivel na embarcacao.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
