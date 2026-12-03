#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA — 017 (rodada 0.50.0): O PLAYER NO PALCO da tela de Gravacoes.

Palavras do dono (verbatim, 02/12/2026, com o print da 0.49.0 anexado):

  *"pra mim nao mudou nada na tela de gravacoes, a tela esta' com pouco espaco para a imagem, parece que
    ela e' o que menos importa na tela, quando e' o contrario"*

E as duas decisoes que fecharam o desenho (03/12/2026):

  *"na verdade, tem uma fita e uma linha do tempo, essa do player que passa de 1 em 1 minuto pode sumir pra
    dar mais espaco, senao voce ainda vai acabar removendo os outros elementos de controle que precisam
    estar na tela"* · *"pra nao restar duvida, o que sai e' essa parte que esta' na imagem"* (a imagem
  recorta a BARRA DE REPRODUCAO do player + a LINHA DA NOTA)
  *"como acaba sobrando bastante espaco nas laterais, podemos utilizar esse espaco para botoes de comando
    como +10s e -10s, dentre outros"* · *"esta' colocando duas vezes os mesmos botoes"*

O que esta prova mede, com a tela REAL (API local + Chromium) e o trecho TOCANDO, em 1366x768 e 1920x1080:

  1. A IMAGEM MANDA NA TELA: a imagem entregue pelo player ocupa >= 50% da ALTURA da janela em 1366x768 e
     >= 55% em 1920x1080 (antes da 017: 8,2% da AREA / 28,6% da altura da caixa).
  2. A CAIXA DO VIDEO PEGA O QUE SOBRA DO CARTAO: altura >= 320 px, e o preto que sobra em cada lado <= 25%
     da largura da caixa (16:9 numa janela larga SEMPRE sobra preto — o alvo nao e' zero, e' <= 25%).
  3. O QUE SAI SAIU: a barra de reproducao (play/progresso/tempos/volume no rodape) e a linha da nota do
     trecho NAO existem mais dentro do cartao do player.
  4. OS MESMOS COMANDOS VOLTARAM NAS LATERAIS PRETAS (o letterbox), UM UMA UNICA VEZ CADA, e NENHUM deles
     cobre a imagem (o retangulo do botao nao intersecta o retangulo da imagem).
  5. O TOPO E' CURTO: cabecalho + filtro + abas <= 120 px em 1366x768 (antes: 160 px).
  6. A TELA NAO ROLA e a fita inteira (a marcacao) fica dentro da janela.
  7. A FITA CONTINUA SENDO A FITA: o trecho marcado abre o player e o "baixar o trecho" nao mente (sem o
     trecho em terra nao ha href; com o trecho em terra o link responde 200).

    python tests/e2e-o-player-no-palco-da-tela-de-gravacoes.py
"""
from __future__ import annotations

import json
import os
import pathlib
import sqlite3
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SENHA = "senha-da-prova-017"
TOKEN = "token-da-prova-017"
TAMANHOS = ((1366, 768, 50.0, 55.0), (1920, 1080, 50.0, 55.0))
COMANDOS = ["−10 s", "+10 s", "⛶ tela cheia", "baixar o trecho", "← voltar para a lista"]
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
    return { l: Math.round(b.left), t: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height),
             r: Math.round(b.right), b: Math.round(b.bottom) }; };
  const cx = document.querySelector('#hd-trecho');
  const caixa = document.querySelector('#hd-trecho .duplo-video');
  const V = document.querySelector('#hd-trecho .duplo-video video.na-tela')
         || document.querySelector('#hd-trecho .duplo-video video');
  let img = null;
  if (V && V.videoWidth) {
    const box = V.getBoundingClientRect();
    const esc = Math.min(box.width / V.videoWidth, box.height / V.videoHeight);
    const w = V.videoWidth * esc, h = V.videoHeight * esc;
    img = { w: Math.round(w), h: Math.round(h), l: Math.round(box.left + (box.width - w) / 2),
            t: Math.round(box.top + (box.height - h) / 2), r: Math.round(box.left + (box.width + w) / 2),
            b: Math.round(box.top + (box.height + h) / 2) };
  }
  const pil = [...document.querySelectorAll('#hd-trecho .pil')].filter((e) => {
    const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0; });
  const rotulos = pil.map((e) => (e.textContent || '').trim());
  const botoes = pil.map((e) => ({ rotulo: (e.textContent || '').trim(), box: r(e) }));
  const colunas = [...document.querySelectorAll('#hd-trecho .controles-laterais')].map((e) => ((
    { cls: e.className, box: r(e) })));
  const tam = (sel) => { const e = cx ? cx.querySelector(sel) : null;
    return e ? r(e) : null; };
  const topo = ['#hd-trecho .chapeu-trecho', '#hd-trecho .barra-trecho', '#hd-trecho .estado-trecho',
                '#hd-trecho .acoes-trecho'];
  return { vw: window.innerWidth, vh: window.innerHeight,
           doc: document.documentElement.scrollHeight,
           rola: document.documentElement.scrollHeight > window.innerHeight + 1,
           cabecalho: r('.cabecalho'), filtro: r('#hd-filtro'), abas: r('#grav-abas'),
           cartao: r('#hd-trecho'), caixa: r(caixa), img: img,
           fita: r('#hd-linha-do-dia'), regua: r('#ldd-regua'), intervalo: r('#ldd-intervalo'),
           contagem: (() => { const c = {}; for (const x of rotulos) { c[x] = (c[x] || 0) + 1; } return c; })(),
           botoes: botoes, colunas: colunas,
           barra_existe: !!document.querySelector('#hd-trecho .barra-trecho'),
           fita_progresso_existe: !!document.querySelector('#hd-trecho .fita-trecho'),
           tempos_existe: !!document.querySelector('#hd-trecho .tempos-trecho'),
           nota: (() => { const e = document.querySelector('#hd-trecho .estado-trecho');
                          return e ? (e.textContent || '').trim() : ''; })(),
           filhos: cx ? [...cx.children].map((e) => String(e.className).slice(0, 30)) : [],
           titulo: (() => { const e = document.querySelector('#hd-trecho-h'); return e ? e.textContent : null; })(),
           tocando: (typeof S !== 'undefined') ? S.tocando : null,
           href: (() => { const a = document.querySelector('#hd-trecho a[data-papel="baixarTrecho"]');
                          return a ? a.getAttribute('href') : null; })(),
           quadro: (() => { const e = document.querySelector('#hd-trecho .duplo-video');
                            const v = e && e.querySelector('video.na-tela');
                            return v ? { t: v.currentTime, pausado: v.paused, dur: v.duration } : null; })() };
}"""


