#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA do PLAY DO TRECHO e do DIA ESCOLHIDO SEM DIGITAR (0.34.0).

Palavras do dono (27/11/2026): "preciso poder selecionar data e hora, nao ter que digitar";
"nao aparece nada para dar play na gravacao, eu deveria poder dar play e ver em tempo real com barra de
linha do tempo". Decisoes dele: D4 = "do bordo em tempo real" · D5 = "continua" · D6 = "completo".
Palavras dele (30/11/2026): "isso esta' muito confuso" — o filtro `de…ate'` e os 4 atalhos SAIRAM.

REESCRITA na 0.34.0 (a especificacao mudou com a ordem do dono): o periodo deixou de ter `de…ate'` e
listas de hora/minuto; agora ha' UM caminho so' — o DIA (passo + campo de data + "hoje"). O que se MEDE,
olhando a tela:
  1) o DIA se escolhe SEM DIGITAR: nenhum campo de texto e nenhum `datetime-local` (o dia e' calendario e
     passo); nada de LISTAS de hora/minuto (isso mora na linha do tempo);
  2) o passo `‹` anda para tras e o "hoje" volta ao dia corrente;
  3) a LINHA DO TEMPO e' a FITA CONTINUA (0.37.0): os blocos GRAVADOS viram UMA faixa (sem emenda de
     bloco) e o que nao existe fica vazio — nada de grade de quadradinhos;
  4) clicar na fita (no minuto gravado) abre o PLAYER com o video apontando para o trecho do bordo
     (ped-0001);
  5) tocar um trecho que ja' chegou entrega 200 + o arquivo inteiro, e aceita `Range` (o player puxa
     pedacos);
  6) o `<video>` NAO e' recriado enquanto o trecho nao muda (o play nao reinicia a cada atualizacao);
  7) tocar um trecho que ainda ESTA' CHEGANDO (ped-0002) abre o player e a tela diz quanto ja' chegou (D4);
  8) a tela abre sem erro de javascript.

    python tests/e2e-play-do-trecho-e-seletor-sem-digitar.py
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
SENHA = "senha-da-prova-do-play-028"
TOKEN_INGESTAO = "token-da-prova-do-play"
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


def mp4_fragmentado(destino: pathlib.Path) -> bool:
    """Um bloco de VERDADE, com os MESMOS flags do gravador de bordo (mp4 fragmentado)."""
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


