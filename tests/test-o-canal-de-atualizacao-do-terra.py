#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O CANAL DE ATUALIZACAO DO TERRA DO CLIENTE + A TRILHA IMUTAVEL (rodada 030, T014/T015).

D4 do dono (verbatim, 07/12/2026): *"nos podemos acessar tanto o terra quanto o bordo... no caso do terra,
devemos poder enviar atualizacoes e o app cliente autorizar"*. Nada abre porta:

  A. sem pedido, a publicacao do terra nao recebe recado nenhum;
  B. a operacao REGISTRA o pedido (nao envia nada);
  C. a publicacao seguinte do terra RECEBE o pedido na resposta (versao alvo + quem pediu);
  D. o app do cliente AUTORIZA e o terra devolve a decisao na publicacao seguinte;
  E. decidido, o pedido nao volta a aparecer como pendente;
  F. a trilha tem os eventos (pedido + autorizada) e a CORRENTE confere;
  G. mexer no banco direto QUEBRA a corrente (a trilha e' imutavel na pratica).

    python tests/test-o-canal-de-atualizacao-do-terra.py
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
import vinculo  # noqa: E402
import atualizacao  # noqa: E402

falhas: list[str] = []
SENHA = "senha-do-admin-de-teste"
ESPERA = 20000
TOKEN = "token-do-vinculo-de-teste-123"
TERRA = "https://terra-do-cliente.invalid"
EMB = "emb-do-vinculo"
ALVO = "0.59.0"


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
    con.commit()
    con.close()


def subir(banco: pathlib.Path, porta: int) -> subprocess.Popen:
    env = dict(os.environ)
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_DESTINO_SRT", "LECSOR_TOKEN_INGESTAO", "LECSOR_EMBARCACAO", "LECSOR_LICENCA",
              "LECSOR_LADO_TERRA_API", "LECSOR_VINCULO_URL"):
        env.pop(k, None)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_PORTA_API": str(porta), "LECSOR_SEM_AMBIENTE": "1",
                "LECSOR_VINCULO_TOKEN": TOKEN, "LECSOR_SENHA_DEMO": "senha-de-bancada-nao-usada",
                "PYTHONIOENCODING": "utf-8"})
    log = (banco.parent / f"api-{porta}.log").open("wb")
    proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                            cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(60):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/saude", timeout=3):
                return proc
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    raise RuntimeError("a API nao subiu")


def entrar(pag, base: str) -> None:
    pag.goto(base + "/entrada/")
    pag.fill("#email", "admin@lecsor.test")
    pag.fill("#senha", SENHA)
    pag.click("form#form-entrar button[type=submit]")
    pag.wait_for_selector("button[data-tela=empresas]", timeout=ESPERA)
    pag.wait_for_load_state("networkidle")


def postar(pag, rota: str, corpo: dict) -> dict:
    return pag.evaluate(
        """async ([rota, corpo]) => { const r = await fetch(rota, { method: 'POST',
             headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) });
             let j = {}; try { j = await r.json(); } catch (e) {}
             return { status: r.status, corpo: j }; }""", [rota, corpo])


