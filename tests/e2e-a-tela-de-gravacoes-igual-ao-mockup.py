#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA — 013: a tela de Gravacoes igual ao mockup congelado (o front que o dono exige).

Palavras do dono (verbatim):
  02/12/2026, com a imagem `mockup-hd-player-1366x768.png`: *"tem que ser esse front!"*
  e, antes: *"a tela de gravacao segue no padrao antigo, so' tem as duas abas de gravado do hd e gravado ao
  vivo, mas nao tem nada dentro delas e falta a aba de linha do tempo que e' a inicial da tela de gravacoes"*.
  Decisoes: *"e' logico! nas outras abas sao as listas"* · *"a" so' o que foi gravado do hd* · *"lista de
  gravacoes tambem, da mesma forma que a aba 'Gravado do HD', os nomes das abas sao auto explicativos"*.

Esta prova compara a tela real com o mockup congelado
(`_reversa_forward/013-a-aba-linha-do-tempo-e-as-duas-listas/`) por TEXTO e por ORDEM, contra a API de
verdade e um Chromium de verdade, com o cliente `cliente@lecsor.test`.

    python tests/e2e-a-tela-de-gravacoes-igual-ao-mockup.py
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SENHA = "senha-da-prova-013"
TOKEN = "token-da-prova-013"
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


