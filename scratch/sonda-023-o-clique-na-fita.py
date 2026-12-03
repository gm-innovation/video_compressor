#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SONDA 023 — POR QUE o clique na fita nao chega: quem ouve o pointerdown da trilha? (medicao)

A sonda 022 mediu, na tela real, o seguinte (zoom 5 min, campo 1084 px):
  * clico em x = 357 / 574 / 791 / 1007 / 1224 e `S.cursor` fica **726 (= `S.fitaIni`) em TODOS** —
    a agulha fica no x = 250 (left 0%), ou seja, no inicio da janela, nao onde cliquei;
  * arrasto de x1 a x2 e `S.selecao` fica **null** e o #ldd-selecao nem aparece;
  * `S.janelaIni` NAO congela (fica null) — e o `pointerdown` da trilha (l.1440) e' quem congela.

Ou seja: o clique nao esta' aplicando. Esta sonda responde POR QUE: registra cada evento de ponteiro que
chega ao documento (tipo, clientX, alvo, se cai dentro da trilha), se a trilha foi LIGADA
(`dataset.ligada`), e o estado de `S` antes/depois de cada gesto. Tambem prova se o no' da trilha e' o
MESMO do inicio ao fim (se o app o troca, os ouvintes vao embora com ele).

Roda: python scratch/sonda-023-o-clique-na-fita.py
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
SENHA = "senha-da-sonda-023"
TOKEN = "token-da-sonda-023"

ESPIAO = """() => {
  window.__log = [];
  window.__alvo = document.querySelector('#ldd-trilha');
  const describe = (e) => {
    const t = e.target;
    return { tipo: e.type, x: (e.clientX === undefined ? null : Math.round(e.clientX)),
             y: (e.clientY === undefined ? null : Math.round(e.clientY)),
             alvo: t ? (t.id || t.className || t.tagName) : null,
             naTrilha: !!(window.__alvo && t && window.__alvo.contains(t)),
             pid: e.pointerId, ptipo: e.pointerType, botoes: e.buttons };
  };
  ['pointerdown','pointermove','pointerup','pointercancel','mousedown','mouseup','click'].forEach((tp) => {
    document.addEventListener(tp, (e) => { window.__log.push(describe(e)); }, true);
  });
  window.__estado = () => ({
    cursor: (typeof S !== 'undefined') ? S.cursor : 'sem S',
    janelaIni: (typeof S !== 'undefined') ? S.janelaIni : 'sem S',
    fitaIni: (typeof S !== 'undefined') ? S.fitaIni : 'sem S',
    janela: (typeof S !== 'undefined') ? S.janela : 'sem S',
    arrastando: (typeof S !== 'undefined') ? !!S.arrastando : 'sem S',
    selecao: (typeof S !== 'undefined' && S.selecao) ? { de: S.selecao.de, ate: S.selecao.ate } : null,
    ligada: document.querySelector('#ldd-trilha') ? document.querySelector('#ldd-trilha').dataset.ligada : null,
    mesmoNo: document.querySelector('#ldd-trilha') === window.__alvo,
  });
  return true;
}"""


def _chromium() -> str:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    achados = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(achados[0]) if achados else ""


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-023-"))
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
        pag.click('#ldd-zoom button[data-janela="5"]')
        pag.wait_for_timeout(1200)

        print("estado inicial:", json.dumps(pag.evaluate("() => ({ ligada: document.querySelector('#ldd-trilha').dataset.ligada, "
                                                         "cursor: S.cursor, janela: S.janela, fitaIni: S.fitaIni })"),
                                            ensure_ascii=False))

        pag.evaluate(ESPIAO)
        c = pag.evaluate("() => { const b = document.querySelector('#ldd-campo').getBoundingClientRect();"
                         " return { l: b.left, t: b.top, w: b.width, h: b.height }; }")
        print("campo:", json.dumps(c))
        y = c["t"] + c["h"] / 2

        # GESTO 1: clique simples no meio do campo
        antes = pag.evaluate("() => window.__estado()")
        x = c["l"] + c["w"] * 0.5
        pag.mouse.move(x, y)
        pag.mouse.down()
        pag.wait_for_timeout(80)
        meio = pag.evaluate("() => window.__estado()")
        pag.mouse.up()
        pag.wait_for_timeout(600)
        depois = pag.evaluate("() => window.__estado()")
        print()
        print("=" * 100)
        print("GESTO 1 — clique simples em x=%.1f (meio do campo)" % x)
        print("-" * 100)
        print("  antes  :", json.dumps(antes))
        print("  no down:", json.dumps(meio))
        print("  depois :", json.dumps(depois))

        log = pag.evaluate("() => window.__log.slice()")
        print("  eventos que chegaram ao documento (%d):" % len(log))
        for e in log:
            print("     ", json.dumps(e, ensure_ascii=False))

        # GESTO 2: arrasto
        pag.evaluate("() => { window.__log = []; }")
        x1 = c["l"] + c["w"] * 0.2
        x2 = c["l"] + c["w"] * 0.45
        pag.mouse.move(x1, y)
        pag.mouse.down()
        for i in range(1, 9):
            pag.mouse.move(x1 + (x2 - x1) * i / 8, y)
            pag.wait_for_timeout(35)
        pag.mouse.up()
        pag.wait_for_timeout(600)
        depois2 = pag.evaluate("() => window.__estado()")
        print()
        print("=" * 100)
        print("GESTO 2 — arrasto de x=%.1f a x=%.1f" % (x1, x2))
        print("-" * 100)
        print("  depois :", json.dumps(depois2))
        log2 = pag.evaluate("() => window.__log.slice()")
        print("  eventos (%d) — so' os pointer*:" % len(log2))
        for e in log2:
            if str(e["tipo"]).startswith("pointer") or e["tipo"] in ("mousedown", "mouseup"):
                print("     ", json.dumps(e, ensure_ascii=False))

        # GESTO 3: medir a largura do campo durante o arrasto (o "tamanho da tela variando")
        pag.evaluate("""() => {
          window.__larg = [];
          window.__medir = setInterval(() => {
            const b = document.querySelector('#ldd-campo').getBoundingClientRect();
            window.__larg.push([Math.round(b.left), Math.round(b.width), document.documentElement.clientWidth]);
          }, 25);
        }""")
        x1 = c["l"] + c["w"] * 0.3
        x2 = c["l"] + c["w"] * 0.6
        pag.mouse.move(x1, y)
        pag.mouse.down()
        for i in range(1, 12):
            pag.mouse.move(x1 + (x2 - x1) * i / 11, y)
            pag.wait_for_timeout(40)
        pag.mouse.up()
        pag.wait_for_timeout(400)
        pag.evaluate("() => clearInterval(window.__medir)")
        larguras = pag.evaluate("() => window.__larg.slice()")
        unicas = sorted({tuple(v) for v in larguras})
        print()
        print("=" * 100)
        print("GESTO 3 — a largura do campo DURANTE o arrasto (%d amostras, %d variacoes)" %
              (len(larguras), len(unicas)))
        print("-" * 100)
        for u in unicas:
            print("     left=%s width=%s docCliW=%s" % u)

        print()
        print("estado final:", json.dumps(pag.evaluate("() => window.__estado()"), ensure_ascii=False))
        pag.close()
        nav.close()
    api.terminate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
