#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA — 019 (rodada 0.52.0): A AGULHA E A SELEÇÃO DA FITA.

Palavras do dono (verbatim, 03/12/2026, com o print da fita da 0.51.0):

  *"a seleção de localização da agulha não está precisa, eu clico em uma posição e a agulha fica ao lado, não
    onde eu cliquei, da mesma forma que a seleção do recorte do vídeo, tentei várias vezes, o tamanho da tela
    fica variando quando tento fazer a seleção, o que atrapalha"*

As três causas foram MEDIDAS (sondas 022/023/024) antes desta prova:

  * o CLIQUE arredondava o cursor ao minuto cheio (`Math.round`): no zoom de 5 min o campo tinha 1084 px
    (216 px/min) e o clique no meio levou a agulha 108 px ao lado do dedo;
  * o ARRASTO arredondava as duas bordas da seleção (e o limiar de "moveu" era de 1 MINUTO = 54 px, então um
    arrasto curto não marcava nada);
  * a FITA DESCA 475 px quando o trecho abria (o palco do player era `display:none` sem trecho): o arrasto
    seguinte caía fora da trilha — o "tentei várias vezes".

O que esta prova mede, com a tela REAL (API local + Chromium) e a fita no zoom PADRÃO (20 min) e no de 1 min:

  1. A AGULHA CAI ONDE O CLIENTE CLICA: para x em 10/30/50/70/90 % do campo, a agulha desenhada fica a
     <= 4 px do x clicado (nos dois zooms e em 1366x768 e 1920x1080).
  2. O RECORTE CAI ONDE O DEDO PASSOU: as duas bordas da #ldd-selecao ficam a <= 4 px de x1 e x2.
  3. A FITA NAO ANDA: o `top` da #ldd-trilha e' o MESMO antes e depois de um clique que abre o trecho, e o
     arrasto seguinte (no MESMO y) MARCA a seleção.
  4. O RELOGIO DA AGULHA CONTINUA NO SEGUNDO (hh:mm:ss) e a fita continua sendo a fita (régua na tela).
  5. SEM ERRO DE JS.

    python tests/e2e-a-agulha-e-a-selecao-da-fita.py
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
SENHA = "senha-da-prova-019"
TOKEN = "token-da-prova-019"
TAMANHOS = ((1366, 768), (1920, 1080))
ZOOMS = (20, 5)   # o padrão (20 min) e o mais apertado da fita (5 min: 1 px ≈ 0,3 s)
# FRAÇÕES QUE NÃO CAEM EM MINUTO INTEIRO em nenhum zoom (10% da largura = 2,0 min no zoom de 20 e 0,5 min no
# de 5 — as duas exatas: o defeito do arredondamento ESCAPAVA no zoom de 20). Com estes valores o ponto clicado
# sempre tem fração de minuto, então o `Math.round` antigo erra nos DOIS zooms.
FRAÇOES = (0.13, 0.27, 0.42, 0.58, 0.71, 0.89)
ARRASTOS = ((0.13, 0.38), (0.47, 0.72), (0.08, 0.91))
TOLERANCIA_PX = 4.0
falhas: list[str] = []


def checar(texto: str, cond, detalhe: str = "") -> None:
    print(("OK   " if cond else "FALHA ") + texto + (f" — {detalhe}" if detalhe and not cond else ""))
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