def main() -> int:  # noqa: C901  (a prova e' longa de proposito: mede a jornada inteira)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-play-034-"))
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
        # --- o que o PC de captura publicou: 3 blocos, todos na HORA DE AGORA (a linha do tempo abre nela) ---
        agora = time.time()
        agora_min = time.localtime(agora).tm_min
        minuto = max(2, min(agora_min, 57))
        base_t = agora - (agora_min - minuto) * 60
        # o bloco mais antigo nasce de VERDADE (mp4 fragmentado do mesmo jeito que o gravador escreve)
        real = mp4_fragmentado(hd)
        if real:
            gerados = sorted(hd.glob("bloco-*.mp4"), key=lambda p: p.stat().st_size)
            escolhido = gerados[-1]
            alvo = hd / (time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(base_t - 120)) + ".mp4")
            if escolhido != alvo:
                escolhido.replace(alvo)
            for resto in (hd.glob("bloco-*.mp4")):
                if resto.name != alvo.name:
                    resto.unlink()
        blocos = []
        for k, t in enumerate([base_t, base_t - 60, base_t - 120]):
            if real and k == 2:
                continue
            nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(t)) + ".mp4"
            (hd / nome).write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"radar" * (200000 + k))
        for t in [base_t, base_t - 60, base_t - 120]:
            nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(t)) + ".mp4"
            caminho = hd / nome
            if caminho.exists():
                blocos.append({"arquivo": nome, "inicio": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t)),
                               "bytes": caminho.stat().st_size, "fim": ""})
        blocos.sort(key=lambda b: b["inicio"])   # ASC
        novo, meio = blocos[-1], blocos[-2]
        print("     blocos publicados:", ", ".join(b["arquivo"] for b in blocos),
              "· mp4 de verdade:", real)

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
        # Os pedidos nascem em UTC (o terra compara com o relogio dele).
        agora_utc = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "+00:00"
        # (A) o mais NOVO ja' CHEGOU: o trecho inteiro esta' em terra -> play do arquivo completo
        pronto_nome = f"ped-0001-{novo['arquivo']}"
        (hd / pronto_nome).write_bytes((hd / novo["arquivo"]).read_bytes())
        con.execute("""INSERT OR REPLACE INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                       VALUES ('ped-0001',?,'radar-01',?,'cliente@lecsor.test','enviado',?,?,?,?,?)""",
                    (emb_id, novo["arquivo"], pronto_nome, (hd / pronto_nome).stat().st_size, "",
                     agora_utc, agora_utc))
        # (B) o do MEIO ESTA' CHEGANDO: so' 40% do bloco esta' em terra -> D4 (play enquanto chega)
        dados = (hd / meio["arquivo"]).read_bytes()
        chegando_nome = f"ped-0002-{meio['arquivo']}"
        (hd / chegando_nome).write_bytes(dados[: max(4096, int(len(dados) * 0.4))])
        con.execute("""INSERT OR REPLACE INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                       VALUES ('ped-0002',?,'radar-01',?,'cliente@lecsor.test','pedido','',0,'',?,'')""",
                    (emb_id, meio["arquivo"], agora_utc))
        con.commit()
        con.close()
        parcial_esperado = (hd / chegando_nome).stat().st_size

        with sync_playwright() as pw:
            nav = pw.chromium.launch(executable_path=_chromium() or None)
            pag = nav.new_context(viewport={"width": 1500, "height": 950}).new_page()
            erros: list[str] = []
            pag.on("pageerror", lambda e: erros.append(str(e)))
            entrar(pag, base, "/app/", "cliente@lecsor.test")
            pag.click('[data-tela="gravacoes"]')
            pag.wait_for_selector("#hd-linha-do-dia:not(.oculto)", timeout=20000)
            pag.wait_for_timeout(2500)

            print()
            print("== 1. NADA DE DIGITAR: o DIA se escolhe no calendario e por passo")
            faixa = pag.locator("#hd-filtro")
            texto = faixa.locator('input[type="text"], input[type="datetime-local"], textarea').count()
            dias = faixa.locator('input[type="date"]').count()
            # O SELETOR DE CAMERA (feature 010, F4 item 4 · feature 014, R-C03) e' o UNICO select da barra e
            # NAO e' lista de dia: a regra do dono ("nada de LISTAS") e' sobre a escolha do DIA (hora/minuto
            # moram na linha do tempo). ELE FICA A' VISTA mesmo com UMA camera (dono, 02/12/2026, componente 1
            # dos recortes do mockup: *"nao, nao esta' com o layout novo, onde estao esses componentes?"* —
            # antes ele se escondia com um so' tipo e o cliente nao sabia de qual camera era a gravacao).
            listas = faixa.locator("select:not(#hd-camera)").count()
            cameras = faixa.locator("select#hd-camera").count()
            checar("o DIA nao tem campo de digitacao (nada de text/datetime-local)",
                   texto == 0, f"{texto} campo(s) de digitacao")
            checar("o dia se escolhe no calendario (input type=date) e por passo — nada de LISTAS",
                   dias == 1 and listas == 0, f"date={dias} select={listas}")
            checar("o unico seletor da barra e' o de CAMERA, e ele FICA A' VISTA (feature 014 / R-C03)",
                   cameras == 1 and pag.locator("#hd-camera-caixa").is_visible(),
                   f"cameras={cameras} visivel={pag.locator('#hd-camera-caixa').is_visible()}")

            print()
            print("== 2. o passo de DIA anda de verdade (e o 'hoje' volta)")
            ontem = time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400))
            pag.click("#hd-dia-antes")
            pag.wait_for_timeout(600)
            checar("o passo '‹' mostra o dia anterior", pag.input_value("#hd-de-data") == ontem,
                   f"{pag.input_value('#hd-de-data')!r} (esperado {ontem!r})")
            pag.click("#hd-hoje")
            pag.wait_for_timeout(600)
            checar("o 'hoje' volta ao dia corrente (o campo mostra o dia em foco, como no print)",
                   pag.input_value("#hd-de-data") == time.strftime("%Y-%m-%d"),
                   f"{pag.input_value('#hd-de-data')!r}")

            print()
            print("== 3. a LINHA DO TEMPO e' a FITA CONTINUA (os blocos viram UMA faixa, sem emenda)")
            pag.wait_for_selector("#ldd-fita .ldd-faixa", timeout=20000)
            faixas = pag.locator("#ldd-fita .ldd-faixa")
            checar(f"os {len(blocos)} blocos de 60 s viram UMA faixa continua (nao {len(blocos)} emendas)",
                   faixas.count() == 1, f"{faixas.count()} faixa(s)")
            ini_min = int(blocos[0]["inicio"][11:13]) * 60 + int(blocos[0]["inicio"][14:16])
            fim_min = int(blocos[-1]["inicio"][11:13]) * 60 + int(blocos[-1]["inicio"][14:16]) + 1
            hhmm = lambda m: f"{m // 60:02d}:{m % 60:02d}"  # noqa: E731
            checar("a faixa cobre o trecho inteiro (do primeiro bloco ao fim do ultimo)",
                   faixas.first.get_attribute("data-ini") == hhmm(ini_min)
                   and faixas.first.get_attribute("data-fim") == hhmm(fim_min),
                   f"{faixas.first.get_attribute('data-ini')} → {faixas.first.get_attribute('data-fim')}"
                   f" (esperado {hhmm(ini_min)} → {hhmm(fim_min)})")
            checar("o que NAO existe nao e' pintado (a grade de quadradinhos saiu)",
                   pag.locator("#ldd-horas, #ldd-minutos").count() == 0
                   and pag.locator("#ldd-trilha").count() == 1)

            print()
            print("== 4. o play: clicar na FITA (no minuto gravado) abre o PLAYER (o 'dar play' que faltava)")
            clicar_no_minuto(pag, novo["inicio"])
            pag.wait_for_selector("#hd-trecho:not(.oculto)", timeout=15000)
            pag.wait_for_selector(".video-trecho.na-tela", timeout=15000)
            # 0.38.0: DOIS <video> (o que toca + o que pré-carrega o próximo). O que toca é o `na-tela`.
            ativo = pag.locator(".video-trecho.na-tela").first
            ped = ativo.get_attribute("data-pedido") or ""
            src = ativo.get_attribute("src") or ""
            checar("o player aponta para o trecho puxado do computador de captura",
                   ped == "ped-0001" and "/api/hd/tocar?id=ped-0001" in src, f"{ped} · {src[:60]}")

            print()
            print("== 5. o trecho que ja' chegou: 200 + o arquivo INTEIRO, e aceita Range")
            inteiro = (hd / novo["arquivo"]).stat().st_size
            med = pag.evaluate("""async () => {
                const r = await fetch('/api/hd/tocar?id=ped-0001', {cache: 'no-store'});
                const b = await r.arrayBuffer();
                const r2 = await fetch('/api/hd/tocar?id=ped-0001', {headers: {Range: 'bytes=0-99'}});
                const b2 = await r2.arrayBuffer();
                return {status: r.status, bytes: b.byteLength, range: r2.status, rangeBytes: b2.byteLength};
            }""")
            checar("o trecho completo sai do bordo e chega inteiro (200 + tamanho exato)",
                   med["status"] == 200 and med["bytes"] == inteiro,
                   f"{med['status']} · {med['bytes']} B (esperado {inteiro} B)")
            checar("a rota do trecho aceita Range (o player puxa pedacos, nao o arquivo todo de uma vez)",
                   med["range"] == 206 and med["rangeBytes"] == 100,
                   f"{med['range']} · {med['rangeBytes']} B")

            print()
            print("== 6. o player e' DOIS <video> e nenhum e' recriado na atualizacao da tela (nao reinicia)")
            handles = pag.query_selector_all(".video-trecho")
            pag.wait_for_timeout(6000)
            ligados = [pag.evaluate("(e) => !!(e && e.isConnected)", h) for h in handles]
            checar("o player e' de DOIS <video> e os dois continuam os MESMOS durante a atualizacao da tela",
                   len(handles) == 2 and all(ligados), f"{len(handles)} video(s), conectados={ligados}")

            print()
            print("== 7. o trecho que AINDA ESTA' CHEGANDO: o player abre e a tela diz quanto ja' chegou (D4)")
            clicar_no_minuto(pag, meio["inicio"])
            pag.wait_for_selector(".video-trecho.na-tela", timeout=15000)
            pag.wait_for_timeout(1500)
            estado = pag.locator("#hd-trecho .estado-trecho").inner_text()
            ativo2 = pag.locator(".video-trecho.na-tela").first
            ped2 = ativo2.get_attribute("data-pedido") or ""
            src2 = ativo2.get_attribute("src") or ""
            checar("tocar o trecho que esta' chegando abre o player do lado do bordo (D4)",
                   ped2 == "ped-0002" and "/api/hd/tocar?id=ped-0002" in src2, f"{ped2} · {src2[:60]}")
            checar("a tela diz quanto do trecho ja' chegou, sem prometer mais do que tem",
                   "chegando do bordo" in estado and f"{parcial_esperado / 1048576:.1f} MB" in estado, estado)
            print(f"     parcial medido: {parcial_esperado} B — a tela escreveu: {estado}")

            checar("a pagina 'Gravações' com o play abriu sem erro de javascript", not erros,
                   "; ".join(erros)[:200])
            nav.close()
    finally:
        api.terminate()

    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("OK — o cliente escolhe o DIA sem digitar e toca o trecho do HD com a linha do tempo (DVR)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
