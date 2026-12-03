#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SONDA 030b — o CLIQUE na fita: a agulha cai onde o dono clica? (VPS ao vivo)

O dono (03/12/2026): "clico em varios lugares da fita a agulha nunca fica no lugar onde eu clico". A sonda
mede, para VÁRIOS cliques no zoom de 20 m: (a) o minuto que a fita DESENHADA (`S.fitaIni`) pede, e (b) o
`S.cursor` da agulha em DOIS instantes — 60 ms depois (antes de qualquer quadro pintar) e 900 ms depois
(com o `agulhaDoVideo` ja' correndo). Se o cursor cai certo aos 60 ms e volta aos 900 ms, quem arrasta a
agulha e' o VIDEO, nao o clique.

Roda: python scratch/sonda-030b-o-clique-na-fita-na-vps.py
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


ESTADO = """() => {
  const c = document.querySelector('#ldd-campo');
  const b = c ? c.getBoundingClientRect() : null;
  const P = (typeof PLAYER !== 'undefined') ? PLAYER : null;
  const v = P ? P.vids[P.ativo] : null;
  return {
    fitaIni: (typeof S !== 'undefined') ? S.fitaIni : null,
    fitaJanela: (typeof S !== 'undefined') ? S.fitaJanela : null,
    janela: (typeof S !== 'undefined') ? S.janela : null,
    cursor: (typeof S !== 'undefined') ? S.cursor : null,
    tocando: (typeof S !== 'undefined' && S.tocando) ? S.tocando.arquivo : null,
    vAtual: v ? Number(v.currentTime) : null,
    vPausado: v ? v.paused : null,
    campo: b ? { l: b.left, w: b.width, t: b.top, h: b.height } : null,
  };
}"""


def main() -> int:
    sn = senha_demo()
    if not sn:
        print("FALHA: nao li a senha do cliente de teste no servidor")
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

        botao = pag.query_selector('#ldd-zoom button[data-janela="20"]')
        print("botao 20m existe?      ", bool(botao))
        if botao:
            botao.click()
            pag.wait_for_timeout(1200)

        e0 = pag.evaluate(ESTADO)
        campo = e0["campo"]
        print("fitaIni/fitaJanela     ", e0["fitaIni"], "/", e0["fitaJanela"], " janela=", e0["janela"])
        if not campo:
            print("FALHA: sem #ldd-campo")
            nav.close()
            return 1
        print()

        print("== CLIQUE EM VARIOS PONTOS: a agulha aos 60 ms vs 900 ms (fita em %s..%s)" % (
            e0["fitaIni"], round((e0["fitaIni"] or 0) + (e0["fitaJanela"] or 0), 1)))
        print("   frac   xpx   esperado   cursor@60ms  cursor@900ms  tocando            vAtual")
        for frac in (0.10, 0.25, 0.40, 0.55, 0.70, 0.85):
            x = campo["l"] + campo["w"] * frac
            y = campo["t"] + campo["h"] / 2
            antes = pag.evaluate(ESTADO)
            fi = antes["fitaIni"]
            fj = antes["fitaJanela"]
            esperado = (fi + ((x - campo["l"]) / campo["w"]) * fj) if (fi is not None and fj) else None
            pag.mouse.click(x, y)
            pag.wait_for_timeout(60)
            c60 = pag.evaluate(ESTADO)
            pag.wait_for_timeout(840)
            c900 = pag.evaluate(ESTADO)
            print("   %.2f  %5d  %8s  %11s  %12s  %-18s %s" % (
                frac, round(x),
                None if esperado is None else round(esperado, 2),
                None if c60["cursor"] is None else round(c60["cursor"], 2),
                None if c900["cursor"] is None else round(c900["cursor"], 2),
                c900["tocando"], None if c900["vAtual"] is None else round(c900["vAtual"], 2)))

        print()
        print("== A AGULHA FICA DENTRO DO TRECHO ARRASTADO? ==")
        y = campo["t"] + campo["h"] / 2
        x1 = campo["l"] + campo["w"] * 0.30
        x2 = campo["l"] + campo["w"] * 0.65
        pag.mouse.move(x1, y)
        pag.mouse.down()
        pag.mouse.move(x1 + 20, y, steps=4)
        pag.mouse.move(x2, y, steps=12)
        pag.wait_for_timeout(300)
        pag.mouse.up()
        pag.wait_for_timeout(200)
        d = pag.evaluate("() => ({ sel: S.selecao, cur: S.cursor, toc: S.tocando && S.tocando.arquivo })")
        print("   aos 200ms: selecao=%s cursor=%s tocando=%s" % (d["sel"], d["cur"], d["toc"]))
        pag.wait_for_timeout(1200)
        d2 = pag.evaluate("() => ({ sel: S.selecao, cur: S.cursor })")
        print("   aos 1400ms: selecao=%s cursor=%s" % (d2["sel"], d2["cur"]))
        sel, cur = d2["sel"], d2["cur"]
        if sel and cur is not None:
            dentro = (cur >= sel["de"] - 1.0 / 60 - 0.01) and (cur <= sel["ate"] + 1.0 / 60 + 0.01)
            print("   >>> a agulha esta' DENTRO do trecho (aos 1,4 s)? %s" % ("OK" if dentro else "NAO"))

        pag.close()
        nav.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
