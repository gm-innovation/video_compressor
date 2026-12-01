#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA: o CLIENTE ve o HD do radar na linha do tempo do DVR, PEDE o trecho e BAIXA (0.34.0).

Palavras do dono (19/11/2026): "mesmo que o cliente nao acione o streaming do radar de oleo, as imagens
estarao sendo comprimidas e gravadas full time, o cliente pode acessar as imagens a qualquer momento" e
"o cliente vai procurar na linha do tempo de acordo com data e hora".

REESCRITA na 0.34.0 (dono, 30/11/2026: "isso esta' muito confuso, nao precisa tambem dessa lista no bloco
abaixo 'Gravado a bordo...'"). A lista "Gravado a bordo" SAIU da pagina: o que era a tabela do HD virou a
LINHA DO TEMPO (o DVR). O que se prova agora, olhando a tela:

  1) a pagina unica "Gravacoes" abre com o DIA (um caminho so': passo + campo + "hoje") — SEM o filtro
     `de…ate'`, sem listas de hora/minuto e SEM a lista "Gravado a bordo";
  2) a LINHA DO TEMPO e' a FITA CONTINUA do radar (0.37.0): os blocos viram UMA faixa, sem emenda;
  3) o trecho que JA' chegou em terra toca no player e BAIXA o arquivo inteiro;
  4) o trecho que ainda nao foi pedido: o clique na fita vira pedido DE VERDADE no lado terra;
  5) a tela nao tem erro de javascript.

    python tests/e2e-tela-do-radar-hd-do-cliente.py
