#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SONDA 030 — o CLIQUE na fita: a agulha cai onde o dono clica? (VPS ao vivo)

O dono (03/12/2026): "clico em varios lugares da fita a agulha nunca fica no lugar onde eu clico". A suspeita
e' o `minutoDoEvento()` — o mapa pixel->minuto usa `janelaDaFita()` (a janela RECALCULADA a partir do cursor)
em vez de `S.fitaIni` (a fita DESENHADA que o dono esta' vendo). Se os dois diferem, a agulha nasce ao lado
do dedo. Esta sonda mede, para VÁRIOS cliques num zoom de 20 m: o minuto que a fita DESENHADA pede, o minuto
que o `janelaDaFita()` pede, e o `S.cursor` que a agulha recebeu.

Roda: python scratch/sonda-030-o-clique-na-fita-na-vps.py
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


# Le o estado vivo do que a fita esta' mostrando agora.
ESTADO = """() => {
  const c = document.querySelector('#ldd-campo');
  const b = c ? c.getBoundingClientRect() : null;
  return {
    fitaIni: (typeof S !== 'undefined') ? S.fitaIni : null,
    fitaJanela: (typeof S !== 'undefined') ? S.fitaJanela : null,
    janela: (typeof S !== 'undefined') ? S.janela : null,
    janelaIni: (typeof S !== 'undefined') ? S.janelaIni : null,
    cursor: (typeof S !== 'undefined') ? S.cursor : null,
    agoraMin: (typeof S !== 'undefined') ? S.agoraMin : null,
    jf: (typeof janelaDaFita === 'function') ? janelaDaFita() : null,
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

        # o dono abre no zoom de 20 m (o print dele) e clica
        botao = pag.query_selector('#ldd-zoom button[data-janela="20"]')
        print("botao 20m existe?      ", bool(botao))
        if botao:
            botao.click()
            pag.wait_for_timeout(1200)

        e0 = pag.evaluate(ESTADO)
        print("fitaIni/fitaJanela     ", e0["fitaIni"], "/", e0["fitaJanela"], " janela=", e0["janela"])
        print("janelaDaFita()         ", e0["jf"], " janelaIni=", e0["janelaIni"])
        campo = e0["campo"]
        if not campo:
            print("FALHA: sem #ldd-campo")
            nav.close()
            return 1
        print()

        print("== CLIQUE (sem arrastar) EM VARIOS PONTOS DA FITA ==")
        print("   frac   xpx    cursor   esperado(fitaIni)  esperado(janelaDaFita)  erro_px")
        piores = []
        for frac in (0.10, 0.25, 0.40, 0.55, 0.70, 0.85):
            x = campo["l"] + campo["w"] * frac
            y = campo["t"] + campo["h"] / 2
            antes = pag.evaluate(ESTADO)
            fi, fj = antes["fitaIni"], antes["fitaJanela"]
            pag.mouse.click(x, y)
            pag.wait_for_timeout(350)
            depois = pag.evaluate(ESTADO)
            cur = depois["cursor"]
            # o minuto que a fita DESENHADA pede (o que o dono acha que clicou):
            esperado_desenho = (fi + ((x - campo["l"]) / campo["w"]) * fj) if (fi is not None and fj) else None
            # o minuto que o mapa ATUAL pede:
            esperado_jf = (antes["jf"] + ((x - campo["l"]) / campo["w"]) * (antes["janela"] or 1440)) if antes["jf"] is not None else None
            # erro em PIXELS: quanto a agulha ficou longe do dedo (na escala desenhada)
            erro_px = None
            if cur is not None and esperado_desenho is not None and fj:
                erro_px = round((cur - esperado_desenho) / fj * campo["w"], 1)
            print("   %.2f  %5d  %8s  %16s  %16s   %s" % (
                frac, round(x), None if cur is None else round(cur, 3),
                None if esperado_desenho is None else round(esperado_desenho, 3),
                None if esperado_jf is None else round(esperado_jf, 3),
                erro_px))
            piores.append(abs(erro_px) if erro_px is not None else 0)

        print()
        print("   pior erro da agulha (px): %s" % (round(max(piores), 1) if piores else None))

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
        pag.wait_for_timeout(600)
        d = pag.evaluate("() => ({ sel: (typeof S!=='undefined')?S.selecao:null, cur:(typeof S!=='undefined')?S.cursor:null })")
        sel, cur = d["sel"], d["cur"]
        print("   selecao=%s  cursor=%s" % (sel, cur))
        if sel and cur is not None:
            dentro = (cur >= sel["de"] - 1.0 / 60 - 0.01) and (cur <= sel["ate"] + 1.0 / 60 + 0.01)
            print("   >>> a agulha esta' DENTRO do trecho? %s" % ("OK" if dentro else "NAO (dono reclama disso)"))
        else:
            print("   >>> sem selecao/cursor medidos")

        pag.close()
        nav.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
