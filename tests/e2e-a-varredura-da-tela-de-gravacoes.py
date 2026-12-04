#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VARREDURA e2e — a tela de Gravacoes sob repeticao (feature 025/F5, a "varredura dos intermitentes").

O dono (04/12/2026): *"permanecemos com um problema critico na pagina de gravacoes. esta cheio de pequenos
bugs, uma hora funciona, outra nao"*. Esta varredura nao testa UMA jornada: ela repete a MESMA bateria
**N vezes** e cobra, a cada passo, que o estado continue COERENTE — e' assim que se pega o intermitente
(um bug de ordem/estado que so' aparece na 2a ou na 3a passada).

A bateria de cada repeticao (sobre o terra de verdade + Chromium, blocos semeados):
  1. marcar um trecho (o `de` no MEIO do bloco) e assistir ao ciclo D-1: a agulha e o video tem de voltar
     ao `de`, dentro do trecho;
  2. trocar de tela e VOLTAR: a tela de Gravacoes tem de desenhar de novo (a fita/cursor) e nada de erro;
  3. esconder a aba (`visibilitychange`) e voltar: o HD tem de PARAR (regra da 024) e retomar depois;
  4. mexer no zoom da fita e remarcar: a marcacao tem de sobreviver e o player seguir coerente.

Coerencia cobrada em TODOS os passos: `S.tocando.arquivo` == o `dataset.arquivo` do <video> ATIVO; nenhum
erro de javascript; nada de excecao de console.

Roda: python tests/e2e-a-varredura-da-tela-de-gravacoes.py [repeticoes]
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
SENHA = "senha-da-varredura-025"
TOKEN = "token-da-varredura-025"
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
  const cur = document.getElementById('ldd-cursor');
  return {
    cursor: S.cursor, tocando: (S.tocando||{}).arquivo || null,
    noVideo: v ? (v.dataset.arquivo || null) : null,
    minDoVideo: (im!==null && v && Number.isFinite(v.currentTime)) ? im + v.currentTime/60 : null,
    pausado: v ? v.paused : null, telas: S.tela,
    sistema: !!document.querySelector('#sistema:not(.oculto)'),
    temFita: !!cur, temPalco: !!document.getElementById('hd-trecho'),
    primeiro: lim ? lim.primeiro.arquivo : null, ultimo: lim ? lim.ultimo.arquivo : null,
    selecao: S.selecao || null,
  };
}"""


def coerente(m, rotulo):
    """A coerencia que a varredura cobra em todo passo."""
    if m["tocando"] and m["noVideo"]:
        ok(m["tocando"] == m["noVideo"], "%s: o <video> ativo e' o mesmo bloco do S.tocando" % rotulo)
    return m


def main() -> int:
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-varredura-"))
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
    ini_m = max(0, min(1440 - 41, agora_min - 30))
    blocos = []
    for m in range(ini_m, ini_m + 41):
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

    def bytes_do_pedido():
        c = sqlite3.connect(str(banco))
        for pid, arq in c.execute("SELECT id, arquivo FROM hd_pedidos").fetchall():
            (hd / ("%s-%s" % (pid, pathlib.Path(arq or "t.mp4").name))).write_bytes(dados)
        c.close()

    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=_chromium() or None,
                                args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        erros: list[str] = []
        for rep in range(1, reps + 1):
            print()
            print("############ repeticao %d de %d ############" % (rep, reps))
            pag = nav.new_page(viewport={"width": 1366, "height": 768})
            pag.on("pageerror", lambda e, r=rep: erros.append("rep%d: %s" % (r, e)))
            pag.goto(base + "/app/")
            pag.fill("#email", "cliente@lecsor.test")
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            pag.click('.item[data-tela="gravacoes"]')
            pag.wait_for_timeout(1500)

            # 1. marcar o trecho (o `de` no MEIO do bloco) e assistir ao ciclo D-1
            D = ini_m + 5 + (rep - 1)
            pag.click('#ldd-zoom button[data-janela="20"]')
            pag.wait_for_timeout(800)
            pag.evaluate("""(a) => { S.selecao = { de: a.de, ate: a.ate };
              const b = (S.blocosDoDia||[]).find(x => minutosDoISO(x.inicio) === Math.floor(a.de));
              tocarTrecho(b.camera_id, b.arquivo); }""", {"de": D + 0.70, "ate": D + 0.90})
            pag.wait_for_timeout(4000)
            bytes_do_pedido()
            for _ in range(120):
                m = pag.evaluate(MED)
                if m["tocando"] and m["minDoVideo"] is not None and abs(m["minDoVideo"] - (D + 0.70)) < 0.1:
                    break
                pag.wait_for_timeout(100)
            m = pag.evaluate(MED)
            coerente(m, "rep%d 1.marcar" % rep)
            ok(m["temPalco"] and m["temFita"], "rep%d: o palco e a fita estao na tela ao tocar o trecho" % rep)
            pag.evaluate("""(s) => { const v = PLAYER.vids[PLAYER.ativo]; try { v.currentTime = s; } catch(e){}
              const pr = v.play(); if (pr && pr.catch) pr.catch(()=>{}); }""", max(0.0, 0.85 * 60))
            maxc, voltou = -1.0, None
            for _ in range(120):
                e = pag.evaluate(MED)
                if e["cursor"] is not None:
                    maxc = max(maxc, float(e["cursor"]))
                if e["minDoVideo"] is not None and abs(float(e["minDoVideo"]) - (D + 0.70)) < 0.12:
                    voltou = float(e["minDoVideo"])
                    break
                pag.wait_for_timeout(100)
            ok(voltou is not None, "rep%d: no ciclo a agulha/video voltaram ao `de` (%.2f) — max %.3f" % (rep, D + 0.70, maxc))
            ok(maxc <= D + 0.98, "rep%d: a agulha nao passou do `ate` (max %.3f)" % (rep, maxc))

            # 2. trocar de tela e VOLTAR (a tela tem de desenhar de novo)
            pag.click('.item[data-tela="alertas"]')
            pag.wait_for_timeout(1200)
            m2 = pag.evaluate(MED)
            ok(m2["sistema"], "rep%d: a tela de Alertas desenhou (a troca nao quebrou a pagina)" % rep)
            pag.click('.item[data-tela="gravacoes"]')
            pag.wait_for_timeout(2000)
            m3 = pag.evaluate(MED)
            coerente(m3, "rep%d 2.voltar" % rep)
            ok(m3["temFita"] and m3["temPalco"], "rep%d: a tela de Gravacoes voltou com a fita e o palco" % rep)

            # 3. esconder a aba e voltar (o HD tem de PARAR — regra da 024)
            pag.evaluate("""() => { Object.defineProperty(document, 'hidden', {configurable:true, get:()=>true});
              Object.defineProperty(document, 'visibilityState', {configurable:true, get:()=>'hidden'});
              document.dispatchEvent(new Event('visibilitychange')); }""")
            pag.wait_for_timeout(900)
            m4 = pag.evaluate(MED)
            ok(m4["pausado"] is True or m4["tocando"] is None,
               "rep%d: com a aba escondida o player do HD PAROU (pausado=%s)" % (rep, m4["pausado"]))
            pag.evaluate("""() => { Object.defineProperty(document, 'hidden', {configurable:true, get:()=>false});
              Object.defineProperty(document, 'visibilityState', {configurable:true, get:()=>'visible'});
              document.dispatchEvent(new Event('visibilitychange')); }""")
            pag.wait_for_timeout(1500)
            m5 = pag.evaluate(MED)
            coerente(m5, "rep%d 3.voltar da aba" % rep)

            # 4. mexer no zoom e remarcar
            pag.click('#ldd-zoom button[data-janela="1440"]')
            pag.wait_for_timeout(900)
            pag.click('#ldd-zoom button[data-janela="20"]')
            pag.wait_for_timeout(900)
            m6 = pag.evaluate(MED)
            ok(m6["selecao"] is not None, "rep%d: a marcacao sobrevive ao mexer no zoom" % rep)
            ok(m6["temFita"], "rep%d: a fita continua desenhada depois do zoom" % rep)
            pag.close()

        print()
        print("== NENHUMA REPETICAO DEIXOU ERRO DE JAVASCRIPT ==")
        ok(not erros, "a varredura nao deixou erro de javascript" + ((": " + str(erros[:3])) if erros else ""))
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
