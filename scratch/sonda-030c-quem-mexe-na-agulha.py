#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SONDA 030c — quem mexe na agulha depois do clique? (VPS ao vivo)

Envolve `agulhaDoVideo` e `minutoDoEvento` na propria pagina e registra cada chamada (quem chamou, com o
`S.tocando` e o `S.cursor` no momento), para provar quem re-grampeia o cursor depois de um clique no meio da
fita. Roda: python scratch/sonda-030c-quem-mexe-na-agulha.py
"""
from __future__ import annotations

import subprocess

from playwright.sync_api import sync_playwright

VPS = "187.127.60.250"
BASE = f"http://{VPS}:8085"
CHAVE = "C:/Users/EngenhariaGoogleMari/.ssh/lecsor_vps"


def senha_demo() -> str:
    r = subprocess.run(["ssh", "-i", CHAVE, "-o", "StrictHostKeyChecking=no", f"root@{VPS}",
                        "grep -m1 '^LECSOR_SENHA_DEMO=' /opt/pipeline/app/ground/.env.local"],
                       capture_output=True, text=True, timeout=60)
    return (r.stdout or "").strip().split("=", 1)[-1].strip().strip('"').strip("'")


WRAP = """() => {
  window.__log = [];
  const oAg = agulhaDoVideo;
  window.agulhaDoVideo = function(s){
    try { window.__log.push(['agulhaDoVideo', s, S.tocando && S.tocando.arquivo,
      PLAYER && PLAYER.vids[PLAYER.ativo] ? PLAYER.vids[PLAYER.ativo].paused : null,
      Math.round(Number(S.cursor)*1000)/1000, new Error().stack.split('\\n')[1]]); } catch(e){}
    return oAg.apply(this, arguments);
  };
  const oMe = minutoDoEvento;
  window.minutoDoEvento = function(ev){
    const r = oMe.apply(this, arguments);
    try { window.__log.push(['minutoDoEvento', Math.round(r*1000)/1000]); } catch(e){}
    return r;
  };
}"""


def main() -> int:
    sn = senha_demo()
    if not sn:
        print("FALHA: nao li a senha")
        return 1
    with sync_playwright() as p:
        nav = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
        pag = nav.new_page(viewport={"width": 1366, "height": 768})
        pag.goto(BASE + "/app/", wait_until="domcontentloaded")
        pag.fill("#email", "cliente@lecsor.test")
        pag.fill("#senha", sn)
        pag.click("form#form-entrar button[type=submit]")
        pag.wait_for_selector("#sistema:not(.oculto)", timeout=25000)
        pag.click('.item[data-tela="gravacoes"]')
        pag.wait_for_timeout(2500)
        b = pag.query_selector('#ldd-zoom button[data-janela="20"]')
        if b:
            b.click()
            pag.wait_for_timeout(1000)
        pag.evaluate(WRAP)

        campo = pag.evaluate("() => { const c=document.querySelector('#ldd-campo'); const r=c.getBoundingClientRect();"
                             " return { l:r.left, w:r.width, t:r.top, h:r.height }; }")
        print("fita:", pag.evaluate("() => [S.fitaIni, S.fitaJanela, S.cursor]"))
        # clique 1 (abre o player) e clique 2 (bem à direita, que "nao pega")
        for tag, frac in (("clique-1", 0.40), ("clique-2", 0.80)):
            x = campo["l"] + campo["w"] * frac
            y = campo["t"] + campo["h"] / 2
            pag.evaluate("() => { window.__log = []; }")
            pag.mouse.click(x, y)
            pag.wait_for_timeout(500)
            log = pag.evaluate("() => window.__log")
            est = pag.evaluate("() => ({ cursor: S.cursor, tocando: S.tocando && S.tocando.arquivo,"
                               " vp: PLAYER && PLAYER.vids[PLAYER.ativo] ? PLAYER.vids[PLAYER.ativo].paused : null })")
            print()
            print("== %s (frac %.2f, x=%d) ==" % (tag, frac, round(x)))
            print("   estado final:", est)
            for e in log[:14]:
                print("   ", e)
        pag.close()
        nav.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
