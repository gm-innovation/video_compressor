#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PROVA e2e — a agulha volta AO INICIO do trecho (no `de`) quando ele finaliza (feature 025).

O dono (04/12/2026, sobre a 0.57.0):
  *"a agulha continua retornando fora do trecho selecionado quando o finaliza"*.

A prova da 022 (`e2e-o-fim-do-trecho-no-ate.py`) so' marcava um trecho com o `de` NA BORDA do bloco (o `de`
era inteiro, `off = 0`) — o caso que funciona. Esta prova marca o `de` NO MEIO do bloco (o `de` com fracao),
que e' o caso do dono, em duas formas:
  A. o trecho cabe DENTRO DE UM BLOCO SO' (primeiro == ultimo);
  B. o trecho cruza DOIS BLOCOS com o `de` no meio do primeiro.

O que se mede no instante do ciclo D-1 (ao alcancar o `ate`):
  * o minuto da AGULHA (S.cursor) e o minuto DO VIDEO tem de voltar para o `de` (tolerancia de 0,1 min);
  * e a agulha NUNCA pode ir alem do `ate`.

Roda: python tests/e2e-a-agulha-no-inicio-do-trecho-ao-ciclar.py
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
SENHA = "senha-da-prova-025"
TOKEN = "token-da-prova-025"
falhas: list[str] = []


def ok(cond, texto):
    print(("OK   " if cond else "FALHA") + " " + texto)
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


