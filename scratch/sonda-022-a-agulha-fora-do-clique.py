#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SONDA 022 — a AGULHA e a SELEÇÃO da fita: o clique cai ONDE o cliente clicou? (medicao, nao prova)

Dono, 03/12/2026, sobre a 0.51.0 no ar, com o print da fita:

    "a selecao de localizacao da agulha nao esta' precisa, eu clico em uma posicao e a agulha fica ao
     lado, nao onde eu cliquei, da mesma forma que a selecao do recorte do video, tentei varias vezes,
     o tamanho da tela fica variando quando tento fazer a selecao, o que atrapalha"

Esta sonda NAO corrige nada: mede a tela REAL (API local + Chromium) e responde, com numeros:
  1) para cada x clicado, QUAL minuto o app calculou (`S.cursor`) e ONDE a agulha foi desenhada (px);
  2) o DESALINHAMENTO (px e minutos) entre o clique e a agulha;
  3) o mesmo para o ARRASTO (a selecao do recorte);
  4) a LARGURA do campo (#ldd-campo) antes e depois de cada gesto — o "tamanho da tela variando";
  5) a geometria/CSS de cada peca da fita (campo, fita, cursor, regua, trilha) para achar a origem do
     desalinhamento (largura diferente da que o `%` usa? padding? borda? scroll?).

Roda: python scratch/sonda-022-a-agulha-fora-do-clique.py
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
SENHA = "senha-da-sonda-022"
TOKEN = "token-da-sonda-022"


def _chromium() -> str:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    achados = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(achados[0]) if achados else ""


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


