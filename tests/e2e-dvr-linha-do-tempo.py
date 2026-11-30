#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA: a tela de Gravacoes como um app de DVR/NVR (dono, 30/11/2026).

Palavras do dono:
  * "essa tela de gravacoes nao e' o que buscamos, e o player nem funciona. o que precisamos e' de
     algo como um app de dvr ou nvr";
  * "a visao de dvr/nvr e' apenas para o radar de oleo/flir, nao para cameras comuns".

O que se prova AQUI, olhando a tela de verdade (Chromium do Playwright, sobre a API de verdade):
  1) na tela "Gravacoes" aparece a LINHA DO TEMPO, e nas outras telas ela desaparece;
  2) NIVEL 1 — o DIA: 24 barras de hora; a hora COM gravacao fica marcada ("tem"), a hora vazia nao,
     e a hora de agora fica marcada como "agora";
  3) NIVEL 2 — os MINUTOS da hora escolhida: 60 casas; o minuto GRAVADO e' clicavel e o minuto sem
     gravacao e' BURACO (nao clicavel). Nada de "todos os minutos iguais";
  4) clicar numa barra de hora TROCA a hora escolhida e redesenha os 60 minutos daquela hora;
  5) clicar num minuto gravado PUXA aquele bloco do computador de captura (POST /api/hd/pedir) e abre
     o player — o botao do NVR que faltava;
  6) nenhum erro de javascript.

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


