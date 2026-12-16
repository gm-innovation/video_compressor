#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PROVA e2e — a AGULHA fica ONDE o dono clica (feature 021).

O dono (03/12/2026, sobre a 0.53.0):
  *"além de a agulha não ficar dentro da área selecionada e clico em vários lugares da fita a agulha nunca
   fica no lugar onde eu clico"*.

O defeito (medido na VPS pela sonda 030c): o `agulhaDoVideo()` — chamado a CADA QUADRO pelo `animarAgulha` —
reescrevia `S.cursor` com o minuto do bloco que o <video> segura. Como o clique quase sempre cai num bloco
que ainda NAO TEM BYTES (o player nao troca), a agulha durava UM QUADRO e voltava para o bloco do video.

O que ela mede, na tela real (API local + Chromium, com os blocos semeados em volta do agora e um trecho
REAL de bytes para o video):
  1. depois de o <video> estar tocando o bloco A, um CLIQUE num bloco B (longe, sem bytes) poe a agulha em B
     e ela FICA (numa 0.53.0 o cursor voltava para o minuto de A no quadro seguinte);
  2. depois de um ARRASTE a agulha fica DENTRO do trecho marcado (e nao no bloco do video).

Roda: python tests/e2e-a-agulha-onde-eu-clico.py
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
SENHA = "senha-da-prova-021"
TOKEN = "token-da-prova-021"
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


