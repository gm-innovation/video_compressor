#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA da REPRODUCAO CONTINUA sem travar (0.38.0, feature Reversa 005).

Palavras do dono (30/11/2026): "quando passa para o outro bloco a imagem para pra carregar, o buffer tem
que acontecer enquanto o bloco anterior esta' sendo transmitido". A causa medida no codigo era NOSSA, no
player: `desenharTrecho()` recriava o `<video>` a cada troca de bloco e so' pedia o proximo no fim do
atual, entao a imagem parava "para carregar" na emenda.

O que se MEDE, olhando a tela (tudo com blocos JA' em terra, `enviado`):
  1) o player e' DOIS `<video>` empilhados: um `na-tela` (o que toca) e um OCULTO (sem a classe);
  2) ao abrir um trecho, o PROXIMO bloco ja' vai sendo BAIXADO INTEIRO para o `<video>` oculto — o buffer
     acontece enquanto o atual toca (era isto que faltava);
  3) quando o atual ACABA, a emenda e' TROCA DE VISIBILIDADE no MESMO par de elementos (nenhum `src` novo
     e' pedido, nenhum `<video>` e' recriado) e o bloco emendado ja' esta' pronto (blob em memoria);
  4) a tela NAO recarrega e nao ha' erro de javascript.

    python tests/e2e-reproducao-continua-sem-travar.py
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
SENHA = "senha-da-prova-continua-038"
TOKEN_INGESTAO = "token-da-prova-continua"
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
    """Clica na FITA (a linha do tempo da 0.37.0) na altura do minuto do bloco (fracao do dia)."""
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
    """Um bloco de VERDADE, com os MESMOS flags do gravador de bordo (mp4 fragmentado).

    O bloco tem os 60 s de verdade do gravador (era 4 s): com bloco curto ele ACABAVA no meio da prova, o
    `ended` NATURAL emendava antes do `ended` da prova e o par de `<video>` lido mudava — uma corrida que
    nao tinha nada a ver com o que a prova mede (a TROCA sem recriar elemento)."""
    ff = shutil.which("ffmpeg")
    if not ff:
        return False
    r = subprocess.run([ff, "-hide_banner", "-nostdin", "-f", "lavfi",
                        "-i", "testsrc=size=320x240:rate=30", "-t", "60", "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-b:v", "800k", "-g", "30",
                        "-segment_format_options", "movflags=+frag_keyframe+empty_moov+default_base_moof",
                        "-f", "segment", "-segment_time", "60", "-reset_timestamps", "1",
                        "-strftime", "1", str(destino / "bloco-%Y%m%d-%H%M%S.mp4")],
                       capture_output=True, text=True, timeout=300)
    return r.returncode == 0 and bool(list(destino.glob("bloco-*.mp4")))


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-continua-038-"))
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
        # --- o PC de captura publicou 3 blocos JA' CHEGADOS em terra (todos `enviado`) ---
        agora = time.time()
        agora_min = time.localtime(agora).tm_min
        minuto = max(3, min(agora_min, 56))
        base_t = agora - (agora_min - minuto) * 60
        # os blocos nascem de VERDADE (mp4 fragmentado, os MESMOS flags do gravador de bordo) quando o
        # ffmpeg existe; sem ele, um cabecalho ftyp serve (a prova nao depende de playback real).
        dados = b""
        if mp4_fragmentado(hd):
            gerado = sorted(hd.glob("bloco-*.mp4"), key=lambda p: p.stat().st_size)[-1]
            if gerado.stat().st_size > 0:
                dados = gerado.read_bytes()
            for resto in hd.glob("bloco-*.mp4"):
                resto.unlink()
        blocos = []
        for k, t in enumerate([base_t - 120, base_t - 60, base_t]):   # antigo, meio, novo
            nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(t)) + ".mp4"
            (hd / nome).write_bytes(dados or (b"\x00\x00\x00\x18ftypmp42" + b"radar" * (200000 + k)))
            blocos.append({"arquivo": nome, "inicio": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t)),
                           "bytes": (hd / nome).stat().st_size, "fim": ""})
        antigo, meio, novo = blocos

        con = sqlite3.connect(str(banco))
        con.row_factory = sqlite3.Row
        dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
        emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (dono["cliente_id"],)).fetchone()
        emb_id = emb["id"]
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo)
                       VALUES ('radar-01',?,'Radar de oleo','',1,1,'','','dshow','','300k')""", (emb_id,))
        resumo = {"ligada": True, "camera": "radar-01", "blocos": len(blocos),
                  "bytes": sum(b["bytes"] for b in blocos)}
        con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                       VALUES (?, 'radar-01', ?, ?, ?)""",
                    (emb_id, json.dumps(resumo), json.dumps(blocos),
                     time.strftime("%Y-%m-%dT%H:%M:%S")))
        agora_utc = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "+00:00"
        # os 3 trechos INTEGROS em terra, cada um com o seu pedido `enviado`
        for i, b in enumerate(blocos, start=1):
            nome_pronto = f"ped-{i:04d}-{b['arquivo']}"
            (hd / nome_pronto).write_bytes((hd / b["arquivo"]).read_bytes())
            con.execute("""INSERT OR REPLACE INTO hd_pedidos
                           (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                           VALUES (?,?,'radar-01',?,'cliente@lecsor.test','enviado',?,?,'',?,?)""",
                        (f"ped-{i:04d}", emb_id, b["arquivo"], nome_pronto,
                         (hd / nome_pronto).stat().st_size, agora_utc, agora_utc))
        con.commit()
        con.close()
        print("     blocos publicados:", ", ".join(b["arquivo"] for b in blocos))
        print("     o mais ANTIGO tem por PROXIMO o do MEIO:", meio["arquivo"])

        erros: list[str] = []
        with sync_playwright() as p:
            navegador = p.chromium.launch(executable_path=_chromium() or None,
                                          args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
            pag = navegador.new_page(viewport={"width": 1440, "height": 900})
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
            entrar(pag, base, "/app/", "cliente@lecsor.test")
            pag.click('.item[data-tela="gravacoes"]')
            pag.wait_for_selector("#ldd-trilha", timeout=20000)

            print()
            print("== 1. o player sao DOIS <video>: um na tela (o que toca) e um OCULTO (o que pre-busca)")
            # abre o bloco MAIS ANTIGO — ele tem um PROXIMO (o do meio), entao ha' o que pre-buscar
            clicar_no_minuto(pag, antigo["inicio"])
            pag.wait_for_selector("#hd-trecho:not(.oculto)", timeout=15000)
            pag.wait_for_selector(".video-trecho.na-tela", timeout=15000)
            total = pag.locator(".video-trecho").count()
            na_tela = pag.locator(".video-trecho.na-tela").count()
            checar("o player monta DOIS <video> na mesma caixa e so' UM esta' na tela",
                   total == 2 and na_tela == 1, f"{total} video(s), na tela={na_tela}")

            print()
            print("== 2. ao tocar, o PROXIMO bloco vai sendo baixado INTEIRO no <video> oculto (o buffer)")
            # o buffer do proximo tem de acontecer ENQUANTO o atual toca — sem clique nenhum
            pag.wait_for_function(
                "() => { const v = [...document.querySelectorAll('.video-trecho')].find(x => !x.classList.contains('na-tela'));"
                " return v && v.dataset.arquivo && (v.src||'').startsWith('blob:'); }",
                timeout=25000)
            oculto_arq = pag.evaluate(
                "() => { const v=[...document.querySelectorAll('.video-trecho')].find(x=>!x.classList.contains('na-tela'));"
                " return v ? v.dataset.arquivo : null; }")
            checar("enquanto o bloco atual toca, o PROXIMO ja' esta' baixado inteiro (blob) no <video> oculto",
                   oculto_arq == meio["arquivo"], f"oculto={oculto_arq} esperado={meio['arquivo']}")

            print()
            print("== 3. a emenda (o atual acaba) e' troca de VISIBILIDADE — sem recriar <video> e sem travar")
            # A prova e' sobre a TROCA, nao sobre o relogio: o bloco da bancada tem 60 s e o `ended` NATURAL
            # nao chega no meio da prova; ainda assim pausa o <video> para o unico `ended` ser o da prova.
            # O QUE SE MEDE: o elemento <video> NAO pode ser recriado — o par e' o MESMO, so' muda a
            # visibilidade (era a recriacao que dava a pausa "para carregar"). Cada elemento recebe uma
            # MARCA no proprio objeto ANTES da emenda: um <video> recriado nasce sem ela. O `data-arquivo`
            # do slot OCIOSO MUDA de proposito — a pre-busca do bloco SEGUINTE continua enquanto o atual
            # toca (e' o pedido do dono) —, entao ele nao serve de comparacao; os elementos, sim.
            pag.evaluate("() => { const v=document.querySelector('.video-trecho.na-tela'); if (v) v.pause(); }")
            pag.wait_for_timeout(200)
            pag.evaluate("() => { for (const v of document.querySelectorAll('.video-trecho')) v.__marca = 'mesmo'; }")
            antes = pag.evaluate("() => [...document.querySelectorAll('.video-trecho')].map(v => v.dataset.arquivo)")
            # o atual "acaba" -> o handler `ended` emenda no proximo (o que ja' esta' no oculto)
            pag.evaluate("() => document.querySelector('.video-trecho.na-tela').dispatchEvent(new Event('ended'))")
            pag.wait_for_timeout(600)
            depois = pag.evaluate("() => [...document.querySelectorAll('.video-trecho')].map(v => v.dataset.arquivo)")
            marcas = pag.evaluate("() => [...document.querySelectorAll('.video-trecho')].map(v => v.__marca || 'NOVO')")
            ativo_agora = pag.evaluate(
                "() => { const v=document.querySelector('.video-trecho.na-tela');"
                " return v ? {arq:v.dataset.arquivo, ped:v.dataset.pedido, blob:(v.src||'').startsWith('blob:')} : null; }")
            checar("a emenda NAO recria nenhum <video> (os MESMOS elementos: so' troca de visibilidade)",
                   marcas == ["mesmo", "mesmo"], f"antes={antes} depois={depois} marcas={marcas}")
            checar("o bloco emendado passa a tocar na tela, ja' pronto do buffer (blob)",
                   bool(ativo_agora) and ativo_agora["arq"] == meio["arquivo"] and ativo_agora["blob"],
                   str(ativo_agora))
            checar("o player sobe o bloco do MEIO sem pedir `src` novo (nada de 'parar para carregar')",
                   bool(ativo_agora) and ativo_agora.get("ped") == "ped-0002", str(ativo_agora))

            print()
            print("== 4. a tela abre sem erro de javascript")
            checar("a pagina 'Gravacoes' com o play continuo abriu sem erro de javascript",
                   not erros, "; ".join(erros[:3]))
            pag.screenshot(path=str(tmp / "reproducao-continua.png"))
            navegador.close()

        print()
        if falhas:
            print(f"FALHOU — {len(falhas)} verificacao(oes):")
            for f in falhas:
                print("   -", f)
            return 1
        print("OK — o cliente abre um trecho do HD e a fita EMENDA o proximo bloco sem parar para carregar (0.38.0)")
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
