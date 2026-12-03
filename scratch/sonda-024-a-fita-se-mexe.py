#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SONDA 024 — "o tamanho da tela fica variando": a fita se MOVE quando o trecho abre? (medicao)

A sonda 023 mostrou o defeito em duas metades:
  * o CLIQUE arredonda a agulha ao minuto INTEIRO (`S.cursor = Math.round(m)`): no zoom de 5 min o campo
    tinha 1084 px (216 px por minuto), o clique no meio (x=791, minuto 730,5) levou a agulha para x=899 —
    **108 px ao lado do dedo**;
  * o ARRASTO seguinte nao marcou nada: o `pointerdown` caiu em `alvo: "estado-trecho"`, `naTrilha: false`
    — ou seja, o clique anterior TROCOU A TELA e a fita saiu debaixo do ponteiro (o gesto 2 usou o y medido
    ANTES do gesto 1). E' o "tamanho da tela fica variando" do dono.

Esta sonda mede quanto e QUANDO a fita (a trilha, o campo, a regua) se desloca depois de um clique que abre
o trecho: guarda o `rect` antes e vai amostrando a cada 250 ms por 8 s. Reporta o delta de topo e de largura,
e a altura da barra de estado (`#estado-trecho`), alem do `#ldd-intervalo`.

Roda: python scratch/sonda-024-a-fita-se-mexe.py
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
SENHA = "senha-da-sonda-024"
TOKEN = "token-da-sonda-024"


def _chromium() -> str:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    achados = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(achados[0]) if achados else ""


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


MEDIDA = """() => {
  const r = (sel) => { const e = document.querySelector(sel);
    if (!e) return null; const b = e.getBoundingClientRect();
    return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height)]; };
  return { trilha: r('#ldd-trilha'), campo: r('#ldd-campo'), regua: r('#ldd-regua'),
           intervalo: r('#ldd-intervalo'), estado: r('#estado-trecho'), trecho: r('#hd-trecho'),
           cursorMin: (typeof S !== 'undefined') ? S.cursor : null,
           scrollH: document.documentElement.scrollHeight, innerH: window.innerHeight };
}"""


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-024-"))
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
        pag.click('#ldd-zoom button[data-janela="20"]')
        pag.wait_for_timeout(1200)

        a = pag.evaluate(MEDIDA)
        print("=" * 100)
        print("ANTES de qualquer clique (zoom 20 min)")
        print("-" * 100)
        for k in ("trilha", "campo", "regua", "intervalo", "estado", "trecho"):
            print("  %-11s [left, top, larg, alt] = %s" % (k, a[k]))
        print("  scrollH=%s innerH=%s" % (a["scrollH"], a["innerH"]))

        c = a["campo"]
        x = c[0] + c[2] * 0.5
        y = c[1] + c[3] / 2
        print()
        print("clique no meio do campo: x=%.0f y=%.0f" % (x, y))
        pag.mouse.move(x, y)
        pag.mouse.down()
        pag.mouse.up()

        print()
        print("=" * 100)
        print("DEPOIS do clique — a fita, a cada 250 ms por 8 s")
        print("-" * 100)
        print("  %-5s %-26s %-26s %-22s %-26s %s" % ("t(s)", "trilha[l,t,w,h]", "campo[l,t,w,h]",
                                                    "intervalo", "estado-trecho", "cursor"))
        t0 = time.time()
        while time.time() - t0 < 8:
            m = pag.evaluate(MEDIDA)
            print("  %-5.2f %-26s %-26s %-22s %-26s %s" % (time.time() - t0, m["trilha"], m["campo"],
                                                           m["intervalo"], m["estado"], m["cursorMin"]))
            pag.wait_for_timeout(250)

        f = pag.evaluate(MEDIDA)
        print()
        print("=" * 100)
        print("DELTA (antes -> depois) — o 'tamanho da tela variando'")
        print("-" * 100)
        for k in ("trilha", "campo", "regua"):
            if a[k] and f[k]:
                print("  %-11s top  %4d -> %4d  (%+d)   largura %4d -> %4d  (%+d)   altura %4d -> %4d (%+d)" %
                      (k, a[k][1], f[k][1], f[k][1] - a[k][1], a[k][2], f[k][2], f[k][2] - a[k][2],
                       a[k][3], f[k][3], f[k][3] - a[k][3]))
        print("  scrollH %s -> %s" % (a["scrollH"], f["scrollH"]))
        pag.close()
        nav.close()
    api.terminate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