# O estado da fita: a janela DESENHADA (`S.fitaIni`/`S.fitaJanela`) e a agulha (`S.cursor`).
MED = """() => {
  const c = document.querySelector('#ldd-campo');
  if (!c) return null;
  const r = c.getBoundingClientRect();
  return {
    fitaIni: Number(S.fitaIni), fitaJanela: Number(S.fitaJanela),
    cursor: S.cursor, tocando: (S.tocando || {}).arquivo || null,
    selecao: S.selecao || null,
    agora: S.agulhaDoUsuario,
  };
}"""


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-021-"))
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
    print("o molde do bloco: %d bytes (MP4 de 60 s — o `loadedmetadata` dispara)" % len(dados))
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
    ini_m = max(0, min(1440 - 241, agora_min - 240))
    blocos = []
    for m in range(ini_m, ini_m + 241):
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
    print("acervo semeado: %d blocos, de %s a %s" % (len(blocos), blocos[0]["inicio"][11:16], blocos[-1]["inicio"][11:16]))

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
        pag.wait_for_timeout(1500)

        cx = pag.locator("#ldd-campo").bounding_box()
        y = cx["y"] + cx["height"] / 2

        def x_de(frac):
            return cx["x"] + cx["width"] * frac

        def minuto_esperado(frac):
            e = pag.evaluate(MED)
            return e["fitaIni"] + frac * e["fitaJanela"]

        print()
        print("== 1. O CLIQUE MOVE A AGULHA E ELA FICA (mesmo com o <video> tocando outro bloco)")
        # clique 1: abre o player num bloco A (a esquerda). O pedido vai ao bordo e o teste escreve o arquivo.
        pag.mouse.click(x_de(0.25), y)
        pag.wait_for_timeout(4000)
        con = sqlite3.connect(str(banco))
        linhas = con.execute("SELECT id, arquivo FROM hd_pedidos").fetchall()
        for pid, arquivo_ped in linhas:
            (hd / ("%s-%s" % (pid, pathlib.Path(arquivo_ped or "t.mp4").name))).write_bytes(dados)
        con.close()
        # espera o <video> do bloco A montar e BUSCAR/tocar (a agulha passa a acompanhar A)
        tocou = None
        for _ in range(140):
            tocou = pag.evaluate("() => ({ tocando: (S.tocando||{}).arquivo||null,"
                                 " ready: PLAYER ? PLAYER.vids[PLAYER.ativo].readyState : 0,"
                                 " atual: PLAYER ? Number(PLAYER.vids[PLAYER.ativo].currentTime) : 0 })")
            if tocou and tocou["tocando"] and tocou["ready"] >= 1 and tocou["atual"] > 0.2:
                break
            pag.wait_for_timeout(100)
        a_arq = (tocou or {}).get("tocando")
        ok(bool(a_arq), "o <video> montou um bloco A e esta' tocando (%s)" % a_arq)
        pag.wait_for_timeout(800)
        # clique 2: MUITO à direita (bloco B, longe de A e SEM bytes — o player nao troca). O cursor TEM de
        # ficar em B; sem a correcao, o `agulhaDoVideo` o arrastava de volta para o minuto de A.
        esperado_b = minuto_esperado(0.80)
        pag.mouse.click(x_de(0.80), y)
        pag.wait_for_timeout(1200)
        e = pag.evaluate(MED)
        cur = e["cursor"]
        print("     clique A=%s | clique B esperado=%.3f | cursor depois=%.3f | ainda tocando=%s"
              % (a_arq, esperado_b, cur, e["tocando"]))
        ok(cur is not None and abs(float(cur) - esperado_b) <= 1.5,
           "a agulha ficou ONDE o dono clicou (cursor %.3f, clique %.3f) — na 0.53.0 voltava para o bloco do video" % (cur, esperado_b))
        # A REGRA DO DONO (feature 021, 03/12/2026): "clique = levar o cursor e assistir dali". As duas
        # checagens que ficavam aqui exigiam a regra ANTIGA da 0.53.0 ("o player NAO troca de bloco no
        # clique" e "a agulha NAO fica no minuto do bloco do video") e acusavam DEFEITO onde havia a regra
        # nova — MEDIDO 16/12/2026: o clique em 80% abriu o bloco do minuto clicado (964 = 16:04) e a agulha
        # ficou nele. O que a regra nova exige: o clique abre o bloco debaixo do cursor e a agulha acompanha.
        bloco_do_clique = pag.evaluate("() => { const b = (S.blocosDoDia||[]).find((x) => {"
                                       " const m = minutosDoISO(x.inicio); return m <= %f && %f < m + 1; });"
                                       " return b ? {arquivo: b.arquivo, minuto: minutosDoISO(b.inicio)} : null; }"
                                       % (esperado_b, esperado_b))
        if bloco_do_clique:
            ok(e["tocando"] == bloco_do_clique["arquivo"],
               "o clique ABRE o bloco debaixo do cursor (tocando=%s, minuto %.0f)"
               % (e["tocando"], bloco_do_clique["minuto"]))
            ok(cur is not None and abs(float(cur) - float(bloco_do_clique["minuto"])) <= 1.5,
               "a agulha acompanha o bloco que abriu (cursor %.3f, bloco %.3f) — o video manda quando TROCA"
               % (cur, bloco_do_clique["minuto"]))
        else:
            ok(e["tocando"] == a_arq,
               "sem bloco no minuto clicado, o player NAO troca (tocando=%s)" % e["tocando"])

        print()
        print("== 2. DEPOIS DO ARRASTE A AGULHA FICA DENTRO DO TRECHO")
        x1 = x_de(0.30)
        x2 = x_de(0.60)
        pag.mouse.move(x1, y)
        pag.mouse.down()
        pag.mouse.move(x2, y, steps=12)
        pag.mouse.up()
        pag.wait_for_timeout(1800)
        t = pag.evaluate("() => ({ sel: S.selecao, cur: S.cursor })")
        sel, cur = t["sel"], t["cur"]
        print("     selecao=%s cursor=%s" % (json.dumps(sel), cur))
        ok(bool(sel), "o arraste marcou um trecho")
        if sel and cur is not None:
            dentro = (float(cur) >= float(sel["de"]) - 1.0 / 60 - 0.01) and (float(cur) <= float(sel["ate"]) + 1.0 / 60 + 0.01)
            ok(dentro, "a agulha esta' DENTRO do trecho marcado (cursor %.3f, trecho %s..%s)" % (cur, sel["de"], sel["ate"]))

        print()
        print("== 3. NADA DISSO DEIXA ERRO DE JAVASCRIPT")
        ok(not erros, "a jornada da fita nao deixou erro de javascript" + ((": " + erros[0]) if erros else ""))
        pag.screenshot(path=str(RAIZ / "scratch" / "_t21-agulha-clique.png"))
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
