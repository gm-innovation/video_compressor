#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA — 008: a LINHA DO TEMPO abaixo do PLAYER, o player maior e a AGULHA de SEGUNDO a SEGUNDO.

Palavras do dono (01/12/2026): *"a linha do tempo deve ficar abaixo do player, o player deve ter um pouco
mais de zoom para que a agulha se mova por segundos, não por minutos"*.

O DEFEITO (medido na producao, 01/12/2026): a fita do `#ldd-trilha` tem 1316 px para a janela de 24 h
(1440 min) -> **1 px = 65,7 s** (1 s = 0,015 px). O navegador pinta o `#ldd-cursor` em pixel inteiro, entao
a agulha SO' PODIA andar de minuto em minuto. Nao era o `timeupdate`: era a escala da fita. O padrao agora
e' 20 min (1 px ~ 0,9 s) e o relogio do cursor ganhou o SEGUNDO (HH:MM:SS).

O que se MEDE, olhando a tela:
  1) a ORDEM: `#hd-linha-do-dia` vem DEPOIS de `#hd-trecho` no DOM e desenha ABAIXO dele (mesma largura);
  2) o ZOOM PADRAO: a fita abre em 20m (nao em 24h) e oferece os 6 degraus;
  3) o PLAYER ficou MAIOR (o video passa de 60 vh do que era para mais de 70 vh de teto);
  4) a AGULHA: com o video tocando, o `#ldd-cursor` anda ~1 px por SEGUNDO (na 0.40.0 andava 0,015 px/s);
  5) o RELOGIO do cursor e' HH:MM:SS e o SEGUNDO muda sozinho;
  6) nada disso deixa erro de javascript.

    python tests/e2e-agulha-de-segundo-e-fita-abaixo-do-player.py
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
SENHA = "senha-da-prova-agulha-041"
TOKEN_INGESTAO = "token-da-prova-agulha-041"
SEGUNDOS_DO_BLOCO = 12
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


def clicar_no_minuto(pag, inicio_iso: str) -> None:
    """Clica na FITA na altura do minuto do bloco, na JANELA VIGENTE (a 0.41.0 abre em 20 min; o bloco de
    agora esta' nela). NAO mexe no zoom: e' o zoom padrao que esta' sob prova."""
    minuto_do_dia = int(inicio_iso[11:13]) * 60 + int(inicio_iso[14:16])
    ini, janela = pag.evaluate("() => { try { return [S.fitaIni, S.fitaJanela]; } "
                               "catch (e) { return [0, 1440]; } }")
    janela = float(janela) or 1440.0
    campo = pag.locator("#ldd-campo")
    campo.scroll_into_view_if_needed()
    caixa = campo.bounding_box()
    frac = max(0.0, min(1.0, (minuto_do_dia - float(ini)) / janela))
    x = caixa["x"] + max(2, min(caixa["width"] - 3, caixa["width"] * frac))
    pag.mouse.click(x, caixa["y"] + caixa["height"] / 2)