GEOMETRIA = """() => {
  const info = (sel) => {
    const e = document.querySelector(sel);
    if (!e) return null;
    const b = e.getBoundingClientRect();
    const cs = getComputedStyle(e);
    return { sel, l: +b.left.toFixed(2), t: +b.top.toFixed(2), w: +b.width.toFixed(2), h: +b.height.toFixed(2),
             offsetWidth: e.offsetWidth, clientWidth: e.clientWidth,
             box: cs.boxSizing, pos: cs.position, left: cs.left, width: cs.width,
             padL: cs.paddingLeft, padR: cs.paddingRight, borL: cs.borderLeftWidth, borR: cs.borderRightWidth,
             overflow: cs.overflow, transform: cs.transform };
  };
  const g = (expr) => { try { return eval(expr); } catch (e) { return 'ERRO: ' + e.message; } };
  return {
    campo: info('#ldd-campo'), fita: info('#ldd-fita'), cursor: info('#ldd-cursor'),
    regua: info('#ldd-regua'), trilha: info('#ldd-trilha'), sel: info('#ldd-selecao'),
    intervalo: info('#ldd-intervalo'),
    janela: g('S.janela'), janelaIni: g('S.janelaIni'), fitaIni: g('S.fitaIni'), fitaJanela: g('S.fitaJanela'),
    cursorMin: g('S.cursor'), selecao: g('JSON.stringify(S.selecao)'), tocando: g('S.tocando && S.tocando.arquivo'),
    innerW: window.innerWidth, docCliW: document.documentElement.clientWidth,
    scrollH: document.documentElement.scrollHeight, innerH: window.innerHeight,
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
    dados = b"\x00\x00\x00\x18ftypmp42" + b"radar" * 200000

    hoje = time.strftime("%Y-%m-%d")
    meia_noite = time.mktime(time.strptime(hoje, "%Y-%m-%d"))
    agora_min = int((time.time() - meia_noite) // 60)

    def iso(minuto: int) -> str:
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(meia_noite + minuto * 60))

    def nome(minuto: int) -> str:
        return time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(meia_noite + minuto * 60)) + ".mp4"

    con = sqlite3.connect(str(banco))
    cliente = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()[0]
    emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (cliente,)).fetchone()[0]
    con.execute("""INSERT OR REPLACE INTO cameras
                   (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                   VALUES ('radar-01',?,'Radar de oleo','',1,1,'','','dshow','','radar','300k')""", (emb,))
    ini = max(0, min(1440 - 241, agora_min - 120))
    blocos = []
    for m in range(ini, ini + 241):
        (hd / nome(m)).write_bytes(dados)
        blocos.append({"arquivo": nome(m), "inicio": iso(m), "bytes": len(dados), "fim": ""})
    resumo = {"ligada": True, "camera": "radar", "camera_rotulo": "Radar de oleo", "blocos": len(blocos),
              "bytes": len(dados) * len(blocos)}
    con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                   VALUES (?,?,?,?,?)""",
                (emb, "radar-01", json.dumps(resumo), json.dumps(blocos), time.strftime("%Y-%m-%dT%H:%M:%S")))
    con.commit()
    con.close()
    print("semeado: radar-01, %d blocos em volta de %02d:%02d\n" % (len(blocos), agora_min // 60, agora_min % 60))

    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=_chromium() or None,
                                args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        pag = nav.new_page(viewport={"width": 1366, "height": 768})
        pag.goto(base + "/app/")
        pag.fill("#email", "cliente@lecsor.test")
        pag.fill("#senha", SENHA)
        pag.click("form#form-entrar button[type=submit]")
        pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
        pag.click('.item[data-tela="gravacoes"]')
        pag.wait_for_timeout(2000)

        zooms = pag.evaluate("() => [...document.querySelectorAll('#ldd-zoom button')]"
                             ".map(b => Number(b.dataset.janela))")
        print("zooms da fita:", zooms)
        menor = min(z for z in zooms if z and z < 1440)
        pag.click(f'#ldd-zoom button[data-janela="{menor}"]')
        pag.wait_for_timeout(1200)
        print("usando o zoom de %s min (o caso do print: marca de minuto a minuto)\n" % menor)

        g = pag.evaluate(GEOMETRIA)
        print("=" * 100)
        print("GEOMETRIA E CSS DA FITA")
        print("-" * 100)
        for k in ("trilha", "regua", "campo", "fita", "cursor", "sel", "intervalo"):
            c = g[k]
            if not c:
                print("  %-10s (nao existe)" % k)
                continue
            print("  %-10s rect l=%-8.2f w=%-8.2f (offsetW %-5d clientW %-5d) | %s %s left=%s width=%s "
                  "pad=%s/%s borda=%s/%s overflow=%s" %
                  (k, c["l"], c["w"], c["offsetWidth"], c["clientWidth"], c["box"], c["pos"], c["left"],
                   c["width"], c["padL"], c["padR"], c["borL"], c["borR"], c["overflow"]))
        print("  janela(S.janela)=%s  S.fitaIni=%s  S.fitaJanela=%s  S.janelaIni=%s  S.cursor=%s" %
              (g["janela"], g["fitaIni"], g["fitaJanela"], g["janelaIni"], g["cursorMin"]))
        print("  innerW=%s  docCliW=%s  scrollH=%s  innerH=%s" %
              (g["innerW"], g["docCliW"], g["scrollH"], g["innerH"]))

        campo = g["campo"]
        jan = float(g["fitaJanela"] or g["janela"] or 1440)
        ini_fita = float(g["fitaIni"] or 0)
        y = campo["t"] + campo["h"] / 2

        def estado() -> dict:
            return pag.evaluate(GEOMETRIA)

        print()
        print("=" * 100)
        print("1) O CLIQUE SIMPLES: clico em x e vejo ONDE a agulha foi desenhada")
        print("-" * 100)
        print("  %-8s %-9s %-10s %-11s %-11s %-10s %-12s" %
              ("frac", "x_clique", "min_esper", "S.cursor", "x_agulha", "erro_px", "erro_min"))
        for frac in (0.10, 0.30, 0.50, 0.70, 0.90):
            c0 = estado()
            campo0 = c0["campo"]
            x = campo0["l"] + campo0["w"] * frac
            pag.mouse.move(x, y)
            pag.mouse.down()
            pag.wait_for_timeout(60)
            pag.mouse.up()
            pag.wait_for_timeout(700)
            c1 = estado()
            esperado = ini_fita + (x - campo0["l"]) / campo0["w"] * jan
            min_esperado_no_campo = ini_fita + frac * jan
            x_agulha = c1["cursor"]["l"] if c1["cursor"] else None
            erro_px = (x_agulha - x) if x_agulha is not None else None
            erro_min = (c1["cursorMin"] - min_esperado_no_campo) if isinstance(c1["cursorMin"], (int, float)) else None
            print("  %-8.2f %-9.1f %-10.1f %-11s %-11s %-10s %-12s" %
                  (frac, x, min_esperado_no_campo, c1["cursorMin"],
                   ("%.1f" % x_agulha) if x_agulha is not None else "-",
                   ("%.1f" % erro_px) if erro_px is not None else "-",
                   ("%.2f" % erro_min) if erro_min is not None else "-"))
            if abs(c1["campo"]["w"] - campo0["w"]) > 0.5:
                print("      >>> A LARGURA DO CAMPO MUDOU NO CLIQUE: %.1f -> %.1f px" %
                      (campo0["w"], c1["campo"]["w"]))

        print()
        print("=" * 100)
        print("2) O ARRASTO (a selecao do recorte): arrasto de x1 a x2 e vejo ONDE a faixa foi desenhada")
        print("-" * 100)
        print("  %-8s %-8s %-9s %-9s %-10s %-10s %-11s %-11s %-9s" %
              ("de", "ate", "x1", "x2", "x_faixa", "x_faixa", "w_faixa", "w_esperada", "erro_px"))
        for f1, f2 in ((0.20, 0.45), (0.55, 0.80), (0.10, 0.90)):
            c0 = estado()
            campo0 = c0["campo"]
            x1 = campo0["l"] + campo0["w"] * f1
            x2 = campo0["l"] + campo0["w"] * f2
            pag.mouse.move(x1, y)
            pag.mouse.down()
            for i in range(1, 9):
                pag.mouse.move(x1 + (x2 - x1) * i / 8, y)
                pag.wait_for_timeout(35)
            pag.mouse.move(x2, y)
            pag.wait_for_timeout(60)
            pag.mouse.up()
            pag.wait_for_timeout(700)
            c1 = estado()
            sel = c1["sel"]
            largura_esperada = x2 - x1
            print("  %-8.2f %-8.2f %-9.1f %-9.1f %-10s %-10s %-11s %-11.1f %-9s" %
                  (f1, f2, x1, x2, ("%.1f" % sel["l"]) if sel else "-", "-",
                   ("%.1f" % sel["w"]) if sel else "-", largura_esperada,
                   ("%.1f" % (sel["l"] - x1)) if sel else "-"))
            print("      S.selecao = %s   S.cursor = %s" % (c1["selecao"], c1["cursorMin"]))
            if abs(c1["campo"]["w"] - campo0["w"]) > 0.5:
                print("      >>> A LARGURA DO CAMPO MUDOU NO ARRASTO: %.1f -> %.1f px" %
                      (campo0["w"], c1["campo"]["w"]))

        print()
        print("=" * 100)
        print("3) A LARGURA DA FITA E O LAYOUT EM VOLTA (o 'tamanho da tela variando')")
        print("-" * 100)
        c = estado()
        print("  campo w=%.1f (clientW %d) | fita w=%.1f | cursor w=%.1f | trilha w=%.1f | regua w=%.1f" %
              (c["campo"]["w"], c["campo"]["clientWidth"], c["fita"]["w"] if c["fita"] else -1,
               c["cursor"]["w"] if c["cursor"] else -1, c["trilha"]["w"], c["regua"]["w"]))
        print("  a fita e o campo tem a MESMA largura? %s" %
              ("SIM" if c["fita"] and abs(c["fita"]["w"] - c["campo"]["w"]) < 0.5 else
               "NAO (%.1f vs %.1f)" % (c["fita"]["w"] if c["fita"] else -1, c["campo"]["w"])))
        print("  scrollH=%s innerH=%s (a pagina rola? %s)" %
              (c["scrollH"], c["innerH"], "SIM" if c["scrollH"] > c["innerH"] + 1 else "NAO"))
        pag.close()
        nav.close()
    api.terminate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