def entrar(pag, base: str, email: str) -> None:
    pag.goto(base + "/app/")
    pag.fill("#email", email)
    pag.fill("#senha", SENHA)
    pag.click("form#form-entrar button[type=submit]")
    pag.wait_for_selector("#sistema:not(.oculto)", timeout=25000)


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

        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo,
                        tipo_definido_pelo_admin)
                       VALUES ('radar-01',?,'Radar de oleo (DVR)','radar-01','mastro',1,'','','dshow','',
                               '300k','radar',1)""", (emb_id,))

        # Os trechos: 3 no MINUTO de agora (a hora de agora) e 2 na hora anterior, para a linha do dia
        # ter hora cheia E hora com buraco — que e' justamente o que um NVR mostra.
        def bloco(quando: float, k: int) -> dict:
            nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(quando)) + ".mp4"
            (hd / nome).write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"radar" * (2000 + k))
            return {"arquivo": nome, "inicio": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(quando)),
                    "bytes": (hd / nome).stat().st_size}

        blocos = [bloco(agora - 60 * k, k) for k in (0, 1, 2)]
        HORA_ANTERIOR = agora - 3 * 3600              # a hora "cheia" de 2 trechos, 3 h atras
        blocos += [bloco(HORA_ANTERIOR - 60 * k, 10 + k) for k in (0, 1)]
        minutos = {}                                  # hora -> {HH:MM: arquivo}
        for b in blocos:
            minutos.setdefault(b["inicio"][11:13], {})[b["inicio"][11:16]] = b["arquivo"]
        hora_de_agora = time.strftime("%H", time.localtime(agora))
        hora_ant = time.strftime("%H", time.localtime(HORA_ANTERIOR))
        print(f"     hora de agora={hora_de_agora} ({len(minutos.get(hora_de_agora, {}))} trecho(s)) · "
              f"hora anterior={hora_ant} ({len(minutos.get(hora_ant, {}))} trecho(s))")

        con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                       VALUES (?, 'radar-01', ?, ?, ?)""",
                    (emb_id, json.dumps({"blocos": len(blocos)}), json.dumps(blocos),
                     time.strftime("%Y-%m-%dT%H:%M:%S")))
        con.commit()
        con.close()

        with sync_playwright() as pw:
            nav = pw.chromium.launch(executable_path=_chromium() or None)
            pag = nav.new_context(viewport={"width": 1500, "height": 950}).new_page()
            erros: list[str] = []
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
            print("== 2. NIVEL 1 — o DIA: uma barra por hora (o que existe x o buraco)")
            barras = pag.locator("#ldd-horas .ldd-hora")
            checar("o dia tem as 24 horas desenhadas", barras.count() == 24, f"{barras.count()} barra(s)")
            com = pag.locator(f'#ldd-horas .ldd-hora.tem[data-hora="{hora_de_agora}"]')
            checar("a hora COM gravacao esta' marcada como 'tem'",
                   com.count() == 1 and com.first.get_attribute("class").count("tem") >= 1)
            vazias = [h for h in range(24)
                      if f"{h:02d}" not in minutos and f"{h:02d}" != hora_de_agora]
            alvo_vazio = f"{vazias[0]:02d}" if vazias else "23"
            checar(f"a hora {alvo_vazio} (sem gravacao) NAO esta' marcada como 'tem'",
                   "tem" not in (pag.locator(f'#ldd-horas .ldd-hora[data-hora="{alvo_vazio}"]')
                                 .first.get_attribute("class") or ""))
            checar("a hora de agora tem a marca de 'agora'",
                   pag.locator(f'#ldd-horas .ldd-hora.agora[data-hora="{hora_de_agora}"]').count() == 1)

            print()
            print("== 3. NIVEL 2 — os MINUTOS da hora escolhida (gravado clicavel x buraco)")
            pag.wait_for_selector("#ldd-minutos .ldd-minuto", timeout=25000)
            checar("a hora escolhida abre com os 60 minutos desenhados",
                   pag.locator("#ldd-minutos .ldd-minuto").count() == 60,
                   f"{pag.locator('#ldd-minutos .ldd-minuto').count()} casa(s)")
            gravados = pag.locator("#ldd-minutos .ldd-minuto.gravado")
            checar(f"na hora de agora os {len(minutos.get(hora_de_agora, {}))} minutos gravados estao' marcados",
                   gravados.count() == len(minutos.get(hora_de_agora, {})),
                   f"{gravados.count()} marcado(s)")
            mm = sorted(minutos.get(hora_de_agora, {}))[0]
            checar(f"o minuto {mm} (que TEM bloco) e' clicavel",
                   pag.locator(f'#ldd-minutos .ldd-minuto.gravado[data-minuto="{mm}"]').count() == 1)
            buracos = pag.locator("#ldd-minutos .ldd-minuto.buraco")
            checar("o minuto sem gravacao e' BURACO (existe, mas nao clica)",
                   buracos.count() == 60 - len(minutos.get(hora_de_agora, {}))
                   and buracos.first.is_disabled())

            print()
            print("== 4. clicar numa barra de hora TROCA a hora escolhida e redesenha os minutos")
            pag.locator(f'#ldd-horas .ldd-hora[data-hora="{hora_ant}"]').first.click()
            pag.wait_for_timeout(400)
            checar("a hora anterior ficou marcada como a escolhida",
                   pag.locator(f'#ldd-horas .ldd-hora.escolhida[data-hora="{hora_ant}"]').count() == 1)
            esperados = sorted(minutos.get(hora_ant, {}))
            checar("os minutos gravados DAQUELA hora agora sao os clicaveis",
                   pag.locator("#ldd-minutos .ldd-minuto.gravado").count() == len(esperados)
                   and pag.locator(f'#ldd-minutos .ldd-minuto.gravado[data-minuto="{esperados[0]}"]')
                   .count() == 1,
                   f"{pag.locator('#ldd-minutos .ldd-minuto.gravado').count()} x {len(esperados)}")

            print()
            print("== 5. clicar num minuto gravado PUXA o bloco do bordo e abre o player (o botao do NVR)")
            alvo = pag.locator(f'#ldd-minutos .ldd-minuto.gravado[data-minuto="{esperados[0]}"]')
            with pag.expect_response(lambda r: "/api/hd/pedir" in r.url) as resp:
                alvo.click()
            print("     POST /api/hd/pedir -> %s %s" % (resp.value.status, resp.value.text()[:120]))
            checar("o clique no minuto pediu o trecho ao computador de captura", resp.value.ok)
            pag.wait_for_selector("#hd-trecho:not(.oculto)", timeout=25000)
            checar("o player do trecho abriu (o 'dar play' que faltava)",
                   pag.locator("#hd-trecho").is_visible())
            time.sleep(1.2)
            c2 = sqlite3.connect(str(banco))
            novos = c2.execute("SELECT COUNT(*) FROM hd_pedidos WHERE estado='pedido'").fetchone()[0]
            c2.close()
            checar("o pedido chegou DE VERDADE no lado terra (fila do bordo)", novos >= 1, f"{novos}")

            print()
            print("== 6. nada quebrou")
            checar("a tela do DVR nao tem erro de javascript", not erros, "; ".join(erros)[:250])
            checar("a linha do tempo continua no ar depois do play",
                   pag.locator("#hd-linha-do-dia").is_visible())
            nav.close()
    finally:
        api.terminate()

    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("OK — a tela de Gravacoes e' um DVR/NVR de verdade: linha do tempo do dia, minutos gravados "
          "clicaveis e o player que puxa o trecho do bordo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
