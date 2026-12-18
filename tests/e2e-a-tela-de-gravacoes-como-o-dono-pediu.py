#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA — 014: a tela de Gravacoes com os componentes do mockup NO LUGAR e a fita marcando o que
o cliente arrasta.

Palavras do dono (verbatim, 02/12/2026), depois de mandar os recortes numerados do mockup congelado:
  *"nao, nao esta' com o layout novo, onde estao esses componentes?"*
  *"C-05 1"* · *"tem que ser simples, intuitivo, o usuario nao deve precisar de um curso pra utilizar"* ·
  *"C-02 some"* · *"C-03 so' no que vem do hd"* · *"C-04 o trecho marcado"*.

O que esta prova mede (e o que ela exige):
  1. com UMA camera o seletor NAO aparece e ela ja' vale; com MAIS DE UMA, o seletor aparece no
     cabecalho (na faixa do dia) e so' diz respeito ao HD (regra do dono, 18/12/2026 - supera a de
     02/12/2026, que exigia o seletor a' vista mesmo com uma camera);
  2. a PAUSA fica na barra de reproducao (nao no cabecalho do player);
  3. o cabecalho do player tem "baixar o trecho (N min)" e "tela cheia" COM rotulo, e "← voltar para a lista";
  4. "baixar o trecho" baixa O TRECHO MARCADO (o pedido da marcacao, nao o que estiver tocando);
  5. arrastar na fita marca SO' o arrastado — inclusive fora do zoom de 24h (o defeito medido na sonda 019:
     `janelaDaFita()` lê `S.janelaIni = null` como 0 e a fita SALTA para 00:00, marcando o acervo inteiro);
  6. o rotulo da marcacao nao esconde o tamanho real atras do teto de 120 min;
  7. o trecho que NAO ABRE nao aparece na fita (some);
  8. "assistir dali" toca do ponto marcado — um clique, sem passo extra;
  9. o bloco que ainda esta' vindo abre SOZINHO assim que chega (o relogio da tela olha de perto);
 10. a lista mostra o ROTULO da camera ("Radar de oleo"), nao o id do dispositivo.

    python tests/e2e-a-tela-de-gravacoes-como-o-dono-pediu.py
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
SENHA = "senha-da-prova-014"
TOKEN = "token-da-prova-014"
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
        return !e.classList.contains('oculto') && !e.hidden && r.width > 0 && r.height > 0; }""", sel))


def texto(pag, sel: str) -> str:
    return (pag.evaluate("(sel) => { const e = document.querySelector(sel); return e ? (e.innerText || '') : ''; }",
                         sel) or "")


def estado(pag) -> dict:
    return pag.evaluate("""() => { const r = (sel) => { const e = document.querySelector(sel);
          if (!e) return null; const b = e.getBoundingClientRect();
          return { l: Math.round(b.left), w: Math.round(b.width), t: Math.round(b.top), h: Math.round(b.height) }; };
        return { janela: (typeof S !== 'undefined') ? S.janela : null,
                 janelaIni: (typeof S !== 'undefined') ? S.janelaIni : null,
                 selecao: (typeof S !== 'undefined') ? S.selecao : null,
                 tocando: (typeof S !== 'undefined') ? S.tocando : null,
                 fitaIni: (typeof S !== 'undefined') ? S.fitaIni : null,
                 selecao_txt: (() => { const e = document.querySelector('#ldd-intervalo'); return e ? e.innerText.trim().replace(/\\s+/g, ' ') : ''; })(),
                 faixas: document.querySelectorAll('#ldd-fita .ldd-faixa').length,
                 campo: r('#ldd-campo') }; }""")


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-014-"))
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
        return time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(meia_noite + minuto * 60)) + f"-{cam}.mp4"

    con = sqlite3.connect(str(banco))
    cliente = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()[0]
    emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (cliente,)).fetchone()[0]
    # UMA camera cadastrada: pela regra de 18/12/2026 o seletor NAO aparece (com uma so' camera nao ha'
    # o que escolher) e ela ja' vale - e' esse o caminho medido aqui.
    con.execute("""INSERT OR REPLACE INTO cameras
                   (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                   VALUES ('radar-01',?,'Radar de óleo','',1,1,'','','dshow','','radar','300k')""", (emb,))
    # O HD: 3 blocos — 600 min (10:00, ped-10), 660 min (11:00, ped-11) e 720 min (12:00, o que NAO abre).
    blocos = []
    for m in (600, 660, 720):
        (hd / nome(m, "radar-01")).write_bytes(dados)
        blocos.append({"arquivo": nome(m, "radar-01"), "inicio": iso(m), "bytes": len(dados), "fim": ""})
    resumo = {"ligada": True, "camera": "radar", "camera_rotulo": "Radar de óleo", "blocos": len(blocos),
              "bytes": len(dados) * len(blocos)}
    con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                   VALUES (?,?,?,?,?)""",
                (emb, "radar-01", json.dumps(resumo), json.dumps(blocos), time.strftime("%Y-%m-%dT%H:%M:%S")))
    # Um catalogo do BORDO com id cru de dispositivo ("cam-device-...") que tem rotulo no resumo.
    (hd / nome(780, "cam-device-xyz")).write_bytes(dados)
    resumo_bordo = {"ligada": True, "camera": "radar", "camera_rotulo": "Radar de óleo", "blocos": 1,
                    "bytes": len(dados)}
    con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                   VALUES (?,?,?,?,?)""",
                (emb, "cam-device-xyz", json.dumps(resumo_bordo),
                 json.dumps([{"arquivo": nome(780, "cam-device-xyz"), "inicio": iso(780), "bytes": len(dados),
                              "fim": ""}]), time.strftime("%Y-%m-%dT%H:%M:%S")))
    criado = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "+00:00"
    for pid, m in (("ped-10", 600), ("ped-11", 660)):
        trecho = pid + "-" + nome(m, "radar-01")
        (hd / trecho).write_bytes(dados)
        con.execute("""INSERT OR REPLACE INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                       VALUES (?,?,'radar-01',?,'cliente@lecsor.test','enviado',?,?,'',?,?)""",
                    (pid, emb, nome(m, "radar-01"), trecho, len(dados), criado, criado))
    # O pedido que o dono viu: bloco do bordo com id cru, que veio do HD e tem rotulo no catalogo.
    con.execute("""INSERT OR REPLACE INTO hd_pedidos
                   (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                   VALUES ('ped-bordo',?,?,?,'cliente@lecsor.test','enviado',?,?,'',?,?)""",
                (emb, "cam-device-xyz", nome(780, "cam-device-xyz"), "ped-bordo-trecho", len(dados), criado, criado))
    # O bloco de 12:00 NAO ABRE (gravado antes da 0.32.0): o bordo ja' disse o motivo.
    con.execute("""INSERT OR REPLACE INTO hd_pedidos
                   (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,criado_em,pronto_em)
                   VALUES ('ped-12',?,'radar-01',?,'cliente@lecsor.test','erro','',0,?,?,?)""",
                (emb, nome(720, "radar-01"),
                 "o bloco foi gravado sem SPS/PPS (versao anterior a 0.32.0): o player nao abre", criado, criado))
    con.commit()
    con.close()
    print("     semeado: 1 camera (radar-01), HD com 3 blocos (10:00/11:00/12:00), ped-10 e ped-11 'enviado',"
          " o de 12:00 em 'erro' sem SPS/PPS, e um pedido do bordo (id cru)\n")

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
        pag.wait_for_timeout(1800)
        # a fita e' sempre medida no zoom de 24h (a janela de 20 m só mostra o trecho debaixo do cursor)
        zm = pag.query_selector('#ldd-zoom button[data-janela="1440"]')
        if zm:
            zm.click(); pag.wait_for_timeout(900)
        print("     diagnostico: " + json.dumps(pag.evaluate("""() => ({
              tela: (typeof S !== 'undefined') ? S.tela : null,
              cameraDoHd: (typeof S !== 'undefined') ? S.cameraDoHd : null,
              catalogos: (typeof S !== 'undefined' && S.hd) ? (S.hd.catalogos || []).map((c) => c.camera_id) : null,
              pedidos: (typeof S !== 'undefined' && S.hd) ? ((S.hd.pedidos || []).length) : null,
              blocosDoDia: (typeof S !== 'undefined') ? (S.blocosDoDia || []).length : null,
              faixas: document.querySelectorAll('#ldd-fita .ldd-faixa').length,
              conta: (() => { const e = document.querySelector('#ldd-conta'); return e ? e.textContent : null; })(),
              aviso: (() => { const e = document.querySelector('#hd-resumo'); return e ? e.textContent : null; })(),
            })"""), ensure_ascii=False))

        print("== 1. O SELETOR DE CAMERA NO CABECALHO (o componente 1 do mockup)")
        # Palavras do dono (18/12/2026, verbatim): "se houver apenas uma embarcacao, e uma unica camera,
        # nao precisa abrir mais nenhum seletor, mas se houver mais de uma embarcacao e mais de uma camera,
        # precisa abrir o seletor pra elas". Esta prova semeia UMA camera.
        checar("com UMA camera o seletor NAO aparece e ela ja' vale (regra de 18/12/2026)",
               (not visivel(pag, "#hd-camera-caixa"))
               and (pag.evaluate("() => S.cameraDoHd") in ("radar", "radar-01")),
               f"visivel={visivel(pag, '#hd-camera-caixa')} camDoHd={pag.evaluate('() => S.cameraDoHd')}")
        checar("o seletor mora na faixa do dia (#hd-filtro), nao dentro da lista",
               bool(pag.evaluate("""() => !!document.querySelector('#hd-filtro #hd-camera-caixa')""")))
        checar("o seletor traz a camera do HD ('Radar de óleo')",
               "Radar de óleo" in (pag.evaluate("""() => [...document.querySelectorAll('#hd-camera option')]
                   .map((o) => o.textContent.trim()).join(' | ')""") or ""),
               f"opcoes={pag.evaluate('() => [...document.querySelectorAll(\"#hd-camera option\")].map((o) => o.textContent)')}")

        print("\n== 2. MARCAR NA FITA O TRECHO DAS 11:00 (no zoom de 24h, onde o mapa e' fiel)")
        est = estado(pag)
        c = est["campo"]
        x1 = c["l"] + c["w"] * (660 / 1440)
        x2 = x1 + c["w"] * (4 / 1440)
        y = c["t"] + c["h"] / 2
        pag.mouse.move(x1, y); pag.mouse.down()
        pag.mouse.move(x2, y, steps=4); pag.mouse.up()
        pag.wait_for_timeout(900)
        est = estado(pag)
        sel = est["selecao"] or {}
        checar("a marcacao cobre o bloco das 11:00 (661..663)",
               bool(sel) and sel.get("de", 9999) <= 661 and sel.get("ate", 0) >= 661, f"selecao={est['selecao']}")
        checar("a marcacao tem so' os 4 min arrastados (nao o acervo inteiro)",
               0 <= (sel.get("ate", 0) - sel.get("de", 0)) <= 6, f"selecao={est['selecao']}")

        print("\n== 3. 'ASSISTIR DALI' ABRE O TRECHO MARCADO (R-C01: um clique, sem passo extra)")
        botao = pag.query_selector("#ldd-intervalo button")
        if botao:
            botao.click()
        pag.wait_for_timeout(1800)
        est = estado(pag)
        checar("'assistir dali' toca o bloco do ponto marcado (o das 11:00)",
               bool(est["tocando"]) and "-1100" in str(est["tocando"].get("arquivo", "")),
               f"tocando={est['tocando']}")
        checar("o player abriu", visivel(pag, "#hd-trecho"), f"visivel={visivel(pag, '#hd-trecho')}")

        # 017 (dono, 03/12/2026): a barra de reproducao saiu do rodape e a pausa passou a ser o PRIMEIRO
        # controle da COLUNA de comandos da esquerda (as faixas pretas laterais da imagem).
        print("\n== 4. A PAUSA NA COLUNA DE COMANDOS (o componente 2 do mockup; 017: saiu da barra)")
        checar("existe a pausa NA COLUNA de comandos da esquerda",
               bool(pag.evaluate("""() => { const b = document.querySelector('#hd-trecho .controles-laterais.esq');
                   return !!b && !!b.querySelector('[data-papel="play"]'); }""")))
        checar("a pausa NAO fica no cabecalho do player",
               not pag.evaluate("""() => !!document.querySelector('#hd-trecho .chapeu-trecho [data-papel="play"]')"""))
        checar("a pausa e' o PRIMEIRO controle da coluna da esquerda",
               bool(pag.evaluate("""() => { const b = document.querySelector('#hd-trecho .controles-laterais.esq');
                   return !!b && b.firstElementChild && b.firstElementChild.getAttribute('data-papel') === 'play'; }""")))

        print("\n== 5. OS ROTULOS DOS COMANDOS (os componentes 3 e 4 do mockup; 017: na coluna da direita)")
        col = texto(pag, "#hd-trecho .controles-laterais.dir")
        checar("os comandos tem 'baixar o trecho (N min)' COM rotulo",
               "baixar o trecho (" in col, f"coluna={col!r}")
        checar("os comandos tem 'tela cheia' COM rotulo (nao so' o simbolo)",
               "tela cheia" in col, f"coluna={col!r}")
        checar("os comandos tem '← voltar para a lista'", "voltar para a lista" in col, f"coluna={col!r}")
        cab = texto(pag, "#hd-trecho .chapeu-trecho")
        checar("o chapeu do player fica SO' com o titulo (017) — sem comando repetido",
               "Reprodução do trecho" in cab and "baixar o trecho" not in cab and "tela cheia" not in cab,
               f"cabecalho={cab!r}")

        print("\n== 6. 'BAIXAR O TRECHO' BAIXA O TRECHO MARCADO (R-C04)")
        href = pag.evaluate("""() => { const a = document.querySelector('#hd-trecho [data-papel="baixarTrecho"]');
            return a ? (a.getAttribute('href') || '') : ''; }""")
        checar("o 'baixar o trecho' aponta para o pedido do TRECHO MARCADO (ped-11)", "id=ped-11" in href,
               f"href={href!r}")
        # A FOTO DA TELA (a conferencia visual do dono: o mockup congelado contra o que esta' no ar)
        foto = pathlib.Path(os.environ.get("LOCALAPPDATA", str(tmp))) / "Temp" / "014-a-tela-como-o-dono-pediu.png"
        try:
            pag.screenshot(path=str(foto), full_page=True)
            print(f"     foto da tela: {foto}")
        except Exception as e:  # noqa: BLE001
            print(f"     (nao consegui salvar a foto: {e})")

        print("\n== 7. A FITA MARCA SO' O ARRASTADO, EM QUALQUER ZOOM (o defeito medido)")
        # DIAGNOSTICO (18/12/2026): a prova passou a parar aqui depois da cascata - mede o estado antes de culpar.
        diag = pag.evaluate("""() => ({ papel: S.papel, empresa: S.empresaDoHd, emb: S.embarcacaoDoHd,
            sel: S.embarcacoesSel ? [...S.embarcacoesSel] : null, cam: S.cameraDoHd,
            empresas: (typeof empresasDoHd === 'function') ? empresasDoHd() : null,
            daCasa: (typeof embarcacoesDaEmpresa === 'function') ? embarcacoesDaEmpresa().map((e) => e.id) : null,
            escopo: (typeof embarcacoesDoHd === 'function') ? embarcacoesDoHd() : null,
            zoom20: !!document.querySelector('#ldd-zoom button[data-janela="20"]'),
            janelas: [...document.querySelectorAll('#ldd-zoom button')].map((b) => b.dataset.janela),
            nota: (document.body.innerText.match(/escolha a embarca[^\\n]*/) || [''])[0] })""")
        print("     DIAGNOSTICO antes da fita:", diag)
        pag.click('#ldd-zoom button[data-janela="20"]')
        pag.wait_for_timeout(700)
        antes = estado(pag)
        c = antes["campo"]
        pag.mouse.move(c["l"] + c["w"] * 0.20, c["t"] + c["h"] / 2); pag.mouse.down()
        pag.mouse.move(c["l"] + c["w"] * 0.60, c["t"] + c["h"] / 2, steps=4); pag.mouse.up()
        pag.wait_for_timeout(900)
        depois = estado(pag)
        sel = depois["selecao"] or {}
        amplitude = (sel.get("ate", 0) - sel.get("de", 0)) if sel else 0
        checar("marcou alguma coisa", bool(sel), f"selecao={depois['selecao']}")
        checar("o arrasto no zoom de 20m marca o que foi arrastado (ate' 10 min, nao o acervo inteiro)",
               bool(sel) and amplitude <= 10,
               f"amplitude={amplitude} min, selecao={depois['selecao']}")
        checar("a fita NAO salta para 00:00 quando o zoom nao e' 24h",
               (depois["fitaIni"] or 0) > 100, f"fitaIni={depois['fitaIni']} (antes={antes['fitaIni']})")
        checar("a fita continua desenhada na mesma janela",
               abs((depois["fitaIni"] or 0) - (antes["fitaIni"] or 0)) <= 20,
               f"antes={antes['fitaIni']} depois={depois['fitaIni']}")
        minutos_no_rotulo = [int(x) for x in (depois["selecao_txt"] or "").replace("(", " ").replace(")", " ").split()
                             if x.isdigit()]
        checar("o rotulo da marcacao nao mente sobre o tamanho ('(120 min)' com trecho de 669 min)",
               (amplitude == 0) or (minutos_no_rotulo and min(minutos_no_rotulo) <= max(6, amplitude)),
               f"rotulo={depois['selecao_txt']!r} amplitude={amplitude}")

        print("\n== 8. O TRECHO QUE NAO ABRE SOME DA FITA (R-C02)")
        pag.click('#ldd-zoom button[data-janela="1440"]')
        pag.wait_for_timeout(800)
        est = estado(pag)
        # o acervo tem 4 blocos: 10:00 (ped-10), 11:00 (ped-11), 12:00 (pedido em ERRO, sem SPS/PPS) e
        # 12:00+ do bordo. O que NAO abre tem de SUMIR da fita — sobram 3 faixas.
        checar("a fita mostra 3 faixas (a das 12:00, que nao abre, SUMIU)", est["faixas"] == 3,
               f"faixas={est['faixas']}")

        print("\n== 9. O BLOCO QUE ESTA' VINDO ABRE SOZINHO (o relogio da tela olha de perto)")
        # 'ped-11' volta para 'pedido' (em voo): a tela tem de descobrir sozinha que o trecho chegou.
        con = sqlite3.connect(str(banco))
        con.execute("UPDATE hd_pedidos SET estado='pedido', trecho='', bytes=0 WHERE id='ped-11'")
        con.commit()
        # marca de novo o trecho das 11:00 (o arrasto do zoom de 20m mexeu na marcacao)
        pag.click('#ldd-zoom button[data-janela="1440"]')
        pag.wait_for_timeout(700)
        c = estado(pag)["campo"]
        x1 = c["l"] + c["w"] * (659 / 1440)
        pag.mouse.move(x1, c["t"] + c["h"] / 2); pag.mouse.down()
        pag.mouse.move(x1 + c["w"] * (4 / 1440), c["t"] + c["h"] / 2, steps=4); pag.mouse.up()
        pag.wait_for_timeout(900)
        botao = pag.query_selector("#ldd-intervalo button")     # 'assistir dali' com a marcacao viva
        if botao:
            botao.click()                                      # abre o que esta' em voo
        pag.wait_for_timeout(1500)
        # agora o bordo manda: o trecho fica pronto no banco, e NINGUEM toca na tela
        con.execute("""UPDATE hd_pedidos SET estado='enviado', trecho='ped-11-trecho', bytes=1100000
                       WHERE id='ped-11'""")
        con.commit()
        con.close()
        abriu = False
        for _ in range(12):                      # ate' 6 s
            pag.wait_for_timeout(500)
            if pag.evaluate("""() => !!document.querySelector('#hd-trecho video[data-arquivo]')"""):
                abriu = True
                break
        checar("o trecho que chegou abre sozinho em ate' 6 s (o relogio olha de perto)", abriu,
               "o <video> nunca recebeu o arquivo do trecho que chegou")

        print("\n== 10. A LISTA MOSTRA O ROTULO DA CAMERA, NAO O ID CRU (o que o dono viu na VPS)")
        pag.click('#grav-abas button[data-aba="hd"]')
        pag.wait_for_timeout(1200)
        lista = texto(pag, "#grav-lista-hd")
        checar("a lista 'Gravado do HD' mostra 'Radar de óleo'", "Radar de óleo" in lista,
               f"lista={lista[:200]!r}")
        checar("a lista NAO mostra o id cru do dispositivo", "cam-device-xyz" not in lista,
               f"lista={lista[:200]!r}")

        checar("nenhum erro de javascript na tela", not erros, f"erros={erros[:3]}")
        nav.close()
    api.terminate()

    print()
    if falhas:
        print(f"VERMELHO — {len(falhas)} falha(s): " + " | ".join(falhas))
        return 1
    print("OK — a tela de Gravacoes esta' como o dono pediu (014)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
