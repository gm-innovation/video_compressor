#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PROVA + MEDIÇÃO — o NOME da câmera no seletor (037) e a AGULHA da fita (medida, não suposta).

Dois pedidos do dono (09/12/2026), depois de a 036 fechar o resto:

  (A) O NOME DA CÂMERA NO SELETOR. No print dele o seletor dizia
      `cam-device-pnp-usb-vid-534d-pid-2109-mi-00-6-37f` — o id do DISPOSITIVO. O bordo JÁ publica o rótulo
      no catálogo (`resumo.camera_rotulo`) e o app JÁ o usa nas listas (`rotuloDe`); o SELETOR é que caía no
      mapa de TIPOS (`NOMES_DE_TIPO`) — e, quando o bordo publica o id do dispositivo como tipo, o cliente
      lia o id. Mede: o texto da opção do seletor é o rótulo do catálogo.

  (B) A AGULHA DA FITA ("instável", e o próprio dono disse: "não é possível conseguir medir"). Aqui ela é
      MEDIDA na tela real, em dois regimes:
        B1. AGULHA DO USUÁRIO — clique num bloco que o <video> NÃO tem (sem bytes): a agulha fica no ponto do
            clique e o filme NÃO a puxa de volta (feature 021). Mede o DESVIO em 4 s de amostras.
        B2. AGULHA DO FILME — com o bloco na tela e tocando, a agulha ACOMPANHA o vídeo (o desenho).
      Sem a feature 021 o desvio do B1 era de um QUADRO (voltava ao bloco do vídeo) — é o que o dono viu
      como "instável". Este teste imprime a MEDIDA (desvio máximo em segundos de fita) e o veredito.

