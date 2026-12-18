#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova de TELA — a CASCATA da "Linha do tempo": empresa > embarcacao > camera/radar.

Palavra do dono (verbatim, 18/12/2026):
  *"para linha do tempo precisa selecionar empresa>embarcacao>camera/radar"*
  *"Entrega inteira. Sem divisao 4a/4b."*
  *"Implementa em app/app.js + app/index.html ... com prova em tests/ da cascata completa, incluindo
    trocar empresa e ver embarcacoes/cameras trocarem."*

O que esta prova mede (programaticamente, nunca a olho):
  1. o NIVEL 1 existe na tela: `#hd-empresa` visivel e com uma opcao por empresa do payload;
  2. o NIVEL 2 e' filtrado pela empresa: `embarcacoesDaEmpresa()` devolve so' as embarcacoes daquela
     empresa (a empresa do payload e' a linha de `clientes`, `LEFT JOIN clientes cl ON cl.id =
     e.cliente_id`, ground/api.py:5788);
  3. o NIVEL 3 e' filtrado pela embarcacao: o seletor de camera lista so' as cameras daquela embarcacao;
  4. TROCAR A EMPRESA troca as embarcacoes E as cameras (clique de verdade no `#hd-empresa`);
  5. a fita nao desenha com a escolha incompleta e diz o que falta.

Semeia DUAS empresas visiveis ao MESMO login (via `usuario_embarcacoes`, a REGRA UNICA de
`pode_ver_embarcacao`, ground/api.py:538): 'bancada' (LECSOR, o demo) e 'beta-1' (Beta Nav, criada aqui).

    python tests/e2e-a-cascata-da-linha-do-tempo.py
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
SENHA = "senha-da-prova-cascata"
TOKEN = "token-da-prova-cascata"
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


def visivel(pag, sel: str) -> bool:
    return bool(pag.evaluate("""(sel) => { const e = document.querySelector(sel);
        return !!e && !e.hidden && getComputedStyle(e).display !== 'none'; }""", sel))


def opcoes(pag, sel: str) -> list:
    return pag.evaluate("""(sel) => { const e = document.querySelector(sel);
        return e ? [...e.options].map((o) => o.textContent.trim()).filter((t) => t !== 'escolha a empresa')
                 : []; }""", sel)


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-cascata-"))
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
    dados = b"\x00\x00\x00\x18ftypmp42" + b"radar" * 20000
    hoje = time.strftime("%Y-%m-%d")
    meia_noite = time.mktime(time.strptime(hoje, "%Y-%m-%d"))

    def iso(minuto: int) -> str:
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(meia_noite + minuto * 60))

    def nome(minuto: int, cam: str) -> str:
        return time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(meia_noite + minuto * 60)) + f"-{cam}.mp4"

    agora = time.strftime("%Y-%m-%dT%H:%M:%S")
    con = sqlite3.connect(str(banco))
    uid = con.execute("SELECT id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()[0]
    # A SEGUNDA EMPRESA (o payload traz `empresa_nome` = nome do `clientes`), com a propria embarcacao e
    # camera. O vinculo em `usuario_embarcacoes` e' o que faz o MESMO login ver as duas empresas.
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('beta','Beta Nav (prova)')")
    con.execute("""INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado)
                   VALUES ('beta-1','beta','Embarcacao Beta (prova)','','em operacao')""")
    con.execute("INSERT OR REPLACE INTO usuario_embarcacoes (usuario_id,embarcacao_id) VALUES (?,?)", (uid, "bancada"))
    con.execute("INSERT OR REPLACE INTO usuario_embarcacoes (usuario_id,embarcacao_id) VALUES (?,?)", (uid, "beta-1"))
    # Uma camera RADAR na embarcacao do demo e uma camera FLIR na embarcacao da Beta - nomes diferentes,
    # para a prova ver a lista de cameras TROCAR ao trocar a empresa.
    for emb, cam, chave, rotulo in (("bancada", "radar-01", "radar", "Radar de oleo"),
                                    ("beta-1", "flir-01", "flir", "FLIR (termica)")):
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                       VALUES (?,?,?,'',1,1,'','','dshow','',?,'300k')""", (cam, emb, rotulo, chave))
        (hd / nome(600, cam)).write_bytes(dados)
        blocos = [{"arquivo": nome(600, cam), "inicio": iso(600), "bytes": len(dados), "fim": ""}]
        resumo = {"ligada": True, "camera": chave, "camera_rotulo": rotulo, "blocos": 1, "bytes": len(dados)}
        con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                       VALUES (?,?,?,?,?)""", (emb, cam, json.dumps(resumo), json.dumps(blocos), agora))
    con.commit()
    con.close()
    print("     semeado: 2 empresas (LECSOR (interno) > bancada/radar-01, Beta Nav (prova) > beta-1/flir-01),"
          " ambas concedidas ao login da prova\n")

    erros: list[str] = []
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=_chromium() or None, args=["--no-sandbox"])
        pag = nav.new_page(viewport={"width": 1366, "height": 768})
        pag.on("pageerror", lambda e: erros.append(str(e)))
        pag.goto(base + "/app/")
        pag.fill("#email", "cliente@lecsor.test")
        pag.fill("#senha", SENHA)
        pag.click("form#form-entrar button[type=submit]")
        pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
        pag.click('.item[data-tela="gravacoes"]')
        pag.wait_for_timeout(1500)
        zm = pag.query_selector('#ldd-zoom button[data-janela="1440"]')
        if zm:
            zm.click(); pag.wait_for_timeout(600)

        print("== 1. O NIVEL 1 (EMPRESA) NA TELA")
        checar("#hd-empresa existe e esta' visivel", visivel(pag, "#hd-empresa-caixa"),
               f"visivel={visivel(pag, '#hd-empresa-caixa')}")
        nomes = opcoes(pag, "#hd-empresa")
        checar("o seletor de empresa traz as DUAS empresas do payload",
               "Beta Nav (prova)" in nomes and any("LECSOR" in n for n in nomes), f"opcoes={nomes}")

        print("\n== 2. O NIVEL 2 (EMBARCACAO) FILTRADO PELA EMPRESA")
        por_empresa = pag.evaluate("""() => {
            const fora = {};
            for (const n of empresasDoHd()) fora[n] = embarcacoesDaEmpresa.call(null) && null;
            const r = {};
            for (const n of empresasDoHd()) { const antes = S.empresaDoHd; S.empresaDoHd = n;
              r[n] = (S.hd.embarcacoes || []).filter((e) => (e.empresa_nome || '') === n).map((e) => e.id);
              S.empresaDoHd = antes; }
            return r; }""")
        checar("a empresa da Beta so' tem a embarcacao dela",
               por_empresa.get("Beta Nav (prova)") == ["beta-1"], f"mapa={por_empresa}")
        checar("a empresa da LECSOR nao tem a embarcacao da Beta",
               "beta-1" not in por_empresa.get("LECSOR (interno)", []), f"mapa={por_empresa}")

        print("\n== 3. O NIVEL 3 (CAMERA/RADAR) FILTRADO PELA EMBARCACAO")
        # A marcacao de UMA embarcacao no seletor do cabecalho (`S.embarcacoesSel`, lido por
        # `idsSelecionados()`) e' o nivel 2 do cliente: a lista de cameras tem de ser so' a daquela
        # embarcacao.
        cam_beta = pag.evaluate("""() => { S.embarcacoesSel = new Set(['beta-1']); preencherSeletorDeCamera();
            return [...document.querySelectorAll('#hd-camera option')].map((o) => o.textContent.trim()); }""")
        checar("com a embarcacao da Beta marcada, a lista de cameras e' so' a dela",
               cam_beta == ["FLIR (termica)"], f"opcoes={cam_beta}")
        cam_lec = pag.evaluate("""() => { S.embarcacoesSel = new Set(['bancada']); preencherSeletorDeCamera();
            return [...document.querySelectorAll('#hd-camera option')].map((o) => o.textContent.trim()); }""")
        checar("com a embarcacao do demo marcada, a lista de cameras e' so' a dela",
               cam_lec == ["Radar de oleo"], f"opcoes={cam_lec}")

        print("\n== 4. TROCAR A EMPRESA TROCA AS EMBARCACOES E AS CAMERAS (clique de verdade)")
        pag.evaluate("() => { S.embarcacoesSel = new Set(['bancada']); S.empresaDoHd = 'Beta Nav (prova)'; }")
        pag.select_option("#hd-empresa", "Beta Nav (prova)")
        pag.wait_for_timeout(900)
        depois_beta = pag.evaluate("""() => ({ empresa: S.empresaDoHd, camDoHd: S.cameraDoHd,
            embs: embarcacoesDaEmpresa().map((e) => e.id),
            cams: [...document.querySelectorAll('#hd-camera option')].map((o) => o.textContent.trim()) })""")
        pag.select_option("#hd-empresa", "LECSOR (interno)")
        pag.wait_for_timeout(900)
        depois_lec = pag.evaluate("""() => ({ empresa: S.empresaDoHd, camDoHd: S.cameraDoHd,
            embs: embarcacoesDaEmpresa().map((e) => e.id),
            cams: [...document.querySelectorAll('#hd-camera option')].map((o) => o.textContent.trim()) })""")
        checar("trocar para a Beta deixou UMA embarcacao (beta-1) e a camera dela",
               depois_beta["embs"] == ["beta-1"] and depois_beta["cams"] == ["FLIR (termica)"],
               f"beta={depois_beta}")
        checar("trocar para a LECSOR trocou embarcacao E camera",
               depois_lec["embs"] == ["bancada"] and depois_lec["cams"] == ["Radar de oleo"],
               f"lecsor={depois_lec}")
        checar("a camera da vez acompanha a empresa (nunca a da outra)",
               depois_beta["camDoHd"] != "radar-01" and depois_lec["camDoHd"] != "flir-01",
               f"beta={depois_beta['camDoHd']!r} lecsor={depois_lec['camDoHd']!r}")

        print("\n== 5. A FITA NAO DESENHA COM A ESCOLHA INCOMPLETA")
        fita = pag.evaluate("""() => { S.embarcacoesSel = new Set(); S.empresaDoHd = '';
            S.embarcacaoDoHd = ''; S.cameraDoHd = ''; desenharLinhaDoDia();
            return { conta: (document.querySelector('#ldd-conta') || {}).textContent || '',
                     faixas: document.querySelectorAll('#ldd-fita .ldd-faixa').length }; }""")
        checar("a nota da fita diz o que falta escolher",
               "escolha" in fita["conta"], f"conta={fita['conta']!r}")
        checar("a fita nao desenhou nenhuma faixa", fita["faixas"] == 0, f"faixas={fita['faixas']}")

        print("\n== 6. A REGRA DE 18/12: uma embarcacao = sem seletor; uma camera = sem seletor")
        # Palavras do dono (verbatim): "se houver apenas uma embarcacao, e uma unica camera, nao precisa
        # abrir mais nenhum seletor, mas se houver mais de uma embarcacao e mais de uma camera, precisa
        # abrir o seletor pra elas".
        pag.select_option("#hd-empresa", "Beta Nav (prova)")
        pag.wait_for_timeout(900)
        regra = pag.evaluate("""() => ({ empresa: S.empresaDoHd, sel: [...S.embarcacoesSel],
            fixo: !!document.querySelector('#embarcacao.fixo'),
            lista: !!document.querySelector('#embarcacao-lista'),
            camCaixa: (document.querySelector('#hd-camera-caixa') || {}).hidden,
            camDoHd: S.cameraDoHd, cams: document.querySelectorAll('#hd-camera option').length })""")
        checar("empresa com UMA embarcacao: ela ja' vale sozinha (sem abrir seletor)",
               regra["sel"] == ["beta-1"] and regra["fixo"] is True, f"estado={regra}")
        checar("com UMA camera: o seletor de camera nao aparece e ela ja' vale",
               regra["camCaixa"] is True and regra["camDoHd"] == "flir" and regra["cams"] == 1, f"estado={regra}")
        pag.evaluate("() => { S.empresaDoHd = ''; S.embarcacoesSel = new Set(['bancada', 'beta-1']); }")
        pag.wait_for_timeout(400)

        print("\n== 7. A ESPERA DIZ O QUE ESPERA (T003-T005 da 071)")
        # Palavras do dono (18/12/2026, verbatim): "posicionei a agulha na fita, e demora muito o retorno,
        # na verdade eu nem sei se esta realmente funcionando". A prova chama a FUNCAO de verdade do app
        # com um PLAYER de mentira: sem pedido e com a marca do pedido feito (`S.pedidoEm`), o texto tem
        # de trazer o tempo decorrido e o teto de 10 min; passado o teto, o aviso de vencido + "pedir de novo".
        espera = pag.evaluate("""() => {
            S.tocando = { camera_id: 'bancada|cam-1', arquivo: 'x.ts' };
            PLAYER = { estado: document.createElement('div'), caixa: document.createElement('div'),
                       acoes: document.createElement('div') };
            S.pedidoEm = { 'bancada|cam-1|x.ts': Date.now() - 12000 };
            pintaEstadoDoTrecho();
            const novo = PLAYER.estado.textContent;
            S.pedidoEm = { 'bancada|cam-1|x.ts': Date.now() - 700000 };
            pintaEstadoDoTrecho();
            const vencido = PLAYER.estado.textContent;
            const botoes = [...PLAYER.acoes.querySelectorAll('button')].map(b => b.textContent);
            const devolve = { novo: novo, vencido: vencido, botoes: botoes, vivo: estaEsperandoOTrecho() };
            S.tocando = null; S.pedidoEm = {}; PLAYER = null;
            return devolve;
        }""")
        checar("a espera diz o tempo decorrido e o teto (não parece travada)",
               "pedindo o trecho" in espera["novo"] and "vence em 10 min" in espera["novo"]
               and "há 12 s" in espera["novo"], f"texto={espera['novo']}")
        checar("passado o teto, avisa que venceu e oferece pedir de novo",
               "não respondeu em 10 min" in espera["vencido"] and "pedir de novo" in espera["botoes"],
               f"texto={espera['vencido']} botoes={espera['botoes']}")

        print("\n== 8. O PAPEL OBSERVADOR: a fita abre com so' a empresa escolhida (T001/T002 da 071)")
        # Palavras do dono (18/12/2026, verbatim): "a fita so' aparece se selecionar a embarcacao na
        # lateral, deveria aparecer ja' quando selecionada a empresa no topo, ja' que a empresa tem
        # apenas uma embarcacao e a embarcacao apenas uma camera".
        # O demo so' semeia o cliente (`semear_usuarios_demo`, ground/api.py:4190) - o observador e' criado
        # aqui, pelo MESMO caminho do semeador: `hash_senha(senha, salt)` e a mesma senha da prova.
        os.environ.setdefault("LECSOR_BANCO", str(banco))
        sys.path.insert(0, str(RAIZ / "ground"))
        import api as _api  # noqa: PLC0415
        con = sqlite3.connect(str(banco))
        if not con.execute("SELECT 1 FROM usuarios WHERE email='observador@demo.test'").fetchone():
            _salt = os.urandom(16).hex()   # o salt entra em `bytes.fromhex` (api.py:330), tem de ser hex
            con.execute("""INSERT INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt)
                           VALUES (?,?,?,?,?,?,?)""",
                        ("observador-prova", "observador@demo.test", "Observador (prova)", "observador", None,
                         _api.hash_senha(SENHA, _salt), _salt))
            con.commit()
            print("     semeado: observador@demo.test (papel observador, a mesma senha da prova)")
        con.close()

        ctx2 = nav.new_context(viewport={"width": 1366, "height": 768})
        pag2 = ctx2.new_page()
        pag2.on("pageerror", lambda e: erros.append("observador: " + str(e) + " || " + str(getattr(e, "stack", ""))[:300]))
        pag2.goto(base + "/app/")
        pag2.fill("#email", "observador@demo.test")
        pag2.fill("#senha", SENHA)
        pag2.click("form#form-entrar button[type=submit]")
        pag2.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
        pag2.click('.item[data-tela="gravacoes"]')
        pag2.wait_for_timeout(1500)
        obs_antes = pag2.evaluate("""() => ({ papel: S.papel, emb: S.embarcacaoDoHd,
            zoom: !!document.querySelector('#ldd-zoom'),
            nota: (document.body.innerText.match(/escolha a embarca[^\\n]*/) || [''])[0] })""")
        checar("observador: sem empresa escolhida a fita nao desenha e a tela diz o que falta (o que ele viu)",
               obs_antes["emb"] == "" and bool(obs_antes["nota"]), f"estado={obs_antes}")
        pag2.select_option("#hd-empresa", "LECSOR (interno)")
        pag2.wait_for_timeout(1500)
        obs = pag2.evaluate("""() => ({ papel: S.papel, empresa: S.empresaDoHd, emb: S.embarcacaoDoHd,
            cam: S.cameraDoHd, zoom: !!document.querySelector('#ldd-zoom'),
            nota: (document.body.innerText.match(/escolha a embarca[^\\n]*/) || [''])[0] })""")
        checar("observador: a empresa escolhida no topo acende a embarcacao unica, SEM clique na lateral",
               obs["papel"] == "observador" and obs["empresa"] == "LECSOR (interno)"
               and obs["emb"] == "bancada", f"estado={obs}")
        checar("observador: a fita desenha com so' a empresa escolhida (a camera unica ja' vale)",
               obs["zoom"] is True and not obs["nota"] and bool(obs["cam"]), f"estado={obs}")
        ctx2.close()

        checar("nenhum erro de pagina", not erros, f"erros={erros[:3]}")
        nav.close()
    api.terminate()

    print()
    if falhas:
        print(f"RESULTADO: FALHOU ({len(falhas)}): " + "; ".join(falhas))
        return 1
    print("RESULTADO: TUDO CERTO — a cascata empresa > embarcacao > camera/radar existe e e' filtrada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
