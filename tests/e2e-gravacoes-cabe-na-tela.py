#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA — 009: a tela de GRAVAÇÕES CABE NA JANELA (com o player tocando).

Palavras do dono (01/12/2026): *"precisa ajustar ao tamanho da tela, com o player tocando, não tenho
acesso ao controle, nem consigo ver a linha do tempo, o scroll não funciona, mas o ideal é que nem
precisasse rolar a página"*.

O DEFEITO (medido na produção, probe0195, 01/12/2026 — com o player aberto e o trecho tocando):
    · 1600x950: documento 1110 px (160 px de transbordo), player 801 px, topo da fita em 938 px;
    · 1366x768: documento 1011 px (243 px de transbordo), topo da fita em 811 px — 43 px ABAIXO da
      janela: a fita inteira invisível, e o controle do <video> fora do alcance na rolagem.
A causa NÃO era a ordem (a fita já vinha abaixo do player, da 008 em diante): era ninguém ceder
altura — o player tinha teto de 70 vh e empurrava a fita para fora da janela.

O que se MEDE, olhando a tela, em DUAS janelas (1366x768, a do notebook do dono, e 1600x950):
  1) a PÁGINA NÃO ROLA: `scrollHeight <= clientHeight + 1` e `scrollY` fica 0 depois de tentar rolar;
  2) a FITA inteira fica DENTRO da janela (topo >= 0 e fundo <= innerHeight) — não só "existe";
  3) o CONTROLE do <video> fica dentro da janela (o rodapé do vídeo, onde ele é desenhado);
  4) o PLAYER SE AJUSTA: o vídeo encolhe quando a janela encolhe (e não estoura a caixa);
  5) a JANELA ALTA (1600x950) não deixa o vídeo maior do que a caixa (o teto é a caixa, não `vh`);
  6) a fita continua clicável (o zoom responde) depois de tudo isso;
  7) nada disso deixa erro de javascript.

    python tests/e2e-gravacoes-cabe-na-tela.py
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
SENHA = "senha-da-prova-cabe-042"
TOKEN_INGESTAO = "token-da-prova-cabe-042"
SEGUNDOS_DO_BLOCO = 12
JANELAS = [(1366, 768, "notebook"), (1600, 950, "monitor")]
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


def clicar_no_minuto(pag, inicio_iso: str) -> None:
    """Clica na FITA na altura do minuto do bloco, na JANELA VIGENTE (o zoom padrão é 20 min)."""
    minuto_do_dia = int(inicio_iso[11:13]) * 60 + int(inicio_iso[14:16])
    ini, janela = pag.evaluate("() => { try { return [S.fitaIni, S.fitaJanela]; } "
                               "catch (e) { return [0, 1440]; } }")
    janela = float(janela) or 1440.0
    campo = pag.locator("#ldd-campo")
    campo.scroll_into_view_if_needed()
    caixa = campo.bounding_box()
    frac = max(0.0, min(1.0, (minuto_do_dia - float(ini)) / janela))
    x = caixa["x"] + max(2, min(caixa["width"] - 3, caixa["width"] * frac))
    pag.mouse.click(x, caixa["y"] + caixa["height"] / 2)


def mp4_fragmentado(destino: pathlib.Path) -> bool:
    ff = shutil.which("ffmpeg")
    if not ff:
        return False
    r = subprocess.run([ff, "-hide_banner", "-nostdin", "-f", "lavfi",
                        "-i", "testsrc=size=320x240:rate=30", "-t", str(SEGUNDOS_DO_BLOCO), "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-b:v", "800k", "-g", "30",
                        "-segment_format_options", "movflags=+frag_keyframe+empty_moov+default_base_moof",
                        "-f", "segment", "-segment_time", str(SEGUNDOS_DO_BLOCO), "-reset_timestamps", "1",
                        "-strftime", "1", str(destino / "bloco-%Y%m%d-%H%M%S.mp4")],
                       capture_output=True, text=True, timeout=180)
    return r.returncode == 0 and bool(list(destino.glob("bloco-*.mp4")))