def ler(pag, rota: str) -> dict:
    return pag.evaluate(
        """async (rota) => { const r = await fetch(rota); let j = {}; try { j = await r.json(); } catch (e) {}
             return { status: r.status, corpo: j }; }""", rota)


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-atualizacao-"))
    banco = tmp / "pipeline.db"
    porta = porta_livre()
    base = f"http://127.0.0.1:{porta}"
    os.environ["LECSOR_TERRA_ENDERECO"] = TERRA
    os.environ["LECSOR_EMBARCACAO"] = EMB
    os.environ["LECSOR_BANCO"] = str(banco)
    os.environ.pop("LECSOR_VINCULO_TOKEN", None)

    api = subir(banco, porta)
    try:
        criar_admin(banco)
        with sync_playwright() as p:
            navegador = p.chromium.launch(executable_path=_chromium())
            pag = navegador.new_context().new_page()
            entrar(pag, base)

            print("== A. sem pedido, a publicacao nao recebe recado nenhum ==")
            r = vinculo.empurrar(base, TOKEN)
            aviso = (r.get("resposta") or {}).get("atualizacao")
            checar("publicou e a resposta nao traz atualizacao", r.get("ok") is True and aviso is None, str(aviso))

            print("== B. a operacao REGISTRA o pedido (nao envia nada) ==")
            ped = postar(pag, "/api/atualizacao/terra", {"terra_url": TERRA, "embarcacao": EMB,
                                                         "versao_alvo": ALVO, "pacote_url": "https://pacotes/A.tar.gz"})
            checar("o pedido foi registrado (200)", ped["status"] == 200 and ped["corpo"].get("ok"), str(ped)[:200])
            pedido_id = ped["corpo"].get("pedido_id")

            print("== C. a publicacao seguinte RECEBE o pedido na resposta ==")
            r = vinculo.empurrar(base, TOKEN)
            aviso = (r.get("resposta") or {}).get("atualizacao") or {}
            checar("o terra recebeu o pedido (versao alvo)", aviso.get("versao_alvo") == ALVO, str(aviso)[:200])
            checar("o terra soube quem pediu", str(aviso.get("quem") or "") != "", str(aviso.get("quem")))

            print("== D. o app do cliente AUTORIZA e devolve a decisao ==")
            r = vinculo.empurrar(base, TOKEN, decisao={"pedido_id": pedido_id, "estado": "autorizada",
                                                       "quem": "cliente@armador.invalid",
                                                       "detalhe": "autorizado na tela do app"})
            dec = (r.get("resposta") or {}).get("decisao") or {}
            checar("a decisao foi registrada (autorizada)", r.get("ok") is True and dec.get("evento") == "autorizada", str(dec)[:200])

            print("== E. decidido, o pedido nao volta como pendente ==")
            r = vinculo.empurrar(base, TOKEN)
            checar("nao ha mais pendente para o terra", (r.get("resposta") or {}).get("atualizacao") is None,
                   str((r.get("resposta") or {}).get("atualizacao"))[:160])

            print("== F. a trilha e a corrente ==")
            got = ler(pag, "/api/atualizacoes")
            trilha = (got.get("corpo") or {}).get("trilha") or []
            eventos = [t.get("evento") for t in trilha]
            checar("a trilha guardou o pedido e a autorizacao", "pedido" in eventos and "autorizada" in eventos, str(eventos))
            checar("a CORRENTE da trilha confere", (got.get("corpo") or {}).get("corrente", {}).get("ok") is True,
                   str((got.get("corpo") or {}).get("corrente"))[:200])

            print("== G. mexer no banco direto QUEBRA a corrente ==")
            con = sqlite3.connect(str(banco))
            con.execute("UPDATE atualizacoes_terra SET versao_alvo='9.9.9' WHERE evento='autorizada'")
            con.commit()
            con.close()
            got = ler(pag, "/api/atualizacoes")
            checar("a corrente acusou a quebra", (got.get("corpo") or {}).get("corrente", {}).get("ok") is False,
                   str((got.get("corpo") or {}).get("corrente"))[:200])
            checar("a quebra aponta a linha adulterada",
                   any("selo nao confere" in q for q in (got.get("corpo") or {}).get("corrente", {}).get("quebras", [])))
            navegador.close()
    finally:
        api.terminate()
        try:
            api.wait(timeout=5)
        except Exception:  # noqa: BLE001
            api.kill()

    print()
    if falhas:
        print(f"FALHOU: {len(falhas)} prova(s) vermelha(s): {falhas}")
        return 1
    print("TUDO VERDE: o canal de atualizacao e' pedido->autorizacao do cliente, na trilha encadeada (T014/T015)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
