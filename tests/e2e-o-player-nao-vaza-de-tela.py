#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA — 006: o player nao pode VAZAR para fora da tela de Gravacoes + a AGULHA segue o video.

Palavras do dono (30/11/2026): *"quando retorno da pagina 'Gravacoes' e vou para 'Visualizar', as paginas
sao 'misturadas'"* e *"a agulha precisa movimentar para acompanhar o andamento do video"*.

O DEFEITO (medido): `#hd-trecho` (o player) e IRMAO do `#palco` — fica FORA dos conteineres de tela. O
`desenharTela()` escondia o `#hd-filtro` e o `#hd-linha-do-dia` fora de `gravacoes`, mas NAO o `#hd-trecho`
(so' o `desenharTrecho()`, no ramo de gravacoes, o ligava). Indo para Visualizar, o player ficava visivel.
A agulha (`#ldd-cursor`) tambem ficava parada: ninguem a ligava ao `currentTime` do <video>.

O que se MEDE, olhando a tela:
  1) em Gravacoes, com um trecho aberto, o player esta' A VISTA;
  2) indo para Visualizar, o player SOME (e o `<video>` PAUSA — nada de tocar escondido) e a grade de
     cameras aparece no lugar;
  3) em Cameras, idem;
  4) voltando para Gravacoes, o player VOLTA e o `<video>` RETOMA (nao ficou pausado);
  5) a AGULHA: mexendo o `currentTime` do <video>, o cursor da fita ANDA junto;
  6) nada disso deixa erro de javascript.

    python tests/e2e-o-player-nao-vaza-de-tela.py
