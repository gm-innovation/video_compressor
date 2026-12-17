#!/usr/bin/env python3
"""SONDA (066 / T014c) — o contador do destaque, MEDIDO com o teto LIGADO.

A pergunta: o A005 ("o contador do destaque nao aparece e nao anda com o tique") e' DEFEITO DE PRODUTO ou
LACUNA DE PROVA?

O que ja' esta medido: a prova `tests/e2e-tela-cheia-e-pausa.py` sobe a transmissao de uma camera **SEM
teto** — e o `app/app.js:2914` decide `temTeto = !!(minha && minha.termina_em)`: sem teto, o proprio app
escreve "· sem limite" (regra do dono, 09/12/2026: *"se deixar o teto de transmissao vazio, a camera
continua transmitindo enquanto a tela estiver aberta"*). Nesse cenario "· sem limite" e' o ESPERADO.

Esta sonda publica o teto de 120 s na camera (`config_bordo.chave='teto_s'`, a fonte unica do tempo —
`ground/api.py:787`), sobe a transmissao e le o contador do destaque DUAS vezes, 4 s de diferenca:

  - com teto: espera-se "· 01:5x" com ":" e o numero DIMINUINDO entre as duas leituras;
  - o codigo do app nao muda em nada por causa desta sonda (ela so' mede).

    python _reversa_forward/066-*/audit/probe-a005-contador-do-destaque.py
"""
from __future__ import annotations

import datetime
import hashlib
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

RAIZ = pathlib.Path(__file__).resolve().parents[3]
SENHA = "senha-da-sonda-do-contador"
EMPRESA, EMB, CAM = "petrobras", "emb-1", "cam-01"
TETO_S = 120
ESPERA = 20000
falhas: list[str] = []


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


def criar_usuario(banco: pathlib.Path, uid: str, email: str, papel: str, cliente_id: str | None) -> None:
    con = sqlite3.connect(str(banco))
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,interacoes,ativo)
                   VALUES (?,?,?,?,?,?,?,200000,1)""", (uid, email, uid, papel, cliente_id, senha, salt))
    con.commit(); con.close()


def semear(banco: pathlib.Path) -> None:
    con = sqlite3.connect(str(banco))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,?)", (EMPRESA, "Petrobras"))
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,?,?)",
                (EMB, EMPRESA, "PSV LECSOR I"))
    con.execute("""INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,alvo)
                   VALUES (?,?,'Proa',?,'bordo',1,'800k')""", (CAM, EMB, CAM))
    con.commit(); con.close()


def publicar_teto(banco: pathlib.Path, segundos: int) -> None:
    """O teto da TRANSMISSAO e' por camera e mora em `config_bordo` (a fonte unica: api.py:787)."""
    con = sqlite3.connect(str(banco))
    agora = datetime.datetime.now(datetime.timezone.utc).isoformat()
    con.execute("""INSERT INTO config_bordo (embarcacao_id,camera_id,chave,valor,versao,origem,atualizado_em)
                   VALUES (?,?,?,?,?,?,?)
                   ON CONFLICT(embarcacao_id,camera_id,chave) DO UPDATE SET valor=excluded.valor,
                     versao=excluded.versao, origem=excluded.origem, atualizado_em=excluded.atualizado_em""",
                (EMB, CAM, "teto_s", str(segundos), 1, "sonda-a005", agora))
    con.commit()
    linha = con.execute("SELECT valor FROM config_bordo WHERE embarcacao_id=? AND camera_id=? AND chave='teto_s'",
                        (EMB, CAM)).fetchone()
    con.close()
    print(f"  teto publicado na camera: teto_s={linha[0] if linha else None}")


