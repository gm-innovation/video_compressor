#!/usr/bin/env python3
"""Prova, num navegador de verdade, o SELETOR DE EMBARCACOES por tipo de cliente (rodada 045).

Pedido do dono (09/12/2026, verbatim):

  *"de acordo com os tipos de clientes, precisamos corrigir esse seletor de embarcacoes, se e' cliente
  que pode ver apenas uma embarcacao, nem precisa de seletor, se pode ver varias embarcacoes, precisa
  poder selecionar uma, mais de uma ou todas as embarcacoes ... sendo por padrao iniciar ja todos
  selecionados"*.

O que este teste MEDE (na tela, nao no codigo-fonte):

  A. o cliente de UMA embarcacao NAO ve seletor: `#embarcacao` e' texto (sem botao e sem caixas);
  B. o cliente de VARIAS abre o seletor com TODAS as caixas MARCADAS (o padrao do dono) e o rotulo
     diz "N embarcacoes";
  C. desmarcar uma tira as cameras dela da grade (a grade e' a UNIAO do que ficou marcado), e o nome
     da embarcacao continua em cada quadro;
  D. "nenhuma" esvazia a grade e "todas" devolve tudo;
  E. a tela abre SEM erro de JavaScript.
"""
from __future__ import annotations

import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
falhas: list[str] = []
checks = 0
EMB2 = "psv-exemplo-2"


def checar(rotulo: str, ok: bool, detalhe: str = "") -> None:
    global checks
    checks += 1
    print(("  ok  " if ok else "FALHA") + f"  {rotulo}" + (f"  [{detalhe}]" if detalhe else ""))
    if not ok:
        falhas.append(rotulo)


def senha_de_bancada() -> str:
    if os.environ.get("LECSOR_SENHA_DEMO"):
        return os.environ["LECSOR_SENHA_DEMO"]
    arq = RAIZ / "ground" / ".env.local"
    if arq.exists():
        for linha in arq.read_text(encoding="utf-8").splitlines():
            if linha.strip().startswith("LECSOR_SENHA_DEMO="):
                return linha.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def subir_api(pasta: Path):
    banco = pasta / "pipeline.db"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("LECSOR_", "SUPABASE_"))}
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_DADOS": str(pasta),
                "LECSOR_SENHA_DEMO": senha_de_bancada(), "LECSOR_SEM_AMBIENTE": "1"})
    porta = porta_livre()
    log = open(pasta / "api.log", "w", encoding="utf-8")
    proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta), "--semear-demo"],
                            cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{porta}"
    for _ in range(80):
        try:
            urllib.request.urlopen(base + "/api/saude", timeout=2).read()
            return proc, base, banco
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("o lado terra nao subiu: " + (pasta / "api.log").read_text(errors="replace")[-400:])


def semear_segunda_embarcacao(banco: Path) -> None:
    """O cliente demo ve' UMA embarcacao (`psv-exemplo`). Mais uma, com 2 cameras, faz o seletor
    aparecer — e' o caso 'varias embarcacoes de uma empresa'."""
    with sqlite3.connect(banco) as c:
        c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                  "VALUES (?,?,'PSV Exemplo 2 (demo)','','em operacao')", (EMB2, "armador-demo"))
        for i, cam in enumerate(("cam-2-1", "cam-2-2"), start=1):
            c.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo) "
                      "VALUES (?,?,?,?,'',1)", (cam, EMB2, f"Camera {i} da 2a embarcacao", cam))


def entrar(ctx, pag, base: str, email: str, senha: str) -> None:
    ctx.clear_cookies()          # cada cliente entra na SUA sessao (a anterior nao pode vazar)
    pag.goto(base + "/app", wait_until="domcontentloaded")
    pag.fill("#email", email)
    pag.fill("#senha", senha)
    pag.click("#form-entrar button")
    pag.wait_for_selector(".grade-vms", timeout=30000)
    pag.wait_for_timeout(1500)


def embarcacoes_na_grade(pag) -> list:
    return pag.evaluate("() => (S.cameras || []).map((c) => c.embarcacao_id)")


def abrir_lista(pag) -> None:
    """Abre a lista do seletor se ela estiver fechada (o clique alterna; nao clicar duas vezes)."""
    oculta = pag.eval_on_selector("#embarcacao-lista", "e => e.classList.contains('oculto')")
    if oculta:
        pag.click("#embarcacao-btn")
        pag.wait_for_timeout(300)


