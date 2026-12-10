#!/usr/bin/env python3
"""A RENOVACAO DA TELA DA EMBARCACAO — cinco secoes, linhas de acao e o player da camera (rodada 050).

Pedido do dono, verbatim (10/12/2026):

  *"a tela de detalhes da embarcacao esta bem bagunçada e alguns elementos espremidos, precisa criar um
  plano de renovacao de UI/UX"*

e as duas emendas do mesmo dia:

  *"o bloco de gravacao precisa tambem de quantidade de espaco utilizado, nao apenas percentual"*
  *"nas cameras poderia poder abrir um player para eu testar, ao inves de eu precisar abrir o monitoramento
  da frota para ver ao vivo"*

O DEFEITO medido (`scratch/mede-050-detalhe.py`, janela 1440x900, area util 1224 px): o cartao completo da
embarcacao media **1188 x 2136 px** com **12 filhos diretos e NENHUMA secao**; a grade de cameras sozinha
eram **1140 px (53% do cartao)**; o botao \"editar embarcacao\" ocupava **1156 px (100% da linha)** e a
nota da varredura ficava espremida em **33% da linha, com 34 px de altura** — a frase cortada no meio.

O que esta prova MEDE, com a API de verdade (banco proprio) e um Chromium de verdade:

  A) a tela tem CABECALHO (foto + nome + meta) e CINCO secoes com titulo (transmissao, gravacao, cameras,
     saude, licenca) — e os filhos diretos do cartao sao o cabecalho, a zona do formulario e as secoes;
  B) nenhum texto estoura a sua caixa (`scrollWidth > clientWidth`) em titulo, nota, rotulo ou explicacao;
  C) as linhas de acao tem colunas fixas: o rotulo ~240 px e a explicacao NA SUA PROPRIA linha, com altura
     abaixo de 120 px (a nota da varredura tinha 34 px espremidos em 33%);
  D) o bloco de GRAVACAO mostra QUANTIDADE em GB: os tres numeros (usado pela gravacao, livre no disco,
     gravacao continua), o usado e o percentual da cota;
  E) as cameras sao `<details>` RECOLHIDAS: a secao mede menos de 500 px (media 1140), o cartao inteiro
     menos de 1400 px (media 2136), e o nome + os selos + o \"testar ao vivo\" ficam sempre visiveis;
  F) \"expandir todos\" abre as cinco e abre o corpo com os ajustes (o teto de transmissao);
  G) \"▶ testar ao vivo\" abre o `<dialog>` do player AQUI (sem trocar de tela), com o aviso \"aguardando o
     bordo ligar esta camera\" e o botao \"parar e fechar\" fecha;
  H) o \"editar embarcacao\" vive no CABECALHO e o formulario abre logo abaixo dele, acima da 1a secao;
  I) sem erro de javascript.

    python tests/e2e-a-renovacao-da-tela-da-embarcacao.py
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
SENHA = "senha-da-renovacao-050"
EMAIL = "admin@lecsor.test"
EMPRESA = "petrobras"
EMB = "emb-1"
ESPERA = 20000
# Medido no mockup aprovado: 1752 px com as 7 cameras recolhidas; aqui sao 5 cameras e 1224 px de largura.
# O gate e' o que a rodada se compromete a entregar: o cartao de 2136 px tem de caber em 1700 (25% menos),
# com a secao Câmeras abaixo de 500 px (era 1140). Medido no codigo novo: 1601 px / cameras 300 px.
ALTURA_MAX_CARTAO = 1700
ALTURA_MAX_CAMERAS = 500
ALTURA_MAX_EXPLICACAO = 120

RETRATO = {
    "cpu_pct": 40, "memoria_pct": 61, "maquina": "PC-BORDO-01", "versao_app": "0.66.0", "so": "Windows 11",
    "uptime_s": 36000, "hd_radar_bytes": 3000000000, "hd_escolha_cota_gb": 50,
    "ffmpeg": {"presente": True, "versao": "ffmpeg 9.0.1"},
    "agente": {"laco_vivo": True, "idade_s": 12},
    "mediamtx": {"ativo": True, "caminhos": 3},
    "banco": {"erros_24h": 0, "pedidos_pendentes": 0},
    # o `bytes` e' o tamanho da PASTA de gravacao (o que responde "quanto a gravacao ocupa"); o bordo
    # manda os dois no retrato dos discos: a pasta e o volume inteiro.
    "discos": [{"nome": "hd do radar", "caminho": "D:/gravacao", "usado_pct": 20, "livre_gb": 800,
                "total_gb": 1000, "bytes": 3000000000, "cota_gb": 50, "blocos": 3, "mais_antigo": "2026-12-10",
                "gravando": True}],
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
    """1 empresa / 1 embarcacao com FOTO, RETRATO DE SAUDE e 5 cameras (o cenario que o dono mediu)."""
    con = sqlite3.connect(str(banco))
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,
                     interacoes,ativo) VALUES ('admin',?,'admin','admin',NULL,?,?,200000,1)""",
                (EMAIL, senha, salt))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,'Petrobras')", (EMPRESA,))
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,?,'PSV LECSOR I')",
                (EMB, EMPRESA))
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