def mp4_fragmentado(destino: pathlib.Path) -> bool:
    """Um bloco de VERDADE (mp4 fragmentado, os MESMOS flags do gravador de bordo), de 12 s — tempo de
    sobra para medir a agulha andando."""
    ff = shutil.which("ffmpeg")
    if not ff:
        return False
    r = subprocess.run([ff, "-hide_banner", "-nostdin", "-f", "lavfi",
                        "-i", "testsrc=size=320x240:rate=30", "-t", str(SEGUNDOS_DO_BLOCO), "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-b:v", "800k", "-g", "30",
                        "-segment_format_options", "movflags=+frag_keyframe+empty_moov+default_base_moof",
                        "-f", "segment", "-segment_time", str(SEGUNDOS_DO_BLOCO), "-reset_timestamps", "1",
                        "-strftime", "1", str(destino / "bloco-%Y%m%d-%H%M%S.mp4")],
                       capture_output=True, text=True, timeout=180)
    return r.returncode == 0 and bool(list(destino.glob("bloco-*.mp4")))


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-agulha-041-"))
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
        minuto = max(2, min(agora_min, 50))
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
        print("     bloco publicado:", bloco["arquivo"], "· mp4 de verdade:", bool(dados),
              f"· {SEGUNDOS_DO_BLOCO} s")

        erros: list[str] = []
        with sync_playwright() as p:
            navegador = p.chromium.launch(executable_path=_chromium() or None,
                                          args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
            pag = navegador.new_page(viewport={"width": 1440, "height": 900})
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.on("console", lambda m: erros.append(m.text)
                   if (m.type == "error" and "Failed to load resource" not in m.text) else None)
            pag.goto(base + "/app/")
            pag.fill("#email", "cliente@lecsor.test")
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            pag.click('.item[data-tela="gravacoes"]')
            pag.wait_for_selector("#ldd-trilha", timeout=20000)

            print()
            print("== 1. a LINHA DO TEMPO desce para BAIXO do PLAYER")
            clicar_no_minuto(pag, bloco["inicio"])
            pag.wait_for_selector("#hd-trecho:not(.oculto)", timeout=20000)
            pag.wait_for_selector(".video-trecho.na-tela", timeout=20000)
            pag.wait_for_timeout(600)
            geo = pag.evaluate("""() => {
              const pl = document.getElementById('hd-trecho');
              const ld = document.getElementById('hd-linha-do-dia');
              if (!pl || !ld) return null;
              const rp = pl.getBoundingClientRect(), rl = ld.getBoundingClientRect();
              return {
                depoisNoDom: !!(pl.compareDocumentPosition(ld) & Node.DOCUMENT_POSITION_FOLLOWING),
                topoPlayer: rp.top, topoFita: rl.top, largPlayer: rp.width, largFita: rl.width,
                vh: window.innerHeight,
                alturaVideo: (() => { const v=document.querySelector('.video-trecho.na-tela');
                                      return v ? v.getBoundingClientRect().height : 0; })(),
              };
            }""")
            checar("a linha do tempo vem DEPOIS do player no DOM", bool(geo and geo["depoisNoDom"]),
                   str(geo))
            checar("a fita e' desenhada ABAIXO do player (o topo dela fica depois do topo do player)",
                   bool(geo and geo["topoFita"] > geo["topoPlayer"] + 50),
                   f"topo player={geo and round(geo['topoPlayer'])} topo fita={geo and round(geo['topoFita'])}")
            checar("a fita ocupa a mesma largura do player (linha inteira, abaixo dele)",
                   bool(geo and abs(geo["largFita"] - geo["largPlayer"]) <= 6),
                   f"fita={geo and round(geo['largFita'])} player={geo and round(geo['largPlayer'])}")

            print()
            print("== 2. o ZOOM PADRAO e' 20m (nao mais 24h) e o player ocupa o espaco que sobra")
            checar("a fita abre em 20m — 1 px ~ 0,9 s",
                   pag.locator("#ldd-zoom .pil.escolhido").inner_text().strip() == "20m",
                   pag.locator("#ldd-zoom .pil.escolhido").inner_text().strip())
            checar("a fita oferece os 6 degraus (24h/2h/1h/30m/20m/5m)",
                   pag.locator("#ldd-zoom .pil").count() == 6,
                   f"{pag.locator('#ldd-zoom .pil').count()} degrau(is)")
            # A 0.41.0 dava ao player um teto FIXO de 70 vh e isso empurrava a fita para fora da janela
            # num notebook (medido: topo da fita em 811 px numa janela de 768). A 0.42.0 tirou o teto em
            # vh: quem manda na altura do video e' a CAIXA (flex:1 + min-height:0) e a fita fica sempre
            # inteira na janela. Aqui se cobra o que a 008 queria (video grande, fita visivel) do jeito
            # NOVO — o detalhe do "cabe na janela" tem prova propria (e2e-gravacoes-cabe-na-tela.py).
            teto_css = pag.evaluate("() => { const v=document.querySelector('.video-trecho.na-tela');"
                                    " return v ? getComputedStyle(v).maxHeight : ''; }")
            checar("o video nao tem mais teto fixo em vh (quem manda e' a caixa)",
                   teto_css in ("none", "100%"), f"max-height={teto_css}")
            # O PISO: com a fita sempre visivel (a regra da 009), o video nao pode ser espremido a um
            # selo. Ele enche a caixa do player e ainda guarda uma altura util na janela de 900 px.
            caixa_video = pag.evaluate("() => { const c=document.querySelector('.duplo-video');"
                                       " return c ? c.getBoundingClientRect().height : 0; }")
            checar("o video desenhado enche a caixa e guarda altura util (>= 35 vh numa janela de 900)",
                   bool(geo and geo["alturaVideo"] > 0.35 * geo["vh"]
                        and geo["alturaVideo"] >= caixa_video - 2),
                   f"altura={geo and round(geo['alturaVideo'])} (35 vh = {geo and round(0.35 * geo['vh'])})"
                   f" · caixa={round(caixa_video)}")
            checar("e a fita fica INTEIRA dentro da janela (o defeito que o dono reclamou)",
                   bool(pag.evaluate("() => { const e=document.querySelector('#hd-linha-do-dia');"
                                     " const r=e.getBoundingClientRect();"
                                     " return r.top >= 0 && r.bottom <= window.innerHeight + 1; }")))
            checar("e a pagina nao rola (documento <= janela)",
                   bool(pag.evaluate("() => document.documentElement.scrollHeight"
                                     " <= document.documentElement.clientHeight + 1")))
            print(f"     video: {geo and round(geo['alturaVideo'])} px de altura para {geo and geo['vh']} px de janela")

            print()
            print("== 3. a AGULHA anda de SEGUNDO a SEGUNDO (o defeito da 0.40.0: 24 h = 1 px a cada 65,7 s)")
            pag.evaluate("""() => { const v=document.querySelector('.video-trecho.na-tela');
                                     if (v) { try { v.currentTime = 0; } catch (e) {}
                                              v.play().catch(() => {}); } }""")
            pag.wait_for_timeout(500)
            amostras: list[tuple[float, float]] = []
            for _ in range(13):                      # ~3 s de amostragem
                amostras.append(pag.evaluate("""() => { const c=document.querySelector('#ldd-cursor');
                    const r = c ? c.getBoundingClientRect() : null;
                    return [r ? r.left : 0, performance.now()]; }"""))
                pag.wait_for_timeout(250)
            px = [a[0] for a in amostras]
            segundos = (amostras[-1][1] - amostras[0][1]) / 1000.0
            andou_px = max(px) - min(px)
            por_segundo = andou_px / segundos if segundos > 0 else 0.0
            print(f"     a agulha andou {andou_px:.1f} px em {segundos:.1f} s = {por_segundo:.2f} px/s "
                  f"(24 h seriam 0,015 px/s; 20 min dao ~1,1 px/s)")
            checar("a agulha anda pelo menos 0,5 px por SEGUNDO (na 0.40.0 nao chegava a 0,02 px/s)",
                   por_segundo >= 0.5, f"{por_segundo:.3f} px/s")

            print()
            print("== 4. o RELOGIO da agulha tem o SEGUNDO (HH:MM:SS) e ele anda sozinho")
            rot1 = (pag.locator("#ldd-cursor b").inner_text() or "").strip()
            pag.wait_for_timeout(2200)
            rot2 = (pag.locator("#ldd-cursor b").inner_text() or "").strip()
            checar(f"o relogio esta' em HH:MM:SS ({rot1})",
                   len(rot1) == 8 and rot1[2] == ":" and rot1[5] == ":" and rot1.replace(":", "").isdigit())
            checar(f"o relogio andou sozinho ({rot1} -> {rot2})", rot1 != rot2,
                   "o segundo nao mudou — o relogio ainda esta' preso no minuto")

            print()
            print("== 5. nada disso deixa erro de javascript")
            checar("a jornada da linha do tempo nao deixou erro de javascript", not erros, "; ".join(erros[:3]))
            pag.screenshot(path=str(tmp / "agulha-041.png"))
            navegador.close()

        print()
        if falhas:
            print(f"FALHOU — {len(falhas)} verificacao(oes):")
            for f in falhas:
                print("   -", f)
            return 1
        print("OK — a fita abaixo do player, o zoom de 20m e a agulha de segundo a segundo (0.41.0)")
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
