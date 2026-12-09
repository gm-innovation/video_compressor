#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PROVA — o trecho do dia escolhido abre (039).

Dono (09/12/2026, verbatim): *"selecionei o dia 08/12 (ontem), selecionei o horário, mas não carrega"* e
*"eu só preciso que quando eu seleciono um ponto da fita pra ver, que seja carregado e comece a transmitir
na tela, como deveria ser"*.

O defeito medido (sonda na VPS do dono, 09/12/2026): o clique do dono em 20:38 de 08/12 CRIOU o pedido
(`bloco-20261208-203900.mp4`) e o bordo ENVIOU (3,7 MB, `enviado`), mas a tela nunca trocou — porque o
clique na fita só trocava o trecho quando o bloco apontado já tinha bytes em terra, e a troca de dia não
fechava o trecho aberto (o título continuou em "09/12/2026 09:59:01").

Aquecimento (2 dias: ONTEM com 60 blocos de 60 s, HOJE com 61; só o bloco de HOJE tem bytes em terra):
  A) abrir um trecho e TROCAR O DIA fecha o trecho (o player não fica com o quadro de outro dia).
  B) O CLIQUE NA FITA (o caso do dono): com um trecho aberto, clicar num bloco de ONTEM que ainda NÃO tem
     bytes em terra APONTA o trecho para ele — o título passa a ser o do bloco clicado.
  C) quando os bytes CHEGAM (o bordo manda), o vídeo abre e toca o bloco clicado.
  D) o "hoje" fecha o trecho e volta o dia (a mesma regra do seletor de câmera/abas).
  E) a jornada não deixa erro de JavaScript.

Roda: python tests/test-o-trecho-do-dia-escolhido-nao-abre.py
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
SENHA = "senha-da-prova-039"
TOKEN = "token-da-prova-039"
falhas: list[str] = []


