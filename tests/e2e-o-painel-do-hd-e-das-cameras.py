#!/usr/bin/env python3
"""O PAINEL DO HD E DAS CAMERAS QUE GRAVAM, NA TELA DO ADMIN (026) — prova de ponta a ponta.

Dono (07/12/2026), com um print da tela: "UI horrivel! esta' tudo muito baguncado, precisa melhorar esse
design". No print, o painel do HD vivia DENTRO de uma `.linha-form` — um grid auto-fit de 190px — e cada
rotulo, cada checkbox e cada nota virava uma COLUNA: o caminho longo do disco vazava por cima do rotulo
vizinho e a lista de cameras ficava solta num cartao vazio. Aqui a prova que trava o defeito:

  1) o painel e' DOIS cartoes (o disco/cota e as cameras), nao uma coluna solta da linha-form;
  2) os dois cartoes NAO se sobrepoem (nem o cartao com o texto do vizinho);
  3) cada camera tem o NOME visivel (a largura do rotulo e' > 0 — no defeito o texto saia com largura 0);
  4) a lista tem uma linha por camera cadastrada, e a cota tem o seu campo;
  5) sem erro de javascript.

    python tests/e2e-o-painel-do-hd-e-das-cameras.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import pathlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]
falhas: list[str] = []
TOKEN = "token-de-ingestao-do-teste"
EMB = "bancada"
SENHA = "senha-do-admin-de-teste"
CAMS = [("cam-1", "USB Video (1)", "camera"), ("cam-2", "Radar de Óleo", "radar"),
        ("cam-3", "USB Video (2)", "camera"), ("cam-4", "AFN-USB", "camera"),
        ("cam-5", "gravador-cam-radar-de-teste", "radar"), ("cam-6", "vivo-flag-1901", "camera"),
        ("cam-7", "ACER HD User Facing", "camera")]


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def nota(texto):
    print("     " + texto)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(metodo, url, corpo=None, cookie="", token=""):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    cab = {"Content-Type": "application/json"} if dados else {}
    if cookie:
        cab["Cookie"] = f"sessao={cookie}"
    if token:
        cab["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=dados, method=metodo, headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=60) as f:
            b = f.read()
            return f.status, (json.loads(b) if b else {})
    except urllib.error.HTTPError as e:
        b = e.read()
        try:
            return e.code, json.loads(b or b"{}")
        except Exception:  # noqa: BLE001
            return e.code, {}


def sobe_api(banco: pathlib.Path, porta: int, env_extra: dict):
    env = dict(os.environ)
    env["LECSOR_BANCO"] = str(banco)
    env["PYTHONIOENCODING"] = "utf-8"
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_DESTINO_SRT", "LECSOR_LADO_TERRA_API", "LECSOR_EMBARCACAO"):
        env.pop(k, None)
    env.update(env_extra)
    log = (banco.parent / f"api-{porta}.log").open("wb")
    proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                            cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(80):
        if proc.poll() is not None:
            raise RuntimeError("a API saiu: "
                               + (banco.parent / f"api-{porta}.log").read_text(errors="replace")[-700:])
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/saude", timeout=3):
                return proc
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    raise RuntimeError("a API nao subiu")


def sessao_de(con, uid, email, papel):
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,interacoes,ativo)
                   VALUES (?,?,?,?,?,?,?,200000,1)""", (uid, email, uid, papel, None, senha, salt))
    tok = "tok-" + uid
    exp = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)).isoformat(timespec="seconds")
    con.execute("INSERT OR REPLACE INTO sessoes (token,usuario_id,expira_em,user_agent) VALUES (?,?,?,?)",
                (tok, uid, exp, "teste"))
    con.commit()
    return tok


def executa(banco, sql, args=()):
    con = sqlite3.connect(str(banco))
    try:
        con.execute(sql, args)
        con.commit()
    finally:
        con.close()


def todos(banco, sql, args=()):
    con = sqlite3.connect(str(banco))
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, args).fetchall()]
    finally:
        con.close()


