#!/usr/bin/env python3
"""O CARTAO DA EMBARCACAO: SO' FOTO, NOME E SAUDE — O RESTO NA TELA (rodada 049).

Pedido do dono, verbatim (10/12/2026):

  *"os cards das embarcacoes devem exibir apenas foto, nome da embarcacao e dados de saude, para acessar o
  restante tem que clicar nele e abrir a tela"*

O DEFEITO medido (sonda `scratch/sonda-049-card.py`, janela 1440x900, a area util da tela = 1224 px): o
cartao da embarcacao com foto + retrato de saude + 7 cameras media **588 x 4031 px** — a grade de cameras
sozinha eram **2809 px** (num cartao de 588 px de largura os cartoes de camera empilham numa coluna), mais o
HD do radar (414+56), a licenca (95) e os campos do "editar" (28+77+42). Um cartao "so' foto + nome + saude"
mede **~406 px**.

O que esta prova mede, com a API de verdade (banco proprio) e um Chromium de verdade:

  A) o cartao COMPACTO na lista da empresa: tem a FOTO, o NOME e o PAINEL DE SAUDE — e NAO tem o formulario
     de editar, nem o HD do radar, nem a licenca, nem a grade de cameras (e' o que o dono pediu);
  B) CLICAR no cartao ABRE a TELA da embarcacao, com tudo (o editar, o HD, a licenca, a varredura e as
     cameras) e a barra "← voltar";
  C) o "← voltar" devolve para a empresa (os cartoes compactos de novo);
  D) um controle DE DENTRO do painel (o "ver o JSON do bordo") NAO navega — abre o <dialog>;
  E) o marcador do refresco de 60 s (`.saude-emb[data-emb]`, rodada 047) continua no cartao compacto;
  F) sem erro de javascript.

    python tests/e2e-o-cartao-da-embarcacao-so-foto-nome-e-saude.py
"""
from __future__ import annotations

import hashlib
import io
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

from PIL import Image
from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
falhas: list[str] = []
SENHA = "senha-do-cartao-049"
EMAIL = "admin@lecsor.test"
EMPRESA = "petrobras"
EMB, EMB2 = "emb-1", "emb-2"
ESPERA = 20000
# O cartao compacto medido tem ~406 px (foto + nome + saude). O limite de 700 px pega uma regressao que
# devolva qualquer bloco grande (a grade de cameras sozinha ja' passa de 2800 px).
ALTURA_MAX = 700

RETRATO = {
    "cpu_pct": 40, "memoria_pct": 61, "maquina": "PC-BORDO-01", "versao_app": "0.66.0", "so": "Windows 11",
    "uptime_s": 36000, "hd_radar_bytes": 3000000000, "hd_escolha_cota_gb": 50,
    "ffmpeg": {"presente": True, "versao": "ffmpeg 9.0.1"},
    "agente": {"laco_vivo": True, "idade_s": 12},
    "mediamtx": {"ativo": True, "caminhos": 3},
    "banco": {"erros_24h": 0, "pedidos_pendentes": 0},
    "discos": [{"nome": "hd do radar", "caminho": "D:/gravacao", "usado_pct": 20, "livre_gb": 800,
                "total_gb": 1000, "blocos": 3, "mais_antigo": "2026-12-10"}],
}


def checar(nome: str, cond: bool, detalhe: str = "") -> None:
    print(("  ok    " if cond else "  FALHA ") + f"— {nome}" + (f"  [{detalhe}]" if detalhe else ""))
    if not cond:
        falhas.append(nome)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _chromium() -> str | None:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    achados = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(achados[0]) if achados else None


def imagem(formato: str, cor=(200, 60, 30)) -> bytes:
    b = io.BytesIO()
    Image.new("RGB", (8, 8), cor).save(b, formato)
    return b.getvalue()


def pedir(url: str, corpo=None, cookie: str = "", metodo: str | None = None, timeout: float = 15.0):
    cab = {"Content-Type": "application/json"}
    if cookie:
        cab["Cookie"] = cookie
    dado = None if corpo is None else json.dumps(corpo).encode()
    req = urllib.request.Request(url, data=dado, headers=cab,
                                 method=metodo or ("POST" if dado is not None else "GET"))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}"), (r.headers.get("Set-Cookie", "") or "").split(";")[0]
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}"), ""
        except Exception:  # noqa: BLE001
            return e.code, {}, ""
    except Exception as e:  # noqa: BLE001
        return 0, {"erro": f"{type(e).__name__}: {e}"}, ""


