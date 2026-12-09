#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PROVA — a TROCA DE CÂMERA AVISA (feature 036).

Dono (09/12/2026, com dois prints da tela de Gravações, verbatim):
  *"quando eu seleciono uma câmera (e é câmera, não camâra), e depois seleciono outra, fica aparecendo ainda
   a primeira na tela sem nenhum aviso, então parece que não funcionou, mas demora um pouco pra outra entrar,
   dessa forma o usuário pensa que não está funcionando, precisa ter algo que mostre o usuário que o comando
   está em execussão. corrija a grafia de 'camâra' para 'câmera'"*.

O defeito (medido no código): o `change` do `#hd-camera` (`app/app.js:3174` na 0.64.0) trocava `S.cameraDoHd`
e redesenhava, mas **não fechava o trecho aberto** — a troca de ABA já fechava (`:3184`). O player
(`desenharTrecho`, `:2160`) desenha a partir de `S.tocando`: o quadro da câmera ANTERIOR ficava na tela, sem
nenhum aviso.

O que ela mede, na tela real (API local + SQLite + Chromium, com DUAS câmeras publicadas e blocos semeados):
  1. a grafia: o rótulo do seletor diz "câmera" (e a palavra "camâra" não existe em `app/`);
  2. com um trecho aberto da câmera A, trocar para B FECHA o trecho — nenhum `<video>` carregado de A sobra
     no palco (na 0.64.0 o trecho continuava aberto, com o quadro de A);
  3. aparece o aviso de trabalho em andamento (`#hd-trecho .hd-trabalhando`, com `role="status"`), nomeando
     a câmera escolhida — e ele SAI sozinho;
  4. a troca não faz requisição nova (`/api/hd/*`) — o catálogo é do cliente.

Roda: python tests/test-a-troca-de-camera-avisa.py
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
SENHA = "senha-da-prova-036"
TOKEN = "token-da-prova-036"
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


# O ESTADO DA TELA: a câmera da vez, o trecho aberto, os vídeos montados e o aviso de trabalho em andamento.
MED = """() => {
  const cx = document.querySelector('#hd-trecho');
  const sel = document.querySelector('#hd-camera');
  const av = cx ? cx.querySelector('.hd-trabalhando') : null;
  return {
    camera: S.cameraDoHd || null,
    seletor: sel ? sel.value : null,
    tocando: (S.tocando || {}).arquivo || null,
    videos: [...document.querySelectorAll('#hd-trecho .video-trecho')]
              .map((v) => v.dataset.arquivo || '').filter(Boolean),
    aviso: av ? { texto: (av.textContent || ''), oculto: !!av.hidden,
                  papel: av.getAttribute('role') || '' } : null,
    rotulo: (document.querySelector('#hd-camera-caixa .rotulo-hd') || {}).textContent || '',
  };
}"""