def mp4(destino: pathlib.Path) -> bool:
    """Gera um mp4 de verdade (ffmpeg do pacote). Sem ele, o <video> nao tem o que tocar."""
    ff = ""
    for cand in (RAIZ / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe", RAIZ / "tools" / "ffmpeg" / "ffmpeg.exe"):
        if cand.exists():
            ff = str(cand)
            break
    if not ff:
        achado = shutil.which("ffmpeg")
        if not achado:
            return False
        ff = achado
    r = subprocess.run([ff, "-y", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=15", "-t", "3",
                        "-pix_fmt", "yuv420p", "-c:v", "libx264", "-an", str(destino / "bloco-x.mp4")],
                       capture_output=True)
    return r.returncode == 0


def abas(pag) -> list[dict]:
    return pag.evaluate("""() => [...document.querySelectorAll('#grav-abas button')].map((b) => ({
        rotulo: (b.textContent || '').trim(), dados: b.getAttribute('data-aba'),
        ativa: b.classList.contains('on'), oculta: b.hidden }))""")


def visivel(pag, sel: str) -> bool:
    return bool(pag.evaluate("""(sel) => { const e = document.querySelector(sel);
        if (!e) return false; const r = e.getBoundingClientRect();
        return !e.classList.contains('oculto') && r.width > 0 && r.height > 0; }""", sel))


def texto(pag, sel: str) -> str:
    return (pag.evaluate(
        "(sel) => { const e = document.querySelector(sel); return e ? (e.innerText || '') : ''; }", sel) or "")


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-013-"))
    banco = tmp / "pipeline.db"
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SENHA_DEMO": SENHA, "LECSOR_TOKEN_INGESTAO": TOKEN,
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
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    if not pronto:
        print("FALHA a API nao subiu:", (tmp / "api.log").read_text(errors="replace")[-600:])
        api.terminate()
        return 1

    hd = tmp / "gravacoes" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(banco))
    dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
    emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (dono[0],)).fetchone()[0]
    for cid, tipo, rot in (("radar-01", "radar", "Radar de óleo"), ("flir-01", "flir", "FLIR (térmica)")):
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                       VALUES (?,?,?,'',1,1,'','','dshow','',?,'300k')""", (cid, emb, rot, tipo))
    amostra = tmp / "amostra"
    amostra.mkdir(exist_ok=True)
    dados = b"\x00\x00\x00\x18ftypmp42" + b"radar" * 200000
    if mp4(amostra):
        gerado = sorted(amostra.glob("bloco-*.mp4"), key=lambda p: p.stat().st_size)[-1]
        if gerado.stat().st_size > 0:
            dados = gerado.read_bytes()
    agora_min = time.localtime().tm_min
    minuto = max(2, min(agora_min, 50))
    bloco = {}
    for cid in ("radar-01", "flir-01"):
        base_t = time.time() - (agora_min - minuto) * 60
        nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(base_t)) + f"-{cid}.mp4"
        (hd / nome).write_bytes(dados)
        bloco[cid] = nome
        resumo = {"ligada": True, "camera": cid.split("-")[0], "blocos": 1, "bytes": len(dados)}
        con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                       VALUES (?,?,?,?,?)""",
                    (emb, cid, json.dumps(resumo),
                     json.dumps([{"arquivo": nome, "inicio": time.strftime("%Y-%m-%dT%H:%M:%S",
                                                                          time.localtime(base_t)),
                                  "bytes": len(dados), "fim": ""}]),
                     time.strftime("%Y-%m-%dT%H:%M:%S")))
    trecho = "ped-0001-" + bloco["radar-01"]
    (hd / trecho).write_bytes(dados)
    criado = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "+00:00"
    con.execute("""INSERT OR REPLACE INTO hd_pedidos
                   (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                   VALUES ('ped-0001',?,'radar-01',?,'cliente@lecsor.test','enviado',?,?,'',?,?)""",
                (emb, bloco["radar-01"], trecho, len(dados), criado, criado))
    con.commit()
    con.close()
    print("     semeado: 2 cameras, 2 catalogos, 1 pedido 'enviado' com trecho\n")

    erros: list[str] = []
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=_chromium() or None,
                                args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        pag = nav.new_page(viewport={"width": 1366, "height": 768})
        pag.on("pageerror", lambda e: erros.append(str(e)))
        pag.goto(base + "/app/")
        pag.fill("#email", "cliente@lecsor.test")
        pag.fill("#senha", SENHA)
        pag.click("form#form-entrar button[type=submit]")
        pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
        pag.click('.item[data-tela="gravacoes"]')
        pag.wait_for_timeout(1500)

        print("== 1. AS TRES ABAS, NA ORDEM DO MOCKUP, E A 'LINHA DO TEMPO' ABERTA")
        a = abas(pag)
        checar("a barra de abas tem 3 abas", len(a) == 3, f"veio {len(a)}: {[x['rotulo'] for x in a]}")
        checar("a 1a aba e' 'Linha do tempo'",
               bool(a) and a[0]["rotulo"].startswith("Linha do tempo"), f"1a = {a[0]['rotulo'] if a else '-'}")
        checar("a 2a aba e' 'Gravado do HD'", len(a) > 1 and a[1]["rotulo"] == "Gravado do HD")
        checar("a 3a aba e' 'Gravado ao Vivo'", len(a) > 2 and a[2]["rotulo"] == "Gravado ao Vivo")
        checar("a aba inicial e' a 'Linha do tempo'", bool(a) and a[0]["ativa"])
        checar("a nota do prazo fica na barra de abas (mockup)",
               "7 dias ou até o download" in texto(pag, "#grav-abas"))
        checar("a fita do dia fica visivel na aba 'Linha do tempo'", visivel(pag, "#hd-linha-do-dia"))

        print("\n== 2. AS OUTRAS ABAS SAO AS LISTAS (e a fita sai de cena)")
        pag.click('#grav-abas [data-aba="hd"]')
        pag.wait_for_timeout(700)
        checar("na aba 'Gravado do HD' a fita fica oculta", not visivel(pag, "#hd-linha-do-dia"))
        checar("na aba 'Gravado do HD' a lista aparece", visivel(pag, "#grav-lista-hd"))
        t = texto(pag, "#grav-lista-hd")
        checar("a lista do HD tem o cabecalho do mockup", "os trechos que você tirou do HD do barco" in t, t[:120])
        for col in ("EMBARCAÇÃO", "CÂMERA", "TRECHO", "DURAÇÃO", "TAMANHO", "GUARDA ATÉ"):
            checar(f"a lista do HD tem a coluna {col}", col in t.upper())
        checar("a lista do HD tem o botao 'escolher outro trecho no HD'",
               "escolher outro trecho no HD" in t, t[:200])
        checar("a lista do HD mostra a linha do trecho trazido do HD",
               "assistir" in t and "baixar" in t, t[:200])
        checar("o prazo de guarda sai como DATA VALIDA (dd/mm/aaaa)",
               bool(re.search(r"\d{2}/\d{2}/\d{4}", t)), t[:300])
        checar("o prazo NAO sai 'Invalid Date'", "Invalid Date" not in t)

        pag.click('#grav-abas [data-aba="vivo"]')
        pag.wait_for_timeout(700)
        checar("na aba 'Gravado ao Vivo' a fita fica oculta", not visivel(pag, "#hd-linha-do-dia"))
        checar("na aba 'Gravado ao Vivo' a lista aparece", visivel(pag, "#grav-lista-vivo"))
        tv = texto(pag, "#grav-lista-vivo")
        checar("a lista do ao vivo tem o cabecalho do mockup",
               "o que você gravou na tela ao vivo" in tv, tv[:140])
        checar("a lista do ao vivo mantem o aviso da regra (J5)",
               "saem do lado terra quando você deixa a tela" in tv, tv[:300])

        print("\n== 3. O PLAYER ABERTO E' O DO MOCKUP (cabecalho, barra propria e a linha unica)")
        pag.click('#grav-abas [data-aba="linha"]')
        pag.wait_for_timeout(600)
        checar("voltando para a 'Linha do tempo' a fita aparece de novo", visivel(pag, "#hd-linha-do-dia"))
        pag.click('#grav-abas [data-aba="hd"]')
        pag.wait_for_timeout(600)
        botao = pag.query_selector("#grav-lista-hd [data-assistir]")
        checar("a lista do HD oferece 'assistir'", bool(botao))
        if botao:
            botao.click()
            pag.wait_for_timeout(2500)
            checar("com o trecho aberto a janela do player aparece", visivel(pag, "#hd-janela-player"))
            h = texto(pag, "#hd-trecho-h")
            checar("o titulo do player e' 'Reprodução do trecho · dd/mm/aaaa hh:mm:ss'",
                   bool(re.search(r"Reprodução do trecho · \d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}", h)), h)
            checar("o titulo NAO carrega o nome do arquivo", "-radar-01" not in h, h)
            for papel, nome in (("play", "o botao de pausa"), ("cheia", "o botao de tela cheia")):
                checar(f"o cabecalho tem {nome}",
                       pag.evaluate("(p) => !!document.querySelector(`#hd-trecho [data-papel=${p}]`)", papel))
            checar("o cabecalho tem 'baixar o trecho'", "baixar o trecho" in texto(pag, "#hd-trecho"),
                   texto(pag, "#hd-trecho")[:200])
            checar("o cabecalho tem 'voltar para a lista'", "voltar para a lista" in texto(pag, "#hd-trecho"))
            # 017 (dono, 03/12/2026): a barra de reproducao e a linha da nota sairam do rodape do cartao; os
            # MESMOS comandos passaram para as COLUNAS nas faixas pretas laterais (o letterbox da imagem).
            checar("o player tem a coluna de comandos nas laterais (017)",
                   visivel(pag, "#hd-trecho .controles-laterais"))
            for sel, nome in (("[data-papel='volta10']", "−10 s"), ("[data-papel='avanca10']", "+10 s"),
                              ("[data-papel='volume']", "o volume")):
                checar(f"os comandos tem {nome}",
                       pag.evaluate("(s) => !!document.querySelector"
                                    "('#hd-trecho .controles-laterais ' + s)", sel))
            checar("a barra propria de reproducao SAIU do cartao (017)",
                   not visivel(pag, "#hd-trecho .barra-trecho"))
            linha = texto(pag, "#hd-trecho")
            checar("a linha do trecho marcado SAIU do cartao (017)", "trecho marcado na fita" not in linha)
            checar("a nota do 'guardado no lado terra' SAIU do cartao (017)", "guardado no lado terra" not in linha)
        checar("nenhum erro de pagina", not erros, "; ".join(erros[:2]))

        png = pathlib.Path(tempfile.gettempdir()) / "prova-013-gravacoes.png"
        pag.screenshot(path=str(png), full_page=True)
        print("\nPNG:", png)
        nav.close()
    api.terminate()

    if falhas:
        print(f"\nFALHOU — {len(falhas)} checagem(ns): " + "; ".join(falhas))
        return 1
    print("\nOK — a tela de Gravacoes esta igual ao mockup (013)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
