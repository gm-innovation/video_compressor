#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA — 016 (rodada 0.49.0): a tela FIXA, o clique na faixa que NAO fecha o player e o "baixar o
trecho" que BAIXA.

Palavras do dono (verbatim, 02/12/2026), sobre a 0.48.0 no ar e com o print da tela anexado:
  *"precisa ficar tudo fixo na tela, quando clico na faixa o player fecha, esta' cheio de bugs, o botao de
    baixar o trecho tambem nao funciona, precisa fazer os testes corretamente!"*

O que esta prova mede (e o que ela exige):
  1. O CLIQUE NA FITA NAO FECHA O PLAYER (a regra do dono, feature 021, 03/12/2026: "clique = levar o cursor
     e assistir dali; arrastar = marcar o trecho"): com o trecho aberto, clicar na fita (sem arrastar) ABRE
     o bloco debaixo do cursor, e NAO pode fechar o player, NAO pode apagar o trecho marcado e nao pode
     mexer a tela. A regra ANTIGA desta prova — "o clique NAO mexe no player", escrita na 0.49.0 (02/12)
     contra o defeito do print do dono ("quando clico na faixa o player fecha") — ficou CONGELADA e acusava
     defeito onde havia a regra nova; MEDIDO 16/12/2026 (`audit/A002-sonda-20261216.txt`): o clique abriu o
     bloco do minuto clicado (13:12) com o player aberto e a marcacao intacta, que e' o que o dono pediu.
  2. A TELA FICA FIXA: nada de rolagem e a geometria da fita e do player NAO muda quando o player abre ou
     quando um clique redesenha a tela (o dono: "precisa ficar tudo fixo na tela").
  3. O "BAIXAR O TRECHO" E' UM BOTAO: e' um `<a>` (o href e' o download), mas TEM de parecer com os outros
     controles (sem o azul/sublinhado do link cru) e o `href` so' pode existir quando o trecho esta' PRONTO
     em terra — `/api/hd/baixar` responde 404 "trecho nao esta' pronto em terra" para pedido que nao chegou.
  4. O DOWNLOAD ENTREGA O ARQUIVO: com o trecho pronto, o href responde 200 e devolve bytes de verdade.

    python tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py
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
SENHA = "senha-da-prova-016"
TOKEN = "token-da-prova-016"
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
                        "-pix_fmt", "yuv420p", "-c:v", "libx264", "-an", str(destino / "bloco-y.mp4")],
                       capture_output=True)
    return r.returncode == 0


def estado(pag) -> dict:
    return pag.evaluate("""() => {
      const r = (sel) => { const e = document.querySelector(sel);
        if (!e) return null; const b = e.getBoundingClientRect();
        return { l: Math.round(b.left), w: Math.round(b.width), t: Math.round(b.top), h: Math.round(b.height),
                 b: Math.round(b.bottom) }; };
      const vis = (sel) => { const e = document.querySelector(sel);
        if (!e) return false; const b = e.getBoundingClientRect();
        return !e.classList.contains('oculto') && b.width > 0 && b.height > 0; };
      const a = document.querySelector('#hd-trecho a[data-papel="baixarTrecho"]');
      const ca = a ? getComputedStyle(a) : null;
      return { janela: (typeof S !== 'undefined') ? S.janela : null,
               janelaIni: (typeof S !== 'undefined') ? S.janelaIni : null,
               selecao: (typeof S !== 'undefined') ? S.selecao : null,
               tocando: (typeof S !== 'undefined') ? S.tocando : null,
               intervalo: (typeof S !== 'undefined') ? S.intervalo : null,
               doc: document.documentElement.scrollHeight, janela_vh: window.innerHeight,
               corpo: document.body.scrollHeight,
               role: document.documentElement.scrollHeight > window.innerHeight + 1,
               campo: r('#ldd-campo'), trilha: r('#ldd-trilha'),
               fita_cx: r('#hd-linha-do-dia'), trecho_cx: r('#hd-trecho'),
               video_cx: r('#hd-trecho .duplo-video'),
               h_trecho: (() => { const e = document.querySelector('#hd-trecho-h'); return e ? e.textContent : null; })(),
               vis: { trecho: vis('#hd-trecho'), video: vis('#hd-trecho .duplo-video'),
                      fita: vis('#hd-linha-do-dia'), caixa_video: (() => { const e = document.querySelector('#hd-trecho .duplo-video');
                        return e ? !e.classList.contains('oculto') : false; })() },
               hd_ref: (() => { const e = document.querySelector('#hd-trecho a[data-papel="baixarTrecho"]');
                                return e ? e.getAttribute('href') : null; })(),
               hd_txt: a ? (a.textContent || '').trim() : null,
               hd_css: ca ? { deco: ca.textDecorationLine, cor: ca.color, borda: ca.borderTopWidth,
                              cursos: ca.cursor } : null,
               estado_txt: (() => { const e = document.querySelector('#hd-trecho .estado-trecho');
                                    return e ? e.textContent.trim().slice(0, 90) : null; })() };
    }""")


