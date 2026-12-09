#!/usr/bin/env python3
"""Prova, num navegador de verdade, que a barra de "Transmissoes ao vivo" ficou como o dono pediu.

O dono pediu (09/12/2026, verbatim):
  1) "esses numeros de quantidade de players, podemos substituir po um icone de grade, ao clicar nele
     altera a quantidade de players e a grade tambem muda";
  2) "IA-Analises nao vamos utilizar por enquanto, pode remover";
  3) "Destacar e Tela Cheia deve ser apenas um botaozinho no player, como ja tem o ver em tela cheia".

O que este teste MEDE (na tela, nao no codigo-fonte):
  A. os QUATRO botoes de layout (Automatico / 2x2 / 3x3 / 4x4), o "IA - Analises", o "Destacar" e o
     "Tela cheia" NAO estao mais na barra (`#controles`);
  B. ha UM botao de grade (`#btn-grade`) e CADA CLIQUE avanca o modo — o rotulo AO LADO do icone e o
     `data-cols` da grade acompanham: Automatico -> 2x2 -> 3x3 -> 4x4 -> Automatico;
  C. o botao de destaque do PROPRIO quadro (o "⤢") abre o destaque de 1 camera — a tela cheia de uma
     camera vive no player, nao na barra;
  D. a tela abre SEM erro de JavaScript.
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

MODOS = (("Automático", 0), ("2×2", 2), ("3×3", 3), ("4×4", 4), ("Automático", 0))
        # (rotulo esperado, data-cols esperado; 0 = "o valor do modo Automatico", conferido no fim)
MORTOS = ("#btn-auto", "#btn-ia", "#btn-destaque", "#btn-cheia", "[data-layout]")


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
                "LECSOR_SENHA_DEMO": senha_de_bancada()})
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


def semear_cameras(banco: Path, quantas: int = 6) -> int:
    """A grade precisa de cameras para montar; 6 deixam a grade 'automatica' com 3 colunas."""
    with sqlite3.connect(banco) as c:
        linha = c.execute("SELECT embarcacao_id FROM cameras GROUP BY embarcacao_id "
                          "ORDER BY count(*) DESC LIMIT 1").fetchone()
        if not linha:
            return 0
        emb = linha[0]
        for i in range(1, quantas + 1):
            c.execute("INSERT OR REPLACE INTO cameras (id, embarcacao_id, rotulo, fluxo_id, local, ativo) "
                      "VALUES (?,?,?,?,?,1)",
                      (f"icone-cam-{i}", emb, f"Camera {i} da prova", f"icone-cam-{i}", ""))
        return c.execute("SELECT count(*) FROM cameras WHERE embarcacao_id=?", (emb,)).fetchone()[0]


def main() -> int:
    if not senha_de_bancada():
        print("FALHA: falta LECSOR_SENHA_DEMO (ground/.env.local) — sem ela o login do cliente da' 401")
        return 2
    from playwright.sync_api import sync_playwright

    pasta = Path(tempfile.mkdtemp(prefix="grade-no-icone-"))
    api, base, banco = subir_api(pasta)
    print("lado terra de prova:", base)
    try:
        total = semear_cameras(banco)
        print(f"cameras da embarcacao do cliente: {total}")
        if total < 1:
            print("FALHA: sem cameras para montar a grade")
            return 2
        with sync_playwright() as pw:
            try:
                nav = pw.chromium.launch(channel="chrome")
            except Exception:
                nav = pw.chromium.launch()
            ctx = nav.new_context(viewport={"width": 1600, "height": 900})
            pag = ctx.new_page()
            erros: list[str] = []
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.goto(base + "/app", wait_until="domcontentloaded")
            pag.fill("#email", "cliente@armador-demo.test")
            pag.fill("#senha", senha_de_bancada())
            pag.click("#form-entrar button")
            pag.wait_for_selector(".grade-vms", timeout=30000)
            pag.wait_for_timeout(1500)

            print("\n== A. a barra nao tem mais os controles que sairam")
            for sel in MORTOS:
                checar(f"nao existe mais {sel} na tela", pag.locator(sel).count() == 0,
                       f"{pag.locator(sel).count()} encontrado(s)")
            barra = pag.locator("#controles").inner_text()
            for palavra in ("An\u00e1lises", "Destacar", "Tela cheia"):
                checar(f"a barra nao diz mais '{palavra}'", palavra not in barra)
            checar("e o botao de grade ESTA na barra", pag.locator("#btn-grade").count() == 1)

            print("\n== B. o botao de grade cicla os modos e a grade acompanha")
            inicial = pag.evaluate("() => document.querySelector('.grade-vms').dataset.cols")
            print(f"  modo Automatico inicial: {inicial} coluna(s)")
            checar("o botao abre no modo Automatico", pag.inner_text("#btn-grade-modo") == "Automático",
                   pag.inner_text("#btn-grade-modo"))
            for rotulo, cols in MODOS[1:]:
                pag.click("#btn-grade")
                pag.wait_for_timeout(700)
                dito = pag.inner_text("#btn-grade-modo")
                atual = pag.evaluate("() => document.querySelector('.grade-vms').dataset.cols")
                esperado = inicial if cols == 0 else str(cols)
                checar(f"1 clique -> rotulo '{rotulo}' (disse '{dito}')", dito == rotulo)
                checar(f"           e a grade vira {esperado}x{esperado} (data-cols={atual})",
                       atual == esperado, f"rotulo={dito} cols={atual} esperado={esperado}")

            print("\n== C. o destaque de 1 camera vive no botao do PROPRIO quadro")
            bd = pag.locator("button.botao-trecho[title*='destaque']")
            checar("ha um botao de destaque por quadro", bd.count() >= 1, f"{bd.count()} botao(oes)")
            bd.first.click()
            pag.wait_for_selector("#destaque .janela", timeout=10000)
            pag.wait_for_timeout(800)
            checar("o destaque abriu com 1 janela", pag.locator("#destaque .janela").count() == 1,
                   f"{pag.locator('#destaque .janela').count()} janela(s)")
            pag.screenshot(path=str(pasta / "_icone-grade.png"))

            print("\n== D. o estado dormente da IA continua ligavel por dentro")
            # E' EXATAMENTE o que os testes de IA passaram a fazer (o botao saiu): ligar o estado na
            # mao e mandar redesenhar. Se isto quebrar, as provas de caixa/linha/selo quebraram junto.
            ligou = pag.evaluate("() => { S.ia = true; S.cameras.forEach((c) => desenharCaixas(c.id));"
                                 " return S.ia === true && typeof desenharCaixas === 'function'; }")
            checar("liga a IA na mao (S.ia = true + desenharCaixas) sem erro", ligou is True)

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
    print(f"\nTUDO OK: {checks} checagens — a barra perdeu os numeros/IA/Destacar/Tela cheia, o botao de "
          f"grade cicla os 4 modos mudando a grade, e o destaque de 1 camera esta no quadro")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
