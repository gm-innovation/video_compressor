#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PROVA — o "−10 s" atravessa a borda do bloco (038).

Dono (09/12/2026, verbatim): *"o botão '-10s' não está funcionando corretamente, o máximo que ele retorna é
até o final do bloco atual"*.

O `<video>` carrega UM bloco (~60 s): o `currentTime` vive de 0 ao fim DELE, e o `pulo()` de antes prendia o
recuo no `Math.max(0, …)` — o `−10 s` com 3 s tocados devolvia 0 (o INÍCIO do bloco) e nunca o bloco de
baixo. O `+10 s` já atravessava (o `ended` do bloco emenda no seguinte, `aoTerminarSlot`); o recuo não tinha
espelho. Agora, com o recuo que passa do início, o player vai para o bloco ANTERIOR e cai a `d − 7`
(d = a duração do bloco de agora) — a mesma câmera, sem vazar do trecho (o primeiro bloco não tem "antes").

Aquecimento (2 blocos, 60 s cada; o de CIMA já é o pedido):
  A) o `−10 s` com o vídeo a 3 s ABRE o bloco anterior e cai perto do FIM dele (d − 7).
  B) o `+10 s` no bloco de baixo (o mesmo caminho) NÃO muda de bloco: continua dentro dele.
  C) no PRIMEIRO bloco, o `−10 s` para na borda (0) e NÃO inventa bloco anterior.
  D) a jornada não deixa erro de JavaScript.

