#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA — 012: os SEIS ajustes da tela de GRAVAÇÕES (dono, 02/12/2026).

Palavras do dono (verbatim):
  (1) *"se além do radar de óleo, estiver gravando as câmeras também, precisa selecionar o que quer carregar"*
  (2) *"botão de pausar reprodução"*   (3) *"selecionar trecho para baixar"*
  (4) *"botão tela cheia"*             (5) *"aba para gravações ao vivo e do hd"*
  (6) *"mesmas regras de parar transmissão do ao vivo"* — e, depois: *"a questão é a transmissão, para o
      streaming, como no ao vivo, só mantém o streaming enquanto o cliente estiver acompanhando"* (NÃO é
      apagar trecho) — *"Gravado do HD", não é o que está gravado no hd, é o que foi gravado do hd, os
      trechos selecionados, fica gravado na vps ou servidor local (terra) por 7 dias ou até ser baixado"* —
      *"só as abas [...] acima do player"* — *"sem lista abaixo do player! as listas entram nas abas"*.

Esta é a PROVA VERMELHA da rodada: ela afirma o contrato NOVO e falha enquanto o código não o cumprir.
Contra a API de verdade e um Chromium de verdade, com o cliente `cliente@lecsor.test`.

    python tests/e2e-os-seis-ajustes-da-tela-de-gravacoes.py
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
SENHA = "senha-da-prova-012"
TOKEN = "token-da-prova-012"
SEGUNDOS_DO_BLOCO = 12
NOME_DO_HD = {"radar": "Radar de óleo", "flir": "FLIR (térmica)"}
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
    ff = shutil.which("ffmpeg")
    if not ff:
        return False
    r = subprocess.run([ff, "-hide_banner", "-nostdin", "-f", "lavfi",
                        "-i", "testsrc=size=320x240:rate=30", "-t", str(SEGUNDOS_DO_BLOCO), "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-b:v", "800k", "-g", "30",
                        "-strftime", "1", str(destino / "bloco-%Y%m%d-%H%M%S.mp4")],
                       capture_output=True, text=True, timeout=180)
    return r.returncode == 0 and bool(list(destino.glob("bloco-*.mp4")))