"""
from __future__ import annotations

import json
import os
import pathlib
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
SENHA = "senha-da-prova-nao-vaza-039"
TOKEN_INGESTAO = "token-da-prova-nao-vaza"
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
    """Clica na FITA (a linha do tempo) na altura do minuto do bloco (fracao do dia)."""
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


def mp4_fragmentado(destino: pathlib.Path) -> bool:
    """Um bloco de VERDADE (mp4 fragmentado, os MESMOS flags do gravador de bordo)."""
    ff = shutil.which("ffmpeg")
    if not ff:
        return False
    r = subprocess.run([ff, "-hide_banner", "-nostdin", "-f", "lavfi",
                        "-i", "testsrc=size=320x240:rate=30", "-t", "4", "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-b:v", "800k", "-g", "30",
                        "-segment_format_options", "movflags=+frag_keyframe+empty_moov+default_base_moof",
                        "-f", "segment", "-segment_time", "4", "-reset_timestamps", "1",
                        "-strftime", "1", str(destino / "bloco-%Y%m%d-%H%M%S.mp4")],
                       capture_output=True, text=True, timeout=180)
    return r.returncode == 0 and bool(list(destino.glob("bloco-*.mp4")))


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-nao-vaza-039-"))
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
        agora = time.time()
        agora_min = time.localtime(agora).tm_min
        minuto = max(2, min(agora_min, 57))
        base_t = agora - (agora_min - minuto) * 60
        dados = b""
        if mp4_fragmentado(hd):
            gerado = sorted(hd.glob("bloco-*.mp4"), key=lambda p: p.stat().st_size)[-1]
            if gerado.stat().st_size > 0:
                dados = gerado.read_bytes()
            for resto in hd.glob("bloco-*.mp4"):
                resto.unlink()
        nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(base_t)) + ".mp4"
        (hd / nome).write_bytes(dados or (b"\x00\x00\x00\x18ftypmp42" + b"radar" * 200000))
        bloco = {"arquivo": nome, "inicio": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(base_t)),
                 "bytes": (hd / nome).stat().st_size, "fim": ""}

        con = sqlite3.connect(str(banco))
        con.row_factory = sqlite3.Row
        dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
        emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (dono["cliente_id"],)).fetchone()
        emb_id = emb["id"]
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo)
                       VALUES ('radar-01',?,'Radar de oleo','',1,1,'','','dshow','','300k')""", (emb_id,))
        resumo = {"ligada": True, "camera": "radar-01", "blocos": 1, "bytes": bloco["bytes"]}
        con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                       VALUES (?, 'radar-01', ?, ?, ?)""",
                    (emb_id, json.dumps(resumo), json.dumps([bloco]),
                     time.strftime("%Y-%m-%dT%H:%M:%S")))
        agora_utc = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "+00:00"
        pronto_nome = f"ped-0001-{bloco['arquivo']}"
        (hd / pronto_nome).write_bytes((hd / bloco["arquivo"]).read_bytes())
        con.execute("""INSERT OR REPLACE INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                       VALUES ('ped-0001',?,'radar-01',?,'cliente@lecsor.test','enviado',?,?,'',?,?)""",
                    (emb_id, bloco["arquivo"], pronto_nome, (hd / pronto_nome).stat().st_size, agora_utc, agora_utc))
        con.commit()
        con.close()
        print("     bloco publicado:", bloco["arquivo"], "· mp4 de verdade:", bool(dados))

        erros: list[str] = []
        ruins: list[str] = []
        with sync_playwright() as p:
            navegador = p.chromium.launch(executable_path=_chromium() or None,
                                          args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
            pag = navegador.new_page(viewport={"width": 1440, "height": 900})
            pag.on("pageerror", lambda e: erros.append(str(e)))
            # so' os erros de JAVASCRIPT contam: "Failed to load resource" e' a grade de cameras pedindo o
            # fluxo ao vivo (nao existe relay na bancada) — e' do ambiente, nao do defeito desta prova.
            pag.on("console", lambda m: erros.append(m.text)
                   if (m.type == "error" and "Failed to load resource" not in m.text) else None)
            pag.on("response", lambda r: ruins.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            entrar(pag, base, "/app/", "cliente@lecsor.test")

            print()
            print("== 1. em Gravacoes, com um trecho aberto, o player esta' A VISTA")
            pag.click('.item[data-tela="gravacoes"]')
            pag.wait_for_selector("#ldd-trilha", timeout=20000)
            clicar_no_minuto(pag, bloco["inicio"])
            pag.wait_for_selector("#hd-trecho:not(.oculto)", timeout=15000)
            pag.wait_for_selector(".video-trecho.na-tela", timeout=15000)
            checar("o player aparece em Gravacoes (o trecho abriu)",
                   pag.locator("#hd-trecho:not(.oculto)").count() == 1, "o player nao abriu")

            print()
            print("== 2. indo para Visualizar, o player SOME (nada de pagina misturada)")
            pag.click('.item[data-tela="visualizar"]')
            try:
                pag.wait_for_selector("#hd-trecho.oculto", timeout=8000)
            except Exception:
                pass  # sem a correcao o player fica visivel: a verificacao abaixo reprova (prova vermelha)
            visivel = pag.evaluate("() => { const e=document.querySelector('#hd-trecho'); if(!e) return false;"
                                   " const r=e.getBoundingClientRect(); return r.width>0 && r.height>0; }")
            checar("o player SAI da tela de Visualizar (nao fica 'misturado')", not visivel, "o player continua visivel")
            camaras = pag.locator("#palco .janela[data-cam]").count()
            checar("a tela de Visualizar mostra a grade de cameras no lugar", camaras >= 1, f"{camaras} camera(s)")
            pausado = pag.evaluate("() => { const vs=[...document.querySelectorAll('.video-trecho')];"
                                   " return vs.length ? vs.every(v => v.paused) : true; }")
            checar("o <video> PAUSA ao sair (nao toca escondido)", pausado, "o video continuou tocando")

            print()
            print("== 3. em Cameras, o player tambem nao aparece")
            pag.click('.item[data-tela="cameras"]')
            pag.wait_for_timeout(400)
            checar("o player nao aparece em Cameras",
                   pag.locator("#hd-trecho:not(.oculto)").count() == 0, "o player vazou para Cameras")

            print()
            print("== 4. voltando para Gravacoes, o player VOLTA e o <video> RETOMA")
            pag.click('.item[data-tela="gravacoes"]')
            pag.wait_for_selector("#hd-trecho:not(.oculto)", timeout=15000)
            pag.wait_for_timeout(800)
            tocando = pag.evaluate("() => { const v=document.querySelector('.video-trecho.na-tela');"
                                   " return !!v && !v.paused; }")
            checar("o player volta a tocar de onde estava (a pausa era da troca de tela)",
                   tocando, "o video voltou pausado")

            print()
            print("== 5. a AGULHA anda junto com o video (`currentTime` -> cursor da fita)")
            pag.evaluate("() => { const v=document.querySelector('.video-trecho.na-tela'); if (v) v.pause(); }")
            pag.wait_for_timeout(300)
            # 07/12/2026: a medida encostava no limiar (0,0005% do dia) quando o video ja' tinha
            # tocado perto do alvo — o salto ficava minusculo e o teste falhava de vez em quando
            # ("agulha: 47.9196% -> 47.9201%", mesma corrida com e sem a correcao). Pondo o video no
            # INICIO do trecho antes de medir, o salto passa a ser grande e deterministico.
            pag.evaluate("() => { const v=document.querySelector('.video-trecho.na-tela');"
                         " if (v) v.currentTime = 0; }")
            pag.wait_for_timeout(600)
            antes = pag.evaluate("() => parseFloat(document.querySelector('#ldd-cursor').style.left)")
            pag.evaluate("() => { const v=document.querySelector('.video-trecho.na-tela');"
                         " if (v) v.currentTime = Math.max(3, (v.duration || 4) - 0.5); }")
            try:
                pag.wait_for_function(
                    "(a) => parseFloat(document.querySelector('#ldd-cursor').style.left) > a + 0.0005",
                    arg=antes, timeout=8000)
                andou = True
            except Exception:
                andou = False
            depois = pag.evaluate("() => parseFloat(document.querySelector('#ldd-cursor').style.left)")
            checar("a agulha (o cursor da fita) anda quando o video anda", andou, f"{antes}% -> {depois}%")
            print(f"     agulha: {antes:.4f}% -> {depois:.4f}%")

            print()
            print("== 6. nada disso deixa erro de javascript")
            checar("a jornada Gravações→Visualizar→Câmeras→Gravações nao deixou erro de javascript",
                   not erros, "; ".join(erros[:3]))
            print(f"     respostas >=400 (ambiente: a grade de cameras sem relay): {ruins[:4] or 'nenhuma'}")
            pag.screenshot(path=str(tmp / "player-nao-vaza.png"))
            navegador.close()

        print()
        if falhas:
            print(f"FALHOU — {len(falhas)} verificacao(oes):")
            for f in falhas:
                print("   -", f)
            return 1
        print("OK — o player so' aparece em Gravacoes e a agulha acompanha o video (0.39.0)")
        return 0
    finally:
        api.terminate()
        try:
            api.wait(timeout=10)
        except Exception:
            api.kill()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