MED = """() => {
  const P = PLAYER, v = P ? P.vids[P.ativo] : null;
  const lim = (typeof limitesDoTrecho === 'function') ? limitesDoTrecho(S.blocosDoDia) : null;
  const b = (S.tocando && (S.blocosDoDia||[]).find(x => x.arquivo === S.tocando.arquivo)) || null;
  const im = b ? minutosDoISO(b.inicio) : null;
  return {
    cursor: S.cursor, tocando: (S.tocando||{}).arquivo || null,
    minDoVideo: (im!==null && v && Number.isFinite(v.currentTime)) ? im + v.currentTime/60 : null,
    atual: v ? Number(v.currentTime) : null,
    primeiro: lim ? lim.primeiro.arquivo : null, ultimo: lim ? lim.ultimo.arquivo : null,
    ciclo: S.cicloParaArquivo || null, parq: (P && P.arq) || null, ativo: P ? P.ativo : null,
    rdy: v ? Number(v.readyState) : null, selecao: S.selecao || null, pausado: v ? v.paused : null,
  };
}"""


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-025-"))
    banco = tmp / "pipeline.db"
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SENHA_DEMO": SENHA, "LECSOR_TOKEN_INGESTAO": TOKEN,
                "LECSOR_GRAVACOES_DIR": str(tmp / "gravacoes"), "PYTHONIOENCODING": "utf-8"})
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_DESTINO_SRT", "LECSOR_EMBARCACAO"):
        env.pop(k, None)
    porta = porta_livre()
    api = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta), "--semear-demo"],
                           cwd=str(RAIZ), env=env, stdout=(tmp / "api.log").open("wb"), stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{porta}"
    for _ in range(80):
        try:
            with urllib.request.urlopen(base + "/api/saude", timeout=3):
                break
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    else:
        print("FALHA: a API nao subiu:", (tmp / "api.log").read_text(errors="replace")[-600:])
        api.terminate()
        return 1

    hd = tmp / "gravacoes" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    molde = tmp / "molde.mp4"
    ff = shutil.which("ffmpeg") or str(RAIZ / "tools" / "ffmpeg.exe")
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi",
                    "-i", "color=c=black:s=320x240:r=1:d=60", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(molde)],
                   check=True, timeout=120)
    dados = molde.read_bytes()
    hoje = time.strftime("%Y-%m-%d")
    meia_noite = time.mktime(time.strptime(hoje, "%Y-%m-%d"))
    agora_min = int((time.time() - meia_noite) // 60)

    def iso(m):
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(meia_noite + m * 60))

    def nome(m):
        return time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(meia_noite + m * 60)) + ".mp4"

    con = sqlite3.connect(str(banco))
    cliente = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()[0]
    emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (cliente,)).fetchone()[0]
    con.execute("""INSERT OR REPLACE INTO cameras
                   (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                   VALUES ('radar-01',?,'Radar de oleo','',1,1,'','','dshow','','radar','300k')""", (emb,))
    ini_m = max(0, min(1440 - 61, agora_min - 40))
    blocos = []
    for m in range(ini_m, ini_m + 61):
        (hd / nome(m)).write_bytes(dados)
        blocos.append({"camera_id": "radar-01", "arquivo": nome(m), "inicio": iso(m), "bytes": len(dados),
                       "embarcacao": "bancada"})
    resumo = {"ligada": True, "camera": "radar", "camera_rotulo": "Radar de oleo", "blocos": len(blocos),
              "bytes": len(dados) * len(blocos)}
    con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                   VALUES (?,?,?,?,?)""",
                (emb, "radar-01", json.dumps(resumo), json.dumps(blocos), time.strftime("%Y-%m-%dT%H:%M:%S")))
    con.commit()
    con.close()

    def escrever_bytes_do_pedido():
        c = sqlite3.connect(str(banco))
        for pid, arq in c.execute("SELECT id, arquivo FROM hd_pedidos").fetchall():
            (hd / ("%s-%s" % (pid, pathlib.Path(arq or "t.mp4").name))).write_bytes(dados)
        c.close()

    def rodar(pag, de, ate, rotulo, cruza_blocos):
        print()
        print("=== %s: de=%.2f ate=%.2f" % (rotulo, de, ate))
        pag.evaluate("""(a) => { S.selecao = { de: a.de, ate: a.ate };
          const b = (S.blocosDoDia||[]).find(x => minutosDoISO(x.inicio) === Math.floor(a.de));
          tocarTrecho(b.camera_id, b.arquivo); }""", {"de": de, "ate": ate})
        pag.wait_for_timeout(4500)
        escrever_bytes_do_pedido()
        for _ in range(150):
            m = pag.evaluate(MED)
            if m["tocando"] and m["atual"] is not None and m["atual"] > 0.2:
                break
            pag.wait_for_timeout(100)
        m = pag.evaluate(MED)
        print("  abriu em %s | video em %s | primeiro=%s ultimo=%s" % (m["tocando"], m["minDoVideo"], m["primeiro"], m["ultimo"]))
        ok(m["tocando"] == m["primeiro"], "%s: o player abriu no PRIMEIRO bloco do trecho" % rotulo)

        if cruza_blocos:                        # caminha ate' o ultimo bloco (a troca do aoTerminarSlot)
            for _ in range(8):
                mm = pag.evaluate(MED)
                if mm["tocando"] == mm["ultimo"]:
                    break
                pag.evaluate("() => { const v = PLAYER.vids[PLAYER.ativo]; v.dispatchEvent(new Event('ended')); }")
                pag.wait_for_timeout(500)
                escrever_bytes_do_pedido()
            mm = pag.evaluate(MED)
            ok(mm["tocando"] == mm["ultimo"], "%s: o player chegou ao ULTIMO bloco (%s)" % (rotulo, mm["tocando"]))

        # poe o video 3 s antes do `ate` e deixa tocar ate' o ciclo
        mm = pag.evaluate(MED)
        b = pag.evaluate("""() => { const b=(S.blocosDoDia||[]).find(x=>x.arquivo===(S.tocando||{}).arquivo);
          return b ? minutosDoISO(b.inicio) : null; }""")
        alvo_s = max(0.0, (ate - b) * 60 - 3.0)
        pag.evaluate("""(s) => { const v = PLAYER.vids[PLAYER.ativo];
          try { v.currentTime = s; } catch (e) {}
          const pr = v.play(); if (pr && pr.catch) pr.catch(() => {}); }""", alvo_s)
        maxc = -1.0
        e = pag.evaluate(MED)
        pos = None
        for _ in range(140):                    # ate' ~14 s
            e = pag.evaluate(MED)
            if e["cursor"] is not None:
                maxc = max(maxc, float(e["cursor"]))
            if e["tocando"] == e["primeiro"] and e["minDoVideo"] is not None \
               and abs(float(e["minDoVideo"]) - de) < 0.12 and e["cursor"] is not None \
               and abs(float(e["cursor"]) - de) < 0.12:
                pos = (float(e["cursor"]), float(e["minDoVideo"]))
                break
            pag.wait_for_timeout(100)
        print("  no ciclo: agulha MAX=%.3f (ate=%.2f) | pos final: %s" % (maxc, ate, pos))
        print("  fim: %s" % json.dumps({k: e.get(k) for k in
              ("tocando", "primeiro", "ultimo", "cursor", "minDoVideo", "atual", "dur", "ciclo", "parq",
               "ativo", "rdy", "pausado")}, default=str))
        ok(maxc <= ate + 0.08, "%s: a agulha NAO passou do `ate` (max %.3f <= ate %.2f + folha)" % (rotulo, maxc, ate))
        ok(pos is not None, "%s: no ciclo a AGULHA E O VIDEO voltaram ao `de` (%.2f): achou %s" % (rotulo, de, pos))

    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=_chromium() or None,
                                args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        pag = nav.new_page(viewport={"width": 1366, "height": 768})
        erros: list[str] = []
        pag.on("pageerror", lambda e: erros.append(str(e)))
        pag.goto(base + "/app/")
        pag.fill("#email", "cliente@lecsor.test")
        pag.fill("#senha", SENHA)
        pag.click("form#form-entrar button[type=submit]")
        pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
        pag.click('.item[data-tela="gravacoes"]')
        pag.wait_for_timeout(2000)
        pag.click('#ldd-zoom button[data-janela="20"]')
        pag.wait_for_timeout(1200)

        D = ini_m + 5
        rodar(pag, D + 0.70, D + 0.90, "A (1 bloco so', `de` no meio)", False)
        rodar(pag, D + 3.60, D + 4.50, "B (2 blocos, `de` no meio do primeiro)", True)

        print()
        print("== NADA DISSO DEIXA ERRO DE JAVASCRIPT")
        ok(not erros, "a jornada nao deixou erro de javascript" + ((": " + erros[0]) if erros else ""))
        pag.screenshot(path=str(RAIZ / "scratch" / "_t25-agulha-no-ciclo.png"))
        pag.close()
        nav.close()
    api.terminate()

    print()
    if falhas:
        print("FALHOU (%d)" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("TUDO VERDE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
