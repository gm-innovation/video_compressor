#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA: a página única "Gravações" do app do cliente — DEPOIS do enxugamento (0.34.0).

Palavras do dono (26/11/2026): "as telas 'Gravações' e 'Radar de óleo (HD)' podem ser uma página
apenas 'Gravações'" — e (30/11/2026): "isso está muito confuso, não precisa também dessa lista no
bloco abaixo 'Gravado a bordo...'".

REESCRITA na 0.34.0 (a especificação mudou com a ordem do dono): a página deixou de ter DOIS blocos e o
filtro `de…até`. O que se prova agora, olhando a tela:
  1) o menu do cliente tem UM item só de gravações;
  2) a página abre com o DIA (passo anterior/seguinte + campo de data + hoje) — e SEM o filtro `de…até`,
     sem as listas de hora/minuto e sem os 4 atalhos;
  3) a LINHA DO TEMPO (o DVR) está na página — é ela que escolhe a hora e o minuto;
  4) a página desenha UM bloco de tabela: as gravações DO CLIENTE. A lista "Gravado a bordo" SAIU (era a
     mesma informação da linha do tempo);
  5) o passo de dia anda de verdade (e o "hoje" volta);
  6) a tela NAO pisca: recarregar o desenho (o ciclo de 5 s) nao apaga o palco;
  7) as outras telas de tabela (Câmeras) continuam funcionando;
  8) o catálogo vazio diz O MOTIVO que o bordo mediu — e o aviso de BLOCO ILEGÍVEL aparece;
  9) nenhum erro de javascript.

    python tests/e2e-pagina-unica-de-gravacoes.py
