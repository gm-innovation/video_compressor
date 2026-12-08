#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O VINCULO DO TERRA DO CLIENTE COM A NOSSA OPERACAO (rodada 030, T012/T013).

Decisao do dono (verbatim, 07/12/2026): *"nos podemos acessar tanto o terra quanto o bordo... no caso do
terra, devemos poder enviar atualizacoes e o app cliente autorizar"* e a regra que ja' vale para o bordo,
do outro lado: **o terra do cliente NAO abre porta** — ele PUBLICA.

Aqui se prova com servidor de verdade (um terra de cliente de mentira) e navegador de verdade:

  A. sem token configurado do NOSSO lado, a rota fica FECHADA (ninguem publica — 403);
  B. com token errado, tambem recusa (403);
  C. com o token certo, o terra do cliente publica e a NOSSA operacao guarda o retrato (200);
  D. o retrato que chegou LEVA o estado DELE e o ULTIMO SINAL CONHECIDO do bordo (a idade do bordo);
  E. publicar de novo ATUALIZA (um terra = uma linha por embarcacao), nao duplica.

    python tests/test-o-vinculo-do-terra-do-cliente.py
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

falhas: list[str] = []
SENHA = "senha-do-admin-de-teste"
ESPERA = 20000
TOKEN = "token-do-vinculo-de-teste-123"
TERRA = "https://terra-do-cliente.invalid"
EMB = "emb-do-vinculo"
MAQUINA = "PC-DE-CAPTURA-DO-CLIENTE"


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


def semear_bordo(banco: pathlib.Path) -> None:
    """O terra guardou UM sinal do bordo — e' isso que a nossa operacao passa a ver."""
    con = sqlite3.connect(str(banco))
    con.execute("INSERT INTO saude_bordo (embarcacao_id,recebido_em,maquina,versao_app,estado,retrato) "
                "VALUES (?,?,?,?,?,?)", (EMB, "2026-12-07T11:00:00+00:00", MAQUINA, "0.58.0", "ok", "{}"))
    con.commit()
    con.close()


def subir(banco: pathlib.Path, porta: int, token: str | None) -> subprocess.Popen:
    env = dict(os.environ)
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_DESTINO_SRT", "LECSOR_TOKEN_INGESTAO", "LECSOR_EMBARCACAO", "LECSOR_LICENCA",
              "LECSOR_LADO_TERRA_API", "LECSOR_VINCULO_TOKEN", "LECSOR_VINCULO_URL"):
        env.pop(k, None)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_PORTA_API": str(porta), "LECSOR_SEM_AMBIENTE": "1",
                "LECSOR_SENHA_DEMO": "senha-de-bancada-nao-usada", "PYTHONIOENCODING": "utf-8"})
    if token:
        env["LECSOR_VINCULO_TOKEN"] = token
    log = (banco.parent / f"api-{porta}.log").open("wb")
    proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                            cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(60):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/saude", timeout=3):
                return proc
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    raise RuntimeError("a API nao subiu (porta %s)" % porta)


def entrar(pag, base: str) -> None:
    pag.goto(base + "/entrada/")
    pag.fill("#email", "admin@lecsor.test")
    pag.fill("#senha", SENHA)
    pag.click("form#form-entrar button[type=submit]")
    pag.wait_for_selector("button[data-tela=empresas]", timeout=ESPERA)
    pag.wait_for_load_state("networkidle")


def ler(pag, rota: str) -> dict:
    return pag.evaluate(
        """async (rota) => { const r = await fetch(rota); let j = {}; try { j = await r.json(); } catch (e) {}
             return { status: r.status, corpo: j }; }""", rota)


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-vinculo-"))
    banco = tmp / "pipeline.db"
    porta = porta_livre()
    base = f"http://127.0.0.1:{porta}"
    # O TERRA DO CLIENTE tem este endereco publico, esta embarcacao, e le' o mesmo banco local.
    os.environ["LECSOR_TERRA_ENDERECO"] = TERRA
    os.environ["LECSOR_EMBARCACAO"] = EMB
    os.environ["LECSOR_BANCO"] = str(banco)
    os.environ.pop("LECSOR_VINCULO_TOKEN", None)

    api = subir(banco, porta, token=TOKEN)
    api2 = None
    try:
        criar_admin(banco)
        semear_bordo(banco)

        print("== A. sem token configurado do NOSSO lado, a rota fica FECHADA ==")
        porta2 = porta_livre()
        base2 = f"http://127.0.0.1:{porta2}"
        api2 = subir(banco, porta2, token=None)
        r = vinculo.empurrar(base2, "qualquer-token")
        checar("servidor sem LECSOR_VINCULO_TOKEN recusa publicacao", r.get("ok") is False and r.get("status") == 403,
               str(r))

        print("== B. com token ERRADO, tambem recusa ==")
        r = vinculo.empurrar(base, "token-errado")
        checar("token errado recusado (403)", r.get("ok") is False and r.get("status") == 403, str(r))

        print("== C. com o token certo, o terra do cliente publica ==")
        checar("sem token o proprio terra NAO empurra", vinculo.empurrar(base).get("ok") is False,
               str(vinculo.empurrar(base)))
        r = vinculo.empurrar(base, TOKEN)
        checar("o terra do cliente publicou (200)", r.get("ok") is True and r.get("status") == 200, str(r))

        with sync_playwright() as p:
            navegador = p.chromium.launch(executable_path=_chromium())
            pag = navegador.new_context().new_page()
            entrar(pag, base)

            print("== D. o retrato que chegou leva o estado do TERRA e do BORDO ==")
            got = ler(pag, "/api/vinculos")
            checar("a nossa operacao ve' o vinculo (200)", got["status"] == 200, str(got)[:200])
            itens = (got.get("corpo") or {}).get("vinculos") or []
            checar("chegou exatamente 1 vinculo", len(itens) == 1, f"n={len(itens)}")
            it = itens[0] if itens else {}
            checar("o vinculo carrega o endereco do terra", it.get("terra_url") == TERRA, str(it.get("terra_url")))
            checar("o vinculo carrega a embarcacao", it.get("embarcacao") == EMB, str(it.get("embarcacao")))
            et = it.get("estado_terra") or {}
            checar("estado do TERRA veio (versao + contagens)", et.get("ok") is True and "cameras" in et, str(et)[:160])
            eb = it.get("estado_bordo") or {}
            checar("o ULTIMO SINAL do bordo veio", eb.get("visto") is True and eb.get("maquina") == MAQUINA, str(eb)[:200])
            checar("o sinal do bordo tem IDADE (nao some quando o bordo cala)",
                   isinstance(eb.get("ha_segundos"), int))

            print("== E. publicar de novo ATUALIZA (nao duplica) ==")
            vinculo.empurrar(base, TOKEN)
            got = ler(pag, "/api/vinculos")
            itens = (got.get("corpo") or {}).get("vinculos") or []
            checar("segue 1 vinculo (atualizou, nao duplicou)", len(itens) == 1, f"n={len(itens)}")
            navegador.close()
    finally:
        for proc in (api2, api):
            if proc:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except Exception:  # noqa: BLE001
                    proc.kill()

    print()
    if falhas:
        print(f"FALHOU: {len(falhas)} prova(s) vermelha(s): {falhas}")
        return 1
    print("TUDO VERDE: o vinculo do terra do cliente publica, e' guardado e visto (T012/T013)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