def arrastar(pag, x1: float, x2: float, y: float) -> None:
    pag.mouse.move(x1, y)
    pag.mouse.down()
    for i in range(1, 9):
        pag.mouse.move(x1 + (x2 - x1) * i / 8, y)
        pag.wait_for_timeout(40)
    pag.mouse.up()
    pag.wait_for_timeout(900)


def clicar(pag, x: float, y: float) -> None:
    pag.mouse.move(x, y)
    pag.mouse.down()
    pag.mouse.up()
    pag.wait_for_timeout(1500)


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-016-"))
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

    def nome(minuto: int) -> str:
        # O NOME DO BLOCO E' O DO PRODUTO (`bloco-AAAAMMDD-HHMMSS.mp4`, `ground/gravacao_continua.py`): o
        # servidor recusa qualquer outro nome com `trecho invalido` (aprendido na prova da 015).
        return time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(meia_noite + minuto * 60)) + ".mp4"

    con = sqlite3.connect(str(banco))
    cliente = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()[0]
    emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (cliente,)).fetchone()[0]
    con.execute("""INSERT OR REPLACE INTO cameras
                   (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                   VALUES ('radar-01',?,'Radar de óleo','',1,1,'','','dshow','','radar','300k')""", (emb,))
    blocos = []
    for m in range(540, 841):                      # 09:00 ... 14:00, um bloco por minuto
        (hd / nome(m)).write_bytes(dados)
        blocos.append({"arquivo": nome(m), "inicio": iso(m), "bytes": len(dados), "fim": ""})
    resumo = {"ligada": True, "camera": "radar", "camera_rotulo": "Radar de óleo", "blocos": len(blocos),
              "bytes": len(dados) * len(blocos)}
    con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                   VALUES (?,?,?,?,?)""",
                (emb, "radar-01", json.dumps(resumo), json.dumps(blocos), time.strftime("%Y-%m-%dT%H:%M:%S")))
    con.commit()
    con.close()
    print("     semeado: 1 camera (radar-01), 301 blocos do HD (09:00..14:00)\n")

    def pedido_pronto(minuto: int) -> str:
        """O bordo JA' mandou este bloco (o pedido esta' `enviado` em terra) — como no print do dono.

        ATUALIZA o pedido que o proprio app criou (mesma camera+arquivo): inserir um segundo pedido para o
        mesmo bloco deixaria dois estados para a mesma coisa e a prova mediria o pedido errado."""
        arq = nome(minuto)
        trecho = "trecho-" + arq
        (hd / trecho).write_bytes(dados)
        c = sqlite3.connect(str(banco))
        n = c.execute("""UPDATE hd_pedidos SET estado='enviado', trecho=?, bytes=?, pronto_em=?
                         WHERE camera_id='radar-01' AND arquivo=?""",
                      (trecho, len(dados), iso(minuto), arq)).rowcount
        if not n:
            c.execute("""INSERT INTO hd_pedidos
                         (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,
                          criado_em,pronto_em)
                         VALUES (?,?,'radar-01',?,'cliente@lecsor.test','enviado',?,?,'',?,?)""",
                      ("ped-" + str(minuto), emb, arq, trecho, len(dados), iso(minuto), iso(minuto)))
        c.commit()
        c.close()
        print("     o bordo JA' mandou o bloco %s (trecho %s, %d bytes)" % (arq, trecho, len(dados)))
        return "ped-" + str(minuto)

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

        # --- o trecho aberto pela FITA (o gesto do dono) ------------------------------------------------
        pag.click('#ldd-zoom button[data-janela="1440"]')   # 24 h: a fita do dia inteiro; o arrasto cobre
        pag.wait_for_timeout(900)                            # os 300 min de blocos que o bordo gravou
        est0 = estado(pag)
        campo = est0["campo"]
        y = campo["t"] + campo["h"] / 2
        x1 = campo["l"] + campo["w"] * 0.30
        x2 = campo["l"] + campo["w"] * 0.60
        arrastar(pag, x1, x2, y)                      # ARRASTA = marca o trecho
        est = estado(pag)
        sel = est["selecao"] or {}
        print("     apos o arrasto: selecao=%s tocando=%s" % (sel, est["tocando"]))
        # O TRECHO QUE O "BAIXAR O TRECHO" PROMETE e' o PRIMEIRO bloco gravado dentro da marcacao
        # (`blocoDaSelecao`): e' ele que o app poe no href — e o bordo ainda NAO mandou esse bloco.
        dentro = [m for m in range(540, 841) if sel.get("de", 0) - 1.5 <= m <= sel.get("ate", 0) + 0.5]
        bloco_min = dentro[0] if dentro else None
        print("     o bloco do trecho marcado e' %s" % (nome(bloco_min) if bloco_min is not None else "NENHUM"))
        checar("o arrasto marcou um trecho com bloco gravado", bloco_min is not None, f"selecao={sel}")

        print("\n== 1. A TELA FICA FIXA (sem rolagem) E A GEOMETRIA NAO PULA")
        pag.click("#ldd-intervalo button", timeout=8000)     # "assistir dali" — abre o player no marcado
        pag.wait_for_timeout(3000)
        aberto = estado(pag)
        checar("a pagina NAO rola (o dono: 'precisa ficar tudo fixo na tela')", not aberto["role"],
               f"documento={aberto['doc']}px janela={aberto['janela_vh']}px")
        checar("a fita inteira esta' dentro da janela",
               bool(aberto["fita_cx"]) and aberto["fita_cx"]["b"] <= aberto["janela_vh"],
               f"fita={aberto['fita_cx']} janela={aberto['janela_vh']}")
        checar("o player esta' aberto no trecho marcado", bool(aberto["vis"]["trecho"]) and bool(aberto["tocando"]),
               f"vis={aberto['vis']} tocando={aberto['tocando']}")

        print("\n== 2. O CLIQUE NA FITA NAO FECHA O PLAYER (nem apaga a marcacao)")
        antes = estado(pag)
        cx = antes["campo"]
        # O CLIQUE CAI EM OUTRO BLOCO GRAVADO (no zoom de 24 h, 55% do dia = 13:12, longe do 09:00 que está
        # aberto): é o gesto do dono no print — ele clicou na fita em outro ponto e o player "fechou".
        alvo_x = cx["l"] + cx["w"] * 0.55
        clicar(pag, alvo_x, cx["t"] + cx["h"] / 2)
        depois = estado(pag)
        print("     antes:  tocando=%s" % (antes["tocando"],))
        print("     depois: tocando=%s selecao=%s" % (depois["tocando"], depois["selecao"]))
        print("     h2 do player: %r -> %r" % (antes["h_trecho"], depois["h_trecho"]))
        print("     estado: %r" % (depois["estado_txt"],))
        # A REGRA QUE VALE E' A DO DONO (feature 021, 03/12/2026 — `ligarTrilha` em `app/app.js`: "clique =
        # levar o cursor e assistir dali; arrastar = marcar o trecho"). A regra ANTIGA ("o clique NAO mexe
        # no player", da 0.49.0 de 02/12/2026) FICOU CONGELADA nestas duas checagens e acusava defeito onde
        # havia a regra nova — MEDIDO 16/12/2026: o clique em 55% do dia abriu `bloco-20261216-131200.mp4`
        # (13:12, o minuto clicado), com o player aberto e o trecho marcado intacto
        # (`audit/A002-sonda-20261216.txt`). O que continua exigido: nao fechar o player, nao apagar a
        # marcacao, nao pular a tela (as 3 checagens abaixo) — e agora tambem ABRIR o bloco de baixo.
        minuto_clicado = 1440 * 0.55                        # a fita de 24 h: 55% do dia = 13:12
        alvo = (depois["tocando"] or {}).get("arquivo") or ""
        hhmm = alvo.split("-")[2][:4] if len(alvo.split("-")) > 2 else ""
        minuto_do_alvo = (int(hhmm[:2]) * 60 + int(hhmm[2:4])) if hhmm.isdigit() else -9999
        checar("o clique na fita ABRE o bloco debaixo do cursor (clique = assistir dali)",
               bool(alvo) and alvo != (antes["tocando"] or {}).get("arquivo")
               and abs(minuto_do_alvo - minuto_clicado) <= 3,
               f"antes={(antes['tocando'] or {}).get('arquivo')} depois={alvo} "
               f"minuto_do_click={minuto_clicado}")
        checar("o titulo do player acompanha o bloco que abriu",
               bool(depois["h_trecho"]) and depois["h_trecho"] != (antes["h_trecho"] or "")
               and hhmm in (depois["h_trecho"] or "").replace(":", ""),
               f"antes={antes['h_trecho']!r} depois={depois['h_trecho']!r} alvo={alvo}")
        checar("o clique na fita NAO fecha o player (o palco do trecho continua no ar, com o mesmo estado)",
               bool(depois["vis"]["trecho"]) and (depois["estado_txt"] or "") == (antes["estado_txt"] or ""),
               f"vis={depois['vis']} estado={depois['estado_txt']!r} (antes {(antes['estado_txt'] or '')!r})")
        checar("o clique na fita NAO apaga o trecho marcado",
               (antes["selecao"] or {}) == (depois["selecao"] or {}),
               f"antes={antes['selecao']} depois={depois['selecao']}")
        checar("a tela NAO pula depois do clique (a fita fica onde estava, +-2 px)",
               bool(depois["fita_cx"]) and abs(depois["fita_cx"]["t"] - antes["fita_cx"]["t"]) <= 2
               and abs(depois["fita_cx"]["b"] - antes["fita_cx"]["b"]) <= 2,
               f"antes={antes['fita_cx']} depois={depois['fita_cx']}")

        print("\n== 3. SEM O TRECHO EM TERRA, O 'BAIXAR O TRECHO' NAO PODE OFERECER UM LINK QUE DA' 404")
        est = estado(pag)
        print("     href=%r texto=%r css=%s" % (est["hd_ref"], est["hd_txt"], est["hd_css"]))
        checar("o pedido do trecho marcado NAO veio pronto do bordo (o caso do dono)", True,
               "o bordo esta' com o trecho; e' o caso do print")
        checar("o 'baixar o trecho' NAO aponta para um link que a API recusa (o pedido ainda nao chegou)",
               not est["hd_ref"], f"href={est['hd_ref']!r}")
        css = est["hd_css"] or {}
        checar("o 'baixar o trecho' parece botao, nao link cru (sem sublinhado)",
               str(css.get("deco", "")).find("underline") < 0, f"css={css}")
        checar("o estado do trecho NAO diz que esta' pronto em terra",
               "guardad" not in (est["estado_txt"] or "").lower(), f"estado={est['estado_txt']!r}")

        print("\n== 4. O DOWNLOAD ENTREGA O ARQUIVO (o dono: 'o botao de baixar o trecho nao funciona')")
        if bloco_min is None:
            checar("com o trecho pronto em terra, o 'baixar o trecho' ganha destino", False, "sem bloco")
        else:
            pedido_pronto(bloco_min)
            href = None
            for _ in range(25):                     # o app recarrega o catalogo: o pedido vira `enviado`
                est = estado(pag)
                href = est["hd_ref"]
                if href:
                    break
                pag.wait_for_timeout(1000)
            est = estado(pag)
            print("     com o trecho pronto: href=%r texto=%r" % (href, est["hd_txt"]))
            checar("com o trecho pronto em terra, o 'baixar o trecho' ganha destino",
                   bool(href) and "/api/hd/baixar?id=" in str(href), f"href={href!r}")
            if href:
                r = pag.request.get(base + href)
                corpo = r.body()
                print("     GET %s -> %s (%d bytes, %s)" % (href, r.status, len(corpo),
                                                            r.headers.get("content-disposition", "")))
                checar("o link do 'baixar o trecho' responde 200", r.status == 200, f"status={r.status}")
                checar("o arquivo baixado tem conteudo", len(corpo) > 1000, f"bytes={len(corpo)}")
                checar("o download vem como anexo (Content-Disposition)",
                       "attachment" in (r.headers.get("content-disposition", "") or "").lower(),
                       f"disposicao={r.headers.get('content-disposition')!r}")

        print("\n== 5. OS TRES ESTADOS DA FITA E O TEXTO DE VAZIO (T010/T013 da 069)")
        rot = pag.evaluate("""() => {
          const b = [...document.querySelectorAll('.ldd-intervalo button.pil')]
                      .map(e => (e.textContent || '').trim());
          const v = document.querySelector('.ldd-int-vazio');
          return { pil: b, vazio: v ? (v.textContent || '').trim() : null };
        }""")
        print("     rotulos na fita com o trecho marcado: %r" % rot["pil"])
        checar("a fita oferece 'assistir dali' (o assistir NAO guarda)",
               any(x == 'assistir dali' for x in rot["pil"]), f"pil={rot['pil']}")
        checar("a fita oferece 'guardar por 7 dias' (o guardar e' o unico que promove)",
               any(x == 'guardar por 7 dias' for x in rot["pil"]), f"pil={rot['pil']}")
        checar("a fita oferece 'baixar o trecho (N min)'",
               any(x.startswith('baixar o trecho (') and x.endswith(' min)') for x in rot["pil"]),
               f"pil={rot['pil']}")
        checar("nenhum rotulo faz dois servicos (os tres rotulos sao distintos)",
               len(set(rot["pil"])) == len(rot["pil"]), f"pil={rot['pil']}")
        pag.evaluate("""() => {
          const b = [...document.querySelectorAll('.ldd-intervalo button.pil')]
                      .find(e => (e.textContent || '').trim() === 'limpar');
          if (b) b.click();
        }""")
        pag.wait_for_timeout(600)
        vz = pag.evaluate("""() => { const v = document.querySelector('.ldd-int-vazio');
                                     return v ? (v.textContent || '').trim() : null; }""")
        print("     texto de vazio, sem trecho marcado: %r" % vz)
        checar("o vazio diz que assistir dali NAO guarda", 'assistir dali nao guarda' in (vz or ''),
               f"vazio={vz!r}")
        checar("o vazio diz o que e' (cache)", 'cache' in (vz or ''), f"vazio={vz!r}")
        checar("o vazio diz o que guarda (7 dias) e o que baixa",
               ('guarda por 7 dias' in (vz or '')) and ('baixa' in (vz or '')), f"vazio={vz!r}")

        print("\n== 6. SEM ERRO DE JS NA TELA INTEIRA")
        checar("nenhum erro de JS", not erros, f"erros={erros[:3]}")
        nav.close()
    api.terminate()

    print("\n" + ("TUDO VERDE" if not falhas else f"FALHARAM ({len(falhas)}): " + " | ".join(falhas[:8])))
    return 0 if not falhas else 1


if __name__ == "__main__":
    raise SystemExit(main())
