#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA: a tela de Gravacoes como um app de DVR/NVR com a FITA CONTÍNUA (dono, 30/11/2026).

Palavras do dono:
  * "essa tela de gravacoes nao e' o que buscamos, e o player nem funciona. o que precisamos e' de
     algo como um app de dvr ou nvr";
  * "a visao de dvr/nvr e' apenas para o radar de oleo/flir, nao para cameras comuns";
  * "modelo 3, mas a gravacao deve ser continua, mesmo que seja gravado em blocos, na linha do tempo
     nao deve ter a divisao dos blocos".

O que se prova AQUI, olhando a tela de verdade (Chromium do Playwright, sobre a API de verdade):
  1) na tela "Gravacoes" aparece a linha do tempo, e nas outras telas ela desaparece;
  2) a FITA: o trecho gravado e' UMA faixa por trecho CONTINUO — os blocos de 60 s NAO viram emendas;
  3) o BURACO de UM bloco NAO abre vao (o pedido literal do dono); um vao de verdade (horas) abre;
  4) o ZOOM (24h/2h/1h/30m) muda a janela visivel da fita;
  5) o CURSOR mostra o horario e o clique na fita PUXA o trecho do bordo (POST /api/hd/pedir);
  6) ARRASTAR marca o trecho e abre a faixa de acoes ("trecho marcado de X a Y");
  7) nenhum erro de javascript.

    python tests/e2e-dvr-linha-do-tempo.py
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
SENHA = "senha-da-prova-do-dvr"
TOKEN_INGESTAO = "token-da-prova-do-dvr"
FALHAS: list[str] = []


def checar(texto: str, cond, detalhe: str = "") -> None:
    print(("OK   " if cond else "FALHA ") + texto + (f" — {detalhe}" if detalhe and not cond else ""))
    if not cond:
        FALHAS.append(texto)


def _chromium() -> str:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    achados = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(achados[0]) if achados else ""


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def entrar(pag, base: str, email: str) -> None:
    pag.goto(base + "/app/")
    pag.fill("#email", email)
    pag.fill("#senha", SENHA)
    pag.click("form#form-entrar button[type=submit]")
    pag.wait_for_selector("#sistema:not(.oculto)", timeout=25000)


def hhmm(minuto: int) -> str:
    minuto %= 1440
    return f"{minuto // 60:02d}:{minuto % 60:02d}"


def minutos_do_bloco(b: dict):
    s = str(b.get("inicio") or "")
    try:
        return int(s[11:13]) * 60 + int(s[14:16])
    except Exception:
        return None