Roda: python tests/test-o-nome-da-camera-e-a-agulha.py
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
SENHA = "senha-da-prova-037"
TOKEN = "token-da-prova-037"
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
  const c = document.querySelector('#ldd-campo');
  const cur = document.querySelector('#ldd-cursor');
  return {
    cursor: S.cursor,
    esquerda: cur ? cur.style.left : null,
    visivel: !!(cur && cur.offsetParent !== null),
    tocando: (S.tocando || {}).arquivo || null,
    doUsuario: !!S.agulhaDoUsuario,
    tela: S.tela, ativo: PLAYER.ativo,
    blocos: (S.blocosDoDia || []).length,
    naLista: !!(S.blocosDoDia || []).find((b) => b.arquivo === (S.tocando || {}).arquivo),
    pausado: !!(PLAYER.vids[PLAYER.ativo] && PLAYER.vids[PLAYER.ativo].paused),
    rAF: typeof AGULHA_RAF !== 'undefined' ? AGULHA_RAF : 'n/d',
    fitaIni: Number(S.fitaIni), fitaJanela: Number(S.fitaJanela),
    rolagem: c ? c.scrollLeft : null,
  };
}"""


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-037-"))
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
    hoje = time.strftime("%Y-%m-%d")
    meia_noite = time.mktime(time.strptime(hoje, "%Y-%m-%d"))
    agora_min = int((time.time() - meia_noite) // 60)

    def iso(m):
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(meia_noite + m * 60))

    con = sqlite3.connect(str(banco))
    cliente = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()[0]
    emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (cliente,)).fetchone()[0]
    ini_m = max(0, min(1440 - 241, agora_min - 240))
    for cam_id, cam_tipo, cam_nome in (("radar-01", "radar", "Radar de oleo"),
                                       ("usb-01", "usb-video-1", "USB Video (1)")):
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                       VALUES (?,?,?, '',1,1,'','','dshow','',?,'300k')""", (cam_id, emb, cam_nome, cam_tipo))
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
    print("acervo: 2 cameras (radar / USB Video (1)), 241 blocos cada; camera_rotulo no catalogo")

    medido: dict = {}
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

        print("\n== A. O NOME DA CAMERA NO SELETOR ==")
        opcoes = pag.eval_on_selector_all("#hd-camera option", "os => os.map(o => ({v: o.value, t: o.textContent}))")
        print("     opcoes: %s" % json.dumps(opcoes, ensure_ascii=False))
        nomes = {o["v"]: o["t"] for o in opcoes}
        ok(nomes.get("usb-video-1") == "USB Video (1)",
           "a opcao da camera mostra o ROTULO do catalogo (li: %r)" % nomes.get("usb-video-1"))
        ok(nomes.get("radar") == "Radar de oleo", "e o mesmo para o radar (li: %r)" % nomes.get("radar"))
        ok(not any("cam-device" in (o["t"] or "") for o in opcoes), "nenhuma opcao mostra o id do dispositivo")
        ok(all(o["v"] in ("radar", "usb-video-1") for o in opcoes), "o VALOR da opcao continua o TIPO (o filtro nao muda)")

        print("\n== B. A AGULHA DA FITA (MEDIDA) ==")
        pag.click('#ldd-zoom button[data-janela="20"]')
        pag.wait_for_timeout(1500)
        cx = pag.locator("#ldd-campo").bounding_box()
        assert cx is not None, "a fita (#ldd-campo) nao foi encontrada"
        y = cx["y"] + cx["height"] / 2

        def x_de(frac):
            return cx["x"] + cx["width"] * frac

        # B1: abre o trecho num bloco A (a esquerda) e o deixa TOCAR.
        pag.mouse.click(x_de(0.20), y)
        pag.wait_for_timeout(4000)
        con = sqlite3.connect(str(banco))
        for pid, arq in con.execute("SELECT id, arquivo FROM hd_pedidos").fetchall():
            (hd / ("%s-%s" % (pid, pathlib.Path(arq or "t.mp4").name))).write_bytes(dados)
        con.close()
        for _ in range(90):
            if pag.evaluate("() => (S.tocando || {}).arquivo || null"):
                break
            pag.wait_for_timeout(150)
        pag.wait_for_timeout(2500)
        rodando = pag.evaluate(MED)
        print("     tocando=%s | cursor=%.3f | doUsuario=%s" % (rodando["tocando"], rodando["cursor"] or -1, rodando["doUsuario"]))
        ok(bool(rodando["tocando"]), "o trecho abriu e o filme esta' no bloco A")
        ok(rodando["visivel"], "a agulha esta' VISIVEL na fita")

        # B1: clica LONGE (bloco B, sem bytes) — a agulha e' do usuario e NAO pode voltar ao bloco do video.
        x_b = x_de(0.80)
        pag.mouse.click(x_b, y)
        pag.wait_for_timeout(600)
        posse = pag.evaluate(MED)
        ok(posse["doUsuario"], "B1 — o clique na fita POE A AGULHA NA MAO do usuario (S.agulhaDoUsuario=true)")
        ok(posse["cursor"] is not None and abs(posse["cursor"] - (rodando["cursor"] or 0)) > 2,
           "B1 — a agulha saiu do bloco do video e foi para o ponto do clique (%.1f -> %.1f min)"
           % (rodando["cursor"] or -1, posse["cursor"] or -1))
        amostras = []
        for _ in range(20):
            e = pag.evaluate(MED)
            amostras.append(e["cursor"])
            pag.wait_for_timeout(200)
        limpas = [a for a in amostras if a is not None]
        assert limpas, "a agulha nao devolveu nenhuma posicao (S.cursor nulo em todas as amostras)"
        # `S.cursor` e' em MINUTOS de fita: o desvio vira SEGUNDOS (x60) para a medida ler como o dono le'.
        primeiro = limpas[0]
        desvio_max_s = max(abs(a - primeiro) for a in limpas) * 60
        curso_s = (max(limpas) - min(limpas)) * 60
        medido["B1_desvio_max_s"] = round(desvio_max_s, 3)
        medido["B1_curso_s"] = round(curso_s, 3)
        print("     B1 (agulha do usuario, 20 amostras em 4 s): desvio maximo %.3f s de fita | curso %.3f s"
              % (desvio_max_s, curso_s))
        ok(desvio_max_s <= 0.5,
           "B1 — com a agulha na MAO, ela NAO volta para o bloco do video (desvio max %.3f s)" % desvio_max_s)

        # B2: deixa o video mandar — a agulha acompanha o filme (o desenho). So' se MEDE se o <video>
        # realmente tocou: se o navegador nao toca, a agulha do filme fica NAO MEDIDA (regra dura do repo:
        # sem medida, "NAO MEDIDA" — nunca "OK").
        pag.evaluate("""() => { S.agulhaDoUsuario = false;
                                 const v = PLAYER.vids[PLAYER.ativo];
                                 if (v) { v.muted = true; v.play().catch(() => {}); } }""")
        b2, t2 = [], []
        for i in range(16):
            t2.append(pag.evaluate("() => { const v = PLAYER.vids[PLAYER.ativo]; return v ? v.currentTime : null; }"))
            b2.append(pag.evaluate("() => S.cursor"))
            if i in (0, 8):
                e = pag.evaluate(MED)
                print("     [diag B2 #%d] cursor=%s | video=%.3f | doUsuario=%s | tela=%s | ativo=%s | "
                      "blocosDoDia=%s | naLista=%s | pausado=%s | tocando=%s | rAF=%s"
                      % (i, e["cursor"], (t2[-1] or -1), e["doUsuario"], e["tela"], e["ativo"], e["blocos"],
                         e["naLista"], e["pausado"], e["tocando"], e["rAF"]))
            pag.wait_for_timeout(300)
        tt = [v for v in t2 if v is not None]
        video_andou = (max(tt) - min(tt)) if len(tt) >= 2 else 0.0
        b2 = [v for v in b2 if v is not None][3:]          # descarta os 3 primeiros: o retorno ao filme
        # `S.cursor` em MINUTOS: a medida vira SEGUNDOS (x60).
        avanco = ((max(b2) - min(b2)) * 60) if len(b2) >= 2 else 0.0
        medido["B2_video_s"] = round(video_andou, 3)
        medido["B2_agulha_s"] = round(avanco, 3)
        if video_andou > 0.5:
            print("     B2 (agulha do filme, %d amostras): o <video> avancou %.3f s | a agulha, %.3f s"
                  % (len(b2), video_andou, avanco))
            ok(avanco > 0.5, "B2 — com o filme tocando, a agulha ACOMPANHA o video (avanco %.3f s)" % avanco)
        else:
            medido["B2"] = "NAO MEDIDO (o <video> nao tocou neste ambiente: avancou %.3f s)" % video_andou
            print("     B2: NAO MEDIDO — o <video> nao tocou neste ambiente (avancou %.3f s); a agulha do "
                  "filme NAO foi medida aqui" % video_andou)

        print("\n== C. NADA DISSO DEIXA ERRO DE JAVASCRIPT ==")
        ok(not erros, "a jornada nao deixou erro de javascript" + ((": " + erros[0]) if erros else ""))
        pag.screenshot(path=str(RAIZ / "scratch" / "_t37-nome-e-agulha.png"))
        pag.close()
        nav.close()
    api.terminate()

    print("\nMEDICAO DA AGULHA: %s" % json.dumps(medido, ensure_ascii=False))
    print()
    if falhas:
        print("FALHOU (%d)" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("TUDO VERDE — o nome da camera e a agulha (medida)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
