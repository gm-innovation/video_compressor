#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O ENDEREÇO DO LADO TERRA VAI DA TELA DO ADMIN ATÉ A CHAVE (dono, 07/12/2026 — rodada 030, D1+D3).

O dono, verbatim: *"nós podemos acessar tanto o terra quanto o bordo… no caso do terra, devemos poder
enviar atualizações e o app cliente autorizar"* e *"sim, chave de licença, configuro a embarcação com o
endereço e a chave já leva o endereço"*.

Aqui se prova com servidor de verdade e navegador de verdade (Playwright/Chromium) que:

  1. o formulário **vivo** de cadastro ("Nova embarcação nesta empresa") tem o campo do endereço;
  2. o admin cadastra a embarcação com `https://…` e o CARTÃO da embarcação mostra o endereço guardado;
  3. a chave gerada para aquela embarcação **leva o endereço dentro** (a rota responde o envelope — e o
     `licenca.ler_token` do próprio produto o abre, o mesmo que o bordo usa sem rede);
  4. um endereço que não é `http(s)` é recusado com 422 (validação na borda).

    python tests/test-a-embarcacao-e-o-endereco.py
"""
from __future__ import annotations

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

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))
import licenca  # noqa: E402

falhas: list[str] = []
SENHA = "senha-do-admin-de-teste"
ESPERA = 20000
EMPRESA = "armador-do-endereco"
EMB = "emb-do-endereco"
END = "https://terra.do-cliente.invalid"
RUIM = "ftp://nao-serve"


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


def criar_admin(banco: pathlib.Path) -> None:
    con = sqlite3.connect(str(banco))
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios
                   (id,email,nome,papel,cliente_id,senha_hash,salt,interacoes,ativo)
                   VALUES ('admin','admin@lecsor.test','admin','admin',NULL,?,?,200000,1)""", (senha, salt))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,?)", (EMPRESA, "Armador do Endereço"))
    con.commit()
    con.close()


def entrar(pag, base: str) -> None:
    pag.goto(base + "/entrada/")
    pag.fill("#email", "admin@lecsor.test")
    pag.fill("#senha", SENHA)
    pag.click("form#form-entrar button[type=submit]")
    pag.wait_for_selector("button[data-tela=empresas]", timeout=ESPERA)
    pag.wait_for_load_state("networkidle")


def visivel(pag, sel: str) -> bool:
    try:
        return pag.is_visible(sel, timeout=2500)
    except Exception:  # noqa: BLE001
        return False


def palco(pag) -> str:
    try:
        return pag.inner_text("#tela")
    except Exception:  # noqa: BLE001
        return ""


def chamar(pag, rota: str, corpo: dict) -> dict:
    """Chama a API com a SESSÃO da página (o que a própria tela faz)."""
    return pag.evaluate(
        """async ([rota, corpo]) => {
            const r = await fetch(rota, { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                          body: JSON.stringify(corpo) });
            let j = {}; try { j = await r.json(); } catch (e) {}
            return { status: r.status, corpo: j };
        }""", [rota, corpo])


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-endereco-"))
    banco = tmp / "pipeline.db"
    porta = porta_livre()
    base = f"http://127.0.0.1:{porta}"
    env = dict(os.environ)
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_DESTINO_SRT", "LECSOR_TOKEN_INGESTAO", "LECSOR_EMBARCACAO", "LECSOR_LICENCA",
              "LECSOR_LADO_TERRA_API"):
        env.pop(k, None)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_PORTA_API": str(porta), "LECSOR_SEM_AMBIENTE": "1",
                "LECSOR_EMBARCACAO": "bancada", "LECSOR_SENHA_DEMO": "senha-de-bancada-nao-usada",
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
        criar_admin(banco)

        with sync_playwright() as p:
            navegador = p.chromium.launch(executable_path=_chromium())
            pag = navegador.new_context().new_page()
            entrar(pag, base)

            print("== 1. o admin cadastra a embarcação COM o endereço pela tela ==")
            pag.click("button[data-tela=empresas]")
            pag.wait_for_selector("text=Abrir", timeout=ESPERA)
            pag.click("text=Abrir")
            pag.wait_for_selector("#eb-terra", timeout=ESPERA)
            checar("o formulário vivo da embarcação tem o campo do endereço do lado terra",
                   visivel(pag, "#eb-terra"))
            pag.fill("#eb-id", EMB)
            pag.fill("#eb-nome", "Embarcação do Endereço")
            pag.fill("#eb-terra", END)
            pag.click("text=Cadastrar embarcação")
            # RODADA 049: o cartao da embarcacao ficou COMPACTO — a nota "Lado terra desta embarcacao"
            # mudou para a TELA da embarcacao, que abre ao clicar no cartao. Clicar antes de procurar.
            pag.wait_for_selector(".cartes-embarcacoes .cartao-embarcacao", timeout=ESPERA)
            pag.locator(".cartes-embarcacoes .cartao-embarcacao").filter(has_text=EMB).first.click()
            pag.wait_for_function(
                "() => document.querySelector('#tela').innerText.includes('Lado terra desta embarcação')",
                timeout=ESPERA)
            tela = palco(pag)
            checar("o cartão da embarcação mostra o endereço GUARDADO", END in tela,
                   tela[:200].replace("\n", " | "))

            print("== 2. a chave gerada para essa embarcação LEVA o endereço ==")
            r = chamar(pag, "/api/licencas", {"embarcacao_id": EMB, "validade_tipo": "indeterminada"})
            checar("a rota da licença respondeu 201", r["status"] == 201, str(r["corpo"])[:160])
            chave = str((r["corpo"] or {}).get("chave") or "")
            lido = licenca.ler_token(chave)
            checar("a chave tem o endereço DENTRO (o mesmo código que o bordo lê sem rede)",
                   lido.get("endereco") == END, repr(lido))
            checar("e a chave canônica continua dentro dela (o lado terra a valida no banco)",
                   bool(lido.get("chave")) and lido.get("embarcacao_id") == EMB, repr(lido))
            checar("o bordo (licença guardada) resolve o destino por ela",
                   licenca.endereco_do_terra(chave) == END, licenca.endereco_do_terra(chave))

            print("== 3. endereço inválido é recusado na borda ==")
            r = chamar(pag, "/api/embarcacoes", {"id": "emb-ruim", "cliente_id": EMPRESA,
                                                 "nome": "Ruim", "terra_url": RUIM})
            checar("http(s) é exigido (422 e a mensagem diz por quê)",
                   r["status"] == 422 and "http" in str(r["corpo"]).lower(), str(r["corpo"])[:160])
            r = chamar(pag, "/api/embarcacoes/" + EMB + "/editar", {"terra_url": RUIM})
            checar("a mesma validação vale para o editar (422)",
                   r["status"] == 422, str(r["corpo"])[:160])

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
    print("RESULTADO: tudo passou — o endereço do lado terra se cadastra na tela viva, aparece no cartão, "
          "viaja DENTRO da chave (o bordo o lê sem rede) e um endereço fora do http(s) é recusado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