def _chromium() -> str | None:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    achados = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(achados[0]) if achados else None


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-hdpainel-"))
    p_terra = porta_livre()
    terra_db = tmp / "terra.db"
    procs: list = []
    try:
        base = f"http://127.0.0.1:{p_terra}"
        procs.append(sobe_api(terra_db, p_terra, {"LECSOR_LADO_TERRA_API": base,
                                                  "LECSOR_BIND": "127.0.0.1", "LECSOR_TOKEN_INGESTAO": TOKEN}))
        executa(terra_db, "INSERT OR REPLACE INTO clientes (id,nome) VALUES ('lecsor','LECSOR')")
        executa(terra_db, "INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,'lecsor','Bancada de testes')", (EMB,))
        for cid, rotulo, tipo in CAMS:
            executa(terra_db, """INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,tipo)
                                 VALUES (?,?,?,?, '',1,?)""", (cid, EMB, rotulo, cid, tipo))
        # O CATALOGO DO HD (032/Fase 3): o cartao do admin dizia so' o DESEJO (a caixa marcada). O bordo
        # publica o catalogo POR CAMERA; aqui a `cam-1` esta' gravando e o radar (`cam-2`) esta' ligado
        # mas sem bloco — as outras nao tem medida, e o rotulo tem de dizer exatamente isso.
        agora = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        executa(terra_db, """INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,indice,atualizado_em)
                             VALUES (?,?,?, '[]','',?)""",
                (EMB, "cam-1", json.dumps({"ligada": True, "gravando": True}), agora))
        executa(terra_db, """INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,indice,atualizado_em)
                             VALUES (?,?,?, '[]','',?)""",
                (EMB, "cam-2", json.dumps({"ligada": True, "gravando": False}), agora))
        con = sqlite3.connect(str(terra_db))
        admin = sessao_de(con, "adm-hd", "admin@lecsor.test", "admin")
        con.close()
        # o retrato de saude do bordo e' quem DIZ os discos ao admin (sem ele, o painel so' tem o aviso)
        retrato = {"maquina": "pc-de-teste",
                   "versao_app": (RAIZ / "VERSION").read_text(encoding="utf-8").strip(),
                   "discos": [{"nome": "hd do radar",
                               "caminho": "C:\\Users\\EngenhariaGoogleMari\\AppData\\Local\\Programs\\LECSOR\\resources\\servidor\\ground\\gravacoes\\hd",
                               "usado_pct": 72.3, "livre_gb": 141.7, "total_gb": 510.9, "gravando": False}],
                   "ffmpeg": {"presente": True}, "agente": {"laco_vivo": True, "idade_s": 3},
                   "mediamtx": {"ativo": True, "caminhos": 1},
                   "banco": {"ok": True, "erros_24h": 0, "pedidos_pendentes": 0}}
        st, _ = pedir("POST", base + "/api/saude-do-bordo", {"embarcacao_id": EMB, "retrato": retrato}, token=TOKEN)
        exigir(st == 200, f"o bordo reporta o retrato com o disco (HTTP {st})")

        from playwright.sync_api import sync_playwright
        erros: list[str] = []
        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=_chromium())
            pag = nav.new_page(viewport={"width": 1440, "height": 900})
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.goto(base + "/admin")
            pag.fill("#email", "admin@lecsor.test")
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            pag.click('button.item[data-tela="empresas"]')
            pag.wait_for_selector(".cartao-empresa", timeout=20000)
            for i in range(pag.locator(".cartao-empresa").count()):
                pag.locator(".cartao-empresa").nth(i).locator("text=Abrir").first.click()
                try:
                    pag.wait_for_selector('.cartao-embarcacao[data-emb="%s"]' % EMB, timeout=8000)
                    break
                except Exception:  # noqa: BLE001
                    pag.click('button.item[data-tela="empresas"]')
                    pag.wait_for_selector(".cartao-empresa", timeout=10000)
            pag.wait_for_selector(".hd-painel", timeout=20000)

            # ---- 1. DOIS cartoes, e o painel nao esta' solto numa coluna da linha-form -------------
            n_cartoes = pag.locator(".hd-painel .hd-cartao").count()
            exigir(n_cartoes == 2, f"o painel tem DOIS cartoes (disco/cota e cameras) — veio {n_cartoes}")
            exigir(pag.locator(".linha-form > .hd-painel").count() == 0,
                   "o painel NAO esta' pendurado como mais uma coluna da `.linha-form`")
            titulos = [t.lower() for t in pag.locator(".hd-painel .hd-cartao .hd-cab strong").all_inner_texts()]
            exigir(any("hd do radar" in t for t in titulos) and any("câmeras" in t for t in titulos),
                   f"os cartoes dizem o que sao: {titulos}")

            # ---- 2. os cartoes nao se sobrepoem (o defeito: o texto do disco por cima do vizinho) --
            caixas = pag.evaluate("""() => [...document.querySelectorAll('.hd-painel .hd-cartao')]
              .map((e) => { const b = e.getBoundingClientRect(); return {x:b.x,y:b.y,w:b.width,h:b.height}; })""")
            sobrepoe = False
            for i in range(len(caixas)):
                for j in range(i + 1, len(caixas)):
                    a, b = caixas[i], caixas[j]
                    if not (a["x"] + a["w"] <= b["x"] + 1 or b["x"] + b["w"] <= a["x"] + 1
                            or a["y"] + a["h"] <= b["y"] + 1 or b["y"] + b["h"] <= a["y"] + 1):
                        sobrepoe = True
            exigir(not sobrepoe, f"os dois cartoes NAO se sobrepoem ({[(round(c['w']), round(c['h'])) for c in caixas]})")

            # ---- 3. cada camera com o NOME VISIVEL (no defeito o rotulo saia com largura 0) --------
            linhas = pag.locator(".hd-cam")
            qtd_db = todos(terra_db, "SELECT id FROM cameras WHERE embarcacao_id = ?", (EMB,))
            exigir(linhas.count() == len(qtd_db),
                   f"a lista tem uma linha por camera do cadastro ({linhas.count()}/{len(qtd_db)})")
            nomes = pag.evaluate("""() => [...document.querySelectorAll('.hd-cam .hd-nome')]
              .map((e) => ({t: e.textContent.trim(), w: Math.round(e.getBoundingClientRect().width)}))""")
            sem_texto = [n for n in nomes if not n["t"]]
            sem_largura = [n for n in nomes if n["w"] < 20]
            exigir(not sem_texto, f"toda linha tem o nome da camera ({len(nomes)} rotulos)")
            exigir(not sem_largura, f"todo nome sai VISIVEL (largura > 20px) — invisiveis: {sem_largura}")
            exigir(all(any(n["t"] == rotulo for n in nomes) for _, rotulo, _ in CAMS),
                   "cada camera cadastrada aparece na lista pelo nome")
            exigir(sum(1 for n in nomes if n["t"] == "Radar de Óleo") == 1, "o radar aparece na lista")

            # ---- 3b. o ESTADO REAL de cada camera no HD (032/Fase 3) --------------------------------
            #      O cartao dizia so' o DESEJO (a caixa marcada). Agora cada camera diz o que o BORDO
            #      publicou no catalogo do HD — e o rotulo do radar pode chegar pelo id OU pelo nome
            #      interno `radar`. Aqui: cam-1 gravando, cam-2 (o radar) ligada sem bloco, o resto sem
            #      medida — e' a medida, nao o desejo.
            pag.wait_for_timeout(900)
            est = pag.evaluate("""() => [...document.querySelectorAll('.hd-cam')].map((e) => {
              const el = e.querySelector('.hd-estado');
              return { rot: ((e.querySelector('.hd-nome') || {}).textContent || '').trim(),
                       est: el ? el.textContent.trim() : null };
            })""")
            porRotulo = {x["rot"]: x["est"] for x in est}
            exigir(len(est) == len(qtd_db) and all(x["est"] for x in est),
                   f"toda camera tem o rotulo do HD ({len(est)}/{len(qtd_db)})")
            exigir(porRotulo.get("USB Video (1)") == "HD: gravando",
                   f"a camera que grava diz 'HD: gravando' (veio {porRotulo.get('USB Video (1)')!r})")
            exigir(porRotulo.get("Radar de Óleo") == "HD: ligada, sem bloco",
                   f"o radar ligado sem bloco diz isso (veio {porRotulo.get('Radar de Óleo')!r})")
            exigir(porRotulo.get("USB Video (2)") == "HD: sem medição",
                   f"a camera sem catalogo diz 'HD: sem medição' (veio {porRotulo.get('USB Video (2)')!r})")

            # ---- 4. a cota tem o seu campo, e o botao de aplicar existe ---------------------------
            exigir(pag.locator("#hd-cota-" + EMB).count() == 1, "o campo da cota aparece no cartao do disco")
            exigir(any("aplicar no PC de captura" in t for t in pag.locator(".hd-acoes button").all_inner_texts()),
                   "a acao de aplicar fica numa linha propria (nao no meio dos campos)")

            # ---- 5. UM lugar por FATO (029 + 029/2): nada repetido no cartao ----------------------
            cont = pag.evaluate("""() => {
              const cx = document.querySelector('.cartao-embarcacao[data-emb="%s"]');
              const txt = (cx ? cx.innerText : '').replace(/\u00a0/g, ' ');
              const em = (sel, sub) => { const e = cx ? cx.querySelector(sel) : null;
                return e ? ((e.innerText || '').toLowerCase().split(sub.toLowerCase()).length - 1) : 0; };
              const conta = (sub) => (txt.toLowerCase().split(sub.toLowerCase()).length - 1);
              return { campo: em('.hd-campo', 'cota de grava\u00e7\u00e3o'), meta: em('.hd-meta', 'cota'),
                       pub: cx ? cx.querySelectorAll('.hd-pub').length : 0, pubIds: em('.hd-pub', 'cam-'),
                       pubDetalhe: em('.hd-pub', 'usando no m\u00e1ximo'), cotaPalavra: conta('cota'),
                       tetoPalavra: conta('teto'), avisoValor: conta('publicado: '),
                       livres: em('.saude-emb', 'livres'), versao: conta('app do pc de captura v') };
            }""" % EMB)
            exigir(cont["campo"] == 1, f"a cota tem UM campo (veio {cont['campo']})")
            exigir(cont["meta"] == 0, f"o cartao do disco NAO repete a cota no meta (veio {cont['meta']})")
            exigir(cont["pub"] == 1, f"a escolha tem UMA linha de publicacao (veio {cont['pub']})")
            exigir(cont["pubIds"] == 0, f"a linha de publicacao NAO imprime id cru (veio {cont['pubIds']})")
            exigir(cont["pubDetalhe"] == 0,
                   f"a linha de publicacao NAO repete o caminho/a cota do bordo (veio {cont['pubDetalhe']})")
            exigir(cont["cotaPalavra"] == 1, f"a palavra 'cota' aparece UMA vez no cartao (veio {cont['cotaPalavra']})")
            exigir(cont["tetoPalavra"] == 1, f"a palavra 'teto' aparece UMA vez no cartao (veio {cont['tetoPalavra']})")
            exigir(cont["avisoValor"] == 0, f"o aviso do teto NAO repete o valor (veio {cont['avisoValor']})")
            exigir(cont["livres"] == 1, f"o disco livre aparece UMA vez (veio {cont['livres']})")
            exigir(cont["versao"] == 1, f"a versao do app do bordo aparece no cartao (veio {cont['versao']})")

            exigir(not erros, "sem erro de javascript na tela: " + "; ".join(erros[:2]))
            nav.close()
    finally:
        for pr in procs:
            try:
                pr.terminate()
            except Exception:  # noqa: BLE001
                pass
    print()
    if falhas:
        print(f"RESULTADO: {len(falhas)} falha(s)")
        return 1
    print("RESULTADO: tudo verde")
    return 0


if __name__ == "__main__":
    sys.exit(main())