def ok(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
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
  const v = PLAYER ? PLAYER.vids[PLAYER.ativo] : null;
  const h = document.querySelector('#hd-trecho-h');
  const est = document.querySelector('.estado-trecho');
  return {
    tocando: (S.tocando || {}).arquivo || null,
    dia: (document.querySelector('#hd-de-data') || {}).value || null,
    titulo: h ? h.textContent : null,
    estado: est ? est.textContent : null,
    noVideo: v ? (v.dataset.arquivo || null) : null,
    t: v && isFinite(v.currentTime) ? v.currentTime : null,
    caixaOculta: (PLAYER && PLAYER.caixa) ? PLAYER.caixa.classList.contains('oculto') : null,
  };
}"""


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-039-"))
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
                    "-i", "color=c=black:s=320x240:r=5:d=60", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(molde)],
                   check=True, timeout=180)
    dados = molde.read_bytes()

    hoje = time.strftime("%Y-%m-%d")
    meia_noite = time.mktime(time.strptime(hoje, "%Y-%m-%d"))
    ontem = time.strftime("%Y-%m-%d", time.localtime(meia_noite - 86400))
    agora_min = int((time.time() - meia_noite) // 60)

    def iso(dia_meia_noite, m):
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(dia_meia_noite + m * 60))

    con = sqlite3.connect(str(banco))
    cliente = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()[0]
    emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (cliente,)).fetchone()[0]

    blocos = []
    # ONTEM: 60 blocos, das 20:00 as 20:59 (o alvo da prova e' 20:39) — NENHUM com bytes em terra.
    meia_ontem = meia_noite - 86400
    for m in range(20 * 60, 20 * 60 + 60):
        nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(meia_ontem + m * 60)) + ".mp4"
        blocos.append({"camera_id": "radar-01", "arquivo": nome, "inicio": iso(meia_ontem, m),
                       "bytes": len(dados), "embarcacao": "bancada"})
    print("ONTEM: 60 blocos 20:00..20:59 | alvo: 20:39")
    # HOJE: os ultimos 61 minutos (o trecho que ja' esta' aberto na tela quando o dono clica em ontem).
    ini_m = max(0, min(1440 - 61, agora_min - 60))
    hoje_nomes = []
    for m in range(ini_m, ini_m + 61):
        nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(meia_noite + m * 60)) + ".mp4"
        (hd / nome).write_bytes(dados)
        hoje_nomes.append(nome)
        blocos.append({"camera_id": "radar-01", "arquivo": nome, "inicio": iso(meia_noite, m),
                       "bytes": len(dados), "embarcacao": "bancada"})
    alvo_ontem = time.strftime("bloco-%Y%m%d-203900.mp4", time.localtime(meia_ontem))
    alvo_titulo = time.strftime("%d/%m/%Y 20:39:00", time.localtime(meia_ontem))

    con.execute("""INSERT OR REPLACE INTO cameras
                   (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                   VALUES (?,?,?, '',1,1,'','','dshow','',?,'300k')""",
                ("radar-01", emb, "Radar de oleo", "radar"))
    resumo = {"ligada": True, "camera": "radar", "camera_rotulo": "Radar de oleo", "blocos": len(blocos),
              "bytes": len(dados) * len(blocos)}
    con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                   VALUES (?,?,?,?,?)""",
                (emb, "radar-01", json.dumps(resumo), json.dumps(blocos), time.strftime("%Y-%m-%dT%H:%M:%S")))
    con.commit()
    con.close()
    print("acervo: 1 camera, 2 dias (%s e %s) | alvo da prova: %s" % (ontem, hoje, alvo_ontem))

    hoje_ultimo = hoje_nomes[-1]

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

        def servir():
            """O lado TERRA recebe os bytes do bloco pedido (o arquivo que o bordo mandou)."""
            con2 = sqlite3.connect(str(banco))
            for pid, arq in con2.execute("SELECT id, arquivo FROM hd_pedidos").fetchall():
                (hd / ("%s-%s" % (pid, pathlib.Path(arq or "t.mp4").name))).write_bytes(dados)
            con2.close()

        def esperar_video(arquivo, t_min=0.05, voltas=160):
            for _ in range(voltas):
                e = pag.evaluate(MED)
                if e["noVideo"] == arquivo and e["t"] is not None and e["t"] > t_min:
                    return e
                servir()
                pag.wait_for_timeout(250)
            return pag.evaluate(MED)

        # ---- monta a tela como o dono: com um trecho ABERTO (o de hoje, com bytes) ----
        pag.evaluate("(a) => tocarTrecho('radar-01', a)", hoje_ultimo)
        aberto = esperar_video(hoje_ultimo)
        print("\n     aberto em hoje: tocando=%s | no <video>=%s | t=%.2f"
              % (aberto["tocando"], aberto["noVideo"], aberto["t"] or -1))
        ok(aberto["tocando"] == hoje_ultimo, "o trecho de hoje abriu (li: %s)" % aberto["tocando"])

        print("\n== A. TROCAR O DIA FECHA O TRECHO (o player nao fica com o quadro de outro dia) ==")
        pag.evaluate("(d) => { const c = document.querySelector('#hd-de-data'); c.value = d;"
                     " c.dispatchEvent(new Event('change', {bubbles: true})); }", ontem)
        pag.wait_for_timeout(1500)
        a = pag.evaluate(MED)
        print("     dia=%s | tocando=%s | titulo=%s" % (a["dia"], a["tocando"], a["titulo"]))
        ok(a["dia"] == ontem, "o dia da fita virou ontem (li: %s)" % a["dia"])
        ok(a["tocando"] is None, "e o trecho aberto FECHOU (li: %s)" % a["tocando"])

        print("\n== B. O CLIQUE NA FITA APONTA O TRECHO (o defeito do dono) ==")
        pag.click('[data-janela="1440"]')          # a fita do dia inteiro (o bloco alvo fica visivel)
        pag.wait_for_timeout(800)
        pos = pag.evaluate("""(m) => {
          const campo = document.querySelector('#ldd-campo');
          const r = campo.getBoundingClientRect();
          const ini = Number(S.fitaIni) || 0, janela = Number(S.fitaJanela) || 1440;
          return { x: r.left + ((m - ini) / janela) * r.width, y: r.top + r.height * 0.5 };
        }""", 20 * 60 + 39.4)
        print("     clique da prova: bloco das 20:39 (o caso do dono)")
        pag.mouse.move(pos["x"], pos["y"])
        pag.mouse.down()
        pag.mouse.up()
        pag.wait_for_timeout(2000)
        b = pag.evaluate(MED)
        print("     depois do clique: tocando=%s | titulo=%s" % (b["tocando"], b["titulo"]))
        print("     estado do player: %s" % (b["estado"] or "")[:110])
        ok(b["tocando"] == alvo_ontem, "o clique APONTOU o trecho para o bloco de ontem 20:39 (li: %s)" % b["tocando"])
        ok(bool(b["titulo"]) and alvo_titulo in (b["titulo"] or ""),
           "e o titulo passou a ser o do bloco clicado (li: %s)" % b["titulo"])

        print("\n== C. QUANDO OS BYTES CHEGAM, O VIDEO ABRE E TOCA ==")
        c = esperar_video(alvo_ontem)
        print("     bloco=%s | no <video>=%s | t=%.2f" % (c["tocando"], c["noVideo"], c["t"] or -1))
        ok(c["noVideo"] == alvo_ontem, "o <video> carregou o bloco de ontem (li: %s)" % c["noVideo"])
        ok(c["t"] is not None and c["t"] > 0, "e esta' tocando (t=%.2f)" % (c["t"] or -1))

        print("\n== D. O HOJE FECHA O TRECHO E VOLTA O DIA ==")
        pag.click("#hd-hoje")
        pag.wait_for_timeout(1500)
        d = pag.evaluate(MED)
        print("     dia=%s | tocando=%s" % (d["dia"], d["tocando"]))
        ok(d["tocando"] is None, "o hoje FECHOU o trecho (li: %s)" % d["tocando"])
        ok(d["dia"] == hoje, "e a fita voltou para hoje (li: %s)" % d["dia"])

        print("\n== E. NADA DISSO DEIXA ERRO DE JAVASCRIPT ==")
        ok(not erros, "a jornada nao deixou erro de javascript" + ((": " + erros[0]) if erros else ""))
        pag.screenshot(path=str(RAIZ / "scratch" / "_t39-trecho-do-dia.png"))
        pag.close()
        nav.close()
    api.terminate()

    print()
    if falhas:
        print("FALHOU (%d)" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("TUDO VERDE — o trecho do dia escolhido abre e toca")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