def principal() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-sonda-a005-"))
    banco = tmp / "pipeline.db"
    porta = porta_livre()
    base = f"http://127.0.0.1:{porta}"
    env = dict(os.environ)
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_EMBARCACAO", "LECSOR_LICENCA"):
        env.pop(k, None)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_PORTA_API": str(porta), "LECSOR_SEM_AMBIENTE": "1",
                "PYTHONIOENCODING": "utf-8"})
    log = (tmp / "api.log").open("wb")
    api = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                           cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            try:
                with urllib.request.urlopen(base + "/api/saude", timeout=3):
                    break
            except Exception:  # noqa: BLE001
                time.sleep(0.5)
        else:
            raise RuntimeError("a API nao subiu; log em %s" % (tmp / "api.log"))

        criar_usuario(banco, "cli", "cliente@lecsor.test", "cliente", EMPRESA)
        semear(banco)
        print("\n== 0. o teto desta camera (o que o app chama de 'teto de transmissao')")
        publicar_teto(banco, TETO_S)

        erros: list[str] = []
        with sync_playwright() as p:
            navegador = p.chromium.launch(executable_path=_chromium())
            pag = navegador.new_context().new_page()
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.on("dialog", lambda d: d.accept())
            pag.goto(base + "/entrada/")
            pag.fill("#email", "cliente@lecsor.test")
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector(".controle-transmissao", timeout=ESPERA)
            pag.wait_for_load_state("networkidle")

            print("\n== 1. a transmissao sobe COM o teto de %d s" % TETO_S)
            pag.locator('.controle-transmissao [data-papel="iniciar"]').click()
            pag.wait_for_function(
                "() => { const b = document.querySelector('.controle-transmissao [data-papel=parar]');"
                " return b && getComputedStyle(b).display !== 'none'; }", timeout=ESPERA)
            estado_sessao = pag.evaluate("""async () => {
                const r = await fetch('/api/transmissao', {headers:{'Accept':'application/json'}});
                return await r.json(); }""")
            print("  /api/transmissao ->", str(estado_sessao)[:400])

            print("\n== 2. o DESTAQUE (o mesmo controle, dentro da janela)")
            pag.locator("button.botao-trecho[title*='destaque']").first.click()
            pag.wait_for_selector("#destaque .janela", timeout=ESPERA)
            pag.wait_for_timeout(1500)

            def contagem() -> str:
                return pag.evaluate("""() => { const c = document.querySelector('#destaque [data-papel=contagem]');
                    return c ? c.textContent.trim() : '(sem elemento)'; }""")

            def estado() -> str:
                return pag.evaluate("""() => { const e = document.querySelector('#destaque [data-papel=estado]');
                    return e ? e.textContent.trim() : '(sem elemento)'; }""")

            t0 = contagem()
            e0 = estado()
            print(f"  leitura 1: estado={e0!r} contagem={t0!r}")
            time.sleep(4)
            t1 = contagem()
            e1 = estado()
            print(f"  leitura 2: estado={e1!r} contagem={t1!r}  (4 s depois)")

            def segundos(txt: str) -> int | None:
                if ":" not in txt:
                    return None
                a, b = txt.replace("·", "").strip().split(":")[-2:]
                try:
                    return int(a) * 60 + int(b)
                except ValueError:
                    return None

            s0, s1 = segundos(t0), segundos(t1)
            checar("o destaque pinta o estado da transmissao", ("no ar" in e0.lower() or "conectando" in e0.lower()), e0)
            checar("COM teto, a contagem aparece no destaque (com ':')", bool(t0) and ":" in t0, t0)
            checar("e o numero e' MENOR que o teto de %d s (o teto chegou na sessao)" % TETO_S,
                   s0 is not None and s0 <= TETO_S, f"{s0} s")
            checar("e ela ANDA: a leitura 2 e' menor que a leitura 1", s0 is not None and s1 is not None and s1 < s0,
                   f"{t0!r} -> {t1!r}  ({s0} s -> {s1} s)")
            checar("sem erro de JS na tela", not erros, str(erros[:2]))

            print("\n== 3. o CONTRASTE: a MESMA tela com o teto VAZIO (o cenario da prova atual)")
            pag.evaluate("""() => { document.querySelector('#destaque .janela [data-papel=parar]').click(); }""")
            pag.wait_for_timeout(1200)
            publicar_teto(banco, 0)
            pag.reload()
            pag.wait_for_selector(".controle-transmissao", timeout=ESPERA)
            pag.locator('.controle-transmissao [data-papel="iniciar"]').click()
            pag.wait_for_function(
                "() => { const b = document.querySelector('.controle-transmissao [data-papel=parar]');"
                " return b && getComputedStyle(b).display !== 'none'; }", timeout=ESPERA)
            pag.locator("button.botao-trecho[title*='destaque']").first.click()
            pag.wait_for_selector("#destaque .janela", timeout=ESPERA)
            pag.wait_for_timeout(1500)
            v0 = contagem()
            print(f"  SEM teto: contagem={v0!r}")
            checar("SEM teto o app diz 'sem limite' (a regra do dono, 09/12) e nao inventa um cronometro",
                   "sem limite" in v0.lower(), v0)
            navegador.close()
        return 1 if falhas else 0
    finally:
        api.terminate()
        try:
            api.wait(timeout=10)
        except Exception:  # noqa: BLE001
            api.kill()
        print(f"\n{'FALHOU: %d' % len(falhas) if falhas else 'TODAS VERDES'} — sonda do contador do destaque (A005)")
        if falhas:
            print("  " + "\n  ".join(falhas))


if __name__ == "__main__":
    raise SystemExit(principal())
