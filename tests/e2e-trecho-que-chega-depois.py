#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova do player — 007: o trecho que CHEGA DEPOIS de o cliente clicar tem de TOCAR.

Palavras do dono (01/12/2026): *"o player nao esta' funcionando"* + print do player em
`Reproducao do trecho · 01/12/2026 00:57:00`, `▶ 0:00`, sem imagem, com o texto "trecho marcado na fita ... · 10,7 MB — guardado no lado
terra · o streaming so' se mantem enquanto voce esta acompanhando" (a linha do mockup da 013).

O DEFEITO (medido com o bloco REAL da VPS, no Chrome): o cliente clica num bloco que AINDA nao chegou em
terra; o `<video>` e' montado na hora com `/api/hd/tocar?id=…&q=0` (0 byte) e o Chrome devolve
`MEDIA_ELEMENT_ERROR: Format error`. Esse erro e' PEGAJOSO: quando o bloco chega (pedido `enviado`), o app
troca o TEXTO para a linha do mockup ("... guardado no lado terra ..."), mas `P.arq` ja' e' aquele arquivo — o `usarSlot()` e' pulado
e o `<video>` fica quebrado em 0:00 PARA SEMPRE. O bloco e' TOCAVEL (duracao 59,99 s, frame renderiza).

O que se MEDE, olhando a tela:
  1) clicando num bloco que nao chegou, o player abre, NAO monta <video> e NAO deixa erro de midia;
  2) quando os primeiros bytes chegam do bordo, o trecho MONTA e TOCA sozinho (sem recarregar a tela);
  3) com o pedido `enviado`, o texto vira a linha do mockup ("... X MB — guardado no lado terra ...") e o
  4) nada disso deixa erro de javascript.

    python tests/e2e-trecho-que-chega-depois.py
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
SENHA = "senha-da-prova-trecho-depois-040"
TOKEN_INGESTAO = "token-da-prova-trecho-depois"
falhas: list[str] = []


def checar(texto: str, cond, detalhe: str = "") -> None:
    print(("OK   " if cond else "FALHA ") + texto + (f" — {detalhe}" if detalhe and not cond else ""))
    if not cond:
        falhas.append(texto)


def _chromium() -> str:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    for padrao in ("chromium-*/chrome-win64/chrome.exe", "chromium-*/chrome-linux/chrome"):
        achados = sorted(base.glob(padrao), reverse=True)
        if achados:
            return str(achados[0])
    return ""


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def entrar(pag, base: str, email: str) -> None:
    pag.goto(base + "/app/")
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


def bloco_de_verdade(destino: pathlib.Path) -> bool:
    """Um bloco de VERDADE: mp4 fragmentado, com SPS/PPS (os MESMOS flags do gravador de bordo)."""
    ff = shutil.which("ffmpeg")
    if not ff:
        return False
    r = subprocess.run([ff, "-hide_banner", "-nostdin", "-loglevel", "error", "-f", "lavfi",
                        "-i", "testsrc=size=320x240:rate=30", "-t", "5", "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-b:v", "800k", "-g", "30",
                        "-pix_fmt", "yuv420p", "-flags", "+global_header",
                        "-f", "mp4", "-movflags", "+frag_keyframe+empty_moov+default_base_moof",
                        str(destino)], capture_output=True, text=True, timeout=180)
    return r.returncode == 0 and destino.exists() and destino.stat().st_size > 0