def mp4(destino: pathlib.Path) -> bool:
    import shutil
    ff = ""
    for cand in (RAIZ / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe", RAIZ / "tools" / "ffmpeg" / "ffmpeg.exe"):
        if cand.exists():
            ff = str(cand)
            break
    if not ff:
        achado = shutil.which("ffmpeg")
        if not achado:
            return False
        ff = achado
    r = subprocess.run([ff, "-y", "-f", "lavfi", "-i", "testsrc=size=1280x720:rate=15", "-t", "3",
                        "-pix_fmt", "yuv420p", "-c:v", "libx264", "-an", str(destino / "bloco-y.mp4")],
                       capture_output=True)
    return r.returncode == 0


MEDIDA = """() => {
  const r = (el) => { const e = (typeof el === 'string') ? document.querySelector(el) : el;
    if (!e) return null; const b = e.getBoundingClientRect();
    return { l: b.left, t: b.top, w: b.width, h: b.height, r: b.right, b: b.bottom }; };
  const campo = document.querySelector('#ldd-campo');
  const cur = document.querySelector('#ldd-cursor');
  const sel = document.querySelector('#ldd-selecao');
  return { campo: r(campo), trilha: r('#ldd-trilha'), cursor: r(cur),
           cursorOculto: cur ? cur.classList.contains('oculto') : null,
           sel: (sel && !sel.classList.contains('oculto')) ? r(sel) : null,
           balao: cur ? (cur.querySelector('b') ? cur.querySelector('b').textContent : null) : null,
           regua: r('#ldd-regua'),
           janela: (typeof S !== 'undefined') ? S.janela : null,
           cursorMin: (typeof S !== 'undefined') ? S.cursor : null,
           selecao: (typeof S !== 'undefined' && S.selecao) ? { de: S.selecao.de, ate: S.selecao.ate } : null,
           tocando: (typeof S !== 'undefined') ? S.tocando : null,
           rola: document.documentElement.scrollHeight > window.innerHeight + 1 };
}"""


def x_da_agulha(pag) -> float:
    """O x (px de viewport) em que a agulha foi DESENHADA — o `#ldd-cursor` tem largura 0."""
    return pag.evaluate("() => { const e = document.querySelector('#ldd-cursor');"
                        " const b = e.getBoundingClientRect(); return b.left + b.width / 2; }")


def medir(pag) -> dict:
    return pag.evaluate(MEDIDA)


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-019-"))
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
        print("FALHA a API nao subiu:", (tmp / "api.log").read_text(errors="replace")[-600:])
        api.terminate()
        return 1

    hd = tmp / "gravacoes" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    amostra = tmp / "amostra"
    amostra.mkdir(exist_ok=True)
    dados = b"\x00\x00\x00\x18ftypmp42" + b"radar" * 200000
    if mp4(amostra):
        gerado = sorted(amostra.glob("bloco-*.mp4"), key=lambda p: p.stat().st_size)[-1]
        if gerado.stat().st_size > 0:
            dados = gerado.read_bytes()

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
    print("     semeado: radar-01, 241 blocos de %d bytes em volta de %02d:%02d\n"
          % (len(dados), agora_min // 60, agora_min % 60))

    erros: list[str] = []
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=_chromium() or None,
                                args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        for larg, alt in TAMANHOS:
            pag = nav.new_page(viewport={"width": larg, "height": alt})
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.goto(base + "/app/")
            pag.fill("#email", "cliente@lecsor.test")
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            pag.click('.item[data-tela="gravacoes"]')
            pag.wait_for_timeout(2000)

            for janela in ZOOMS:
                pag.click(f'#ldd-zoom button[data-janela="{janela}"]')
                pag.wait_for_timeout(900)
                tag = f"{larg}x{alt} zoom {janela} min"

                print("=" * 104)
                print("TELA %s" % tag)
                print("-" * 104)

                # ---------------------------------------------------------------- 1. A AGULHA NO CLIQUE
                print("== %s · 1. A AGULHA CAI ONDE O CLIENTE CLICA" % tag)
                pior_agulha = 0.0
                for f in FRAÇOES:
                    c = medir(pag)
                    campo = c["campo"]
                    x = campo["l"] + campo["w"] * f
                    y = campo["t"] + campo["h"] / 2
                    pag.mouse.move(x, y)
                    pag.mouse.down()
                    pag.wait_for_timeout(50)
                    pag.mouse.up()
                    pag.wait_for_timeout(500)
                    xa = x_da_agulha(pag)
                    erro = abs(xa - x)
                    pior_agulha = max(pior_agulha, erro)
                    print("   clique x=%7.1f (%.0f%%) -> agulha x=%7.1f   erro %5.1f px  (%s)"
                          % (x, f * 100, xa, erro, "ok" if erro <= TOLERANCIA_PX else "FORA"))
                checar("%s: a agulha fica a <= %.0f px do clique (pior %.1f px)"
                       % (tag, TOLERANCIA_PX, pior_agulha), pior_agulha <= TOLERANCIA_PX,
                       "pior erro %.1f px" % pior_agulha)

                # ---------------------------------------------------------------- 2. O RECORTE NO ARRASTO
                print("== %s · 2. O RECORTE CAI ONDE O DEDO PASSOU" % tag)
                for (f1, f2) in ARRASTOS:
                    c = medir(pag)
                    campo = c["campo"]
                    x1 = campo["l"] + campo["w"] * f1
                    x2 = campo["l"] + campo["w"] * f2
                    y = campo["t"] + campo["h"] / 2
                    pag.mouse.move(x1, y)
                    pag.mouse.down()
                    for i in range(1, 9):
                        pag.mouse.move(x1 + (x2 - x1) * i / 8, y)
                        pag.wait_for_timeout(35)
                    pag.mouse.move(x2, y)
                    pag.wait_for_timeout(60)
                    pag.mouse.up()
                    pag.wait_for_timeout(600)
                    c1 = medir(pag)
                    sel = c1["sel"]
                    if not sel:
                        checar("%s: o arrasto de %.0f%% a %.0f%% marca a seleção" % (tag, f1 * 100, f2 * 100),
                               False, "S.selecao=%s" % c1["selecao"])
                        continue
                    e1 = abs(sel["l"] - x1)
                    e2 = abs(sel["r"] - x2)
                    print("   arrasto x=%7.1f..%7.1f -> faixa x=%7.1f..%7.1f   erros %5.1f / %5.1f px  (%s)"
                          % (x1, x2, sel["l"], sel["r"], e1, e2, "ok" if max(e1, e2) <= TOLERANCIA_PX else "FORA"))
                    checar("%s: a faixa de %.0f%%..%.0f%% começa e termina a <= %.0f px de x1 e x2"
                           % (tag, f1 * 100, f2 * 100, TOLERANCIA_PX), max(e1, e2) <= TOLERANCIA_PX,
                           "erros %.1f / %.1f px" % (e1, e2))

                # ---------------------------------------------------------------- 3. A FITA NAO ANDA
                print("== %s · 3. A FITA NAO ANDA QUANDO O TRECHO ABRE" % tag)
                c = medir(pag)
                top_antes = c["trilha"]["t"]
                campo = c["campo"]
                x = campo["l"] + campo["w"] * 0.62
                y = campo["t"] + campo["h"] / 2
                pag.mouse.move(x, y)
                pag.mouse.down()
                pag.wait_for_timeout(50)
                pag.mouse.up()
                pag.wait_for_timeout(1800)       # o trecho abre (o player monta acima)
                c2 = medir(pag)
                top_depois = c2["trilha"]["t"]
                print("   top da fita: antes %.1f -> depois %.1f  (delta %+.1f px) · tocando=%s"
                      % (top_antes, top_depois, top_depois - top_antes, bool(c2["tocando"])))
                checar("%s: o top da fita NAO muda quando o trecho abre (delta <= 1 px)" % tag,
                       abs(top_depois - top_antes) <= 1.0,
                       "delta %+.1f px (antes %.1f, depois %.1f)" % (top_depois - top_antes, top_antes, top_depois))
                # e o arrasto seguinte, no MESMO y, ainda marca
                c3 = medir(pag)
                campo3 = c3["campo"]
                y3 = campo3["t"] + campo3["h"] / 2
                xa1 = campo3["l"] + campo3["w"] * 0.35
                xa2 = campo3["l"] + campo3["w"] * 0.50
                pag.mouse.move(xa1, y3)
                pag.mouse.down()
                for i in range(1, 9):
                    pag.mouse.move(xa1 + (xa2 - xa1) * i / 8, y3)
                    pag.wait_for_timeout(35)
                pag.mouse.up()
                pag.wait_for_timeout(600)
                c4 = medir(pag)
                checar("%s: com o trecho aberto, o arrasto seguinte MARCA a seleção" % tag,
                       bool(c4["sel"]), "S.selecao=%s" % c4["selecao"])

                # ---------------------------------------------------------------- 4. O RELOGIO E A FITA
                print("== %s · 4. O RELOGIO DA AGULHA E A FITA" % tag)
                checar("%s: o balao da agulha mostra hh:mm:ss" % tag,
                       bool(c4["balao"]) and len(str(c4["balao"]).split(":")) == 3, "balao=%r" % c4["balao"])
                checar("%s: a regua da fita continua na tela" % tag, bool(c4["regua"]), "regua=%s" % c4["regua"])
                checar("%s: a tela nao rola" % tag, not c4["rola"], "rola=%s" % c4["rola"])
                print()

            print("== %s · 5. SEM ERRO DE JS" % ("%dx%d" % (larg, alt)))
            checar("%s: nenhum erro de JS" % ("%dx%d" % (larg, alt)), not erros, "erros=%s" % erros[:3])
            pag.close()
        nav.close()
    api.terminate()

    print("\n" + ("TUDO VERDE" if not falhas else "FALHARAM (%d): " % len(falhas) + " | ".join(falhas[:10])))
    return 0 if not falhas else 1


if __name__ == "__main__":
    raise SystemExit(main())