"""
from __future__ import annotations

import json
import os
import pathlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SENHA = "senha-da-prova-da-pagina-unica"
TOKEN_INGESTAO = "token-da-prova-da-pagina-unica"
TRANS = "prova-transmissao-unica"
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


def entrar(pag, base: str, email: str) -> None:
    pag.goto(base + "/app/")
    pag.fill("#email", email)
    pag.fill("#senha", SENHA)
    pag.click("form#form-entrar button[type=submit]")
    pag.wait_for_selector("#sistema:not(.oculto)", timeout=25000)


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-pagina-unica-"))
    banco = tmp / "pipeline.db"
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SENHA_DEMO": SENHA,
                "LECSOR_TOKEN_INGESTAO": TOKEN_INGESTAO,
                "LECSOR_GRAVACOES_DIR": str(tmp / "gravacoes"), "PYTHONIOENCODING": "utf-8",
                "LECSOR_MINUTOS_SEM_RESPOSTA_HD": "1"})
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
    grav = tmp / "gravacoes"
    grav.mkdir(parents=True, exist_ok=True)
    try:
        con = sqlite3.connect(str(banco))
        con.row_factory = sqlite3.Row
        dono = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()
        emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1",
                          (dono["cliente_id"],)).fetchone()
        if not emb:
            print("FALHA o banco de demonstracao nao tem embarcacao para o cliente")
            return 1
        emb_id = emb["id"]
        agora = time.time()

        # ---- 1) o acervo do bordo: uma camera de RADAR com 3 trechos (2 no dia de hoje: um na hora de
        #         agora e um 3 h antes, para a linha do dia ter hora cheia E buraco).
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo,
                        tipo_definido_pelo_admin)
                       VALUES ('radar-01',?,'Radar de oleo (prova)','radar-01','mastro',1,'','','dshow','',
                               '300k','radar',1)""", (emb_id,))
        blocos = []
        for k in (0, 1, 2):
            quando = agora if k == 0 else agora - 3 * 3600 - (k - 1) * 60
            nome = time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(quando)) + ".mp4"
            (hd / nome).write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"radar" * (2000 + k))
            blocos.append({"arquivo": nome,
                           "inicio": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(quando)),
                           "bytes": (hd / nome).stat().st_size})
        con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                       VALUES (?, 'radar-01', ?, ?, ?)""",
                    (emb_id, json.dumps({"blocos": len(blocos)}), json.dumps(blocos),
                     time.strftime("%Y-%m-%dT%H:%M:%S")))

        # ---- 2) o gravado EM TERRA do CLIENTE: uma transmissao encerrada com gravacao
        fim = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(agora))
        ini = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(agora - 180))
        con.execute("""INSERT OR REPLACE INTO transmissoes (id,seq,embarcacao_id,camera_id,fluxo_id,
                        usuario_email,segundos_max,criada_em,batimento_em,termina_em,encerrada_em,
                        estado,motivo,gravando)
                       VALUES (?,0,?,'radar-01','radar-01','cliente@lecsor.test',900,?,?,?,?,
                               'encerrada','prova da pagina unica',0)""",
                    (TRANS, emb_id, ini, ini, fim, fim))
        (grav / (TRANS + ".mp4")).write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"terra" * 3000)
        con.execute("""INSERT OR REPLACE INTO gravacoes (transmissao_id,embarcacao_id,usuario_email,
                        camera_id,comecou_em,bytes,segundos,pronta_em,avisada_em,baixada_em,apagada_em)
                       VALUES (?,?,'cliente@lecsor.test','radar-01',?,?,180,?,'','','')""",
                    (TRANS, emb_id, ini, (grav / (TRANS + ".mp4")).stat().st_size, fim))
        con.commit()
        con.close()

        with sync_playwright() as pw:
            nav = pw.chromium.launch(executable_path=_chromium() or None)
            pag = nav.new_context(viewport={"width": 1500, "height": 950}).new_page()
            erros: list[str] = []
            pag.on("pageerror", lambda e: erros.append(str(e)))
            entrar(pag, base, "cliente@lecsor.test")

            print("== 1. o menu do cliente")
            menu = pag.inner_text(".lateral")
            checar("existe UM item de menu 'Gravações'", menu.count("Gravações") == 1, menu[:200])
            checar("nao existe mais o item separado do radar/HD gravado",
                   pag.locator('.lateral .item[data-tela="radar_hd"]').count() == 0
                   and "Radar de óleo (HD)" not in menu and "Imagens gravadas a bordo" not in menu,
                   menu[:200])

            print()
            print("== 2. UM caminho só: o DIA (o filtro 'de…até' e os atalhos saíram)")
            pag.click('.lateral .item[data-tela="gravacoes"]')
            pag.wait_for_selector("#hd-filtro:not(.oculto)", timeout=25000)
            pag.wait_for_selector("#hd-linha-do-dia:not(.oculto)", timeout=25000)
            checar("o DIA se escolhe sem digitar: passo anterior, campo de data, passo seguinte e 'hoje'",
                   pag.locator("#hd-dia-antes").count() == 1 and pag.locator("#hd-de-data").count() == 1
                   and pag.locator("#hd-dia-depois").count() == 1 and pag.locator("#hd-hoje").count() == 1)
            checar("a tela NAO tem mais o filtro 'de…até' (nem listas de hora/minuto, nem atalhos)",
                   pag.locator("#hd-de-hora").count() == 0 and pag.locator("#hd-de-min").count() == 0
                   and pag.locator("#hd-ate-data").count() == 0 and pag.locator("#hd-filtrar").count() == 0
                   and pag.locator("#hd-tudo").count() == 0 and pag.locator("#hd-atalhos").count() == 0
                   and pag.locator('#hd-filtro input[type="datetime-local"]').count() == 0)
            pag.wait_for_selector("#ldd-fita .ldd-faixa", timeout=25000)
            checar("a LINHA DO TEMPO (o DVR) esta' na pagina — a FITA CONTINUA e' ela que escolhe o trecho",
                   pag.locator("#hd-linha-do-dia").is_visible()
                   and pag.locator("#ldd-trilha").count() == 1
                   and pag.locator("#ldd-fita .ldd-faixa").count() >= 1
                   and pag.locator("#ldd-zoom .pil").count() == 6)

            print()
            print("== 3. UM bloco só, e é o do CLIENTE (a lista 'Gravado a bordo' saiu)")
            # FEATURE 013 (dono, 02/12/2026: "falta a aba de linha do tempo que é a inicial da tela de
            # gravações"): a tela abre na aba "Linha do tempo" (a fita) e a lista do cliente passou a viver
            # na aba "Gravado ao Vivo" — o teste vai até ela antes de medir o bloco.
            pag.click('#grav-abas [data-aba="vivo"]')
            pag.wait_for_selector("section.bloco-gravacao", timeout=25000)
            pag.wait_for_timeout(1200)
            blocos_tela = pag.locator("section.bloco-gravacao")
            checar("a pagina desenha UM bloco de tabela", blocos_tela.count() == 1,
                   f"{blocos_tela.count()} bloco(s)")
            if blocos_tela.count() >= 1:
                corpo = blocos_tela.nth(0).inner_text()
                checar("o bloco e' o das gravacoes do CLIENTE (o cartao do 'Gravado ao Vivo')",
                       "Gravado ao Vivo" in corpo, corpo[:160].replace("\n", " | "))
                checar("a lista 'Gravado a bordo' NAO existe mais na tela",
                       "Gravado a bordo" not in pag.inner_text("#palco"))
                linhas = blocos_tela.nth(0).locator("tbody tr")
                checar("o bloco lista a gravacao das transmissoes", linhas.count() == 1,
                       f"{linhas.count()} linha(s)")
                baixar = blocos_tela.nth(0).locator('a[href*="/api/gravacoes/"]')
                checar("a gravacao do cliente tem o link de baixar",
                       baixar.count() == 1 and "baixar" in baixar.first.inner_text().lower())

            print()
            print("== 4. o passo de dia anda de verdade (e o 'hoje' volta)")
            de_hoje = pag.input_value("#hd-de-data")
            pag.click("#hd-dia-antes")
            pag.wait_for_timeout(600)
            ontem = pag.input_value("#hd-de-data")
            checar("o passo '‹' levou para o dia anterior (o campo mostra o dia em foco)",
                   ontem == time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400)),
                   f"{de_hoje!r} -> {ontem!r}")
            checar("a linha do tempo passou a mostrar o dia anterior",
                   pag.locator("#ldd-dia").inner_text()
                   == time.strftime("%d/%m/%Y", time.localtime(time.time() - 86400)),
                   pag.locator("#ldd-dia").inner_text())
            pag.click("#hd-hoje")
            pag.wait_for_timeout(600)
            checar("o 'hoje' volta para o dia corrente (o campo mostra o dia em foco, como no print)",
                   pag.input_value("#hd-de-data") == time.strftime("%Y-%m-%d")
                   and pag.locator("#ldd-dia").inner_text() == time.strftime("%d/%m/%Y"),
                   f"{pag.input_value('#hd-de-data')!r}")

            print()
            print("== 5. a tela não pisca (o ciclo de 5 s não remonta o palco)")
            pag.evaluate("() => { const p = document.querySelector('#palco'); p.dataset.marca = 'x'; }")
            pag.wait_for_timeout(6500)
            checar("o palco sobrevive ao ciclo de atualização (não foi remontado à toa)",
                   pag.evaluate("() => document.querySelector('#palco').dataset.marca") == "x")
            checar("e o bloco do cliente continua lá", pag.locator("section.bloco-gravacao").count() == 1,
                   f"{pag.locator('section.bloco-gravacao').count()}")

            print()
            print("== 6. as outras telas de tabela continuam funcionando")
            pag.click('.lateral .item[data-tela="cameras"]')
            pag.wait_for_selector("#palco table", timeout=25000)
            checar("a tela 'Câmeras' desenha a tabela depois da troca do montador de tabela",
                   pag.locator("#palco table tbody tr").count() >= 1,
                   f"{pag.locator('#palco table tbody tr').count()}")
            pag.click('.lateral .item[data-tela="gravacoes"]')
            pag.wait_for_selector("section.bloco-gravacao", timeout=25000)
            checar("voltar para 'Gravações' volta com o bloco do cliente",
                   pag.locator("section.bloco-gravacao").count() == 1)
            checar("a página única não tem erro de javascript", not erros, "; ".join(erros)[:200])

            print()
            print("== 7. catalogo vazio DIZ o motivo que o bordo mediu (dono, 26/11/2026)")
            MOTIVO = ("a camera 'Radar de oleo' (tipo radar) nao casou com nenhum dispositivo desta "
                      "maquina; vi: ACER HD User Facing")

            def reabrir_gravacoes(espera: str) -> str:
                """Recarrega a tela e ESPERA o texto chegar — a tela escreve o motivo so' quando o catalogo
                volta do bordo (e ela nunca inventa: enquanto nao chega, fica o texto de 'sem catalogo')."""
                pag.reload(wait_until="networkidle")
                pag.click('.lateral .item[data-tela="gravacoes"]')
                pag.wait_for_selector("#hd-linha-do-dia:not(.oculto)", timeout=25000)
                try:
                    pag.wait_for_function(
                        "() => { const e = document.querySelector('#hd-resumo');"
                        f" return e && e.textContent.includes({json.dumps(espera)}); }}", timeout=25000)
                except Exception:  # noqa: BLE001  (a checagem abaixo mostra o texto que veio)
                    pass
                return pag.locator("#hd-resumo").first.inner_text()

            c8 = sqlite3.connect(str(banco))
            c8.execute("UPDATE hd_catalogo SET resumo=?, blocos='[]', atualizado_em=? WHERE camera_id='radar-01'",
                       (json.dumps({"ligada": True, "dispositivo": "", "motivo": MOTIVO,
                                    "camera_rotulo": "Radar de oleo", "blocos": 0}),
                        time.strftime("%Y-%m-%dT%H:%M:%S")))
            c8.commit()
            c8.close()
            texto = reabrir_gravacoes("não achou o dispositivo")
            checar("sem trecho nenhum, a tela diz o MOTIVO medido a bordo (nao so 'nenhum trecho')",
                   "não achou o dispositivo do radar" in texto and "nao casou" in texto, texto[:170])
            # e com o dispositivo achado (sem motivo) volta ao texto antigo — o motivo so' aparece medido
            c8 = sqlite3.connect(str(banco))
            c8.execute("UPDATE hd_catalogo SET resumo=? WHERE camera_id='radar-01'",
                       (json.dumps({"ligada": True, "dispositivo": "@device_pnp_usb\\vid_345f&pid_2131",
                                    "dispositivo_origem": "tipo", "camera_rotulo": "Radar de oleo",
                                    "blocos": 0}),))
            c8.commit()
            c8.close()
            texto = reabrir_gravacoes("publicou o catálogo")
            checar("com o dispositivo achado a tela NAO inventa problema (volta ao texto do catalogo vazio)",
                   "não achou o dispositivo" not in texto and "publicou o catálogo" in texto, texto[:170])

            print()
            print("== 8. O BORDO AVISA QUE ESTA' GRAVANDO BLOCO QUE NAO ABRE (dono, 30/11/2026 · D4)")
            # o proprio bordo mede o `avcC` do ultimo bloco que fechou e publica a MEDIDA no resumo.
            c8 = sqlite3.connect(str(banco))
            c8.execute("UPDATE hd_catalogo SET resumo=?, blocos=?, atualizado_em=? WHERE camera_id='radar-01'",
                       (json.dumps({"blocos": len(blocos), "bloco_ilegivel": {
                           "arquivo": blocos[0]["arquivo"], "avcC": 8, "em": blocos[0]["inicio"],
                           "motivo": ("o computador de captura esta' gravando blocos que NAO ABREM (o `avcC` "
                                      "do mp4 saiu vazio, sem SPS/PPS): este app de captura precisa do "
                                      "instalador 0.34.0 — o que ja' esta' gravado nao tem conserto")}}),
                        json.dumps(blocos), time.strftime("%Y-%m-%dT%H:%M:%S")))
            c8.commit()
            c8.close()
            texto = reabrir_gravacoes("NAO ABREM")
            checar("a tela avisa que o bordo esta' gravando bloco que nao abre (com o motivo MEDIDO)",
                   "NAO ABREM" in texto, texto[:170])
            conta = pag.locator("#ldd-conta").inner_text()
            checar("o cabecalho da linha do tempo tambem carrega o aviso", "não abrem" in conta, conta[:170])
            c8 = sqlite3.connect(str(banco))            # devolve o banco como estava (3 trechos)
            c8.execute("UPDATE hd_catalogo SET resumo=?, blocos=? WHERE camera_id='radar-01'",
                       (json.dumps({"blocos": len(blocos)}), json.dumps(blocos)))
            c8.commit()
            c8.close()

            print()
            print("== 9. O TRECHO CONTÍNUO: o cliente ARRASTA na fita e baixa UM arquivo (dono, 30/11/2026)")
            # O dono: "no cliente, gravações, não quero por blocos, preciso que seja contínuo". A escolha
            # de minutos SAIU: o cliente ARRASTA na fita contínua e marca o trecho; o botão manda o pedido
            # ao bordo e a tela conta quantos minutos chegaram. (A junção dos blocos num MP4 é provada em
            # tests/test-intervalo-continuo.py.)
            pag.click('.lateral .item[data-tela="gravacoes"]')
            pag.wait_for_selector("#ldd-fita .ldd-faixa", timeout=25000)
            # 0.41.0: a fita abre em 20 min; o arraste abaixo usa a fracao do DIA inteiro — volta 24h.
            pag.click('#ldd-zoom .pil[data-janela="1440"]')
            pag.wait_for_timeout(250)
            campo = pag.locator("#ldd-campo")
            campo.scroll_into_view_if_needed()
            caixa = campo.bounding_box()
            agora_min = time.localtime(agora).tm_hour * 60 + time.localtime(agora).tm_min
            ym = caixa["y"] + caixa["height"] / 2
            x1 = caixa["x"] + caixa["width"] * max(0.0, (agora_min - 2) / 1440.0)
            x2 = caixa["x"] + caixa["width"] * min(1.0, (agora_min + 2) / 1440.0)
            pag.mouse.move(x1, ym)
            pag.mouse.down()
            pag.mouse.move(x2, ym, steps=8)
            pag.mouse.up()
            try:
                pag.wait_for_selector("#ldd-intervalo:not(.oculto)", timeout=25000)
            except Exception:  # noqa: BLE001  (a checagem abaixo mostra o que veio)
                pass
            texto_int = pag.locator("#ldd-intervalo").inner_text()
            checar("o trecho marcado na fita aparece com o 'de → até' e os minutos",
                   "Trecho marcado" in texto_int and "min" in texto_int, texto_int[:120])
            botao = pag.locator("#ldd-intervalo button", has_text="baixar")
            checar("o botão é UM só: baixar o trecho (não N blocos)",
                   botao.count() == 1 and botao.first.is_enabled(), texto_int[:120])
            botao.first.click()
            pag.wait_for_timeout(2500)
            estado = pag.locator("#ldd-intervalo .ldd-int-estado").inner_text()
            checar("o pedido do trecho vai ao BORDO e a tela diz quantos minutos chegaram",
                   ("juntando" in estado or "pronto" in estado) and "minuto" in estado, estado)
            c9 = sqlite3.connect(str(banco))
            c9.row_factory = sqlite3.Row
            p9 = c9.execute("SELECT arquivo,estado FROM hd_pedidos WHERE camera_id='radar-01'").fetchall()
            c9.close()
            checar("o pedido do intervalo entrou no canal do bordo (hd_pedidos)",
                   len(p9) >= 1 and all(x["arquivo"].startswith("bloco-") for x in p9),
                   f"{len(p9)} pedido(s)")
            checar("e não há erro de javascript na página do intervalo", not erros, "; ".join(erros)[:200])

            nav.close()
    finally:
        api.terminate()

    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("OK — 'Gravações' é UMA página e UM caminho: o dia, a linha do tempo (DVR) e as gravações do "
          "cliente embaixo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