"""
from __future__ import annotations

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
SENHA = "senha-da-prova-do-radar-070"
TOKEN_INGESTAO = "token-da-prova-do-radar"
falhas: list[str] = []


def checar(texto: str, cond, detalhe: str = "") -> None:
    print(("OK   " if cond else "FALHA ") + texto + (f" — {detalhe}" if detalhe and not cond else ""))
    if not cond:
        falhas.append(texto)


def _chromium() -> str:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    achados = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(achados[0]) if achados else ""


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def entrar(pag, base: str, raiz: str, email: str) -> None:
    pag.goto(base + raiz)
    pag.fill("#email", email)
    pag.fill("#senha", SENHA)
    pag.click("form#form-entrar button[type=submit]")
    pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)


def clicar_no_minuto(pag, inicio_iso: str) -> None:
    """Clica na FITA (a linha do tempo da 0.37.0) na altura do minuto do bloco. A fita abre em 24h, entao
    a posicao e' a fracao do dia (o mesmo desenho do cursor: minuto / 1440)."""
    minuto_do_dia = int(inicio_iso[11:13]) * 60 + int(inicio_iso[14:16])
    # 0.41.0: a fita abre em 20 min (a agulha de segundo a segundo); o clique aqui e' a fracao do DIA
    # inteiro — volta o zoom para 24h primeiro, senao cairia no minuto errado.
    pag.click('#ldd-zoom .pil[data-janela="1440"]')
    pag.wait_for_timeout(250)
    campo = pag.locator("#ldd-campo")
    campo.scroll_into_view_if_needed()
    caixa = campo.bounding_box()
    x = caixa["x"] + max(2, min(caixa["width"] - 3, caixa["width"] * (minuto_do_dia / 1440.0)))
    pag.mouse.click(x, caixa["y"] + caixa["height"] / 2)


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-tela-hd-"))
    banco = tmp / "pipeline.db"
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SENHA_DEMO": SENHA,
                "LECSOR_TOKEN_INGESTAO": TOKEN_INGESTAO,
                "LECSOR_GRAVACOES_DIR": str(tmp / "gravacoes"), "PYTHONIOENCODING": "utf-8"})
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_DESTINO_SRT", "LECSOR_EMBARCACAO"):
        env.pop(k, None)
    porta = porta_livre()
    api = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta), "--semear-demo"],
                           cwd=str(RAIZ), env=env, stdout=(tmp / "api.log").open("wb"),
                           stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{porta}"
    pronto = False
    for _ in range(80):
        try:
            with urllib.request.urlopen(base + "/api/saude", timeout=3):
                pronto = True
                break
        except Exception:
            time.sleep(0.5)
    if not pronto:
        print("FALHA a API nao subiu:", (tmp / "api.log").read_text(errors="replace")[-500:])
        api.terminate()
        return 1

    hd = tmp / "gravacoes" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    try:
        con = sqlite3.connect(str(banco))
        con.row_factory = sqlite3.Row
        dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
        emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (dono["cliente_id"],)).fetchone()
        if not emb:
            print("FALHA o banco de demonstracao nao tem embarcacao para o cliente")
            return 1
        emb_id = emb["id"]
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo)
                       VALUES ('radar-01',?,'Radar de oleo','',1,1,'','','dshow','','300k')""", (emb_id,))
        agora = time.time()
        # Os 3 blocos caem SEMPRE na HORA DE AGORA (a linha do tempo abre nela): os minutos ficam entre
        # 0 e 57 da hora corrente, para a hora de agora ter os 3 trechos clicaveis.
        agora_min = time.localtime(agora).tm_min
        minuto = max(2, min(agora_min, 57))
        base_t = agora - (agora_min - minuto) * 60
        blocos = []
        for k in (0, 1, 2):
            nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(base_t - 60 * k)) + ".mp4"
            bloco = hd / nome
            bloco.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"radar" * (2000 + k))
            blocos.append({"arquivo": nome, "inicio": time.strftime("%Y-%m-%dT%H:%M:%S",
                                                                   time.localtime(base_t - 60 * k)),
                           "bytes": bloco.stat().st_size, "fim": ""})
        print("     blocos publicados: " + ", ".join(b["inicio"][11:] for b in blocos))
        resumo = {"ligada": True, "camera": "radar-01", "blocos": len(blocos),
                  "bytes": sum(b["bytes"] for b in blocos)}
        con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                       VALUES (?, 'radar-01', ?, ?, ?)""",
                    (emb_id, json.dumps(resumo), json.dumps(blocos), time.strftime("%Y-%m-%dT%H:%M:%S")))
        # o mais novo ja' foi pedido e chegou: o cliente toca no player e BAIXA (ped-0001)
        pronto_nome = f"ped-0001-{blocos[0]['arquivo']}"
        (hd / pronto_nome).write_bytes((hd / blocos[0]["arquivo"]).read_bytes())
        agora_utc = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "+00:00"
        con.execute("""INSERT OR REPLACE INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                       VALUES ('ped-0001',?,'radar-01',?,'cliente@lecsor.test','enviado',?,?,?,?,?)""",
                    (emb_id, blocos[0]["arquivo"], pronto_nome, (hd / pronto_nome).stat().st_size,
                     "", agora_utc, agora_utc))
        con.commit()
        con.close()

        with sync_playwright() as pw:
            nav = pw.chromium.launch(executable_path=_chromium() or None)
            pag = nav.new_context(viewport={"width": 1500, "height": 950}).new_page()
            erros: list[str] = []
            pag.on("pageerror", lambda e: erros.append(str(e)))
            entrar(pag, base, "/app/", "cliente@lecsor.test")

            menu = pag.locator(".lateral").inner_text()
            checar("o menu do cliente tem o item 'Gravações'", "Gravações" in menu, menu[:120])
            pag.click('[data-tela="gravacoes"]')
            pag.wait_for_selector("#hd-linha-do-dia:not(.oculto)", timeout=20000)
            pag.wait_for_timeout(2500)

            print()
            print("== 1. UM caminho só: o DIA (o filtro 'de…até' e a lista 'Gravado a bordo' saíram)")
            checar("a pagina abre com o DIA (passo anterior, campo de data, passo seguinte e 'hoje')",
                   pag.locator("#hd-de-data").count() == 1 and pag.locator("#hd-dia-antes").count() == 1
                   and pag.locator("#hd-dia-depois").count() == 1 and pag.locator("#hd-hoje").count() == 1)
            checar("o filtro 'de…até' e os atalhos NAO existem mais",
                   pag.locator("#hd-de-hora").count() == 0 and pag.locator("#hd-de-min").count() == 0
                   and pag.locator("#hd-ate-data").count() == 0 and pag.locator("#hd-atalhos").count() == 0)
            checar("a lista 'Gravado a bordo' SAiu da pagina (nao ha tabela do HD)",
                   "Gravado a bordo" not in pag.locator("#palco").inner_text())

            print()
            print("== 2. a LINHA DO TEMPO e' a FITA CONTINUA do radar (os 3 blocos = UMA faixa)")
            pag.wait_for_selector("#ldd-fita .ldd-faixa", timeout=20000)
            faixas = pag.locator("#ldd-fita .ldd-faixa")
            checar("os 3 minutos gravados do radar sao UMA faixa continua (nao 3 emendas)",
                   faixas.count() == 1, f"{faixas.count()} faixa(s)")
            ini = min(b["inicio"] for b in blocos)
            fim = max(b["inicio"] for b in blocos)
            fim_min = int(fim[11:13]) * 60 + int(fim[14:16]) + 1
            checar("a faixa cobre o trecho do radar do primeiro ao ultimo bloco",
                   faixas.first.get_attribute("data-ini") == ini[11:16]
                   and faixas.first.get_attribute("data-fim") == f"{fim_min // 60:02d}:{fim_min % 60:02d}",
                   f"{faixas.first.get_attribute('data-ini')} → {faixas.first.get_attribute('data-fim')}")

            print()
            print("== 3. o trecho que JA' chegou em terra toca no player e BAIXA")
            clicar_no_minuto(pag, blocos[0]["inicio"])
            pag.wait_for_selector("#hd-trecho:not(.oculto)", timeout=15000)
            pag.wait_for_selector(".video-trecho.na-tela", timeout=15000)
            # 0.38.0: DOIS <video> (o que toca e o que pre-carrega o proximo). O que esta' tocando e' o
            # que tem a classe `na-tela` — e' nele que o player aponta o pedido.
            ativo = pag.locator(".video-trecho.na-tela").first
            ped = ativo.get_attribute("data-pedido") or ""
            src = ativo.get_attribute("src") or ""
            checar("o trecho do radar que ja' esta' em terra abre no player",
                   ped == "ped-0001" and "/api/hd/tocar?id=ped-0001" in src, f"{ped} · {src[:60]}")
            baixar = pag.locator('#hd-trecho a[href*="/api/hd/baixar?id="]')
            checar("o trecho pronto oferece o BAIXAR", baixar.count() == 1, f"{baixar.count()} link(s)")
            with pag.expect_download() as dl:
                baixar.first.click()
            tamanho = pathlib.Path(dl.value.path()).stat().st_size
            esperado = (hd / blocos[0]["arquivo"]).stat().st_size
            checar("o cliente BAIXOU o trecho inteiro do radar", tamanho == esperado,
                   f"{tamanho} B x {esperado} B")

            print()
            print("== 4. o trecho que ainda nao foi pedido: o clique na FITA vira pedido no lado terra")
            with pag.expect_response(lambda r: "/api/hd/pedir" in r.url) as resp:
                clicar_no_minuto(pag, blocos[1]["inicio"])
            print("     POST /api/hd/pedir -> " + f"{resp.value.status} {resp.value.text()[:140]}")
            time.sleep(2.0)
            con = sqlite3.connect(str(banco))
            novos = con.execute("SELECT COUNT(*) FROM hd_pedidos WHERE estado='pedido'").fetchone()[0]
            con.close()
            checar("o clique no minuto criou o pedido no lado terra (fila do bordo)", novos >= 1, f"{novos}")

            checar("a pagina 'Gravações' do cliente abriu sem erro de javascript", not erros,
                   "; ".join(erros)[:160])
            nav.close()
    finally:
        api.terminate()

    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("OK — o cliente acha o trecho do radar na linha do tempo do DVR, toca, baixa e pede novo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