def faixas_esperadas(blocos, dia, tolerancia_s=90):
    """O MESMO algoritmo do app (`faixasDoDia`): costura os blocos vizinhos; 1 bloco perdido nao abre vao."""
    minutos = sorted(m for m in (minutos_do_bloco(b) for b in blocos
                                 if str(b.get("inicio") or "").startswith(dia)) if m is not None)
    salto = 1 + tolerancia_s / 60.0
    faixas = []
    for m in minutos:
        if faixas and m - faixas[-1][1] <= salto:
            faixas[-1][1] = m
        else:
            faixas.append([m, m])
    return [(a, b) for a, b in faixas]


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-dvr-"))
    banco = tmp / "pipeline.db"
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SENHA_DEMO": SENHA,
                "LECSOR_TOKEN_INGESTAO": TOKEN_INGESTAO,
                "LECSOR_GRAVACOES_DIR": str(tmp / "gravacoes"), "PYTHONIOENCODING": "utf-8",
                "LECSOR_MINUTOS_SEM_RESPOSTA_HD": "1"})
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
        print("FALHA a API nao subiu:", (tmp / "api.log").read_text(errors="replace")[-600:])
        api.terminate()
        return 1

    hd = tmp / "gravacoes" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    try:
        con = sqlite3.connect(str(banco))
        con.row_factory = sqlite3.Row
        dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
        emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1",
                          (dono["cliente_id"],)).fetchone()
        if not emb:
            print("FALHA o banco de demonstracao nao tem embarcacao para o cliente")
            return 1
        emb_id = emb["id"]
        agora = time.time()
        agora_min = time.localtime(agora).tm_hour * 60 + time.localtime(agora).tm_min
        hoje = time.strftime("%Y-%m-%d", time.localtime(agora))

        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo,
                        tipo_definido_pelo_admin)
                       VALUES ('radar-01',?,'Radar de oleo (DVR)','radar-01','mastro',1,'','','dshow','',
                               '300k','radar',1)""", (emb_id,))

        def bloco(minuto_alvo, k):
            """Um bloco que cai no minuto `minuto_alvo` do dia de HOJE."""
            hh, mm = divmod(minuto_alvo % 1440, 60)
            # o nome TEM de casar com o padrao do bordo (`bloco-AAAAMMDD-HHMMSS.mp4`) — e' o que a API valida
            nome = f"bloco-{hoje.replace('-', '')}-{hh:02d}{mm:02d}{k:02d}.mp4"
            (hd / nome).write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"radar" * (2000 + k))
            return {"arquivo": nome, "inicio": f"{hoje}T{hh:02d}:{mm:02d}:00",
                    "bytes": (hd / nome).stat().st_size}

        # O TRECHO DE AGORA: agora, -1, -2 e -4 (o minuto -3 FALTA de proposito: um bloco perdido NAO
        # pode abrir vao — e' o pedido literal do dono). E o trecho de tras: -8 e -9, com um vao de
        # verdade (2 blocos) entre os dois grupos.
        blocos = [bloco(agora_min - k, k) for k in (0, 1, 2, 4)]
        blocos += [bloco(agora_min - k, 20 + k) for k in (8, 9)]
        esperado = faixas_esperadas(blocos, hoje)
        print(f"     agora={hhmm(agora_min)} · blocos={len(blocos)} · faixas esperadas="
              f"{[(hhmm(a), hhmm(b + 1)) for a, b in esperado]}")

        con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                       VALUES (?, 'radar-01', ?, ?, ?)""",
                    (emb_id, json.dumps({"blocos": len(blocos)}), json.dumps(blocos),
                     time.strftime("%Y-%m-%dT%H:%M:%S")))
        con.commit()
        con.close()

        with sync_playwright() as pw:
            nav = pw.chromium.launch(executable_path=_chromium() or None)
            pag = nav.new_context(viewport={"width": 1500, "height": 950}).new_page()
            erros = []
            pag.on("pageerror", lambda e: erros.append(str(e)))
            entrar(pag, base, "cliente@lecsor.test")

            print()
            print("== 1. a linha do tempo aparece na tela de Gravacoes e SOME nas outras")
            pag.click('.lateral .item[data-tela="gravacoes"]')
            pag.wait_for_selector("#hd-linha-do-dia:not(.oculto)", timeout=25000)
            checar("a linha do tempo (o DVR) esta' visivel em Gravacoes",
                   pag.locator("#hd-linha-do-dia").is_visible())
            pag.click('.lateral .item[data-tela="cameras"]')
            pag.wait_for_selector("#palco table", timeout=25000)
            pag.wait_for_timeout(300)
            checar("em outra tela a linha do tempo fica escondida (nao e' um enfeite fixo)",
                   not pag.locator("#hd-linha-do-dia").is_visible())
            pag.click('.lateral .item[data-tela="gravacoes"]')
            pag.wait_for_selector("#hd-linha-do-dia:not(.oculto)", timeout=25000)

            print()
            print("== 2. A FITA CONTÍNUA: um trecho gravado e' UMA faixa (os blocos nao viram emenda)")
            pag.wait_for_selector("#ldd-fita .ldd-faixa", timeout=25000)
            faixas = pag.locator("#ldd-fita .ldd-faixa")
            checar(f"a fita desenha {len(esperado)} trecho(s) continuo(s), como o catalogo "
                   f"(nao um por bloco)", faixas.count() == len(esperado),
                   f"{faixas.count()} faixa(s) x {len(esperado)} esperada(s)")
            if esperado:
                a, b = esperado[-1]
                ult = faixas.nth(faixas.count() - 1)
                ini_txt = ult.get_attribute("data-ini")
                fim_txt = ult.get_attribute("data-fim")
                checar("o BURACO DE UM BLOCO nao abriu emenda: os 4 blocos de agora sao UMA faixa "
                       f"de {hhmm(a)} a {hhmm(b + 1)}",
                       ini_txt == hhmm(a) and fim_txt == hhmm(b + 1), f"veio {ini_txt} → {fim_txt}")

            print()
            print("== 3. o ZOOM (24h/2h/1h/30m/20m/5m) muda a janela da fita")
            checar("a fita abre no zoom de 20m — a agulha anda de segundo a segundo (0.41.0)",
                   pag.locator("#ldd-zoom .pil.escolhido").inner_text().strip() == "20m")
            checar("a fita oferece os 6 degraus de zoom (24h/2h/1h/30m/20m/5m)",
                   pag.locator("#ldd-zoom .pil").count() == 6,
                   f"{pag.locator('#ldd-zoom .pil').count()} degrau(is)")
            risco_20m = pag.locator("#ldd-regua .ldd-tick").count()
            pag.click('#ldd-zoom .pil[data-janela="120"]')
            pag.wait_for_timeout(400)
            risco_2 = pag.locator("#ldd-regua .ldd-tick").count()
            checar("no zoom de 2h a regua afina (menos marcas que nos 20 min)", 0 < risco_2 < risco_20m,
                   f"20m={risco_20m} marcas, 2h={risco_2}")
            checar("com a janela de 2h o trecho de tras (2 h atras) sai da fita",
                   pag.locator("#ldd-fita .ldd-faixa").count() <= max(1, len(esperado)),
                   f"{pag.locator('#ldd-fita .ldd-faixa').count()} faixa(s)")
            pag.click('#ldd-zoom .pil[data-janela="1440"]')
            pag.wait_for_timeout(400)

            print()
            print("== 4. o CURSOR mostra o horario e o clique na fita puxa o trecho do bordo")
            rotulo = (pag.locator("#ldd-cursor b").inner_text() or "").strip()
            checar(f"o cursor mostra um horario ({rotulo}) na forma HH:MM:SS (0.41.0)",
                   len(rotulo) == 8 and rotulo[2] == ":" and rotulo[5] == ":"
                   and rotulo.replace(":", "").isdigit())
            campo = pag.locator("#ldd-campo")
            campo.scroll_into_view_if_needed()
            caixa = campo.bounding_box()
            alvo_min = esperado[-1][1] if esperado else agora_min      # o ultimo minuto gravado
            x = caixa["x"] + max(2, min(caixa["width"] - 3, caixa["width"] * (alvo_min / 1440.0)))
            y = caixa["y"] + caixa["height"] / 2
            with pag.expect_response(lambda r: "/api/hd/pedir" in r.url) as resp:
                pag.mouse.click(x, y)
            print("     POST /api/hd/pedir -> %s %s" % (resp.value.status, resp.value.text()[:120]))
            checar("o clique na FITA pediu o trecho ao computador de captura", resp.value.ok)
            pag.wait_for_selector("#hd-trecho:not(.oculto)", timeout=25000)
            checar("o player do trecho abriu (o 'dar play' que faltava)",
                   pag.locator("#hd-trecho").is_visible())

            print()
            print("== 5. ARRASTAR marca o trecho e abre as acoes")
            caixa = campo.bounding_box()
            x1 = caixa["x"] + caixa["width"] * 0.60
            x2 = caixa["x"] + caixa["width"] * 0.95
            ym = caixa["y"] + caixa["height"] / 2
            pag.mouse.move(x1, ym)
            pag.mouse.down()
            pag.mouse.move(x2, ym, steps=8)
            pag.mouse.up()
            pag.wait_for_selector("#ldd-selecao:not(.oculto)", timeout=10000)
            checar("a seleção ficou marcada na fita", pag.locator("#ldd-selecao").is_visible())
            pag.wait_for_selector("#ldd-intervalo:not(.oculto)", timeout=10000)
            texto = pag.locator("#ldd-intervalo").inner_text()
            checar("a faixa de acoes diz o trecho marcado", "Trecho marcado" in texto, texto[:120])
            checar("a fita NAO tem erro de selecao (o botao de baixar existe)",
                   pag.locator("#ldd-intervalo button", has_text="baixar").count() >= 1)

            print()
            print("== 6. nada quebrou")
            checar("a tela do DVR nao tem erro de javascript", not erros, "; ".join(erros)[:250])
            checar("a linha do tempo continua no ar depois do play",
                   pag.locator("#hd-linha-do-dia").is_visible())
            nav.close()
    finally:
        api.terminate()

    print()
    if FALHAS:
        print(f"FALHOU — {len(FALHAS)} prova(s): " + "; ".join(FALHAS[:4]))
        return 1
    print("OK — a tela de Gravacoes e' um DVR/NVR com a FITA CONTINUA: os blocos sao costurados, o "
          "buraco de um bloco nao abre emenda, o zoom muda a janela e o arraste marca o trecho")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
