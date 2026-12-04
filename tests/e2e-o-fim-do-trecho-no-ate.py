#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PROVA e2e — o player PARA no `ate` marcado e volta ao INICIO do trecho (feature 022).

O dono (03/12/2026, sobre a 0.54.0):
  *"quando a agulha chega ao final do trecho marcado, ela deveria retornar ao início do trecho, mas ela
   passa alguns segundos e somente depois retorna ao início do trecho"*.

O defeito (medido na VPS pela sonda 031f): o `aoTerminarSlot` só avança quando o BLOCO termina; o `ate`
marcado quase nunca cai na borda do bloco, então o player tocava ALÉM do trecho, até o fim do último bloco
(`ate` 11:48:49 → a agulha ia até 11:48:59,85 = 10,6 s de sobra). A correção (`pararNoAte`) faz o ciclo D-1
no instante em que a agulha alcança o `ate`.

O que a prova mede (API local + Chromium, blocos semeados, trecho REAL com bytes):
  1. com um trecho `de..ate` com o `ate` NO MEIO do último bloco, ao tocar o último bloco a agulha NÃO passa
     do `ate` (numa 0.54.0 ela ia até o FIM do bloco, ~30 s além);
  2. ao alcançar o `ate`, a agulha VOLTA para o primeiro bloco do trecho (o ciclo D-1);
  3. nada disso deixa erro de javascript.

Roda: python tests/e2e-o-fim-do-trecho-no-ate.py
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
SENHA = "senha-da-prova-022"
TOKEN = "token-da-prova-022"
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
    atual: v ? Number(v.currentTime) : null, dur: v ? Number(v.duration) : null,
    primeiro: lim ? lim.primeiro.arquivo : null, ultimo: lim ? lim.ultimo.arquivo : null,
    de: lim ? minutosDoISO(lim.primeiro.inicio) : null,
    iniUltimo: lim ? minutosDoISO(lim.ultimo.inicio) : null,
    selecao: S.selecao || null, pausado: v ? v.paused : null,
  };
}"""


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-022-"))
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
    ini_m = max(0, min(1440 - 241, agora_min - 220))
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

    # o TRECHO da prova: `de` no bloco D, `ate` 30 s dentro do bloco D+2 (o `ate` NAO e' a borda do bloco)
    D = ini_m + 5
    ATE = D + 2.5
    print("trecho marcado: de=%d ate=%.2f (o ultimo bloco e' o de %d; o ate cai 30 s dentro dele)" % (D, ATE, D + 2))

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

        # marca o trecho e abre o player no primeiro bloco (o pedido vai ao bordo; o teste escreve os bytes)
        pag.evaluate("""(a) => { S.selecao = { de: a.de, ate: a.ate };
          const b = (S.blocosDoDia||[]).find(x => minutosDoISO(x.inicio) === Math.floor(a.de));
          tocarTrecho(b.camera_id, b.arquivo); }""", {"de": D, "ate": ATE})
        pag.wait_for_timeout(4000)
        con = sqlite3.connect(str(banco))
        for pid, arq in con.execute("SELECT id, arquivo FROM hd_pedidos").fetchall():
            (hd / ("%s-%s" % (pid, pathlib.Path(arq or "t.mp4").name))).write_bytes(dados)
        con.close()
        # espera o <video> tocar o primeiro bloco
        for _ in range(150):
            m = pag.evaluate(MED)
            if m["tocando"] and (m["atual"] or 0) > 0.2:
                break
            pag.wait_for_timeout(100)
        m = pag.evaluate(MED)
        print("abriu em %s | trecho de %s ate %.2f | ultimo=%s (%s)"
              % (m["tocando"], m["de"], ATE, m["ultimo"], m["iniUltimo"]))
        ok(bool(m["tocando"]) and m["primeiro"] and m["ultimo"], "o trecho marcado ficou com primeiro e ultimo blocos")

        # caminha ate o ULTIMO bloco do trecho (ended artificial = a troca do `aoTerminarSlot`)
        for _ in range(8):
            mm = pag.evaluate(MED)
            if mm["tocando"] == mm["ultimo"]:
                break
            pag.evaluate("() => { const v = PLAYER.vids[PLAYER.ativo]; v.dispatchEvent(new Event('ended')); }")
            pag.wait_for_timeout(500)
        mm = pag.evaluate(MED)
        ok(mm["tocando"] == mm["ultimo"], "o player chegou ao ULTIMO bloco do trecho (%s)" % mm["tocando"])

        print()
        print("== 1. O PLAYER NAO PASSA DO `ate` MARCADO")
        # poe o video 3 s antes do `ate` dentro do ultimo bloco e deixa tocar (o `ate` = 30 s no bloco)
        ini_ult = mm["iniUltimo"]
        alvo_s = max(0.0, (ATE - ini_ult) * 60 - 3.0)
        pag.evaluate("""(s) => { const v = PLAYER.vids[PLAYER.ativo];
          try { v.currentTime = s; } catch (e) {}
          const pr = v.play(); if (pr && pr.catch) pr.catch(() => {}); }""", alvo_s)
        maxc = -1.0
        voltou = None
        for _ in range(120):                       # ate' ~12 s
            e = pag.evaluate(MED)
            if e["cursor"] is not None:
                maxc = max(maxc, float(e["cursor"]))
            if e["tocando"] == e["primeiro"] and e["cursor"] is not None and abs(float(e["cursor"]) - D) < 0.75:
                voltou = float(e["cursor"])
                break
            pag.wait_for_timeout(100)
        print("     `ate` marcado = %.3f | minuto MAXIMO da agulha = %.3f | sobra = %.1f s"
              % (ATE, maxc, (maxc - ATE) * 60))
        ok(maxc <= ATE + 0.08, "a agulha NAO passou do `ate` (max %.3f <= ate %.3f + folha) — na 0.54.0 ia ate' o fim do bloco"
           % (maxc, ATE))

        print()
        print("== 2. AO ALCANCAR O `ate` A AGULHA VOLTA AO INICIO DO TRECHO (ciclo D-1)")
        ok(voltou is not None, "a agulha VOLTOU ao primeiro bloco do trecho (de=%d, cursor=%s)" % (D, voltou))

        print()
        print("== 3. NADA DISSO DEIXA ERRO DE JAVASCRIPT")
        ok(not erros, "a jornada nao deixou erro de javascript" + ((": " + erros[0]) if erros else ""))
        pag.screenshot(path=str(RAIZ / "scratch" / "_t22-fim-do-trecho.png"))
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