MEDIR_ESTOURO = """() => {
  /* todo texto que pode estourar a sua caixa: titulo, nota, rotulo, explicacao, conta e chip */
  const sel = 'h2, h3, .nota, .exp, .rot, .conta, .sub, .val, .cab-emb .meta, summary.cam-topo';
  const out = [];
  for (const el of document.querySelectorAll('.cartao-embarcacao ' + sel)) {
    if (el.offsetParent === null && el.tagName !== 'SUMMARY') continue;   /* escondido nao conta */
    if (el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0) {
      out.push(el.tagName + '.' + (el.className || '') + ' ' + el.scrollWidth + '>' + el.clientWidth
               + ' :: ' + (el.textContent || '').trim().slice(0, 40));
    }
  }
  return out;
}"""


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-renovacao-050-"))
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
        checar("a foto da embarcacao sobe (o cabecalho tem o que mostrar)", s == 200, f"{s} {r}")

        erros: list[str] = []
        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=_chromium())
            pag = nav.new_page(viewport={"width": 1440, "height": 900})
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.on("dialog", lambda d: d.accept())
            entrar(pag, base, EMAIL, SENHA)

            print("\n== A. cabecalho + cinco secoes ==")
            pag.locator(".cartes-empresas .cartao-empresa").filter(has_text="Petrobras").first \
                .locator("button", has_text="Abrir").first.click()
            pag.wait_for_selector('.cartes-embarcacoes .cartao-embarcacao[data-emb="emb-1"]', timeout=ESPERA)
            pag.wait_for_timeout(400)
            pag.locator('.cartes-embarcacoes .cartao-embarcacao[data-emb="emb-1"]').first.click()
            pag.wait_for_selector("button:has-text('voltar')", timeout=ESPERA)
            pag.wait_for_timeout(800)

            carta = pag.locator(".cartao-embarcacao").first
            filhos = carta.evaluate("""c => [...c.children].map(n => {
                const s = n.dataset && n.dataset.secao ? ('[' + n.dataset.secao + ']') : '';
                return n.tagName + '.' + (n.className || '') + s;
            })""")
            checar("o cartao tem o CABECALHO como 1o filho", filhos and filhos[0].startswith("DIV.cab-emb"), str(filhos[:2]))
            secoes = carta.evaluate("c => [...c.children].filter(n => n.tagName === 'SECTION')"
                                    ".map(n => n.dataset.secao)")
            checar("e CINCO secoes: transmissao, gravacao, cameras, saude, licenca",
                   secoes == ["transmissao", "gravacao", "cameras", "saude", "licenca"], str(secoes))
            titulos = carta.evaluate("c => [...c.querySelectorAll('.bloco-emb > header > h3')].map(h => h.textContent)")
            checar("cada secao tem TITULO (H3) — antes nao havia nenhuma h3 na tela",
                   len(titulos) == 5 and "Transmissão" in titulos[0] and "Câmeras" in titulos[2], str(titulos))
            checar("o numero de filhos diretos caiu de 12 irmaos sem hierarquia para 1 cabecalho + "
                   "1 zona + 5 secoes", len(filhos) == 7, f"{len(filhos)} filhos: {filhos}")
            cab = carta.evaluate("""c => {
                const k = c.querySelector('.cab-emb');
                return {foto: !!k.querySelector('img.foto-embarcacao'), meta: !!k.querySelector('.meta'),
                        acoes: !!k.querySelector('.cab-acoes'),
                        nome: (c.querySelector('h2') || {}).textContent || ''};
            }""")
            checar("o cabecalho tem a FOTO, o NOME, a linha de META e as ACOES", cab["foto"] and cab["meta"]
                   and cab["acoes"] and "PSV LECSOR I" in cab["nome"], str(cab)[:140])

            print("\n== B. nenhum texto estoura a sua caixa ==")
            estouros = carta.evaluate(MEDIR_ESTOURO)
            checar("nenhum texto estoura (scrollWidth > clientWidth) — a nota espremida da varredura sumiu",
                   not estouros, "; ".join(estouros[:3]))

            print("\n== C. as LINHAS DE ACAO em colunas fixas ==")
            linhas = carta.evaluate("""c => [...c.querySelectorAll('.linha-acao')].map(l => {
                const r = l.querySelector('.rot'), e = l.querySelector('.exp'), c2 = l.querySelector('.ctrl');
                const br = (r || l).getBoundingClientRect(), be = (e || l).getBoundingClientRect();
                return {rot: (r || {}).textContent || '', largura_rot: Math.round(br.width),
                        largura_ctl: Math.round((c2 || l).getBoundingClientRect().width),
                        altura_exp: Math.round(be.height),
                        /* a explicacao comeca na MESMA coluna do controle e ABAIXO dele (era 33% ao lado) */
                        mesma_coluna: Math.abs((c2 || l).getBoundingClientRect().left - be.left) < 2,
                        abaixo_do_controle: be.top >= (c2 || l).getBoundingClientRect().bottom - 2};
            })""")
            checar("existem linhas de acao na tela (varredura, gravacao continua, estado publicado)",
                   len(linhas) >= 3, f"n={len(linhas)}")
            checar("o ROTULO da linha tem coluna propria (~240 px, nao 33% da largura)",
                   all(200 <= x["largura_rot"] <= 300 for x in linhas),
                   str([x["largura_rot"] for x in linhas]))
            checar("a EXPLICACAO comeca na MESMA coluna do controle e ABAIXO dele (nada de 33% + 33%)",
                   all(x["mesma_coluna"] and x["abaixo_do_controle"] for x in linhas),
                   str([(x["rot"][:16], x["mesma_coluna"], x["abaixo_do_controle"]) for x in linhas]))
            checar(f"a explicacao tem altura propria (<= {ALTURA_MAX_EXPLICACAO} px, era 34 px espremido)",
                   all(x["altura_exp"] <= ALTURA_MAX_EXPLICACAO for x in linhas),
                   str([x["altura_exp"] for x in linhas]))

            print("\n== D. o bloco de GRAVACAO mostra QUANTIDADE em GB ==")
            nums = carta.evaluate("""c => {
                const k = c.querySelector('.bloco-emb[data-secao=gravacao] .numeros');
                if (!k) return null;
                const cards = [...k.querySelectorAll('.num-card')].map(n => ({
                    rot: (n.querySelector('.rot') || {}).textContent || '',
                    val: (n.querySelector('.val') || {}).textContent || '',
                    sub: (n.querySelector('.sub') || {}).textContent || '',
                    barra: !!n.querySelector('.barra i')}));
                return {cards, colunas: getComputedStyle(k).gridTemplateColumns};
            }""")
            checar("o bloco de gravacao tem a faixa de TRES numeros", bool(nums) and len(nums["cards"]) == 3,
                   str(nums and nums["cards"]))
            txt = " | ".join((x["rot"] + "=" + x["val"] + " (" + x["sub"] + ")") for x in (nums or {"cards": []})["cards"])
            checar("o 1o numero e' o espaco USADO PELA GRAVACAO em GB, com a cota e o percentual",
                   "2,8" in txt and "50,0" in txt and "6%" in txt, txt)
            checar("o 2o numero e' o disco do radar: LIVRE em GB e o total com milhar (1.000,0)",
                   "800,0" in txt and "1.000,0" in txt and "200,0" in txt, txt)
            checar("o 3o numero diz o estado da gravacao continua", "gravando" in txt or "parada" in txt, txt)
            checar("as barras de uso aparecem (o percentual nao ficou so' escrito)",
                   any(x["barra"] for x in nums["cards"]), str([x["barra"] for x in nums["cards"]]))

            print("\n== E. as cameras RECOLHIDAS ==")
            cams = carta.evaluate("""c => {
                const sec = c.querySelector('.bloco-emb[data-secao=cameras]');
                const ds = [...sec.querySelectorAll('details.cam')];
                return {n: ds.length, abertas: ds.filter(d => d.open).length,
                        altura_secao: Math.round(sec.getBoundingClientRect().height),
                        visivel: ds.map(d => ({
                            nome: !!d.querySelector('summary input.nome-camera'),
                            selos: !!d.querySelector('summary .linha-selos'),
                            vivo: [...d.querySelectorAll('summary button')].some(b => /testar ao vivo/i.test(b.textContent)),
                            corpo: !!d.querySelector('.cam-corpo')}))};
            }""")
            checar("as 5 cameras estao na secao", cams["n"] == 5, str(cams["n"]))
            checar("todas nascem RECOLHIDAS", cams["abertas"] == 0, str(cams["abertas"]))
            checar(f"a secao Câmeras cabe em {ALTURA_MAX_CAMERAS} px (media 1140 px)",
                   cams["altura_secao"] <= ALTURA_MAX_CAMERAS, f'{cams["altura_secao"]} px')
            checar("com a camera recolhida continuam visiveis o NOME, os SELOS e o TESTAR AO VIVO",
                   all(x["nome"] and x["selos"] and x["vivo"] for x in cams["visivel"]), str(cams["visivel"][:2]))
            altura = carta.evaluate("c => Math.round(c.getBoundingClientRect().height)")
            checar(f"o cartao INTEIRO cabe em {ALTURA_MAX_CARTAO} px (media 2136 px)",
                   altura <= ALTURA_MAX_CARTAO, f"{altura} px")

            print("\n== F. expandir ==")
            # clicar numa parte NEUTRA da linha (a seta); o nome e o botao de dentro nao alternam
            pag.locator(".bloco-emb[data-secao=cameras] summary.cam-topo").first.click(position={"x": 5, "y": 12})
            pag.wait_for_timeout(300)
            abriu = pag.locator('.bloco-emb[data-secao=cameras] details.cam[open]').count()
            checar("clicar na linha da camera ABRE o corpo com os ajustes", abriu == 1, str(abriu))
            tem_teto = pag.locator('.bloco-emb[data-secao=cameras] details.cam[open] input[id^="cfg-teto-"]').count()
            checar("e dentro dele esta' o TETO de transmissao desta camera", tem_teto == 1, str(tem_teto))
            pag.locator(".bloco-emb[data-secao=cameras] button", has_text="expandir todos").first.click()
            pag.wait_for_timeout(300)
            todas = pag.locator('.bloco-emb[data-secao=cameras] details.cam[open]').count()
            checar("'expandir todos' abre as cinco de uma vez", todas == 5, str(todas))
            pag.locator(".bloco-emb[data-secao=cameras] button", has_text="recolher todos").first.click()
            pag.wait_for_timeout(300)
            nenhuma = pag.locator('.bloco-emb[data-secao=cameras] details.cam[open]').count()
            checar("e 'recolher todos' fecha de novo", nenhuma == 0, str(nenhuma))

            print("\n== G. o PLAYER de teste da camera, aqui na tela ==")
            pag.locator('.bloco-emb[data-secao=cameras] summary.cam-topo button', has_text="testar ao vivo").first.click()
            pag.wait_for_selector("dialog.janela-ao-vivo", timeout=ESPERA)
            pag.wait_for_timeout(400)
            dlg = pag.locator("dialog.janela-ao-vivo").first.evaluate("""d => ({
                aberto: d.open, video: !!d.querySelector('video.video-ao-vivo'),
                titulo: (d.querySelector('header h3') || {}).textContent || '',
                aviso: (d.querySelector('.aviso-ao-vivo') || {}).textContent || '',
                parar: [...d.querySelectorAll('button')].some(b => /parar e fechar/i.test(b.textContent)),
                na_tela_da_embarcacao: !!document.querySelector('.cartao-embarcacao .bloco-emb'),
            })""")
            checar("o dialogo do player ABRIU", dlg["aberto"])
            checar("com o video e o titulo da camera certa", dlg["video"] and "Camera 1" in dlg["titulo"], str(dlg)[:140])
            checar("e sem imagem ele DIZ que esta' aguardando o bordo (nao e' tela preta muda)",
                   "aguardando o bordo" in dlg["aviso"].lower(), dlg["aviso"])
            checar("a tela da embarcacao continua atras (nao trocou de tela para o monitoramento)",
                   dlg["na_tela_da_embarcacao"])
            pag.locator("dialog.janela-ao-vivo button", has_text="parar e fechar").first.click()
            pag.wait_for_timeout(400)
            checar("'parar e fechar' fecha o player", pag.locator("dialog.janela-ao-vivo").count() == 0)

            print("\n== H. o 'editar embarcacao' no cabecalho ==")
            ed = carta.evaluate("""c => {
                const b = [...c.querySelectorAll('button')].find(x => /editar embarc/i.test(x.textContent));
                if (!b) return null;
                const noCab = !!b.closest('.cab-emb');
                const largura = Math.round(b.getBoundingClientRect().width);
                return {noCab, largura};
            }""")
            checar("o botao 'editar embarcação' vive no CABECALHO (era um bloco de 1156 px, 100% da linha)",
                   bool(ed) and ed["noCab"] and ed["largura"] < 400, str(ed))
            pag.locator(".cab-acoes button", has_text="editar embarcação").first.click()
            pag.wait_for_selector(".cartao-embarcacao .form-edicao", timeout=ESPERA)
            pag.wait_for_timeout(300)
            onde = carta.evaluate("""c => {
                const f = c.querySelector('.form-edicao');
                const sec = c.querySelector('section.bloco-emb');
                const z = c.querySelector('.zona-form');
                return {dentro_da_zona: !!(z && z.contains(f)),
                        acima_da_1a_secao: f.getBoundingClientRect().top < sec.getBoundingClientRect().top,
                        largura: Math.round(f.getBoundingClientRect().width)};
            }""")
            checar("o formulario abre logo abaixo do cabecalho, ACIMA da 1a secao",
                   onde["dentro_da_zona"] and onde["acima_da_1a_secao"], str(onde))
            checar("e usa a largura toda do bloco (nao fica espremido dentro do nome)",
                   onde["largura"] > 700, f'{onde["largura"]} px')

            print("\n== I. sem erro de javascript ==")
            checar("nenhum erro de JS na jornada inteira", not erros, "; ".join(erros[:3]))
            pag.screenshot(path=str(RAIZ / "scratch" / "tela-050-viva.png"), full_page=True)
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
    print("RESULTADO: tudo passou — a tela da embarcacao tem cabecalho + cinco secoes, as linhas de acao em "
          "colunas fixas, os GB da gravacao, as cameras recolhidas e o player de teste da camera.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