ESTADO = """() => { const v=document.querySelector('.video-trecho.na-tela') || document.querySelector('.video-trecho');
    const cx=document.querySelector('#hd-trecho .duplo-video');
    const e=document.querySelector('.estado-trecho');
    return { caixaOculta: cx ? cx.classList.contains('oculto') : null,
             corrente: v ? (v.currentSrc || '') : null, duration: v ? v.duration : null,
             ready: v ? v.readyState : null, pausado: v ? v.paused : null,
             erro: v && v.error ? (v.error.code + ':' + v.error.message) : null,
             w: v ? v.videoWidth : null, texto: e ? e.textContent : '' }; }"""


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-trecho-depois-040-"))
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
        nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(base_t)) + ".mp4"
        inicio = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(base_t))
        # O BLOCO de verdade fica FORA do acervo ate' o bordo enviar (e' o caso do dono).
        fonte = tmp / "fonte.mp4"
        if not bloco_de_verdade(fonte):
            print("FALHA nao consegui gerar o bloco de verdade (ffmpeg do PATH)")
            api.terminate()
            return 1
        bytes_finais = fonte.stat().st_size

        con = sqlite3.connect(str(banco))
        con.row_factory = sqlite3.Row
        dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
        emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (dono["cliente_id"],)).fetchone()
        emb_id = emb["id"]
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo)
                       VALUES ('radar-01',?,'Radar de oleo','',1,1,'','','dshow','','300k')""", (emb_id,))
        bloco = {"arquivo": nome, "inicio": inicio, "bytes": bytes_finais, "fim": ""}
        resumo = {"ligada": True, "camera": "radar-01", "blocos": 1, "bytes": bytes_finais}
        con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                       VALUES (?, 'radar-01', ?, ?, ?)""",
                    (emb_id, json.dumps(resumo), json.dumps([bloco]), time.strftime("%Y-%m-%dT%H:%M:%S")))
        agora_utc = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "+00:00"
        # O PEDIDO NASCE SEM BYTES: o bordo ainda nao comecou a mandar (0 byte em terra).
        con.execute("""INSERT OR REPLACE INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                       VALUES ('ped-0001',?,'radar-01',?,'cliente@lecsor.test','pedido','',0,'',?,NULL)""",
                    (emb_id, nome, agora_utc))
        con.commit()
        con.close()
        print("     bloco:", nome, "· o bordo ainda NAO mandou (0 byte em terra)")

        parciais: list[str] = []
        erros: list[str] = []
        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=_chromium() or None,
                                    args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
            pag = nav.new_page(viewport={"width": 1440, "height": 900})
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.on("console", lambda m: erros.append(m.text)
                   if (m.type == "error" and "Failed to load resource" not in m.text) else None)
            entrar(pag, base, "cliente@lecsor.test")

            print()
            print("== 1. o cliente clica num bloco que AINDA NAO chegou em terra")
            pag.click('.item[data-tela="gravacoes"]')
            pag.wait_for_selector("#ldd-trilha", timeout=20000)
            clicar_no_minuto(pag, inicio)
            pag.wait_for_selector("#hd-trecho:not(.oculto)", timeout=15000)
            pag.wait_for_timeout(1500)
            e1 = pag.evaluate(ESTADO)
            print("     ", json.dumps(e1, ensure_ascii=False)[:220])
            checar("o player abre (o trecho foi pedido ao bordo)", pag.locator("#hd-trecho:not(.oculto)").count() == 1)
            checar("o app NAO monta <video> sem bytes (nada de erro de midia pegajoso)",
                   e1["caixaOculta"] is True, f"a caixa do video esta' a' mostra (caixaOculta={e1['caixaOculta']})")
            checar("nenhum erro de midia no <video> (era o defeito do dono)", e1["erro"] is None,
                   f"o <video> quebrou: {e1['erro']}")
            checar("o app DIZ que o bordo esta' mandando (nao mente 'toca o que chegou')",
                   "bordo" in (e1["texto"] or "").lower(), e1["texto"])

            print()
            print("== 2. o bloco COMEÇA a chegar do bordo (os primeiros bytes em terra)")
            parcial = hd / f"ped-0001-{nome}"
            parcial.write_bytes(fonte.read_bytes()[: max(64, bytes_finais // 3)])
            parciais.append(str(parcial))
            try:
                pag.wait_for_function(
                    "() => { const v=document.querySelector('.video-trecho.na-tela');"
                    " return !!v && v.readyState >= 2 && !v.error; }", timeout=30000)
                montou = True
            except Exception:
                montou = False
            e2 = pag.evaluate(ESTADO)
            print("     ", json.dumps(e2, ensure_ascii=False)[:220])
            checar("o trecho MONTA e TOCA sozinho quando os bytes chegam (o caso do dono)", montou, e2["erro"] or "nao montou")
            checar("o video decodifica (duracao > 0 e imagem resolvida)",
                   bool(e2["duration"] and e2["duration"] > 0) and (e2["w"] or 0) > 0,
                   f"duration={e2['duration']} w={e2['w']}")
            checar("sem erro de midia depois de montar", e2["erro"] is None, str(e2["erro"]))
            checar("o app diz que esta' chegando o que faltou", "chegando" in (e2["texto"] or "").lower(), e2["texto"])

            print()
            print("== 3. o pedido fica `enviado` (o bloco chegou inteiro)")
            shutil.copyfile(fonte, parcial)
            with sqlite3.connect(str(banco)) as c:
                c.execute("UPDATE hd_pedidos SET estado='enviado', trecho=?, bytes=?, pronto_em=? WHERE id='ped-0001'",
                          (f"ped-0001-{nome}", bytes_finais, time.strftime("%Y-%m-%dT%H:%M:%S") + "+00:00"))
            # 017 (dono, 03/12/2026): a linha da nota saiu da tela — a TELA agora mostra que o trecho chegou
            # pelo VIDEO tocando e pelo "baixar o trecho" ganhando destino (`href`, que so' existe com o
            # pedido `enviado`): e' esse o sinal observavel, e e' o que esta prova passa a medir.
            try:
                pag.wait_for_function(
                    "() => { const a=document.querySelector('#hd-trecho a[data-papel=\"baixarTrecho\"]');"
                    " return !!a && !!a.getAttribute('href'); }", timeout=25000)
                completo = True
            except Exception:
                completo = False
            # O arquivo TROCA por baixo do <video> que esta' tocando: o player pode precisar da re-montagem
            # (a recuperacao da 007). Mede-se a TELA depois que ela assenta — nao no meio da troca.
            try:
                pag.wait_for_function(
                    "() => { const v=document.querySelector('.video-trecho.na-tela');"
                    " return !!v && v.readyState >= 2 && !v.error; }", timeout=30000)
                assentou = True
            except Exception:
                assentou = False
            e3 = pag.evaluate(ESTADO)
            print("     ", json.dumps(e3, ensure_ascii=False)[:220])
            checar("o 'baixar o trecho' ganha destino (a tela SABE que o trecho chegou em terra)", completo,
                   "href=%r texto=%r" % (pag.evaluate(
                       "() => { const a=document.querySelector('#hd-trecho a[data-papel=\"baixarTrecho\"]');"
                       " return a ? a.getAttribute('href') : null; }"), e3["texto"]))
            checar("e o video CONTINUA tocando (a chegada nao deixa o player quebrado)",
                   assentou and e3["erro"] is None and e3["ready"] >= 2,
                   f"ready={e3['ready']} erro={e3['erro']}")
            pag.screenshot(path=str(tmp / "trecho-que-chega-depois.png"))

            print()
            print("== 4. nada disso deixa erro de javascript")
            checar("a jornada nao deixou erro de javascript", not erros, "; ".join(erros[:3]))
            nav.close()

        print()
        if falhas:
            print(f"FALHOU — {len(falhas)} verificacao(oes):")
            for f in falhas:
                print("   -", f)
            return 1
        print("OK — o trecho que chega DEPOIS do clique toca sozinho (0.40.0)")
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