def main() -> int:
    print("== 0. A GRAFIA (o pedido explícito do dono) ==")
    html = (RAIZ / "app" / "index.html").read_text(encoding="utf-8")
    ok("camâra" not in html, "a palavra 'camâra' nao existe mais no app/index.html")
    ok(">câmera<" in html, "o rotulo do seletor diz 'câmera'")
    culpados = [str(p.relative_to(RAIZ)) for p in (RAIZ / "app").rglob("*")
                if p.is_file() and "camâra" in p.read_text(encoding="utf-8", errors="replace")]
    ok(not culpados, "nenhum arquivo do app/ tem 'camâra'" + ((": " + ", ".join(culpados)) if culpados else ""))

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-036-"))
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
    print("\no molde do bloco: %d bytes (MP4 de 60 s)" % len(dados))
    hoje = time.strftime("%Y-%m-%d")
    meia_noite = time.mktime(time.strptime(hoje, "%Y-%m-%d"))
    agora_min = int((time.time() - meia_noite) // 60)

    def iso(m):
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(meia_noite + m * 60))

    con = sqlite3.connect(str(banco))
    cliente = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()[0]
    emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (cliente,)).fetchone()[0]
    # DUAS câmeras que gravam (é a 032: o hd_cameras tem duas) — cada uma com o SEU catálogo.
    ini_m = max(0, min(1440 - 241, agora_min - 240))
    for cam_id, cam_nome, cam_tipo in (("radar-01", "Radar de oleo", "radar"),
                                       ("usb-01", "USB Video (1)", "usb-video-1")):
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                       VALUES (?,?,?, '',1,1,'','','dshow','',?, '300k')""", (cam_id, emb, cam_nome, cam_tipo))
        blocos = []
        for m in range(ini_m, ini_m + 241):
            nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(meia_noite + m * 60)) + ".mp4"
            (hd / nome).write_bytes(dados)
            blocos.append({"camera_id": cam_id, "arquivo": nome, "inicio": iso(m), "bytes": len(dados),
                           "embarcacao": "bancada"})
        resumo = {"ligada": True, "camera": cam_tipo, "camera_rotulo": cam_nome, "blocos": len(blocos),
                  "bytes": len(dados) * len(blocos)}
        con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                       VALUES (?,?,?,?,?)""",
                    (emb, cam_id, json.dumps(resumo), json.dumps(blocos), time.strftime("%Y-%m-%dT%H:%M:%S")))
    con.commit()
    con.close()
    print("acervo semeado: 2 cameras (radar / USB Video (1)), %d blocos cada" % 241)

    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=_chromium() or None,
                                args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        pag = nav.new_page(viewport={"width": 1366, "height": 768})
        erros: list[str] = []
        pag.on("pageerror", lambda e: erros.append(str(e)))
        pag.on("request", lambda r: pedidos.append(r.url))
        pedidos: list[str] = []
        pag.goto(base + "/app/")
        pag.fill("#email", "cliente@lecsor.test")
        pag.fill("#senha", SENHA)
        pag.click("form#form-entrar button[type=submit]")
        pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
        pag.click('.item[data-tela="gravacoes"]')
        pag.wait_for_timeout(2000)
        # o seletor existe (duas cameras publicadas) e o rotulo e' o certo
        ok(pag.locator("#hd-camera").is_visible(), "o seletor de camera aparece (duas cameras publicadas)")
        e0 = pag.evaluate(MED)
        ok(e0["rotulo"].strip() == "câmera", "o rotulo na tela diz 'câmera' (li: %r)" % e0["rotulo"].strip())

        # ---- 1. ABRE UM TRECHO DA CAMERA A (o radar) ----
        pag.click('#ldd-zoom button[data-janela="20"]')
        pag.wait_for_timeout(1200)
        cx = pag.locator("#ldd-campo").bounding_box()
        y = cx["y"] + cx["height"] / 2
        pag.mouse.click(cx["x"] + cx["width"] * 0.25, y)
        pag.wait_for_timeout(4000)
        con = sqlite3.connect(str(banco))
        for pid, arq in con.execute("SELECT id, arquivo FROM hd_pedidos").fetchall():
            (hd / ("%s-%s" % (pid, pathlib.Path(arq or "t.mp4").name))).write_bytes(dados)
        con.close()
        tocando = None
        for _ in range(140):
            tocando = pag.evaluate("() => (S.tocando || {}).arquivo || null")
            if tocando:
                break
            pag.wait_for_timeout(100)
        abriu = pag.evaluate(MED)
        a_camera = abriu["camera"]
        ok(bool(abriu["tocando"]), "o trecho da camera A abriu (tocando=%s, camera=%s)" % (abriu["tocando"], a_camera))
        ok(a_camera == "radar", "a camera da vez e' o radar (li: %s)" % a_camera)

        # ---- 2. TROCA A CAMERA: O TRECHO FECHA ----
        print("\n== 1. a troca de camera FECHA o trecho (nada da camera anterior fica na tela) ==")
        antes = set(pedidos)
        pag.select_option("#hd-camera", "usb-video-1")
        pag.wait_for_timeout(250)
        pag.wait_for_timeout(150)
        e = pag.evaluate(MED)
        print("     seletor=%s | camera=%s | tocando=%s | videos=%s"
              % (e["seletor"], e["camera"], e["tocando"], e["videos"]))
        ok(e["seletor"] == "usb-video-1" and e["camera"] == "usb-video-1",
           "a camera da vez passou para a USB Video (1)")
        ok(e["tocando"] is None, "o trecho aberto FECHOU na troca (na 0.64.0 continuava aberto: %s)" % abriu["tocando"])
        ok(not e["videos"], "nenhum <video> carregado sobrou no palco (videos=%s)" % e["videos"])

        # ---- 3. O AVISO DE TRABALHO EM ANDAMENTO ----
        print("\n== 2. o comando em execucao AVISA (e o aviso sai sozinho) ==")
        av = e["aviso"]
        print("     aviso=%s" % json.dumps(av, ensure_ascii=False))
        ok(bool(av) and not av["oculto"], "o aviso de trabalho em andamento esta' VISIVEL na troca")
        # O aviso nomeia a camera COMO O SELETOR A MOSTRA (a mesma fonte — nao ha dois nomes na tela).
        rotulo_usb = pag.eval_on_selector("#hd-camera option[value='usb-video-1']", "o => o.textContent")
        ok(bool(av) and (rotulo_usb in (av.get("texto") or "")),
           "o aviso diz QUAL camera foi escolhida (%r) — texto=%r" % (rotulo_usb, (av or {}).get("texto")))
        ok(bool(av) and (av.get("papel") == "status"),
           "o aviso e' um `role=\"status\"` (o leitor de tela anuncia)")
        pag.wait_for_timeout(2000)
        depois = pag.evaluate(MED)
        ok(bool(depois["aviso"]) and depois["aviso"]["oculto"],
           "o aviso SAI SOZINHO quando o conteudo novo ja' esta' na tela")

        # ---- 4. A TROCA NAO VIRA REDE NOVA ----
        print("\n== 3. a troca nao faz requisicao (o catalogo e' do cliente) ==")
        # O batimento de 10 s (baterPonto) corre em paralelo e NAO e' da troca — o que a troca nao pode
        # fazer e' pedir o catalogo.
        novos = [u for u in pedidos if u not in antes and "/api/hd/" in u and "/batimento" not in u]
        ok(not novos, "a troca de camera nao pediu o catalogo nem abriu pedido no servidor"
                      + ((" — " + str(novos[:3])) if novos else ""))

        # ---- 5. VOLTAR PARA A CAMERA A: O TRECHO NAO REABRE SOZINHO ----
        pag.select_option("#hd-camera", "radar")
        pag.wait_for_timeout(300)
        e2 = pag.evaluate(MED)
        ok(e2["tocando"] is None, "voltar para a camera A nao reabre o trecho sozinho")

        print("\n== 4. NADA DISSO DEIXA ERRO DE JAVASCRIPT ==")
        ok(not erros, "a jornada da troca nao deixou erro de javascript" + ((": " + erros[0]) if erros else ""))
        pag.screenshot(path=str(RAIZ / "scratch" / "_t36-troca-avisa.png"))
        pag.close()
        nav.close()
    api.terminate()

    print()
    if falhas:
        print("FALHOU (%d)" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("TUDO VERDE — a troca de camera avisa")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