def subir(url: str, dados: bytes, cookie: str = "", tipo: str = "application/octet-stream"):
    cab = {"Content-Type": tipo}
    if cookie:
        cab["Cookie"] = cookie
    req = urllib.request.Request(url, data=dados, headers=cab, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:  # noqa: BLE001
            return e.code, {}
    except Exception as e:  # noqa: BLE001
        return 0, {"erro": f"{type(e).__name__}: {e}"}


def semear(banco: pathlib.Path) -> None:
    """1 empresa / 2 embarcacoes: a `emb-1` com cameras e com RETRATO DE SAUDE; a `emb-2` pelada."""
    con = sqlite3.connect(str(banco))
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,
                     interacoes,ativo) VALUES ('admin',?,'admin','admin',NULL,?,?,200000,1)""",
                (EMAIL, senha, salt))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,'Petrobras')", (EMPRESA,))
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,?,'PSV LECSOR I')",
                (EMB, EMPRESA))
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,?,'PSV LECSOR II')",
                (EMB2, EMPRESA))
    for i in range(5):
        con.execute("""INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,alvo)
                       VALUES (?,?,?,?,'bordo',1,'800k')""",
                    (f"cam-{i:02d}", EMB, f"Camera {i + 1}", f"cam-{i:02d}"))
    con.execute("""INSERT INTO saude_bordo (embarcacao_id,recebido_em,maquina,versao_app,estado,retrato)
                   VALUES (?,?,?,?,'ok',?)""",
                (EMB, time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()), "PC-BORDO-01", "0.66.0",
                 json.dumps(RETRATO)))
    con.commit()
    con.close()


def entrar(pag, base: str, email: str, senha: str) -> None:
    pag.goto(base + "/entrada/")
    pag.fill("#email", email)
    pag.fill("#senha", senha)
    pag.click("form#form-entrar button[type=submit]")
    pag.wait_for_selector("button[data-tela=empresas]", timeout=ESPERA)
    pag.wait_for_load_state("networkidle")


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-cartao-049-"))
    banco = tmp / "pipeline.db"
    porta = porta_livre()
    base = f"http://127.0.0.1:{porta}"
    env = dict(os.environ)
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_DESTINO_SRT", "LECSOR_TOKEN_INGESTAO", "LECSOR_LICENCA"):
        env.pop(k, None)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SEM_AMBIENTE": "1", "LECSOR_EMBARCACAO": "bancada",
                "LECSOR_SENHA_DEMO": "nao-usada", "PYTHONIOENCODING": "utf-8"})
    log = (tmp / "api.log").open("wb")
    api = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                           cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        for _ in range(80):
            try:
                urllib.request.urlopen(base + "/api/saude", timeout=3)
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.5)
        else:
            raise RuntimeError("a API nao subiu; log em %s" % (tmp / "api.log"))
        semear(banco)

        _, _, cookie = pedir(base + "/api/entrar", {"email": EMAIL, "senha": SENHA})
        s, r = subir(f"{base}/api/embarcacoes/{EMB}/foto", imagem("JPEG"), cookie)
        checar("a foto da embarcacao sobe (o cartao compacto tem o que mostrar)", s == 200, f"{s} {r}")

        erros: list[str] = []
        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=_chromium())
            pag = nav.new_page(viewport={"width": 1440, "height": 900})
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.on("dialog", lambda d: d.accept())
            entrar(pag, base, EMAIL, SENHA)

            print("\n== A. o cartao COMPACTO na lista da empresa ==")
            pag.locator(".cartes-empresas .cartao-empresa").filter(has_text="Petrobras").first \
                .locator("button", has_text="Abrir").first.click()
            pag.wait_for_selector(".cartes-embarcacoes .cartao-embarcacao", timeout=ESPERA)
            pag.wait_for_timeout(600)
            comp = pag.locator('.cartes-embarcacoes .cartao-embarcacao[data-emb="emb-1"]')
            checar("o cartao da embarcacao ESTA na lista da empresa", comp.count() == 1)
            so_um = comp.evaluate("""c => {
                const cls = [...c.classList];
                const tem = (s) => !!c.querySelector(s);
                return {compacto: cls.includes('cartao-embarcacao-compacto'),
                        foto: tem('img.foto-embarcacao'), nome: tem('h2'), saude: tem('.saude-emb'),
                        form: tem('.form-edicao'), licenca: tem('.ficha-licenca'), hd: tem('.hd-painel'),
                        cameras: tem('.cartes-cameras'), botao: tem('button')};
            }""")
            checar("o cartao tem a FOTO da embarcacao", so_um["foto"], str(so_um))
            checar("o cartao tem o NOME (o H2)", so_um["nome"])
            checar("o cartao tem os DADOS DE SAUDE (o painel da 047)", so_um["saude"])
            checar("e NAO tem o formulario de editar (saiu para a tela)", not so_um["form"])
            checar("e NAO tem a licenca (saiu para a tela)", not so_um["licenca"])
            checar("e NAO tem o painel do HD do radar (saiu para a tela)", not so_um["hd"])
            checar("e NAO tem a grade de CAMERAS (saiu para a tela)", not so_um["cameras"])
            altura = comp.evaluate("c => Math.round(c.getBoundingClientRect().height)")
            checar(f"o cartao e' COMPACTO (altura <= {ALTURA_MAX} px; era 4031 px com 7 cameras e foto)",
                   altura <= ALTURA_MAX, f"{altura} px")
            marcas = comp.evaluate("c => [...c.children].map(n => (n.tagName + '.' + (n.className || '')).trim())")
            checar("o cartao TEM 3 blocos: a foto, o nome e a saude",
                   len(marcas) == 3 and marcas[0].startswith("IMG") and marcas[1].startswith("H2")
                   and "saude-emb" in marcas[2], str(marcas))
            clicavel = comp.evaluate("""c => ({role: c.getAttribute('role'), tab: c.tabIndex,
                                              mao: getComputedStyle(c).cursor})""")
            checar("o cartao se anuncia como BOTAO (role=button + tabIndex + cursor de mao)",
                   clicavel["role"] == "button" and clicavel["tab"] == 0 and clicavel["mao"] == "pointer",
                   str(clicavel))
            checar("o marcador do refresco de 60 s segue no cartao (.saude-emb[data-emb])",
                   pag.locator('.cartes-embarcacoes .cartao-embarcacao .saude-emb[data-emb="emb-1"]').count() == 1)

            print("\n== B. clicar no cartao ABRE a tela da embarcacao ==")
            comp.click()
            pag.wait_for_selector("button:has-text('voltar')", timeout=ESPERA)
            pag.wait_for_timeout(600)
            barra = pag.locator(".linha-form button", has_text="voltar").first.inner_text()
            checar("a tela abre com a barra de VOLTAR para a empresa", "voltar" in barra.lower(), barra)
            tell = pag.locator(".cartao-embarcacao").first.evaluate("""c => {
                const tem = (s) => !!c.querySelector(s);
                return {completo_tem_form: tem('.form-edicao') || !!c.querySelector('button'),
                        editar: [...c.querySelectorAll('button')].some(b => /editar embarc/i.test(b.textContent)),
                        licenca: tem('.ficha-licenca'), hd: tem('.hd-painel'), cameras: tem('.cartes-cameras'),
                        nome: (c.querySelector('h2') || {}).textContent || ''};
            }""")
            checar("a tela mostra o botao 'editar embarcação'", tell["editar"], str(tell)[:120])
            checar("a tela mostra a LICENCA (a chave do PC de captura)", tell["licenca"])
            checar("a tela mostra o HD DO RADAR", tell["hd"])
            checar("a tela mostra a grade de CAMERAS", tell["cameras"])
            checar("e o nome da embarcacao e' o mesmo", "PSV LECSOR I" in tell["nome"], tell["nome"])

            print("\n== C. o '← voltar' devolve para a empresa ==")
            pag.locator(".linha-form button", has_text="voltar").first.click()
            pag.wait_for_selector(".cartes-embarcacoes .cartao-embarcacao", timeout=ESPERA)
            pag.wait_for_timeout(400)
            n_comp = pag.locator(".cartes-embarcacoes .cartao-embarcacao.cartao-embarcacao-compacto").count()
            checar("voltou para a lista, com os cartoes COMPACTOS de novo", n_comp == 2, f"n={n_comp}")
            na_tela = pag.locator(".cartao-embarcacao .ficha-licenca").count()
            checar("e o conteudo completo (licenca/HD/cameras) NAO ficou na tela da empresa", na_tela == 0)

            print("\n== D. um controle de DENTRO do painel nao navega (o JSON do bordo) ==")
            pag.locator('.cartes-embarcacoes .cartao-embarcacao[data-emb="emb-1"] button',
                        has_text="ver o JSON do bordo").first.click()
            pag.wait_for_selector("dialog.json-bordo", timeout=ESPERA)
            dentro = pag.locator("dialog.json-bordo pre.json-do-bordo").first.inner_text()
            checar("o dialogo do JSON do bordo ABRIU com o retrato cru",
                   "PC-BORDO-01" in dentro and "cpu_pct" in dentro)
            checar("e o clique no painel NAO navegou (a lista de embarcacoes segue na tela)",
                   pag.locator(".cartes-embarcacoes .cartao-embarcacao").count() >= 1
                   and pag.locator("dialog.json-bordo").count() == 1)
            pag.locator("dialog.json-bordo button", has_text="fechar").first.click()

            print("\n== E. o TECLADO tambem abre (Enter no cartao) ==")
            alvo = pag.locator('.cartes-embarcacoes .cartao-embarcacao[data-emb="emb-1"]')
            alvo.focus()
            pag.keyboard.press("Enter")
            pag.wait_for_selector("button:has-text('voltar')", timeout=ESPERA)
            checar("com o cartao em foco, ENTER abre a tela da embarcacao",
                   pag.locator(".cartao-embarcacao .cartes-cameras").count() >= 1)

            print("\n== F. sem erro de javascript ==")
            checar("nenhum erro de JS na jornada inteira", not erros, "; ".join(erros[:3]))
            nav.close()
    finally:
        api.terminate()
        try:
            api.wait(timeout=10)
        except Exception:  # noqa: BLE001
            api.kill()
        log.close()

    print()
    if falhas:
        print(f"RESULTADO: {len(falhas)} falha(s): " + "; ".join(falhas))
        return 1
    print("RESULTADO: tudo passou — o cartao da embarcacao mostra so' a FOTO, o NOME e a SAUDE; clicar nele "
          "(ou apertar Enter) ABRE a tela da embarcacao, com o editar, o HD do radar, a licenca e as cameras.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