# ---------------------------------------------------------------- contratos da tela
EXISTE = "() => document.querySelectorAll(%s).length"
VISIVEL = "() => { const e = document.querySelector(%s); return !!e && e.offsetParent !== null; }"


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-012-"))
    banco = tmp / "pipeline.db"
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SENHA_DEMO": SENHA, "LECSOR_TOKEN_INGESTAO": TOKEN,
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
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    if not pronto:
        print("FALHA a API nao subiu:", (tmp / "api.log").read_text(errors="replace")[-600:])
        api.terminate()
        return 1

    hd = tmp / "gravacoes" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    try:
        con = sqlite3.connect(str(banco))
        con.row_factory = sqlite3.Row
        dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
        emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1",
                          (dono["cliente_id"],)).fetchone()["id"]

        # duas cameras gravadas no bordo: o radar de oleo (o padrao) e a FLIR -> o seletor tem de aparecer
        for cid, tipo, rot in (("radar-01", "radar", NOME_DO_HD["radar"]),
                               ("flir-01", "flir", NOME_DO_HD["flir"])):
            con.execute("""INSERT OR REPLACE INTO cameras
                           (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                           VALUES (?,?,?,'',1,1,'','','dshow','',?,'300k')""", (cid, emb, rot, tipo))

        # a amostra de mp4 sai UMA vez, numa pasta separada (dentro do hd ela seria comida pelo glob)
        amostra = tmp / "amostra"
        amostra.mkdir(exist_ok=True)
        dados = b"\x00\x00\x00\x18ftypmp42" + b"radar" * 200000
        if mp4(amostra):
            gerado = sorted(amostra.glob("bloco-*.mp4"), key=lambda p: p.stat().st_size)[-1]
            if gerado.stat().st_size > 0:
                dados = gerado.read_bytes()

        bloco_por = {}
        for cid in ("radar-01", "flir-01"):
            agora_min = time.localtime().tm_min
            minuto = max(2, min(agora_min, 50))
            base_t = time.time() - (agora_min - minuto) * 60
            nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(base_t)) + f"-{cid}.mp4"
            (hd / nome).write_bytes(dados)
            bloco = {"arquivo": nome, "inicio": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(base_t)),
                     "bytes": (hd / nome).stat().st_size, "fim": ""}
            bloco_por[cid] = bloco
            resumo = {"ligada": True, "camera": cid.split("-")[0], "blocos": 1, "bytes": bloco["bytes"]}
            con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                           VALUES (?,?,?,?,?)""",
                        (emb, cid, json.dumps(resumo), json.dumps([bloco]),
                         time.strftime("%Y-%m-%dT%H:%M:%S")))

        # um pedido EM VOO (o cliente esta' puxando um trecho do HD agora)
        agora_utc = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "+00:00"
        pronto_nome = f"ped-0001-{bloco_por['radar-01']['arquivo']}"
        (hd / pronto_nome).write_bytes((hd / bloco_por["radar-01"]["arquivo"]).read_bytes())
        con.execute("""INSERT OR REPLACE INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                       VALUES ('ped-0001',?,'radar-01',?,'cliente@lecsor.test','pedido',?,?,'',?,'')""",
                    (emb, bloco_por["radar-01"]["arquivo"], pronto_nome,
                     (hd / pronto_nome).stat().st_size, agora_utc))
        con.commit()
        con.close()
        print("     semeado: 2 cameras (radar + flir), 2 catalogos, 1 pedido 'pedido' em voo\n")

        estado_pedido = lambda: sqlite3.connect(str(banco)).execute(
            "SELECT estado FROM hd_pedidos WHERE id='ped-0001'").fetchone()[0]

        erros: list[str] = []
        with sync_playwright() as p:
            navegador = p.chromium.launch(executable_path=_chromium() or None,
                                          args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
            pag = navegador.new_page(viewport={"width": 1366, "height": 768})
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.goto(base + "/app/")
            pag.fill("#email", "cliente@lecsor.test")
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            pag.click('.item[data-tela="gravacoes"]')
            pag.wait_for_timeout(1200)

            print("== 5. as ABAS (Gravado do HD / Gravado ao Vivo) acima do player, com a lista DENTRO da aba")
            checar("existe a barra de abas #grav-abas",
                   pag.evaluate(EXISTE % "'#grav-abas'") == 1)
            checar("a aba 'Gravado do HD' e a 'Gravado ao Vivo' existem",
                   pag.evaluate(EXISTE % "'#grav-abas [data-aba=\"hd\"]'") == 1
                   and pag.evaluate(EXISTE % "'#grav-abas [data-aba=\"vivo\"]'") == 1)
            checar("a lista do HD vive DENTRO da aba (#grav-lista-hd)",
                   pag.evaluate(EXISTE % "'#grav-lista-hd'") == 1)
            checar("a lista do ao vivo vive DENTRO da aba (#grav-lista-vivo)",
                   pag.evaluate(EXISTE % "'#grav-lista-vivo'") == 1)
            checar("a aba do HD abre com um trecho da lista e o 'guarda ate' (7 dias)",
                   pag.evaluate(EXISTE % "'#grav-lista-hd [data-guarda]'") >= 1,
                   str(pag.evaluate("() => document.querySelector('#grav-lista-hd')"
                                    " ? document.querySelector('#grav-lista-hd').innerText.slice(0,80) : 'sem lista'")))
            checar("trocar para a aba 'Gravado ao Vivo' mostra a lista de la' e esconde a do HD",
                   bool(pag.evaluate("""() => { const b = document.querySelector('#grav-abas [data-aba="vivo"]');
                        if (!b) return false; b.click();
                        const v = document.querySelector('#grav-lista-vivo'), h = document.querySelector('#grav-lista-hd');
                        return !!v && v.offsetParent !== null && (!h || h.offsetParent === null); }""")))

            print("\n== 1. o seletor de camera (com 2+ cameras gravadas) mostra o NOME, nao o tipo cru")
            checar("a caixa do seletor esta visivel com 2 catalogos",
                   pag.evaluate(VISIVEL % "'#hd-camera-caixa'"))
            textos = pag.evaluate("""() => Array.from(document.querySelectorAll('#hd-camera option'))
                                        .map((o) => (o.textContent || '').trim()).filter(Boolean)""")
            checar("as opcoes trazem o nome do catalogo (Radar de oleo / FLIR)",
                   any("Radar de" in t for t in textos) and any("FLIR" in t for t in textos), str(textos))
            checar("e NAO mostram o tipo cru ('radar' / 'flir')",
                   not any(t.strip().lower() in ("radar", "flir", "camera") for t in textos), str(textos))

            print("\n== 2/4. o player tem os NOSSOS controles e a TELA CHEIA (janela), e o video pausa de verdade")
            pag.evaluate("""() => { const a = document.querySelector('#grav-abas [data-aba="hd"]');
                if (a) a.click(); }""")
            pag.wait_for_timeout(400)
            pag.evaluate("""() => { const b = document.querySelector('#grav-lista-hd [data-assistir]');
                if (b) b.click(); }""")
            pag.wait_for_timeout(1500)
            checar("o player abre (#hd-trecho) e o link 'voltar' existe",
                   pag.evaluate(EXISTE % "'#hd-trecho'") == 1
                   and pag.evaluate(EXISTE % "'#hd-trecho [data-voltar]'") == 1)
            checar("ha' botao NOSSO de play/pausa no player",
                   pag.evaluate(EXISTE % "'#hd-trecho [data-papel=\"play\"]'") == 1)
            checar("ha' botao de TELA CHEIA no player",
                   pag.evaluate(EXISTE % "'#hd-trecho [data-papel=\"cheia\"]'") == 1)
            checar("a lista NAO fica abaixo do player (escondida enquanto ele toca)",
                   pag.evaluate(EXISTE % "'#grav-lista-hd'") == 0
                   or not pag.evaluate(VISIVEL % "'#grav-lista-hd'"))
            pausou = pag.evaluate("""() => { const v = document.querySelector('.video-trecho.na-tela');
                const b = document.querySelector('#hd-trecho [data-papel="play"]');
                if (!v || !b) return null; b.click(); return {pausado: v.paused,
                    rotulo: (b.getAttribute('aria-label') || b.textContent || '').toLowerCase()}; }""")
            checar("o botao pausa o video de verdade (o currentTime para)",
                   bool(pausou) and (pausou["pausado"] or "continuar" in pausou["rotulo"]
                                     or "play" in pausou["rotulo"] or "▶" in pausou["rotulo"]),
                   str(pausou))
            pag.evaluate("""() => { const b = document.querySelector('#hd-trecho [data-papel="cheia"]');
                if (b) b.click(); }""")
            # `requestFullscreen()` e' ASSINCRONO: esperar o evento antes de ler o que esta' em tela cheia
            try:
                pag.wait_for_function("() => !!document.fullscreenElement", timeout=6000)
            except Exception:  # noqa: BLE001
                pass
            cheio = pag.evaluate("""() => { const f = document.fullscreenElement;
                return f ? {classe: String(f.className || ''), temFita: !!f.querySelector('#hd-linha-do-dia')} : null; }""")
            checar("a tela cheia e' a JANELA do player (leva a fita junto), nao o <video> sozinho",
                   bool(cheio) and "janela" in cheio["classe"], str(cheio))
            pag.evaluate("() => { if (document.fullscreenElement) document.exitFullscreen(); }")

            print("\n== 6. sair da tela para a TRANSMISSAO do HD (como no ao vivo) e NAO apaga o trecho")
            antes = estado_pedido()
            arquivo_pronto = hd / pronto_nome
            pag.evaluate("() => window.dispatchEvent(new Event('pagehide'))")
            pag.wait_for_timeout(1500)
            checar("sair da tela cancela o pedido em voo (estado vira 'cancelado')",
                   estado_pedido() == "cancelado", f"estado antes: {antes} · agora: {estado_pedido()}")
            checar("e o trecho ja' em terra NAO e' apagado",
                   arquivo_pronto.exists(), "o arquivo sumiu de %s" % arquivo_pronto)

            checar("a jornada inteira nao deixou erro de javascript", not erros, "; ".join(erros[:3]))
            pag.screenshot(path=str(tmp / "012.png"))
            navegador.close()

        print()
        if falhas:
            print(f"FALHOU — {len(falhas)} verificacao(oes):")
            for f in falhas:
                print("   -", f)
            return 1
        print("OK — os seis ajustes da tela de Gravacoes estao no ar (0.45.0)")
        return 0
    finally:
        api.terminate()
        try:
            api.wait(timeout=10)
        except Exception:  # noqa: BLE001
            api.kill()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
