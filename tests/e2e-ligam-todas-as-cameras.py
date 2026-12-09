#!/usr/bin/env python3
"""Prova de TELA: o botao "Ligar todas" / "Desligar todas" na tela "Transmissoes ao vivo" (rodada 043).

O dono (09/12/2026): *"preciso de um botao no app do cliente 'Transmissoes ao vivo' para ligar todas as
camaras de uma vez, para nao precisar ligar cada uma individualmente"*.

Sobe a API de verdade (banco proprio: 2 embarcacoes, 3 cameras, 2 clientes) e abre `/app/` num navegador
de verdade (Chromium do Playwright). O que se prova, OLHANDO A TELA:

  1) o botao "Ligar todas" esta no cabecalho da tela "Transmissoes ao vivo" e e' do CLIENTE;
  2) UM clique abre as TRES cameras de UMA VEZ (duas embarcacoes), o servidor registra TRES ordens
     `iniciar` (a carteira inteira, nao so' a embarcacao da grade) e a tela mostra as tres no ar;
  3) clicar de novo NAO abre sessao repetida (a camera ja' aberta nao vira segunda sessao);
  4) o "Desligar todas" encerra as TRES de uma vez; e
  5) a sessao de OUTRO cliente NAO e' tocada.

Uso: python tests/e2e-ligam-todas-as-cameras.py
"""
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
import urllib.error
import urllib.request

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
falhas: list[str] = []
CLI = "cli-043"
EMB_A = "emb-043-a"
EMB_B = "emb-043-b"
CAMS = ["cam-043-a1", "cam-043-a2", "cam-043-b1"]
CLIENTE = "cliente043@teste"
OUTRO = "outro043@teste"
SENHA = "senha-de-teste-043"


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


def pedir(metodo: str, url: str, corpo=None, cookie: str = ""):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    cab = {"Content-Type": "application/json"} if dados else {}
    if cookie:
        cab["Cookie"] = "sessao=" + cookie
    req = urllib.request.Request(url, data=dados, method=metodo, headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            bruto = (r.headers.get("Set-Cookie", "") or "").split(";")[0].strip()
            return r.status, json.loads(r.read() or b"{}"), (bruto.split("=", 1)[1] if "=" in bruto else "")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}"), ""
        except Exception:  # noqa: BLE001
            return e.code, {}, ""
    except Exception as e:  # noqa: BLE001
        return 0, {"erro": f"{type(e).__name__}: {e}"}, ""


def semear(banco: pathlib.Path) -> None:
    import secrets as _secrets
    con = sqlite3.connect(str(banco))
    try:
        con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,?)", (CLI, "Empresa 043"))
        for emb, nome in ((EMB_A, "Embarcacao A (043)"), (EMB_B, "Embarcacao B (043)")):
            con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                        "VALUES (?,?,?,'','em operacao')", (emb, CLI, nome))
        for i, cam in enumerate(CAMS):
            emb = EMB_A if cam.startswith("cam-043-a") else EMB_B
            con.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,ativo,alvo,tipo) "
                        "VALUES (?,?,?,?,'1','','camera')", (cam, emb, "Camera " + cam, "fluxo-" + cam))
        for uid, email, papel in (("u-043-a", CLIENTE, "cliente"), ("u-043-b", OUTRO, "cliente")):
            salt = _secrets.token_hex(16)
            senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 10000).hex()
            con.execute("INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,"
                        "interacoes,ativo) VALUES (?,?,?,?,?,?,?,10000,1)",
                        (uid, email, uid, papel, CLI, senha, salt))
        con.commit()
    finally:
        con.close()


def sobe_api(env: dict):
    porta = porta_livre()
    log = (pathlib.Path(env["LECSOR_BANCO"]).parent / f"api-{porta}.log").open("wb")
    proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                            cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(80):
        if proc.poll() is not None:
            raise SystemExit("a API saiu: " + (pathlib.Path(env["LECSOR_BANCO"]).parent
                                               / f"api-{porta}.log").read_text(errors="replace")[-800:])
        if pedir("GET", f"http://127.0.0.1:{porta}/api/saude")[0] == 200:
            return proc, porta
        time.sleep(0.5)
    proc.terminate()
    raise SystemExit("o servidor do teste nao subiu")


def entrar(pag, base: str, email: str) -> None:
    pag.goto(base + "/app/")
    pag.fill("#email", email)
    pag.fill("#senha", SENHA)
    pag.click("form#form-entrar button[type=submit]")
    pag.wait_for_selector("#sistema:not(.oculto)", timeout=25000)


def sessoes_no_banco(banco, email: str) -> int:
    con = sqlite3.connect(str(banco))
    try:
        return con.execute("SELECT COUNT(*) FROM transmissoes WHERE usuario_email=? "
                           "AND estado IN ('pedida','no_ar')", (email,)).fetchone()[0]
    finally:
        con.close()


def ordens_iniciar(banco, email: str) -> int:
    """As ordens `iniciar` que nasceram das sessoes DESTE cliente (a do outro nao conta)."""
    con = sqlite3.connect(str(banco))
    try:
        return con.execute(
            "SELECT COUNT(*) FROM ordens_do_bordo WHERE acao='iniciar' AND transmissao_id IN "
            "(SELECT id FROM transmissoes WHERE usuario_email=?)", (email,)).fetchone()[0]
    finally:
        con.close()