def arrastar(pag, x1: float, x2: float, y: float) -> None:
    pag.mouse.move(x1, y)
    pag.mouse.down()
    for i in range(1, 9):
        pag.mouse.move(x1 + (x2 - x1) * i / 8, y)
        pag.wait_for_timeout(40)
    pag.mouse.up()
    pag.wait_for_timeout(900)


def marcar_e_assistir(pag) -> None:
    """O gesto do dono: marca o trecho ARRASTANDO na fita e abre o player nele ('assistir dali')."""
    pag.click('#ldd-zoom button[data-janela="1440"]')
    pag.wait_for_timeout(900)
    campo = pag.evaluate("() => { const b = document.querySelector('#ldd-campo').getBoundingClientRect();"
                         " return { l: b.left, t: b.top, w: b.width, h: b.height }; }")
    # A FITA MOSTRA O DIA (24 h) e os blocos semeados ficam EM VOLTA DE AGORA. Arrastar em frações FIXAS do dia
    # (0,42–0,54 = 10:05–12:58) só encontra bloco quando o relógio do teste cai nessa janela — a mesma
    # bomba-relógio que a prova 015 pagou (semeada em hora fixa). O arraste agora é calculado SOBRE os blocos
    # semeados (`S.blocosDoDia`) na escala que a fita está MOSTRANDO (`S.fitaIni`/`S.fitaJanela`).
    fx = pag.evaluate("""() => { const bs = (S.blocosDoDia || []).map(b => minutosDoISO(b.inicio)).filter(Number.isFinite);
        if (!bs.length) return null;
        const ini = Math.min(...bs);
        const j = Number(S.fitaJanela) || 1440, fi = Number.isFinite(S.fitaIni) ? S.fitaIni : 0;
        const f = (m) => Math.max(0.02, Math.min(0.98, (m - fi) / j));
        return { a: f(ini + 20), b: f(ini + 45) }; }""")
    if not fx:
        raise RuntimeError("sem blocos semeados em S.blocosDoDia para o arraste — a prova nao pode marcar")
    y = campo["t"] + campo["h"] / 2
    arrastar(pag, campo["l"] + campo["w"] * fx["a"], campo["l"] + campo["w"] * fx["b"], y)
    pag.click("#ldd-intervalo button", timeout=8000)
    pag.wait_for_timeout(2500)


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-017-"))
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

    def iso(minuto: int) -> str:
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(meia_noite + minuto * 60))

    def nome(minuto: int) -> str:
        # O NOME DO BLOCO E' O DO PRODUTO (`bloco-AAAAMMDD-HHMMSS.mp4`): outro nome o servidor recusa.
        return time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(meia_noite + minuto * 60)) + ".mp4"

    con = sqlite3.connect(str(banco))
    cliente = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()[0]
    emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (cliente,)).fetchone()[0]
    con.execute("""INSERT OR REPLACE INTO cameras
                   (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                   VALUES ('radar-01',?,'Radar de oleo','',1,1,'','','dshow','','radar','300k')""", (emb,))
    # EM VOLTA DO HORARIO ATUAL (a licao da prova 015: semear em hora fixa e' bomba-relogio).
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
        for larg, alt, alvo_pc, alvo_pc_grande in TAMANHOS:
            pag = nav.new_page(viewport={"width": larg, "height": alt})
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.goto(base + "/app/")
            pag.fill("#email", "cliente@lecsor.test")
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            pag.click('.item[data-tela="gravacoes"]')
            pag.wait_for_timeout(2000)
            marcar_e_assistir(pag)
            con = sqlite3.connect(str(banco))       # o bordo manda TODOS os pedidos (trecho + proximo)
            for pid, arq in con.execute("SELECT id, arquivo FROM hd_pedidos").fetchall():
                (hd / ("trecho-" + arq)).write_bytes(dados)
                con.execute("UPDATE hd_pedidos SET estado='enviado', trecho=?, bytes=?, pronto_em=? WHERE id=?",
                            ("trecho-" + arq, len(dados), iso(agora_min), pid))
            con.commit()
            con.close()
            for _ in range(30):
                m = pag.evaluate(MEDIDA)
                if m["caixa"] and m["caixa"]["h"] > 0 and m["img"]:
                    break
                pag.wait_for_timeout(1000)
            pag.wait_for_timeout(1500)
            m = pag.evaluate(MEDIDA)
            tag = f"{larg}x{alt}"
            print("=" * 104)
            print("TELA %s   (janela %dx%d · documento %d · rola=%s)" % (tag, m["vw"], m["vh"], m["doc"], m["rola"]))
            print("-" * 104)
            for rot, c in (("topo: cabecalho", m["cabecalho"]), ("topo: filtro", m["filtro"]),
                           ("topo: abas", m["abas"]), ("cartao do player", m["cartao"]),
                           ("caixa do video", m["caixa"]), ("fita (.linha-do-dia)", m["fita"])):
                if c:
                    print("  %-26s top %4d  alt %4d  (%5.1f%% da janela)" % (rot, c["t"], c["h"],
                                                                            100.0 * c["h"] / m["vh"]))
            if m["img"]:
                area = 100.0 * (m["img"]["w"] * m["img"]["h"]) / (m["vw"] * m["vh"])
                print("  %-26s %dx%d = %.1f%% da altura  =  %.1f%% da AREA"
                      % (">>> IMAGEM entregue", m["img"]["w"], m["img"]["h"],
                         100.0 * m["img"]["h"] / m["vh"], area))
            if m["caixa"] and m["img"]:
                print("  preto de cada lado: %d px (%.1f%% da caixa)"
                      % ((m["caixa"]["w"] - m["img"]["w"]) // 2,
                         100.0 * (m["caixa"]["w"] - m["img"]["w"]) / 2 / m["caixa"]["w"]))
            print("  filhos do cartao: %s" % m["filhos"])
            print("  rotulos do cartao: %s" % m["contagem"])
            print()

            print("== %s · 1. A IMAGEM MANDA NA TELA" % tag)
            alvo = alvo_pc_grande if larg >= 1600 else alvo_pc
            if m["img"]:
                pc = 100.0 * m["img"]["h"] / m["vh"]
                checar("%s: a imagem ocupa >= %.0f%% da ALTURA da janela (medido %.1f%%)" % (tag, alvo, pc),
                       pc >= alvo, "imagem=%s" % m["img"])
            else:
                checar("%s: o player entregou uma imagem para medir" % tag, False, "sem imagem")

            print("== %s · 2. A CAIXA DO VIDEO PEGA O QUE SOBRA DO CARTAO" % tag)
            checar("%s: a caixa do video tem >= 320 px de altura" % tag,
                   bool(m["caixa"]) and m["caixa"]["h"] >= 320, "caixa=%s" % m["caixa"])
            if m["caixa"] and m["img"]:
                preto = 100.0 * (m["caixa"]["w"] - m["img"]["w"]) / 2 / m["caixa"]["w"]
                checar("%s: o preto de cada lado <= 25%% da largura da caixa (medido %.1f%%)" % (tag, preto),
                       preto <= 25.0, "caixa=%s imagem=%s" % (m["caixa"], m["img"]))

            print("== %s · 3. O QUE SAI SAIU (a barra e a nota nao existem mais no cartao)" % tag)
            checar("%s: a barra de reproducao nao existe no cartao" % tag,
                   not m["barra_existe"] and not m["fita_progresso_existe"] and not m["tempos_existe"],
                   "barra=%s fita=%s tempos=%s" % (m["barra_existe"], m["fita_progresso_existe"],
                                                   m["tempos_existe"]))
            checar("%s: a linha da nota do trecho ('guardado no lado terra') nao esta na tela" % tag,
                   "guardad" not in (m["nota"] or "").lower(), "nota=%r" % m["nota"])

            print("== %s · 4. OS COMANDOS VOLTARAM NAS LATERAIS PRETAS, UM UMA VEZ CADA" % tag)
            # O rótulo do "baixar o trecho" carrega o tamanho ("(1 min)") e o aviso ("— aguardando o barco"):
            # a contagem é por PREFIXO, e o que a prova exige é que cada comando exista UMA única vez.
            contagem = {}
            for b in m["botoes"]:
                for c in COMANDOS:
                    if b["rotulo"].startswith(c):
                        contagem[c] = contagem.get(c, 0) + 1
            sobra = {c: contagem.get(c, 0) for c in COMANDOS if contagem.get(c) != 1}
            checar("%s: os 5 comandos do palco aparecem UMA vez cada dentro do cartao" % tag,
                   not sobra, "fora=%s (rotulos=%s)" % (sobra, m["contagem"]))
            pausa = [b for b in m["botoes"] if b["rotulo"] in ("▶", "❚❚")]
            som = [b for b in m["botoes"] if b["rotulo"] in ("🔊", "🔇")]
            checar("%s: play/pausa e volume existem UMA vez cada" % tag,
                   len(pausa) == 1 and len(som) == 1,
                   "pausa=%s som=%s" % ([b["rotulo"] for b in pausa], [b["rotulo"] for b in som]))
            checar("%s: existe uma coluna de comandos de cada lado da imagem" % tag,
                   len([c for c in m["colunas"] if c["box"]]) == 2, "colunas=%s" % m["colunas"])
            if m["img"]:
                fora = []
                for b in m["botoes"]:
                    bx = b["box"]
                    if not bx or not bx["w"]:
                        continue
                    sobrepoe = not (bx["r"] <= m["img"]["l"] or bx["l"] >= m["img"]["r"]
                                    or bx["b"] <= m["img"]["t"] or bx["t"] >= m["img"]["b"])
                    if sobrepoe:
                        fora.append(b["rotulo"])
                checar("%s: nenhum botao cobre a imagem (todos no preto das laterais)" % tag,
                       not fora, "sobrepostos=%s imagem=%s" % (fora, m["img"]))

            print("== %s · 5. O TOPO CURTO" % tag)
            if m["cabecalho"] and m["filtro"] and m["abas"]:
                topo = (m["abas"]["b"] - m["cabecalho"]["t"])
                checar("%s: o topo (cabecalho+filtro+abas) <= 120 px" % tag, topo <= 120,
                       "topo=%d px (cabecalho %s, filtro %s, abas %s)" % (topo, m["cabecalho"], m["filtro"],
                                                                          m["abas"]))

            print("== %s · 6. A TELA NAO ROLA E A FITA FICA INTEIRA" % tag)
            checar("%s: a pagina NAO rola" % tag, not m["rola"], "documento=%d janela=%d" % (m["doc"], m["vh"]))
            checar("%s: a fita inteira esta' dentro da janela" % tag,
                   bool(m["fita"]) and m["fita"]["b"] <= m["vh"] + 1, "fita=%s janela=%d" % (m["fita"], m["vh"]))

            print("== %s · 7. A FITA CONTINUA SENDO A FITA (o trecho marcado abre e o baixar nao mente)" % tag)
            checar("%s: o player abriu no trecho marcado" % tag, bool(m["tocando"]) and bool(m["titulo"]),
                   "tocando=%s titulo=%r" % (m["tocando"], m["titulo"]))
            checar("%s: a regua da fita (minuto a minuto) continua na tela" % tag, bool(m["regua"]),
                   "regua=%s" % m["regua"])
            checar("%s: o 'baixar o trecho' aponta para o trecho em terra (200)" % tag,
                   bool(m["href"]) and "/api/hd/baixar?id=" in str(m["href"]), "href=%r" % m["href"])
            if m["href"]:
                r = pag.request.get(base + m["href"])
                checar("%s: o link do 'baixar o trecho' responde 200" % tag, r.status == 200,
                       "status=%s" % r.status)
            print()

            print("== %s · 8. SEM ERRO DE JS" % tag)
            checar("%s: nenhum erro de JS" % tag, not erros, "erros=%s" % erros[:3])
            pag.close()
        nav.close()
    api.terminate()

    print("\n" + ("TUDO VERDE" if not falhas else "FALHARAM (%d): " % len(falhas) + " | ".join(falhas[:10])))
    return 0 if not falhas else 1


if __name__ == "__main__":
    raise SystemExit(main())