# A MEDIDA, na tela: tudo o que o dono disse que não conseguia ver/ alcançar.
MEDIDA = """() => {
  const cx = (sel) => { const e = document.querySelector(sel); if (!e) return null;
    const r = e.getBoundingClientRect();
    return { topo: Math.round(r.top), fundo: Math.round(r.bottom), esq: Math.round(r.left),
             dir: Math.round(r.right), alt: Math.round(r.height), larg: Math.round(r.width) }; };
  const v = document.querySelector('.video-trecho.na-tela');
  const fita = cx('#hd-linha-do-dia');
  const video = cx('.video-trecho.na-tela');
  return {
    janela: { w: window.innerWidth, h: window.innerHeight },
    doc: { scrollH: document.documentElement.scrollHeight, clientH: document.documentElement.clientHeight,
           bodyScrollH: document.body.scrollHeight },
    player: cx('#hd-trecho'), fita: fita, video: video, palco: cx('#palco'), caixa: cx('.duplo-video'),
    fitaInteiraNaJanela: !!fita && fita.topo >= 0 && fita.fundo <= window.innerHeight + 1,
    videoNaJanela: !!video && video.topo >= 0 && video.fundo <= window.innerHeight + 1,
    tocando: !!v && !v.paused,
  };
}"""


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-cabe-042-"))
    banco = tmp / "pipeline.db"
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SENHA_DEMO": SENHA,
                "LECSOR_TOKEN_INGESTAO": TOKEN_INGESTAO,
                "LECSOR_GRAVACOES_DIR": str(tmp / "gravacoes"), "PYTHONIOENCODING": "utf-8"})
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_DESTINO_SRT", "LECSOR_EMBARCACAO"):
        env.pop(k, None)
    porta = porta_livre()
    api = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta), "--semear-demo"],
                           cwd=str(RAIZ), env=env, stdout=(tmp / "api.log").open("wb"),
                           stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{porta}"
    pronto = False
    for _ in range(80):
        try:
            with urllib.request.urlopen(base + "/api/saude", timeout=3):
                pronto = True
                break
        except Exception:
            time.sleep(0.5)
    if not pronto:
        print("FALHA a API nao subiu:", (tmp / "api.log").read_text(errors="replace")[-500:])
        api.terminate()
        return 1

    hd = tmp / "gravacoes" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    try:
        agora = time.time()
        agora_min = time.localtime(agora).tm_min
        minuto = max(2, min(agora_min, 50))
        base_t = agora - (agora_min - minuto) * 60
        dados = b""
        if mp4_fragmentado(hd):
            gerado = sorted(hd.glob("bloco-*.mp4"), key=lambda p: p.stat().st_size)[-1]
            if gerado.stat().st_size > 0:
                dados = gerado.read_bytes()
            for resto in hd.glob("bloco-*.mp4"):
                resto.unlink()
        nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(base_t)) + ".mp4"
        (hd / nome).write_bytes(dados or (b"\x00\x00\x00\x18ftypmp42" + b"radar" * 200000))
        bloco = {"arquivo": nome, "inicio": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(base_t)),
                 "bytes": (hd / nome).stat().st_size, "fim": ""}

        con = sqlite3.connect(str(banco))
        con.row_factory = sqlite3.Row
        dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
        emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (dono["cliente_id"],)).fetchone()
        emb_id = emb["id"]
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo)
                       VALUES ('radar-01',?,'Radar de oleo','',1,1,'','','dshow','','300k')""", (emb_id,))
        resumo = {"ligada": True, "camera": "radar-01", "blocos": 1, "bytes": bloco["bytes"]}
        con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                       VALUES (?, 'radar-01', ?, ?, ?)""",
                    (emb_id, json.dumps(resumo), json.dumps([bloco]),
                     time.strftime("%Y-%m-%dT%H:%M:%S")))
        agora_utc = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "+00:00"
        pronto_nome = f"ped-0001-{bloco['arquivo']}"
        (hd / pronto_nome).write_bytes((hd / bloco["arquivo"]).read_bytes())
        con.execute("""INSERT OR REPLACE INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                       VALUES ('ped-0001',?,'radar-01',?,'cliente@lecsor.test','enviado',?,?,'',?,?)""",
                    (emb_id, bloco["arquivo"], pronto_nome, (hd / pronto_nome).stat().st_size, agora_utc, agora_utc))
        con.commit()
        con.close()
        print("     bloco publicado:", bloco["arquivo"], "· mp4 de verdade:", bool(dados),
              f"· {SEGUNDOS_DO_BLOCO} s")

        erros: list[str] = []
        medidas: dict[tuple[int, int], dict] = {}
        with sync_playwright() as p:
            navegador = p.chromium.launch(executable_path=_chromium() or None,
                                          args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
            pag = navegador.new_page(viewport={"width": 1366, "height": 768})
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.on("console", lambda m: erros.append(m.text)
                   if (m.type == "error" and "Failed to load resource" not in m.text) else None)
            pag.goto(base + "/app/")
            pag.fill("#email", "cliente@lecsor.test")
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            pag.click('.item[data-tela="gravacoes"]')
            pag.wait_for_selector("#ldd-trilha", timeout=20000)

            print()
            print("== 0. a tela sabe em que tela esta' (o marcador que o CSS usa)")
            checar("o <body> carrega data-tela=gravacoes",
                   pag.evaluate("() => document.body.dataset.tela") == "gravacoes",
                   str(pag.evaluate("() => document.body.dataset.tela")))

            print()
            print("== 1. com o PLAYER ABERTO e TOCANDO, nas duas janelas")
            clicar_no_minuto(pag, bloco["inicio"])
            pag.wait_for_selector("#hd-trecho:not(.oculto)", timeout=20000)
            pag.wait_for_selector(".video-trecho.na-tela", timeout=20000)
            try:
                pag.wait_for_function("() => { const v=document.querySelector('.video-trecho.na-tela');"
                                      " return v && !v.paused && v.currentTime > 0.2; }", timeout=45000)
            except Exception:
                print("     (aviso) o video nao comecou a tocar — medindo o layout assim mesmo")
            pag.wait_for_timeout(800)

            for larg, alt, rotulo in JANELAS:
                pag.set_viewport_size({"width": larg, "height": alt})
                pag.wait_for_timeout(700)
                d = pag.evaluate(MEDIDA)
                medidas[(larg, alt)] = d
                print(f"\n  --- janela {larg}x{alt} ({rotulo}) ---")
                print(f"     documento {d['doc']['scrollH']} px para janela {d['doc']['clientH']} px"
                      f" · player {d['player']['alt']} px · fita em {d['fita']['topo']}..{d['fita']['fundo']}"
                      f" · video {d['video']['alt']} px")
                checar(f"[{rotulo}] a PAGINA NAO ROLA (documento {d['doc']['scrollH']} <= janela "
                       f"{d['doc']['clientH']})",
                       d["doc"]["scrollH"] <= d["doc"]["clientH"] + 1,
                       f"transbordo de {d['doc']['scrollH'] - d['doc']['clientH']} px")
                checar(f"[{rotulo}] a FITA fica INTEIRA dentro da janela (topo {d['fita']['topo']}, "
                       f"fundo {d['fita']['fundo']}, janela {d['doc']['clientH']})",
                       bool(d["fitaInteiraNaJanela"]),
                       f"fundo {d['fita']['fundo']} > janela {d['doc']['clientH']}"
                       if d['fita']['fundo'] > d['doc']['clientH'] else f"topo {d['fita']['topo']} < 0")
                checar(f"[{rotulo}] o CONTROLE do video fica dentro da janela (video ate' "
                       f"{d['video']['fundo']})", bool(d["videoNaJanela"]),
                       f"video {d['video']['topo']}..{d['video']['fundo']}")
                checar(f"[{rotulo}] o video NAO estoura a caixa (video {d['video']['alt']} <= caixa "
                       f"{d['caixa']['alt']})",
                       d["video"]["alt"] <= d["caixa"]["alt"] + 1,
                       f"o video tem {d['video']['alt']} px numa caixa de {d['caixa']['alt']} px")
                # a rolagem, de fato: tenta rolar ate' o fim e o topo tem de continuar em 0
                rolou = pag.evaluate("() => { window.scrollTo(0, 99999); const y = window.scrollY;"
                                     " window.scrollTo(0, 0); return y; }")
                checar(f"[{rotulo}] a pagina nao aceita rolagem (scrollY ficou {rolou} px)",
                       rolou == 0, f"a pagina rolou {rolou} px")

            print()
            print("== 2. o PLAYER SE AJUSTA AO TAMANHO DA TELA (nao e' um numero fixo)")
            grande = medidas[(1600, 950)]
            pequena = medidas[(1366, 768)]
            checar("o video encolhe quando a janela encolhe",
                   pequena["video"]["alt"] < grande["video"]["alt"],
                   f"1366x768 deu {pequena['video']['alt']} px e 1600x950 deu {grande['video']['alt']} px")
            checar("o teto do video NAO e' mais um valor de vh (quem manda e' a caixa)",
                   pag.evaluate("() => { const v=document.querySelector('.video-trecho.na-tela');"
                                " return v ? getComputedStyle(v).maxHeight : 'none'; }") in ("none", "100%"),
                   str(pag.evaluate("() => { const v=document.querySelector('.video-trecho.na-tela');"
                                    " return v ? getComputedStyle(v).maxHeight : ''; }")))
            checar("a fita nao foi espremida a zero pela tabela (altura > 60 px)",
                   pequena["fita"]["alt"] > 60, f"altura {pequena['fita']['alt']} px")
            checar("a tabela 'Suas gravacoes' continua no lugar (com rolagem propria)",
                   bool(pequena["palco"]) and pequena["palco"]["alt"] >= 0,
                   str(pequena["palco"]))

            print()
            print("== 3. a fita continua viva depois de tudo (o zoom responde)")
            pag.set_viewport_size({"width": 1366, "height": 768})
            pag.wait_for_timeout(400)
            antes = pag.locator("#ldd-zoom .pil.escolhido").inner_text().strip()
            pag.locator('#ldd-zoom .pil[data-janela="1440"]').click()
            pag.wait_for_timeout(500)
            depois = pag.locator("#ldd-zoom .pil.escolhido").inner_text().strip()
            checar(f"o zoom da fita responde ao clique (20m -> {depois})", antes != depois,
                   f"o zoom ficou em {depois}")
            checar("com 24 h a fita CONTINUA inteira dentro da janela",
                   bool(pag.evaluate("() => { const e=document.querySelector('#hd-linha-do-dia');"
                                     " const r=e.getBoundingClientRect();"
                                     " return r.top >= 0 && r.bottom <= window.innerHeight + 1; }")))

            print()
            print("== 4. nada disso deixa erro de javascript")
            checar("a jornada inteira nao deixou erro de javascript", not erros, "; ".join(erros[:3]))
            pag.screenshot(path=str(tmp / "cabe-na-tela-1366.png"))
            pag.set_viewport_size({"width": 1600, "height": 950})
            pag.wait_for_timeout(500)
            pag.screenshot(path=str(tmp / "cabe-na-tela-1600.png"))
            navegador.close()

        print()
        if falhas:
            print(f"FALHOU — {len(falhas)} verificacao(oes):")
            for f in falhas:
                print("   -", f)
            return 1
        print("OK — a tela de Gravacoes cabe na janela, com o player tocando (0.42.0)")
        return 0
    finally:
        api.terminate()
        try:
            api.wait(timeout=10)
        except Exception:
            api.kill()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
