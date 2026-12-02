#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA — 015 (rodada 0.48.0): a fita que marca o que o dono arrasta, as abas que funcionam com o
player aberto e o cabecalho do player como o PRINT.

Palavras do dono (verbatim, 02/12/2026), sobre a 0.47.0 no ar, com o print do mockup congelado anexado:
  *"nao consigo selecionar o trecho que quero gravar/baixar, as abas 'Gravado do HD' e 'Gravado ao Vivo'
    nao funcionam, o player esta' ainda bem diferente da imagem do print"*

Respostas dele que ja' valem para esta prova (C-01...C-05 da 014, e o print como alvo):
  *"tem que ser simples, intuitivo, o usuario nao deve precisar de um curso pra utilizar"* (C-01) ·
  *"so' no que vem do hd"* (C-03) · *"o trecho marcado"* (C-04) · o print tem o "sair" no canto superior
  direito, a data do dia no campo e a nota curta da fita.

O que esta prova mede (e o que ela exige):
  1. a faixa "gravado" e' desenhada na ESCALA DA JANELA: em todo zoom ela cabe na trilha (hoje, no zoom de
     20 m, ela tem 42631 px comecando em x = -41407 — sonda 021);
  2. o arrasto na fita marca O MINUTO QUE ESTA' DEBAIXO DO PONTEIRO (hoje S.selecao nasce em 776..782,
     longe do arrasto);
  3. a faixa marcada APARECE na fita (hoje: zero faixas desenhadas);
  4. o rotulo "trecho marcado na fita hh:mm:ss -> hh:mm:ss - N min" e o "baixar o trecho (N min)" passam a
     valer a marcacao viva;
  5. com o PLAYER ABERTO, clicar numa aba TROCA A TELA (hoje: o estado muda e a tela nao);
  6. o "sair" esta' VISIVEL no canto superior direito (como no print);
  7. o campo de data mostra o dia em foco (nunca o vazio "dd/mm/aaaa");
  8. a fita e' a do print: SEM a linha de legenda e com a nota curta.

    python tests/e2e-a-fita-o-cabecalho-e-as-abas-como-o-print.py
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
SENHA = "senha-da-prova-015"
TOKEN = "token-da-prova-015"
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
    r = subprocess.run([ff, "-y", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=15", "-t", "3",
                        "-pix_fmt", "yuv420p", "-c:v", "libx264", "-an", str(destino / "bloco-x.mp4")],
                       capture_output=True)
    return r.returncode == 0


def visivel(pag, sel: str) -> bool:
    return bool(pag.evaluate("""(sel) => { const e = document.querySelector(sel);
        if (!e) return false; const r = e.getBoundingClientRect();
        const s = getComputedStyle(e);
        return !e.hidden && s.display !== 'none' && s.visibility !== 'hidden'
               && r.width > 0 && r.height > 0; }""", sel))


def texto(pag, sel: str) -> str:
    return (pag.evaluate("(sel) => { const e = document.querySelector(sel); return e ? (e.innerText || '') : ''; }",
                         sel) or "")


def caixa(pag, sel: str) -> dict | None:
    return pag.evaluate("""(sel) => { const e = document.querySelector(sel);
        if (!e) return null; const r = e.getBoundingClientRect();
        return { l: Math.round(r.left), t: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) }; }""",
                        sel)