def main() -> int:
    if not senha_de_bancada():
        print("FALHA: falta LECSOR_SENHA_DEMO (ground/.env.local) — sem ela o login do cliente da' 401")
        return 2
    from playwright.sync_api import sync_playwright

    pasta = Path(tempfile.mkdtemp(prefix="seletor-emb-"))
    api, base, banco = subir_api(pasta)
    print("lado terra de prova:", base)
    try:
        semear_segunda_embarcacao(banco)
        with sync_playwright() as pw:
            try:
                nav = pw.chromium.launch(channel="chrome")
            except Exception:
                nav = pw.chromium.launch()
            ctx = nav.new_context(viewport={"width": 1600, "height": 900})
            pag = ctx.new_page()
            erros: list[str] = []
            pag.on("pageerror", lambda e: erros.append(str(e)))

            print("\n== A. o cliente de UMA embarcacao nao tem seletor")
            entrar(ctx, pag, base, "cliente@lecsor.test", senha_de_bancada())
            checar("o controle de embarcacao e' um texto (nao um <select>)",
                   pag.eval_on_selector("#embarcacao", "e => e.tagName") == "DIV")
            checar("nao ha o botao do seletor", pag.locator("#embarcacao-btn").count() == 0,
                   f"{pag.locator('#embarcacao-btn').count()} botao(oes)")
            checar("nem caixas de marcar", pag.locator("#embarcacao input[type=checkbox]").count() == 0)
            checar("e o nome da embarcacao aparece como texto",
                   "bancada" in pag.inner_text("#embarcacao").lower(),
                   pag.inner_text("#embarcacao"))

            print("\n== B. o cliente de VARIAS abre com TODAS marcadas")
            entrar(ctx, pag, base, "cliente@armador-demo.test", senha_de_bancada())
            checar("ha o botao do seletor", pag.locator("#embarcacao-btn").count() == 1)
            caixas = pag.locator("#embarcacao input[type=checkbox]")
            checar("abre com 2 embarcacoes na lista", caixas.count() == 2, f"{caixas.count()} caixa(s)")
            todas_marcadas = pag.eval_on_selector_all("#embarcacao input[type=checkbox]",
                                                      "els => els.every((e) => e.checked)")
            checar("e as 2 ja' vem MARCADAS (o padrao do dono)", todas_marcadas is True)
            checar("o rotulo diz que sao 2 embarcacoes",
                   "2 embarca" in pag.inner_text("#embarcacao-rotulo").lower(),
                   pag.inner_text("#embarcacao-rotulo"))
            grade = embarcacoes_na_grade(pag)
            checar("a grade ja' abre com as cameras das DUAS", set(grade) == {"psv-exemplo", EMB2},
                   f"embarcacoes na grade: {sorted(set(grade))}")
            checar("e cada quadro nomeia a PROPRIA embarcacao (a 2a aparece pelo nome)",
                   "PSV Exemplo 2" in pag.locator(".grade-vms").inner_text(),
                   pag.locator(".grade-vms").inner_text()[:120])

            print("\n== C. desmarcar uma tira as cameras dela da grade")
            # a lista esta' oculta; abre e desmarca a 2a embarcacao
            abrir_lista(pag)
            pag.locator("#embarcacao input[type=checkbox]").nth(1).uncheck()
            pag.wait_for_timeout(1500)
            grade = embarcacoes_na_grade(pag)
            checar("a grade ficou so' com a embarcacao que sobrou", set(grade) == {"psv-exemplo"},
                   f"embarcacoes na grade: {sorted(set(grade))}")
            checar("o quadro diz de qual embarcacao e' a camera",
                   "psv-exemplo" in pag.locator(".grade-vms").inner_text()
                   or "PSV Exemplo" in pag.locator(".grade-vms").inner_text(),
                   pag.locator(".grade-vms").inner_text()[:120])

            print("\n== D. 'nenhuma' esvazia e 'todas' devolve")
            abrir_lista(pag)
            pag.click("#embarcacao-lista .seletor-emb-atalhos button:has-text('nenhuma')")
            pag.wait_for_timeout(1200)
            checar("com 'nenhuma', a grade fica vazia", len(embarcacoes_na_grade(pag)) == 0,
                   f"{len(embarcacoes_na_grade(pag))} camera(s)")
            abrir_lista(pag)
            pag.click("#embarcacao-lista .seletor-emb-atalhos button:has-text('todas')")
            pag.wait_for_timeout(1500)
            checar("com 'todas', as duas embarcacoes voltam",
                   set(embarcacoes_na_grade(pag)) == {"psv-exemplo", EMB2},
                   f"embarcacoes na grade: {sorted(set(embarcacoes_na_grade(pag)))}")
            pag.screenshot(path=str(pasta / "_seletor.png"))

            print("\n== E. a tela abriu sem erro de JavaScript")
            checar("nenhum pageerror durante a prova", not erros, " · ".join(erros[:3]))
            ctx.close()
            nav.close()
    finally:
        api.terminate()
    if falhas:
        print("\nFALHAS:")
        for f in falhas:
            print(" -", f)
        print(f"\nnao passou: {len(falhas)} falha(s) em {checks} checagem(ns)")
        return 1
    print(f"\nTUDO OK: {checks} checagens — o seletor some com uma embarcacao, abre com todas marcadas "
          "e a grade acompanha o que foi marcado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
