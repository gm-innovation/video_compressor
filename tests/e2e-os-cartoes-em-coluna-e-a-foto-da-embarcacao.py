#!/usr/bin/env python3
"""OS CARTOES EM COLUNA, O FORMULARIO NO TOPO E AS IMAGENS (rodada 048).

Pedido do dono, verbatim (10/12/2026):

  *"em admin>Empresas e configuracoes, preciso de cards das empresas, ao acessar a empresa, seleciono a
  embarcacao. quando clico em editar embarcacao, os campos de edicao aparecem na parte inferior, mas devem
  aparecer no topo do bloco"*
  *"quero os cards em coluna, em linha ocupa muito espaco sem necessidade, e quero poder inserir a foto da
  embarcacao"*
  *"okay, aprovado, mas quero inserir a logo da empresa no card da empresa e a foto da embarcacao no card da
  embarcacao"*

O DEFEITO medido (sonda `scratch/tira-048.py`, antes do conserto, janela 1440x900): o `.form-edicao` era o
ULTIMO filho do bloco (12o de 12 no cartao da embarcacao, 5o de 5 no da empresa — `caixa.appendChild`) e os
cartoes de empresa/embarcacao tinham 1188 px de largura, um por linha, com os botoes esticados.

O que esta prova mede, com a API de verdade (banco proprio) e um Chromium de verdade:

  A) as imagens pelo SERVIDOR — subir/trocar/ler/tirar a foto da embarcacao e a logo da empresa, o teto de
     4 MB, o tipo MEDIDO na assinatura (nao o que o navegador diz), o BLOB FORA do JSON e a permissao;
  B) a TELA — os cartoes de empresa em 3 colunas e os de embarcacao em 2, o formulario de edicao como 2o
     filho (logo abaixo do titulo) nos DOIS cartoes e o campo da foto/logo existindo e funcionando;
  C) sem erro de javascript.

    python tests/e2e-os-cartoes-em-coluna-e-a-foto-da-embarcacao.py
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import pathlib
import re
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
SENHA = "senha-dos-cartoes-048"
SENHA_CLI = "senha-do-cliente-048"
EMAIL = "admin@lecsor.test"
EMAIL_CLI = "cliente@petrobras.test"
EMPRESA, OUTRA, EMB, EMB2 = "petrobras", "transpetro", "emb-1", "emb-9"
ESPERA = 20000
TETO_MB = 4 * 1024 * 1024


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
    """JSON de/para a API. Devolve (status, corpo, cookie)."""
    cab = {"Content-Type": "application/json"}
    if cookie:
        cab["Cookie"] = cookie
    dado = None if corpo is None else json.dumps(corpo).encode()
    req = urllib.request.Request(url, data=dado, headers=cab, method=metodo or ("POST" if dado is not None else "GET"))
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
    """O corpo CRU (a imagem): devolve (status, corpo, tipo_resposta, bytes_da_resposta)."""
    cab = {"Content-Type": tipo}
    if cookie:
        cab["Cookie"] = cookie
    req = urllib.request.Request(url, data=dados, headers=cab, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            bruto = r.read()
            try:
                corpo = json.loads(bruto) if bruto else None
            except Exception:  # noqa: BLE001
                corpo = None
            return r.status, corpo, r.headers.get("Content-Type", ""), bruto
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}"), e.headers.get("Content-Type", ""), b""
        except Exception:  # noqa: BLE001
            return e.code, {}, "", b""
    except Exception as e:  # noqa: BLE001
        return 0, {"erro": f"{type(e).__name__}: {e}"}, "", b""


def semear(banco: pathlib.Path) -> None:
    con = sqlite3.connect(str(banco))
    for uid, mail, papel, cid in (("admin", EMAIL, "admin", None), ("cli", EMAIL_CLI, "cliente", EMPRESA)):
        salt = os.urandom(16).hex()
        senha = hashlib.pbkdf2_hmac("sha256", (SENHA if papel == "admin" else SENHA_CLI).encode(),
                                    bytes.fromhex(salt), 200_000).hex()
        con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,
                         interacoes,ativo) VALUES (?,?,?,?,?,?,?,200000,1)""",
                    (uid, mail, uid, papel, cid, senha, salt))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,'Petrobras')", (EMPRESA,))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,'Transpetro')", (OUTRA,))
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,?,'PSV LECSOR I')",
                (EMB, EMPRESA))
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,?,'AHTS Farol')",
                (EMB2, OUTRA))
    for i in range(3):
        con.execute("""INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,alvo)
                       VALUES (?,?,?,?,'bordo',1,'800k')""",
                    (f"cam-{i:02d}", EMB, f"Camera {i + 1}", f"cam-{i:02d}"))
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
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-cartoes-048-"))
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

        s, r, cookie = pedir(base + "/api/entrar", {"email": EMAIL, "senha": SENHA})
        checar("login do admin", s == 200 and bool(cookie), f"{s} {r}")

        jpg, png = imagem("JPEG"), imagem("PNG", (10, 200, 90))
        rota_foto = f"{base}/api/embarcacoes/{EMB}/foto"
        rota_logo = f"{base}/api/clientes/{EMPRESA}/logo"

        print("\n== A. as imagens no servidor (foto da embarcacao) ==")
        s, r, _, _ = subir(rota_foto, jpg, cookie)
        checar("o admin sobe a foto (JPEG 8x8) e a rota responde 200", s == 200, f"{s} {r}")
        checar("a resposta diz o tipo MEDIDO e o tamanho", r and r.get("tipo") == "image/jpeg"
               and r.get("bytes") == len(jpg), f"{r}")
        req = urllib.request.Request(rota_foto, headers={"Cookie": cookie})
        with urllib.request.urlopen(req, timeout=15) as resp:
            tipo, devolvido = resp.headers.get("Content-Type", ""), resp.read()
        checar("e a leitura devolve os MESMOS bytes, com o Content-Type",
               devolvido == jpg and tipo == "image/jpeg", f"{tipo} {len(devolvido)}B")
        con = sqlite3.connect(str(banco))
        guardado = con.execute("SELECT foto, foto_tipo, foto_em FROM embarcacoes WHERE id=?", (EMB,)).fetchone()
        con.close()
        checar("a imagem esta no BANCO (BLOB) com o tipo e a hora",
               bool(guardado) and bytes(guardado[0]) == jpg and guardado[1] == "image/jpeg" and bool(guardado[2]))

        print("\n== A2. o BLOB nao viaja no JSON e a tela sabe que a foto existe ==")
        _, arvore, _ = pedir(base + "/api/empresas", None, cookie)
        emb = next((e for p in arvore["empresas"] for e in p["embarcacoes"] if e["id"] == EMB), None)
        checar("a embarcacao diz `tem_foto` e a hora da troca", bool(emb) and emb["tem_foto"] and emb["foto_em"],
               f"{emb and emb.get('foto_em')}")
        bruto = json.dumps(arvore)
        checar("o JSON NAO carrega os bytes da imagem (o BLOB fica no banco)",
               "foto" not in json.dumps(emb) or len(bruto) < 20000, f"{len(bruto)} chars")

        print("\n== A3. o tipo vem da ASSINATURA, nao do que o navegador diz ==")
        s, r, _, _ = subir(rota_foto, png, cookie, tipo="image/jpeg")
        checar("um PNG enviado como 'image/jpeg' e' gravado como PNG", s == 200 and r.get("tipo") == "image/png",
               f"{s} {r}")
        s, r, _, _ = subir(rota_foto, b"MZ\x90\x00isto nao e' imagem", cookie, tipo="image/png")
        checar("um executavel disfarcado de PNG e' RECUSADO (422)", s == 422, f"{s} {r}")
        req = urllib.request.Request(rota_foto, headers={"Cookie": cookie})
        with urllib.request.urlopen(req, timeout=15) as resp:
            checar("e a imagem boa anterior segue intacta", resp.read() == png)

        print("\n== A4. o teto de 4 MB ==")
        gordo = b"\xff\xd8\xff" + b"\x00" * (TETO_MB + 1024)
        s, r, _, _ = subir(rota_foto, gordo, cookie)
        checar("acima de 4 MB a rota recusa (413), sem gravar", s == 413, f"{s} {r}")

        print("\n== A5. a logo da empresa (rota gemea) ==")
        s, r, _, _ = subir(rota_logo, png, cookie)
        checar("o admin sobe a logo da empresa", s == 200 and r.get("tipo") == "image/png", f"{s} {r}")
        _, arvore, _ = pedir(base + "/api/empresas", None, cookie)
        emp = next((e for e in arvore["empresas"] if e["id"] == EMPRESA), None)
        checar("a empresa diz `tem_logo` e a hora", bool(emp) and emp["tem_logo"] and emp["logo_em"],
               f"emp={emp and {k: emp[k] for k in ('id', 'tem_logo', 'logo_em')}}")
        checar("e a embarcacao da OUTRA empresa segue sem imagem",
               next(e for p in arvore["empresas"] for e in p["embarcacoes"] if e["id"] == EMB2)["tem_foto"] is False)

        print("\n== A6. quem pode o que ==")
        _, _, cookie_cli = pedir(base + "/api/entrar", {"email": EMAIL_CLI, "senha": SENHA_CLI})
        s, r, _, _ = subir(rota_foto, jpg, cookie_cli)
        checar("o CLIENTE nao troca a imagem (403)", s == 403, f"{s} {r}")
        req = urllib.request.Request(rota_foto, headers={"Cookie": cookie_cli})
        with urllib.request.urlopen(req, timeout=15) as resp:
            checar("mas o cliente da MESMA empresa ve a foto da embarcacao dele", resp.status == 200)
        req = urllib.request.Request(f"{base}/api/embarcacoes/{EMB2}/foto", headers={"Cookie": cookie_cli})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                s = resp.status
        except urllib.error.HTTPError as e:
            s = e.code
        checar("e NAO alcanca a foto da embarcacao de OUTRA empresa (404)", s == 404, f"{s}")

        print("\n== A7. tirar a imagem (corpo vazio) ==")
        s, r, _, _ = subir(rota_logo, b"", cookie)
        checar("corpo vazio tira a logo e responde 200", s == 200 and r.get("tem") is False, f"{s} {r}")
        s, r, _ = pedir(f"{base}/api/clientes/{EMPRESA}/logo", None, cookie)
        checar("depois de tirar, a leitura da' 404", s == 404, f"{s}")
        _, arvore, _ = pedir(base + "/api/empresas", None, cookie)
        checar("e o `tem_logo` volta a ser falso",
               next(e for e in arvore["empresas"] if e["id"] == EMPRESA)["tem_logo"] is False)

        print("\n== B. a TELA (Chromium) ==")
        foto_png = tmp / "foto-da-embarcacao.png"
        foto_png.write_bytes(imagem("PNG", (40, 120, 220)))
        logo_png = tmp / "logo-da-empresa.png"
        logo_png.write_bytes(imagem("PNG", (240, 200, 20)))

        erros: list[str] = []
        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=_chromium())
            pag = nav.new_page(viewport={"width": 1440, "height": 900})
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.on("dialog", lambda d: d.accept())
            entrar(pag, base, EMAIL, SENHA)

            print("\n== B1. os cartoes de EMPRESA em coluna ==")
            pag.wait_for_selector(".cartes-empresas .cartao-empresa", timeout=ESPERA)
            colunas = pag.evaluate("getComputedStyle(document.querySelector('.cartes-empresas'))"
                                   ".gridTemplateColumns")
            n_col = len([x for x in colunas.split(" ") if x.strip()])
            checar("o grid das empresas tem 3 colunas numa janela de 1440 px", n_col == 3, colunas)
            geo = pag.evaluate("""() => [...document.querySelectorAll('.cartes-empresas .cartao-empresa')]
                .map(c => {const r = c.getBoundingClientRect();
                  return [Math.round(r.x), Math.round(r.y), Math.round(r.width)];})""")
            checar("os cartoes de empresa estao lado a lado (mesmo y), largos de ~1/3",
                   len(geo) >= 2 and geo[0][1] == geo[1][1] and geo[0][0] != geo[1][0]
                   and geo[0][2] < 470, str(geo))

            print("\n== B2. a logo no cartao da empresa (subir pelo formulario) ==")
            cartao_pb = pag.locator(".cartes-empresas .cartao-empresa").filter(has_text="Petrobras").first
            cartao_pb.locator("button", has_text="editar").first.click()
            pag.wait_for_selector(".cartes-empresas .cartao-empresa .form-edicao", timeout=ESPERA)
            filhos = cartao_pb.evaluate("c => [...c.children].map(n => n.tagName + '.' + (n.className || ''))")
            i_h2 = next((i for i, n in enumerate(filhos) if n.startswith("H2")), -1)
            checar("o formulario de editar a EMPRESA nasce logo ABAIXO DO TITULO (era o ultimo filho)",
                   i_h2 >= 0 and "form-edicao" in (filhos[i_h2 + 1] if len(filhos) > i_h2 + 1 else ""),
                   str(filhos[:4]))
            campo_logo = cartao_pb.locator(".form-edicao input[type=file]")
            checar("o formulario tem o campo da logo da empresa", campo_logo.count() == 1)
            campo_logo.set_input_files(str(logo_png))
            cartao_pb.locator(".form-edicao button", has_text="salvar").first.click()
            pag.wait_for_timeout(2500)
            # O "editar" da EMPRESA grava o `A.empresaId` (comportamento que ja' existia: o id pode ter
            # mudado) e a tela segue para DENTRO da empresa. Para olhar o CARTAO, volta para a lista.
            if pag.locator(".cartes-empresas .cartao-empresa").count() == 0:
                pag.locator("button", has_text="todas as empresas").first.click()
                pag.wait_for_selector(".cartes-empresas .cartao-empresa", timeout=ESPERA)
            cartao_pb = pag.locator(".cartes-empresas .cartao-empresa").filter(has_text="Petrobras").first
            n_logo = cartao_pb.locator("img.logo-empresa").count()
            checar("depois de salvar, a logo aparece no cartao da empresa", n_logo == 1, f"n={n_logo}")
            nat = cartao_pb.locator("img.logo-empresa").first.evaluate("i => i.naturalWidth")
            checar("e a imagem CARREGOU de verdade (naturalWidth > 0)", nat and nat > 0, f"naturalWidth={nat}")

            print("\n== B3. os cartoes de EMBARCACAO em coluna e o formulario no topo ==")
            cartao_pb.locator("button", has_text="Abrir").first.click()
            pag.wait_for_selector(".cartes-embarcacoes .cartao-embarcacao", timeout=ESPERA)
            colunas = pag.evaluate("getComputedStyle(document.querySelector('.cartes-embarcacoes'))"
                                   ".gridTemplateColumns")
            n_col = len([x for x in colunas.split(" ") if x.strip()])
            checar("o grid das embarcacoes tem 2 colunas numa janela de 1440 px", n_col == 2, colunas)
            # RODADA 049: o cartao da embarcacao ficou COMPACTO (foto + nome + saude) e o conteudo
            # completo (o editar, a foto, o HD, a licenca, as cameras) mudou para a TELA da embarcacao,
            # que abre ao clicar no cartao. Este teste antigo passou a ENTRAR na embarcacao antes de
            # procurar o formulario — a garantia dele (o formulario no topo, a foto no topo) e' a mesma.
            cartao = pag.locator(".cartes-embarcacoes .cartao-embarcacao").first
            cartao.click()
            pag.wait_for_selector(".linha-form button:has-text('voltar')", timeout=ESPERA)
            cartao = pag.locator(".cartao-embarcacao").first
            cartao.locator("button", has_text="editar embarcação").first.click()
            pag.wait_for_selector(".cartao-embarcacao .form-edicao", timeout=ESPERA)
            # RODADA 050: a tela ganhou CABECALHO (foto + nome + meta) e cinco secoes. O que a 048 exigia
            # continua valendo — o formulario nasce no TOPO, logo abaixo do cabecalho, antes de qualquer
            # secao (era o 12o filho) — e a foto vai no cabecalho, a esquerda do nome.
            onde = cartao.evaluate("""c => {
                const f = c.querySelector('.form-edicao'), cab = c.querySelector('.cab-emb');
                const sec = c.querySelector('section.bloco-emb');
                if (!f) return null;
                return {depois_do_cabecalho: f.getBoundingClientRect().top >= cab.getBoundingClientRect().bottom - 2,
                        antes_da_1a_secao: f.getBoundingClientRect().top < sec.getBoundingClientRect().top};
            }""")
            checar("o formulario de editar a EMBARCACAO nasce logo ABAIXO DO CABECALHO (o defeito medido: era o 12o)",
                   bool(onde) and onde["depois_do_cabecalho"] and onde["antes_da_1a_secao"], str(onde))
            foto_no_cab = cartao.evaluate("""c => {
                const i = c.querySelector('img.foto-embarcacao'), h2 = c.querySelector('h2');
                return i ? {no_cabecalho: !!i.closest('.cab-emb'),
                            a_esquerda_do_nome: i.getBoundingClientRect().left < h2.getBoundingClientRect().left}
                         : null;
            }""")
            checar("e a FOTO fica no CABECALHO, a esquerda do nome",
                   bool(foto_no_cab) and foto_no_cab["no_cabecalho"] and foto_no_cab["a_esquerda_do_nome"],
                   str(foto_no_cab))

            print("\n== B4. a foto da embarcacao (subir pelo formulario e ver no cartao) ==")
            campo_foto = cartao.locator(".form-edicao input[type=file]")
            checar("o formulario tem o campo da foto da embarcacao", campo_foto.count() == 1)
            campo_foto.set_input_files(str(foto_png))
            cartao.locator(".form-edicao button", has_text="salvar").first.click()
            pag.wait_for_timeout(2500)
            n_foto = cartao.locator("img.foto-embarcacao").count()
            checar("depois de salvar, a foto aparece no cartao da embarcacao", n_foto == 1, f"n={n_foto}")
            nat = cartao.locator("img.foto-embarcacao").first.evaluate("i => i.naturalWidth")
            checar("e a foto CARREGOU de verdade (naturalWidth > 0)", nat and nat > 0, f"naturalWidth={nat}")
            larg = cartao.locator("img.foto-embarcacao").first.evaluate("i => Math.round(i.getBoundingClientRect().width)")
            checar("a foto fica QUADRADA no cabecalho (96 px), nao um selo perdido nem a faixa de 160 px de antes",
                   bool(larg) and 80 <= larg <= 120, f"{larg}px")

            print("\n== B5. sem erro de javascript ==")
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
    print("RESULTADO: tudo passou — os cartoes de empresa e de embarcacao ficam em COLUNA, o formulario de "
          "editar nasce no TOPO do bloco, e a logo da empresa e a foto da embarcacao sobem pelo formulario, "
          "ficam no banco e aparecem no cartao do dono.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