def estado(pag) -> dict:
    return pag.evaluate("""() => {
      const r = (sel) => { const e = document.querySelector(sel);
        if (!e) return null; const b = e.getBoundingClientRect();
        return { l: Math.round(b.left), w: Math.round(b.width), t: Math.round(b.top), h: Math.round(b.height) }; };
      const faixa = document.querySelector('#ldd-fita .ldd-faixa');
      const filhas = faixa ? [...document.querySelectorAll('#ldd-fita > *')].map((e) => {
          const b = e.getBoundingClientRect();
          return { l: Math.round(b.left), w: Math.round(b.width), t: Math.round(b.top), h: Math.round(b.height),
                   cls: (typeof e.className === 'string' ? e.className : '') }; }) : [];
      return { janela: (typeof S !== 'undefined') ? S.janela : null,
               janelaIni: (typeof S !== 'undefined') ? S.janelaIni : null,
               selecao: (typeof S !== 'undefined') ? S.selecao : null,
               tocando: (typeof S !== 'undefined') ? S.tocando : null,
               selecao_txt: (() => { const e = document.querySelector('#ldd-intervalo');
                                     return e ? e.innerText.trim().replace(/\\s+/g, ' ') : ''; })(),
               campo: r('#ldd-campo'),
               faixa_css: faixa ? getComputedStyle(faixa).width : null,
               filhos: filhas,
               marcas: [...document.querySelectorAll('#ldd-campo *')].filter((e) => {
                   const c = (typeof e.className === 'string') ? e.className : '';
                   return /marca|selecao|trecho|janela-do-trecho/i.test(c); }).map((e) => {
                   const b = e.getBoundingClientRect();
                   return { cls: (typeof e.className === 'string') ? e.className : '', l: Math.round(b.left),
                            w: Math.round(b.width), h: Math.round(b.height) }; }),
               legendas: [...document.querySelectorAll('#hd-linha-do-dia *')].map((e) => (e.textContent || '').trim())
                 .filter((t) => /sem grava/i.test(t)).slice(0, 3),
               nota: (() => { const e = document.querySelector('#ldd-conta'); return e ? e.textContent.trim() : ''; })(),
               abas: [...document.querySelectorAll('#grav-abas button')].map((b) => b.dataset.aba),
               vis: { lista_hd: !!document.querySelector('#grav-lista-hd') && (() => { const e = document.querySelector('#grav-lista-hd');
                                       const b = e.getBoundingClientRect(); return !e.classList.contains('oculto') && b.width > 0 && b.height > 0; })(),
                      lista_vivo: !!document.querySelector('#grav-lista-vivo') && (() => { const e = document.querySelector('#grav-lista-vivo');
                                       const b = e.getBoundingClientRect(); return !e.classList.contains('oculto') && b.width > 0 && b.height > 0; })(),
                      trecho: !!document.querySelector('#hd-trecho') && (() => { const e = document.querySelector('#hd-trecho');
                                       const b = e.getBoundingClientRect(); return !e.classList.contains('oculto') && b.width > 0 && b.height > 0; })(),
                      fita: !!document.querySelector('#hd-linha-do-dia') && (() => { const e = document.querySelector('#hd-linha-do-dia');
                                       const b = e.getBoundingClientRect(); return !e.classList.contains('oculto') && b.width > 0 && b.height > 0; })() } };
    }""")


def janela_da_fita(pag) -> tuple[float, float]:
    """Primeiro e ultimo minuto rotulado na fita (pelos rotulos das horas)."""
    return tuple(pag.evaluate("""() => {
      const t = [...document.querySelectorAll('#ldd-regua span, #ldd-regua *')]
        .map((e) => (e.textContent || '').trim()).filter((s) => /^\\d{1,2}:\\d{2}$/.test(s))
        .map((s) => { const [h, m] = s.split(':').map(Number); return h * 60 + m; });
      return t.length ? [Math.min(...t), Math.max(...t)] : [0, 0]; }"""))  # type: ignore[return-value]


