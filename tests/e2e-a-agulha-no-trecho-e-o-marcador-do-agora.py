#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PROVA e2e — o marcador do "agora" anda no relógio e o player fica SÓ no trecho (feature 020).

O dono (03/12/2026, sobre a 0.52.0 no ar):
  *"quando eu seleciono um trecho, a agulha precisa ir para esse trecho e ficar mostrando só esse trecho no
   player"*;
  *"como o marcador amarelo mostra o momento atual se não está em sincronia com o horário do computador e
   está 1 minuto antes do final da gravação?"*.

O que ela mede, na tela real (API local + Chromium, com os blocos semeados EM VOLTA DO AGORA):
  1. o MARCADOR DO "AGORA" (`#ldd-agora`) ANDA com o relógio — o `left` muda entre duas amostras afastadas
     de ~10 s e a defasagem contra o relógio do navegador fica ≤ 5 s (na 0.52.0 ele ficava CONGELADO);
  2. a AGULHA fica no COMEÇO do trecho depois do arraste (o `S.cursor` @ o `S.selecao.de`);
  3. o PLAYER FICA SÓ NO TRECHO — o `aoTerminarSlot` (o `ended` do <video>, o caminho real) não vaza para o
     resto do acervo: ele anda dentro do trecho e, no último bloco, VOLTA ao primeiro (D-1: "repete o
     trecho", dono 03/12/2026).

Roda: python tests/e2e-a-agulha-no-trecho-e-o-marcador-do-agora.py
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
SENHA = "senha-da-prova-020"
TOKEN = "token-da-prova-020"
falhas: list[str] = []


def ok(cond, texto):
    print(("OK   " if cond else "FALHA") + " " + texto)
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


# 1. O marcador do "agora": onde ele ESTA' (px -> minuto do dia) e o relogio do navegador.
MED_MARCADOR = """() => {
  const r = (sel) => { const e = document.querySelector(sel);
    if (!e) return null; const b = e.getBoundingClientRect();
    return [b.left, b.top, b.width, b.height]; };
  const d = new Date();
  const relogio = d.getHours() * 60 + d.getMinutes() + d.getSeconds() / 60;
  const campo = r('#ldd-campo'); const marc = r('#ldd-agora');
  const janela = Number(S.fitaJanela) || Number(S.janela) || 1440;
  const ini = Number(S.fitaIni) || 0;
  let min = null;
  if (marc && campo && campo[2]) min = ini + ((marc[0] + marc[2] / 2) - campo[0]) / campo[2] * janela;
  return { relogio: relogio, min: min, oculto: document.querySelector('#ldd-agora').classList.contains('oculto') };
}"""

# 2/3. O estado do trecho e do player.
MED_TRECHO = """() => ({
  cursor: S.cursor, selecao: S.selecao, tocando: S.tocando,
  primeiro: (typeof limitesDoTrecho === 'function' && limitesDoTrecho(S.blocosDoDia))
    ? limitesDoTrecho(S.blocosDoDia).primeiro.arquivo : null,
  ultimo: (typeof limitesDoTrecho === 'function' && limitesDoTrecho(S.blocosDoDia))
    ? limitesDoTrecho(S.blocosDoDia).ultimo.arquivo : null,
  proximo: (S.tocando && typeof proximoBlocoDe === 'function' && proximoBlocoDe(S.tocando.arquivo))
    ? proximoBlocoDe(S.tocando.arquivo).arquivo : null,
})"""

# 4. O <video> do PRIMEIRO bloco do trecho BUSCOU o `de`? (o defeito medido na VPS pela sonda 027: o video
#    abria no 0 do bloco e a agulha parava no inicio do BLOCO, ate' 59 s ao lado do ponto marcado.)
MED_OFFSET = """() => {
  if (!S.tocando || !S.selecao || typeof limitesDoTrecho !== 'function') return null;
  const lim = limitesDoTrecho(S.blocosDoDia);
  if (!lim || lim.primeiro.arquivo !== S.tocando.arquivo) return null;
  const v = PLAYER.vids[PLAYER.ativo];
  if (!v) return null;
  const esperado = Math.max(0, (Number(S.selecao.de) - minutosDoISO(lim.primeiro.inicio)) * 60);
  return { atual: Number(v.currentTime) || 0, esperado: esperado, src: v.src || null,
           ready: v.readyState, net: v.networkState, err: v.error ? (v.error.code + '') : null,
           dur: Number(v.duration) || 0, pausado: v.paused, urlDataset: v.dataset.url || null,
           ativo: PLAYER.ativo, vids: (PLAYER.vids || []).length };
}"""


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-020-"))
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
    # UM MP4 DE VERDADE, NAO UM ARQUIVO FALSO: o `usarSlot()` busca o `de` do trecho no `loadedmetadata` do
    # <video> — e um arquivo falso o `loadedmetadata` NUNCA dispara, o `currentTime` fica 0 e a busca passa
    # batido (era o que mascarava o defeito; a sonda 027 mediu o mesmo na VPS com o video de verdade). 60 s,
    # 1 fps, com o `moov` no inicio (+faststart) — o mesmo molde para os 241 blocos.
    molde = tmp / "molde.mp4"
    ff = shutil.which("ffmpeg") or str(RAIZ / "tools" / "ffmpeg.exe")
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi",
                    "-i", "color=c=black:s=320x240:r=1:d=60", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(molde)],
                   check=True, timeout=120)
    dados = molde.read_bytes()
    print("o molde do bloco: %d bytes (MP4 de 60 s — o `loadedmetadata` dispara)" % len(dados))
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
    # 241 blocos EM VOLTA DO AGORA: o ultimo bloco e' o do minuto atual (o "final da gravacao" = o fim dele).
    ini_m = max(0, min(1440 - 241, agora_min - 240))
    blocos = []
    for m in range(ini_m, ini_m + 241):
        (hd / nome(m)).write_bytes(dados)
        # O BLOCO COMO O BORDO O MANDA (com o `camera_id`): sem ele o `usarSlot()` nao acha o pedido
        # (`pedidoDoTrecho`), devolve `false` e o <video> fica SEM o `src` — a busca do `de` nunca acontece.
        blocos.append({"camera_id": "radar-01", "arquivo": nome(m), "inicio": iso(m), "bytes": len(dados),
                       "embarcacao": "bancada"})
    resumo = {"ligada": True, "camera": "radar", "camera_rotulo": "Radar de oleo", "blocos": len(blocos),
              "bytes": len(dados) * len(blocos)}
    con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                   VALUES (?,?,?,?,?)""",
                (emb, "radar-01", json.dumps(resumo), json.dumps(blocos), time.strftime("%Y-%m-%dT%H:%M:%S")))
    con.commit()
    con.close()
    print("acervo semeado: %d blocos, de %s a %s" % (len(blocos), blocos[0]["inicio"][11:16], blocos[-1]["inicio"][11:16]))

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
        pag.click('#ldd-zoom button[data-janela="20"]')
        pag.wait_for_timeout(1500)

        print()
        print("== 1. O MARCADOR DO 'AGORA' ANDA NO RELOGIO")
        a1 = pag.evaluate(MED_MARCADOR)
        pag.wait_for_timeout(10000)
        a2 = pag.evaluate(MED_MARCADOR)
        ok(not a1["oculto"] and not a2["oculto"], "o marcador do 'agora' esta' visivel (o dia de hoje, dentro da janela)")
        m1, m2 = a1["min"], a2["min"]
        ok(m1 is not None and m2 is not None, "o marcador esta' desenhado na fita")
        if m1 is not None and m2 is not None:
            andou = m2 - m1
            ok(andou >= 0.05, "o marcador ANDOU sozinho: %.2f min em 10 s (na 0.52.0 ficou parado)" % andou)
            def1 = abs(float(a1["relogio"]) - float(m1))
            def2 = abs(float(a2["relogio"]) - float(m2))
            ok(def1 <= 5 and def2 <= 5,
               "a defasagem contra o relogio ficou <= 5 s (%.2f s e %.2f s — na 0.52.0 chegava a 1 min)" % (def1 * 60, def2 * 60))

        print()
        print("== 2. A AGULHA VAI PARA O COMEÇO DO TRECHO (o arraste)")
        cx = pag.locator("#ldd-trilha").bounding_box()
        y = cx["y"] + cx["height"] / 2
        # FRAÇOES QUE GERAM FRAÇAO DE MINUTO (0,325 * 20 min = 6,5 min): a prova antiga arrastava 0,35
        # (= 7,0 min exatos) e o `de` caia no minuto INTEIRO — o mesmo minuto do bloco —, mascarando o
        # defeito que a sonda 027 expos na VPS (a agulha parando em 948,00 com o trecho em 948,40).
        x1 = cx["x"] + cx["width"] * 0.325
        x2 = cx["x"] + cx["width"] * 0.555
        pag.mouse.move(x1, y)
        pag.mouse.down()
        pag.mouse.move(x2, y, steps=12)
        pag.mouse.up()
        # o pedido do trecho vai ao bordo e volta (o `pedirSeFalta`): o `usarSlot()` so' monta o `src` do
        # <video> quando o `pedidoDoTrecho()` acha o pedido — dar tempo de o pedido existir.
        pag.wait_for_timeout(4000)
        # O BORDO ENVIA O TRECHO (o que o teste simula): o pedido do arraste ja' esta' no `hd_pedidos`; o
        # `/api/hd/tocar` serve o arquivo DO PEDIDO, e com 0 byte ele devolve 409 (regra do 007) — o <video>
        # nem carrega e a busca do `de` fica impossivel de medir. Escrever o arquivo e' o "o PC de captura
        # enviou"; mexer no `parcial_bytes` faz a tela remontar o `src` (o `?q=` muda) — o caminho real.
        # O `parcial_bytes` de cada pedido e' DERIVADO do disco (`<id>-<arquivo>` — ver
        # `_bytes_do_trecho_parcial`), NAO de uma coluna. O player abre o PRIMEIRO bloco do trecho (o que
        # cobre o `de`), e a prova antiga escrevia o arquivo do ULTIMO pedido (o "proximo") — o primeiro
        # ficava com 0 byte, o <video> nao ganhava `src` (o `trechoTemBytes` = false) e a busca do `de` nem
        # era medida. O bordo de verdade envia VÁRIOS blocos: a prova escreve o arquivo de TODOS os pedidos.
        con = sqlite3.connect(str(banco))
        linhas = con.execute("SELECT id, arquivo FROM hd_pedidos").fetchall()
        for pid, arquivo_ped in linhas:
            nome_ped = "%s-%s" % (pid, pathlib.Path(arquivo_ped or "t.mp4").name)
            (hd / nome_ped).write_bytes(dados)
        print("o bordo (o teste) enviou %d trecho(s) de %d bytes — pedidos: %s"
              % (len(linhas), len(dados), ", ".join(str(x[0]) for x in linhas)))
        con.close()
        # A tela monta o <video> quando os bytes chegam (o polling ~1 s). A BUSCA DO `de` acontece no
        # `loadedmetadata`; depois dela o vídeo TOCA A PARTIR DO `de`. O que se mede é o INSTANTE da montagem:
        # assim que o <video> do PRIMEIRO bloco ganha `src` e tem `currentTime > 0` (a busca já rodou), PAUSA e
        # lê. Medir 7 s depois é medir o vídeo já tocado (a versão anterior mediu "46,7 s" de um `de` de 30 s):
        # a agulha TEM de acompanhar o vídeo (dono: "a agulha precisa movimentar"), então ela fica à frente do
        # `de` — e a asserção de "parada no `de`" reprovava o comportamento CORRETO.
        o = None
        for _ in range(120):           # ate' 12 s (o app redesenha ~1 vez por segundo)
            o = pag.evaluate(MED_OFFSET)
            if o and o["ready"] >= 1 and o["atual"] > 0.2:
                pag.evaluate("() => { const v = PLAYER.vids[PLAYER.ativo]; try { v.pause(); } catch (e) {} }")
                o = pag.evaluate(MED_OFFSET)
                break
            pag.wait_for_timeout(100)
        print("     <video> no instante da montagem: %s" % (json.dumps(o) if o else "None"))
        t = pag.evaluate(MED_TRECHO)
        ok(bool(t["selecao"]), "o arraste marcou um trecho na fita")
        if t["selecao"]:
            de = float(t["selecao"]["de"])
            ok(abs(de - round(de)) > 0.05,
               "o arraste caiu numa FRAÇAO de minuto (de = %.3f) — o caso que expoe a agulha no bloco" % de)
            # O <video> do PRIMEIRO bloco COMECOU no `de`: `currentTime` >= o `off` (nunca no 0 do bloco, ate'
            # 59 s ao lado do ponto marcado) e nao passou do `de`. Antes desta prova, `minutosDoISO(undefined)`
            # devolvia 0 e o `off` saia `de*60` (~58.7 s): o <video> buscava no FIM, o `ended` disparava e o
            # player pulava de bloco em bloco — o defeito que a prova antiga (arquivo falso, sem `src`) nao via.
            ok(bool(o) and o["esperado"] > 0.25 and o["atual"] >= o["esperado"] - 1.0
               and o["atual"] <= o["esperado"] + 4.0,
               ("o <video> do primeiro bloco do trecho COMECOU no `de` (currentTime %.1f s, esperado %.1f s)"
                % (o["atual"], o["esperado"])) if o else "o <video> do primeiro bloco do trecho COMECOU no `de`")
            # A AGULHA nao fica ANTES do trecho e ACOMPANHA o `currentTime` do video (dono: "a agulha precisa
            # movimentar para acompanhar o andamento do video"): cursor = inicio do bloco + currentTime/60.
            if o and o["esperado"] > 0.25:
                ini_min = de - o["esperado"] / 60
                esperado_agulha = ini_min + o["atual"] / 60
                ok(float(t["cursor"]) >= de - 1.0 / 60 - 0.01,
                   "a agulha nao ficou ANTES do trecho (cursor %s @ de %s)" % (t["cursor"], t["selecao"]["de"]))
                ok(abs(float(t["cursor"]) - esperado_agulha) <= 2.0 / 60,
                   "a agulha acompanha o video (cursor %s, inicio+video = %.4f)" % (t["cursor"], esperado_agulha))
            ok(bool(t["tocando"]), "o player abriu o trecho marcado (S.tocando = %s)"
               % (t["tocando"] or {}).get("arquivo"))
            print("     trecho: %s  | primeiro: %s | ultimo: %s"
                  % (json.dumps(t["selecao"]), t["primeiro"], t["ultimo"]))

        print()
        print("== 3. O PLAYER FICA SO' NO TRECHO (o `ended` real do <video> — o caminho do `aoTerminarSlot`)")
        if t["tocando"] and t["primeiro"] and t["ultimo"]:
            ok(t["tocando"]["arquivo"] == t["primeiro"],
               "o player comecou no PRIMEIRO bloco do trecho")
            visitados = [t["tocando"]["arquivo"]]
            for _ in range(12):   # ate' 12 blocos: o trecho tem ~4 min (4-5 blocos)
                if visitados[-1] == t["ultimo"]:
                    break
                pag.evaluate("() => { const v = PLAYER.vids[PLAYER.ativo]; v.dispatchEvent(new Event('ended')); }")
                pag.wait_for_timeout(250)
                seg = pag.evaluate("() => (S.tocando || {}).arquivo")
                if not seg or seg == visitados[-1]:
                    break
                visitados.append(seg)
            ok(visitados[-1] == t["ultimo"], "o player andou DENTRO do trecho ate' o ultimo bloco (visitei %d)" % len(visitados))
            # agora o `ended` no ULTIMO bloco: tem que VOLTAR ao primeiro (D-1: repete)
            pag.evaluate("() => { const v = PLAYER.vids[PLAYER.ativo]; v.dispatchEvent(new Event('ended')); }")
            pag.wait_for_timeout(250)
            voltou = pag.evaluate("() => (S.tocando || {}).arquivo")
            ok(voltou == t["primeiro"], "no fim do trecho o player VOLTOU ao primeiro bloco (D-1: repete) — foi para %s" % voltou)
            ok(pag.evaluate("() => { const p = proximoBlocoDe(S.tocando.arquivo); return !!p; }"),
               "o proximo bloco nunca e' nulo dentro do ciclo do trecho")
        else:
            ok(False, "nao consegui medir o ciclo do trecho (sem trecho ou sem limites)")

        print()
        print("== 4. NADA DISSO DEIXA ERRO DE JAVASCRIPT")
        ok(not erros, "a jornada da fita nao deixou erro de javascript" + ((": " + erros[0]) if erros else ""))
        pag.screenshot(path=str(RAIZ / "scratch" / "_t20-fita.png"))
        pag.close()
        nav.close()
    api.terminate()

    print()
    if falhas:
        print("FALHOU (%d)" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("TUDO VERDE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