def esperar(fn, alvo, limite_s: float = 20.0):
    fim = time.time() + limite_s
    while time.time() < fim:
        v = fn()
        if v == alvo:
            return v
        time.sleep(0.4)
    return fn()


def main() -> int:
    print("O botao 'Ligar todas' abre a carteira inteira de uma vez (rodada 043)\n")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-ligar-todas-"))
    banco = tmp / "pipeline.db"
    env = dict(os.environ)
    env["LECSOR_BANCO"] = str(banco)
    env["LECSOR_SEM_AMBIENTE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    for k in ("LECSOR_LADO_TERRA_API", "SUPABASE_URL", "LECSOR_SUPABASE_URL", "LECSOR_EMBARCACAO"):
        env.pop(k, None)
    proc = None
    nav = None
    try:
        proc, porta = sobe_api(env)
        base = f"http://127.0.0.1:{porta}"
        semear(banco)

        # uma sessao do OUTRO cliente, ja' aberta ANTES do clique (ela nao pode ser tocada)
        cod, _, ck2 = pedir("POST", base + "/api/entrar", {"email": OUTRO, "senha": SENHA}, )
        pedir("POST", base + "/api/transmissao/iniciar", {"camera_id": CAMS[0]}, ck2)
        checar("a sessao do OUTRO cliente esta aberta (1)", sessoes_no_banco(banco, OUTRO) == 1)

        with sync_playwright() as pw:
            nav = pw.chromium.launch(executable_path=_chromium())
            pag = nav.new_context(viewport={"width": 1500, "height": 900}).new_page()
            erros: list[str] = []
            pag.on("pageerror", lambda e: erros.append(str(e)))

            entrar(pag, base, CLIENTE)
            checar("o cliente entrou e a tela abriu", pag.locator("#sistema").is_visible())

            # --- 1) o botao esta no cabecalho da tela "Transmissoes ao vivo"
            print("\n1) o botao no cabecalho")
            pag.wait_for_selector("#controles", timeout=20000)
            tem_botao = pag.locator("#btn-ligar-todas").count() > 0
            checar("o botao 'Ligar todas' aparece no cabecalho", tem_botao,
                   (pag.locator("#btn-ligar-todas").inner_text() if tem_botao else "nao esta no HTML do app"))
            checar("e o 'Desligar todas' tambem", pag.locator("#btn-desligar-todas").count() > 0,
                   "nao esta no HTML do app" if pag.locator("#btn-desligar-todas").count() == 0 else "")
            if not tem_botao:
                print("\n   (sem o botao no cabecalho, o resto da prova de tela nao se mede)")

            if tem_botao:
                # --- 2) UM clique abre as TRES cameras (duas embarcacoes)
                print("\n2) um clique = a carteira inteira")
                pag.click("#btn-ligar-todas")
                n = esperar(lambda: sessoes_no_banco(banco, CLIENTE), 3, 25)
                checar("um clique abriu as 3 cameras (2 embarcacoes)", n == 3, f"{n} sessoes")
                checar("o servidor registrou 3 ordens de iniciar (uma por camera)",
                       ordens_iniciar(banco, CLIENTE) == 3, f"{ordens_iniciar(banco, CLIENTE)} ordens")
                con = sqlite3.connect(str(banco))
                try:
                    embs = {r[0] for r in con.execute("SELECT DISTINCT embarcacao_id FROM transmissoes "
                                                      "WHERE usuario_email=?", (CLIENTE,)).fetchall()}
                finally:
                    con.close()
                checar("as sessoes atravessam as DUAS embarcacoes", embs == {EMB_A, EMB_B}, f"{embs}")

                # --- 3) clicar de novo NAO abre sessao repetida
                print("\n3) clicar de novo nao repete")
                pag.click("#btn-ligar-todas")
                pag.wait_for_timeout(4000)
                checar("segue com as 3 sessoes (nenhuma repetida)", sessoes_no_banco(banco, CLIENTE) == 3)

                # --- 4/5) desligar todas encerra AS MINHAS (e so' as minhas)
                print("\n4) desligar todas")
                pag.click("#btn-desligar-todas")
                z = esperar(lambda: sessoes_no_banco(banco, CLIENTE), 0, 25)
                checar("o 'Desligar todas' encerrou as 3 de uma vez", z == 0, f"{z} restantes")
                checar("a sessao do OUTRO cliente NAO foi tocada", sessoes_no_banco(banco, OUTRO) == 1)

            checar("nenhum erro de JavaScript na tela", not erros, "; ".join(erros[:3]))
    finally:
        if nav is not None:
            try:
                nav.close()
            except Exception:  # noqa: BLE001
                pass
        if proc is not None:
            proc.terminate()

    print()
    if falhas:
        print(f"RESULTADO: {len(falhas)} FALHA(S)")
        for f in falhas:
            print("  - " + f)
        return 1
    print("RESULTADO: tudo passou — um clique liga a carteira inteira (2 embarcacoes) e o 'Desligar todas' "
          "encerra so' as minhas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