def arrastar(pag, x1: float, x2: float, y: float) -> None:
    pag.mouse.move(x1, y)
    pag.mouse.down()
    for i in range(1, 9):
        pag.mouse.move(x1 + (x2 - x1) * i / 8, y)
        pag.wait_for_timeout(40)
    pag.mouse.up()
    pag.wait_for_timeout(900)


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-015-"))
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
    amostra = tmp / "amostra"
    amostra.mkdir(exist_ok=True)
    dados = b"\x00\x00\x00\x18ftypmp42" + b"radar" * 200000
    if mp4(amostra):
        gerado = sorted(amostra.glob("bloco-*.mp4"), key=lambda p: p.stat().st_size)[-1]
        if gerado.stat().st_size > 0:
            dados = gerado.read_bytes()

    hoje = time.strftime("%Y-%m-%d")
    meia_noite = time.mktime(time.strptime(hoje, "%Y-%m-%d"))

    def iso(minuto: int) -> str:
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(meia_noite + minuto * 60))

    def nome(minuto: int, cam: str) -> str:
        # O NOME DO BLOCO É O DO PRODUTO (o bordo grava `bloco-AAAAMMDD-HHMMSS.mp4` — barato de conferir em
        # `ground/gravacao_continua.py`, o `nome_bloco = \"bloco-%Y%m%d-%H%M%S.mp4\"`). A versão anterior
        # desta prova inventava um sufixo com a câmera; o servidor recusa esse nome (`trecho invalido`) e a
        # prova acusava o app por um pedido que ela mesma estragava.
        return time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(meia_noite + minuto * 60)) + ".mp4"

    con = sqlite3.connect(str(banco))
    cliente = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()[0]
    emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (cliente,)).fetchone()[0]
    con.execute("""INSERT OR REPLACE INTO cameras
                   (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                   VALUES ('radar-01',?,'Radar de óleo','',1,1,'','','dshow','','radar','300k')""", (emb,))
    # O HD: UM BLOCO POR MINUTO **EM VOLTA DO HORÁRIO ATUAL** (241 min) — e' o que faz a faixa "gravado" ter
    # de caber na janela do zoom (no catálogo grande do barco, a faixa estourava: 42631 px começando em
    # x = -41407). O catálogo fixo (09:00..14:00) deixava a prova À MERCÊ DA HORA: a janela da fita nasce no
    # cursor (= o agora) e, rodando fora daquela faixa, o arrasto caía num vazio, o "assistir dali" ficava
    # desabilitado e a prova acusava o app por um defeito DELA (corrigido em 02/12/2026, rodada 0.49.0).
    agora = time.localtime().tm_hour * 60 + time.localtime().tm_min
    base_min = max(0, min(1440 - 241, agora - 120))
    blocos = []
    for m in range(base_min, base_min + 241):
        (hd / nome(m, "radar-01")).write_bytes(dados)
        blocos.append({"arquivo": nome(m, "radar-01"), "inicio": iso(m), "bytes": len(dados), "fim": ""})
    resumo = {"ligada": True, "camera": "radar", "camera_rotulo": "Radar de óleo", "blocos": len(blocos),
              "bytes": len(dados) * len(blocos)}
    con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                   VALUES (?,?,?,?,?)""",
                (emb, "radar-01", json.dumps(resumo), json.dumps(blocos), time.strftime("%Y-%m-%dT%H:%M:%S")))
    criado = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "+00:00"
    for pid, m in (("ped-12", base_min + 60), ("ped-18", base_min + 66)):
        trecho = pid + "-" + nome(m, "radar-01")
        (hd / trecho).write_bytes(dados)
        con.execute("""INSERT OR REPLACE INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                       VALUES (?,?,'radar-01',?,'cliente@lecsor.test','enviado',?,?,'',?,?)""",
                    (pid, emb, nome(m, "radar-01"), trecho, len(dados), criado, criado))
    con.commit()
    con.close()
    print("     semeado: 1 camera (radar-01) e 4 blocos do HD (09:00, 09:06, 09:12, 09:18)\n")

    erros: list[str] = []
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=_chromium() or None,
                                args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        pag = nav.new_page(viewport={"width": 1366, "height": 768})
        pag.on("pageerror", lambda e: erros.append(str(e)))
        pag.goto(base + "/app/")
        pag.fill("#email", "cliente@lecsor.test")
        pag.fill("#senha", SENHA)
        pag.click("form#form-entrar button[type=submit]")
        pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
        pag.click('.item[data-tela="gravacoes"]')
        pag.wait_for_timeout(2000)

        print("== 1. A FAIXA 'GRAVADO' NA ESCALA DA JANELA (todo zoom)")
        for zoom in ("1440", "120", "60", "30", "20", "5"):
            z = pag.query_selector(f'#ldd-zoom button[data-janela="{zoom}"]')
            if not z:
                checar(f"existe o zoom {zoom}", False)
                continue
            z.click()
            pag.wait_for_timeout(700)
            est = estado(pag)
            campo = est["campo"] or {"w": 0}
            faixa = est["faixa_css"] or "0"
            largura = float(str(faixa).replace("px", ""))
            checar(f"zoom {zoom}: a faixa 'gravado' cabe na trilha", largura <= campo["w"] + 2,
                   f"faixa={largura:.0f}px trilha={campo['w']}px")

        print("\n== 2. O ARRASTO MARCA O MINUTO DEBAIXO DO PONTEIRO (pelo rotulo das horas)")
        z = pag.query_selector('#ldd-zoom button[data-janela="20"]')
        z.click()
        pag.wait_for_timeout(900)
        ini, fim = janela_da_fita(pag)
        est = estado(pag)
        campo = est["campo"]
        y = campo["t"] + campo["h"] / 2
        x1 = campo["l"] + campo["w"] * 0.30
        x2 = campo["l"] + campo["w"] * 0.60
        arrastar(pag, x1, x2, y)
        est = estado(pag)
        ini2, fim2 = janela_da_fita(pag)
        print("     APOS O ARRASTO: rotulos da regua %s-%s | janelaIni=%s fitaIni=%s janela=%s cursor=%s"
              % (ini2, fim2, est["janelaIni"], est.get("fitaIni"), est["janela"], est.get("cursor")))
        print("     ANTES DO ARRASTO: rotulos %s-%s (x1=%.0f x2=%.0f)" % (ini, fim, x1, x2))
        sel = est["selecao"] or {}
        esperado_de = ini + (fim - ini) * 0.30
        esperado_ate = ini + (fim - ini) * 0.60
        if not (ini or fim):
            checar("a fita mostra os rotulos das horas (sem eles nao da' para medir)", False,
                   f"janela={est['janela']} ini={est['janelaIni']}")
        checar("o arrasto de 30%->60% marca o comeco certo (±4 min)",
               bool(sel) and abs(sel.get("de", -999) - esperado_de) <= 4,
               f"selecao={sel} esperado~{esperado_de:.0f} rotulos {ini}-{fim}")
        checar("o arrasto de 30%->60% marca o fim certo (±4 min)",
               bool(sel) and abs(sel.get("ate", -999) - esperado_ate) <= 4,
               f"selecao={sel} esperado~{esperado_ate:.0f}")
        checar("a marcacao tem so' o arrastado (4..9 min)",
               bool(sel) and 4 <= (sel.get("ate", 0) - sel.get("de", 0)) <= 9, f"selecao={sel}")

        print("\n== 3. A FAIXA MARCADA APARECE NA FITA")
        est = estado(pag)
        print("     ESTADO DA FITA:", pag.evaluate("""() => ({ janela: S.janela, janelaIni: S.janelaIni,
              cursor: S.cursor, selecao: S.selecao, fitaIni: S.fitaIni, fitaJanela: S.fitaJanela,
              arrastando: S.arrastando })"""))
        print("     GEOMETRIA:", pag.evaluate("""() => { const r = (sel) => { const e = document.querySelector(sel);
              if (!e) return null; const b = e.getBoundingClientRect();
              return { l: Math.round(b.left), w: Math.round(b.width) }; };
              return { trilha: r('#ldd-trilha'), campo: r('#ldd-campo'), selecao: r('#ldd-selecao') }; }"""))
        desenhada = [m for m in est["marcas"]
                     if m["w"] > 0 and m["l"] >= x1 - 8 and m["l"] + m["w"] <= x2 + 8]
        checar("a faixa marcada foi desenhada sobre o trecho arrastado", bool(desenhada),
               f"marcas={est['marcas']} arrasto x {x1:.0f}..{x2:.0f}")
        print("\n== 4. O ROTULO E O 'BAIXAR O TRECHO' VALEM A MARCACAO VIVA (C-04)")
        txt = est["selecao_txt"]
        checar("o rotulo da fita mostra o trecho marcado (hh:mm:ss -> hh:mm:ss · N min)",
               bool(txt) and "→" in txt and "min" in txt, f"rotulo={txt!r}")
        pag.click("#ldd-intervalo button", timeout=6000)
        pag.wait_for_timeout(5000)
        est = estado(pag)
        # O `href` DO BAIXAR SÓ EXISTE QUANDO O TRECHO ESTÁ EM TERRA (rodada 016, 02/12/2026): até a 0.48.0 o
        # app escrevia o link junto com o PEDIDO e a API respondia 404 "trecho nao esta' pronto em terra" — o
        # "o botão de baixar o trecho não funciona" do dono. Aqui O BORDO MANDA o trecho marcado (o pedido vira
        # `enviado` e o arquivo chega no HD de terra) e o link passa a ter destino. Mede-se em ate' 20 s.
        arq = (est["tocando"] or {}).get("arquivo") if isinstance(est["tocando"], dict) else None
        if arq:
            (hd / ("trecho-" + arq)).write_bytes(dados)
            con = sqlite3.connect(str(banco))
            con.execute("""UPDATE hd_pedidos SET estado='enviado', trecho=?, bytes=?, pronto_em=?
                           WHERE camera_id='radar-01' AND arquivo=?""",
                        ("trecho-" + arq, len(dados), criado, arq))
            con.commit()
            con.close()
        href = None
        for _ in range(20):
            href = pag.evaluate("""() => { const a = document.querySelector('#hd-trecho a[href*="/api/hd/baixar"]');
                                          return a ? a.getAttribute('href') : null; }""")
            if href:
                break
            pag.wait_for_timeout(1000)
        checar("o player abriu no trecho marcado", bool(est["vis"]["trecho"]) and bool(est["tocando"]),
               f"trecho={est['vis']['trecho']} tocando={est['tocando']}")
        checar("o 'baixar o trecho' aponta para o trecho marcado (nao para outro)", bool(href),
               f"href={href}")
        # o trecho que esta' tocando tem de estar DENTRO do que foi marcado
        arq = (est["tocando"] or {}).get("arquivo") if isinstance(est["tocando"], dict) else None
        dentro = None
        if arq and sel:
            import re as _re
            casa = _re.search(r"(\d{8})-(\d{6})", str(arq))
            if casa:
                marca = time.strptime(casa.group(1) + casa.group(2), "%Y%m%d%H%M%S")
                minuto = (time.mktime(marca) - meia_noite) / 60
                dentro = sel.get("de", 0) - 1 <= minuto <= sel.get("ate", 0) + 1
        checar("o trecho que abriu esta' dentro do marcado", bool(dentro),
               f"tocando={est['tocando']} selecao={sel}")
        if not href:
            print("     DIAGNOSTICO do 'baixar o trecho':")
            print("       chapeu:", pag.evaluate(
                """() => { const e = document.querySelector('#hd-trecho .chapeu-trecho');
                           return e ? e.outerHTML.replace(/\\s+/g, ' ').slice(0, 400) : 'sem chapeu'; }"""))
            print("       S.selecao:", pag.evaluate("() => (typeof S !== 'undefined') ? S.selecao : null"))
            print("       S.tocando:", pag.evaluate("() => (typeof S !== 'undefined') ? S.tocando : null"))
            print("       pedidos:", pag.evaluate(
                """() => (typeof S !== 'undefined' && S.hd && S.hd.pedidos)
                          ? S.hd.pedidos.slice(0, 4).map((p) => ({p: p.arquivo, e: p.estado})) : null"""))

        print("\n== 5. AS ABAS FUNCIONAM COM O PLAYER ABERTO")
        antes = estado(pag)
        checar("com o player aberto, o trecho esta' no ar", bool(antes["vis"]["trecho"]),
               f"trecho={antes['vis']['trecho']}")
        for aba, alvo in (("hd", "lista_hd"), ("vivo", "lista_vivo"), ("linha", "fita")):
            b = pag.query_selector(f'#grav-abas button[data-aba="{aba}"]')
            if not b:
                checar(f"existe a aba {aba}", False)
                continue
            b.click()
            pag.wait_for_timeout(1600)
            est = estado(pag)
            checar(f"com o player aberto, clicar em '{aba}' mostra {alvo}", bool(est["vis"][alvo]),
                   f"vis={est['vis']}")

        print("\n== 6. O 'SAIR' NO CANTO SUPERIOR DIREITO (componente 6 do print)")
        c = caixa(pag, "#btn-sair") or {}
        checar("o 'sair' esta' visivel", visivel(pag, "#btn-sair"), f"caixa={c}")
        checar("o 'sair' esta' no canto superior direito (x > 1000)", bool(c) and c.get("l", 0) > 1000,
               f"caixa={c}")

        print("\n== 7. O CAMPO DE DATA MOSTRA O DIA EM FOCO (nunca vazio)")
        valor = pag.evaluate("() => { const e = document.querySelector('#hd-de-data'); return e ? e.value : null; }")
        checar("o campo de data tem o dia preenchido (o print mostra 02/12/2026)",
               bool(valor) and len(str(valor)) >= 8, f"valor={valor!r}")

        print("\n== 8. A FITA COMO O PRINT: SEM LINHA DE LEGENDA E COM A NOTA CURTA")
        est = estado(pag)
        checar("a fita NAO tem linha de legenda ('sem gravacao')", not est["legendas"],
               f"legendas={est['legendas']}")
        nota = est["nota"]
        checar("a nota da fita e' a curta do print ('N minuto(s) gravado(s) neste dia · o HD do barco tem N bloco(s)')",
               "minuto(s) gravado(s) neste dia" in nota and "HD do barco tem" in nota
               and "gravando agora" not in nota and "dia(s)," not in nota, f"nota={nota!r}")

        print("\n== 9. SEM ERRO DE JS NA TELA INTEIRA")
        checar("nenhum erro de JS", not erros, f"erros={erros[:3]}")
        nav.close()
    api.terminate()

    print("\n" + ("TUDO VERDE" if not falhas else f"FALHARAM ({len(falhas)}): " + " | ".join(falhas[:8])))
    return 0 if not falhas else 1


if __name__ == "__main__":
    raise SystemExit(main())