Roda: python tests/test-o-dez-segundos-atravessa-o-bloco.py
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
SENHA = "senha-da-prova-038"
TOKEN = "token-da-prova-038"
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
  return {
    tocando: (S.tocando || {}).arquivo || null,
    noVideo: v ? (v.dataset.arquivo || null) : null,
    t: v && isFinite(v.currentTime) ? v.currentTime : null,
    d: v && isFinite(v.duration) && v.duration > 0 ? v.duration : null,
    doUsuario: !!S.agulhaDoUsuario,
    altura: typeof PLAYER !== 'undefined' && PLAYER ? 1 : 0,
  };
}"""


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-038-"))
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
    agora_min = int((time.time() - meia_noite) // 60)

    def iso(m):
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(meia_noite + m * 60))

    con = sqlite3.connect(str(banco))
    cliente = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()[0]
    emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (cliente,)).fetchone()[0]
    ini_m = max(0, min(1440 - 61, agora_min - 60))
    nomes = []
    blocos = []
    for m in range(ini_m, ini_m + 61):
        nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(meia_noite + m * 60)) + ".mp4"
        (hd / nome).write_bytes(dados)
        nomes.append(nome)
        blocos.append({"camera_id": "radar-01", "arquivo": nome, "inicio": iso(m), "bytes": len(dados),
                       "embarcacao": "bancada"})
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
    print("acervo: 1 camera, 61 blocos de 60 s (cada <video> carrega UM bloco)")

    alto = nomes[-3]      # um bloco do MEIO (tem anterior e seguinte)
    alvo = nomes[-4]      # o ANTERIOR dele
    print("bloco da prova: %s | o anterior: %s" % (alto, alvo))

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

        def esperar(arquivo, t_min=0.05, voltas=200):
            """Espera o <video> mostrar o BLOCO pedido E chegar ao ponto (o pedido pode nascer agora)."""
            for _ in range(voltas):
                e = pag.evaluate(MED)
                if e["noVideo"] == arquivo and e["t"] is not None and e["t"] > t_min:
                    return e
                servir()
                pag.wait_for_timeout(250)
            return pag.evaluate(MED)

        # abre o trecho NO BLOCO DO MEIO (o caminho do clique na fita), como o cliente faz.
        pag.evaluate("(a) => tocarTrecho('radar-01', a)", alto)
        est = esperar(alto)
        print("     aberto: tocando=%s | no <video>=%s | t=%.2f | d=%s" % (est["tocando"], est["noVideo"], est["t"] or -1, est["d"]))
        ok(est["tocando"] == alto, "o trecho abriu no bloco do meio (li: %s)" % est["tocando"])
        ok(bool(est["d"]) and est["d"] > 30, "o <video> tem a DURACAO de um bloco (d=%.1f s)" % (est["d"] or -1))

        print("\n== A. O -10 s ATRAVESSA A BORDA (o defeito do dono) ==")
        pag.evaluate("() => { const v = PLAYER.vids[PLAYER.ativo]; v.pause(); v.currentTime = 3; }")
        pag.wait_for_timeout(700)
        antes = pag.evaluate(MED)
        print("     antes do -10 s: bloco=%s | t=%.2f" % (antes["tocando"], antes["t"] or -1))
        pag.click('[data-papel="volta10"]')
        pag.wait_for_timeout(1200)
        setou = pag.evaluate(MED)
        print("     logo apos:      bloco=%s" % setou["tocando"])
        ok(setou["tocando"] == alvo, "o -10 s ABRIU o bloco ANTERIOR (li: %s)" % setou["tocando"])
        depois = esperar(alvo, t_min=20)     # o ponto buscado (~53 s) é o que se espera aqui
        print("     montado:        bloco=%s | no <video>=%s | t=%.2f | d=%s"
              % (depois["tocando"], depois["noVideo"], depois["t"] or -1, depois["d"]))
        ok(depois["noVideo"] == alvo, "o <video> carregou o bloco anterior (li: %s)" % depois["noVideo"])
        # com 3 s tocados, o -10 s cai a 7 s do FIM do bloco de cima (d - 7)
        d_agora = depois["d"] or 60.0
        ok(depois["t"] is not None and abs(depois["t"] - (d_agora - 7)) <= 3.5,
           "e caiu a 7 s do fim do bloco de cima (t=%.2f, esperado ~%.1f)" % (depois["t"] or -1, d_agora - 7))

        print("\n== B. O +10 s continua DENTRO do bloco (nao regride) ==")
        pag.evaluate("() => { const v = PLAYER.vids[PLAYER.ativo]; v.pause(); v.currentTime = 5; }")
        pag.wait_for_timeout(500)
        b_antes = pag.evaluate(MED)
        pag.click('[data-papel="avanca10"]')
        pag.wait_for_timeout(1500)
        b_depois = pag.evaluate(MED)
        print("     antes: bloco=%s t=%.2f | depois: bloco=%s t=%.2f"
              % (b_antes["tocando"], b_antes["t"] or -1, b_depois["tocando"], b_depois["t"] or -1))
        ok(b_depois["tocando"] == b_antes["tocando"], "o +10 s no meio do bloco NAO troca de bloco")
        ok(b_depois["t"] is not None and b_depois["t"] > (b_antes["t"] or 0) + 5,
           "e avancou ~10 s dentro do bloco (%.2f -> %.2f)" % (b_antes["t"] or -1, b_depois["t"] or -1))

        print("\n== C. NO PRIMEIRO BLOCO o -10 s PARA NA BORDA ==")
        pag.evaluate("(a) => tocarTrecho('radar-01', a)", nomes[0])
        primeiro = esperar(nomes[0])
        print("     no primeiro bloco: tocando=%s | no <video>=%s" % (primeiro["tocando"], primeiro["noVideo"]))
        ok(primeiro["noVideo"] == nomes[0], "o primeiro bloco do dia montou (li: %s)" % primeiro["noVideo"])
        pag.evaluate("() => { const v = PLAYER.vids[PLAYER.ativo]; v.pause(); v.currentTime = 3; }")
        pag.wait_for_timeout(600)
        pag.click('[data-papel="volta10"]')
        pag.wait_for_timeout(2000)
        c_depois = pag.evaluate(MED)
        print("     no primeiro bloco: tocando=%s | t=%.2f" % (c_depois["tocando"], c_depois["t"] or -1))
        ok(c_depois["tocando"] == nomes[0], "nao inventou um bloco ANTERIOR ao primeiro do dia (li: %s)" % c_depois["tocando"])
        ok(c_depois["t"] is not None and c_depois["t"] < 2, "o -10 s parou na BORDA (t=%.2f)" % (c_depois["t"] or -1))

        print("\n== D. NADA DISSO DEIXA ERRO DE JAVASCRIPT ==")
        ok(not erros, "a jornada nao deixou erro de javascript" + ((": " + erros[0]) if erros else ""))
        pag.screenshot(path=str(RAIZ / "scratch" / "_t38-dez-segundos.png"))
        pag.close()
        nav.close()
    api.terminate()

    print()
    if falhas:
        print("FALHOU (%d)" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("TUDO VERDE — o -10 s atravessa a borda do bloco")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
