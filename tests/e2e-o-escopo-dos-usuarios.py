#!/usr/bin/env python3
"""A AREA DE USUARIOS: papel legivel, empresa escolhida e o escopo na linha (rodada 051).

Pedido do dono, verbatim (10/12/2026):

  *"precisamos trabalhar agora na área de usuários, está meio bagunçado, não sei qual papel é utilizado
  para cada tipo de usuário, não consigo diferenciar por empresa, embarcação ou total"*

O DEFEITO medido (`scratch/mede-051-usuarios.py`, navegador real 1440x900, area util 1224 px):

  * os QUATRO campos do cadastro eram `INPUT[text]` de 281 px — inclusive **papel** e **cliente**: o papel
    aceitava qualquer string e a empresa exigia decorar o ID;
  * a tabela tinha 9 colunas e NENHUMA dizia onde a pessoa enxerga; a coluna "Cliente" mostrava o id cru
    (`petrobras`) e ficava vazia em 4 das 7 linhas;
  * `cliente@petrobras.test` (todas as embarcacoes) e `operacao@petrobras.test` (2 de 4) eram **linhas
    visualmente identicas**;
  * o escopo abria num painel ABAIXO da tabela (y=711; a tabela terminava em 710), com caixas de 1154 px.

O que esta prova MEDE, com a API de verdade (banco proprio) e um Chromium de verdade:

  A) o cadastro e' GUIADO: papel e empresa sao `<select>` (5 papeis; nomes das empresas, nunca id), o campo
     empresa some fora do papel cliente, e cliente sem empresa e' recusado na tela;
  B) a tabela tem a coluna "ONDE ENXERGA" e NAO tem mais o id do cliente; cada linha diz a sua natureza —
     total, empresa, "2 de 4", bordo — e as duas linhas de cliente deixam de ser identicas;
  C) o escopo abre DENTRO DA LINHA (entre ela e a proxima), nao num painel no fim da pagina; a caixa mestra
     "todas as embarcacoes" governa as caixas; o observador nao tem caixa e diz somente leitura;
  D) salvar 1 embarcacao muda a linha para "1 de 4" (ida e volta com a API);
  E) os filtros por empresa e por papel funcionam; os tres numeros da carteira aparecem;
  F) nenhum texto estoura a celula e nao ha erro de javascript.

    python tests/e2e-o-escopo-dos-usuarios.py
"""
from __future__ import annotations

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

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
falhas: list[str] = []
SENHA = "senha-dos-usuarios-051"
EMAIL = "admin@lecsor.test"
ESPERA = 20000

USUARIOS = [
    ("op-1", "operador@lecsor.test", "Operador LECSOR", "operador", None),
    ("tec-1", "tecnico@lecsor.test", "Tecnico do bordo", "tecnico", None),
    ("obs-1", "observador@petrobras.test", "Fiscal Petrobras", "observador", None),
    ("cli-1", "cliente@petrobras.test", "Cliente Petrobras (todas)", "cliente", "petrobras"),
    ("cli-2", "operacao@petrobras.test", "Operacao (2 embarcacoes)", "cliente", "petrobras"),
    ("cli-3", "shell@shell.test", "Cliente Shell", "cliente", "shell"),
]
EMBARCACOES = [("emb-1", "petrobras", "PSV LECSOR I"), ("emb-2", "petrobras", "PSV LECSOR II"),
               ("emb-3", "petrobras", "PSV LECSOR III"), ("emb-4", "petrobras", "AHTS LECSOR"),
               ("emb-shell", "shell", "PSV Shell I")]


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


def semear(banco: pathlib.Path) -> None:
    """A carteira do dono: 2 empresas, 5 embarcacoes, 7 usuarios (um de cada papel)."""
    con = sqlite3.connect(str(banco))
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()

    def user(uid, email, nome, papel, cliente):
        con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,
                       interacoes,ativo) VALUES (?,?,?,?,?,?,?,200000,1)""",
                    (uid, email, nome, papel, cliente, senha, salt))
    user("admin", EMAIL, "Alexandre", "admin", None)
    for u in USUARIOS:
        user(*u)
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('petrobras','Petrobras')")
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('shell','Shell Brasil')")
    for e in EMBARCACOES:
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,?,?)", e)
    # a `cli-2` ve' SO' duas; a `cli-1` nao tem vinculo nenhum (todas as da empresa)
    for emb in ("emb-1", "emb-3"):
        con.execute("INSERT OR REPLACE INTO usuario_embarcacoes (usuario_id,embarcacao_id) VALUES ('cli-2',?)",
                    (emb,))
    con.commit()
    con.close()


def entrar(pag, base: str, email: str, senha: str) -> None:
    pag.goto(base + "/entrada/")
    pag.fill("#email", email)
    pag.fill("#senha", senha)
    pag.click("form#form-entrar button[type=submit]")
    pag.wait_for_selector("button[data-tela=empresas]", timeout=ESPERA)
    pag.wait_for_load_state("networkidle")


def linha_de(pag, email: str):
    return pag.locator("#tela tbody tr.usuario").filter(has_text=email).first


MEDIR_ESTOURO = """() => {
  const out = [];
  for (const el of document.querySelectorAll('#tela table th, #tela table td, #tela .papel-card')) {
    if (el.offsetParent === null) continue;
    if (el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0) {
      out.push(el.tagName + ' ' + el.scrollWidth + '>' + el.clientWidth + ' :: '
               + (el.textContent || '').trim().slice(0, 40));
    }
  }
  return out;
}"""


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-usuarios-051-"))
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
        semear(banco)
        st, corpo, cookie = pedir(base + "/api/entrar", {"email": EMAIL, "senha": SENHA})
        checar("o admin entrou na API", st == 200 and bool(cookie), f"{st}")

        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=_chromium())
            pag = nav.new_page(viewport={"width": 1440, "height": 900})
            erros: list[str] = []
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
            pag.on("dialog", lambda d: d.accept())
            entrar(pag, base, EMAIL, SENHA)
            pag.locator("button[data-tela=usuarios]").first.click()
            pag.wait_for_selector("#tela table", timeout=ESPERA)
            pag.wait_for_timeout(600)

            print("\n== A. o cadastro GUIADO (papel e empresa sao escolha)")
            pa = pag.evaluate("""() => {
                /* defensivo de proposito: no codigo ANTIGO estes campos sao <input> (sem `options`), e a
                   prova vermelha precisa medir isso como FALHA nomeada — nao estourar antes de medir. */
                const s = document.getElementById('u-papel');
                const e = document.getElementById('u-empresa');
                const ops = (n) => (n && n.tagName === 'SELECT') ? [...n.options] : [];
                return {tagPapel: s ? s.tagName : '(nao existe)',
                        opcoesPapel: ops(s).map(o => o.value),
                        opcaoVazia: ops(s).some(o => !o.value),
                        tagEmpresa: e ? e.tagName : '(nao existe)',
                        opcoesEmpresa: ops(e).map(o => o.textContent.trim()),
                        valorInicial: s ? s.value : ''};
            }""")
            checar("o PAPEL e' um <select> com os CINCO papeis (era campo de texto livre)",
                   pa["tagPapel"] == "SELECT" and len(pa["opcoesPapel"]) == 5 and not pa["opcaoVazia"],
                   str(pa["opcoesPapel"]))
            checar("a EMPRESA e' um <select> com os NOMES das empresas (era o id digitado à mão)",
                   pa["tagEmpresa"] == "SELECT" and "Petrobras" in " ".join(pa["opcoesEmpresa"])
                   and "Shell Brasil" in " ".join(pa["opcoesEmpresa"]), str(pa["opcoesEmpresa"])[:120])
            checar("os cinco papeis aparecem como CARTOES, dizendo onde enxergam",
                   pag.locator(".papeis .papel-card").count() == 5
                   and "enxerga" in pag.locator(".papeis .papel-card").first.inner_text().lower())
            nome_empresa_visivel = pag.evaluate(
                "() => { const n = document.getElementById('u-empresa');"
                " return !!n && n.parentElement.offsetParent !== null; }")
            checar("no papel cliente, o campo da EMPRESA esta' visivel", nome_empresa_visivel)
            pag.select_option("#u-papel", "admin")
            pag.wait_for_timeout(250)
            sumiu = pag.evaluate(
                "() => document.getElementById('u-empresa').parentElement.offsetParent === null")
            checar("fora do papel cliente (ex.: administrador) o campo da EMPRESA DESAPARECE", sumiu)
            pag.select_option("#u-papel", "cliente")
            pag.wait_for_timeout(200)

            print("\n== A2. cliente sem empresa e' RECUSADO na tela")
            pag.fill("#u-email", "sem-empresa@teste.test")
            pag.fill("#u-nome", "Sem empresa")
            pag.select_option("#u-papel", "cliente")
            pag.select_option("#u-empresa", "")
            pag.locator("#tela button", has_text="Criar usuário").first.click()
            pag.wait_for_timeout(500)
            recusa = pag.locator("#tela .recado.ruim").first.inner_text()
            checar("sem escolher a empresa, a tela RECUSA antes de chamar a API",
                   "escolha a empresa" in recusa.lower(), recusa[:80])
            st, corpo, _ = pedir(base + "/api/usuarios?credencial=0", cookie=cookie)
            emails = [u["email"] for u in (corpo.get("usuarios") or [])]
            checar("e o usuário NÃO foi criado", "sem-empresa@teste.test" not in emails, str(len(emails)))

            print("\n== B. a tabela: a coluna 'Onde enxerga' e as TRES naturezas de escopo")
            colunas = pag.evaluate(
                "() => [...document.querySelectorAll('#tela table thead th')].map(t => t.innerText.trim())")
            checar("a coluna 'Onde enxerga' existe (era o que faltava)", "Onde enxerga" in colunas, str(colunas))
            checar("e NAO existe mais coluna com o id do cliente", "Cliente" not in colunas)
            textos = {}
            for em in ("admin@lecsor.test", "observador@petrobras.test", "cliente@petrobras.test",
                       "operacao@petrobras.test", "tecnico@lecsor.test"):
                textos[em] = linha_de(pag, em).evaluate("""tr => {
                    const c = tr.querySelector('.escopo-cel');
                    return c ? (c.querySelector('b').textContent + ' | '
                                + (c.querySelector('.pill') || {}).textContent) : '';
                }""")
            checar("administrador -> 'Todas as empresas' + selo total",
                   "Todas as empresas" in textos["admin@lecsor.test"]
                   and "total" in textos["admin@lecsor.test"], textos["admin@lecsor.test"])
            checar("observador -> 'Todas as empresas' + selo leitura",
                   "Todas as empresas" in textos["observador@petrobras.test"]
                   and "leitura" in textos["observador@petrobras.test"], textos["observador@petrobras.test"])
            checar("cliente sem vínculo -> empresa 'Petrobras' + 'todas as embarcações'",
                   "Petrobras" in textos["cliente@petrobras.test"]
                   and "todas as embarcações" in textos["cliente@petrobras.test"], textos["cliente@petrobras.test"])
            checar("cliente com vínculo -> 'Petrobras' + '2 de 4' (a queixa literal do dono)",
                   textos["operacao@petrobras.test"].startswith("Petrobras")
                   and "2 de 4" in textos["operacao@petrobras.test"], textos["operacao@petrobras.test"])
            checar("técnico -> 'PC de captura (bordo)'",
                   "PC de captura" in textos["tecnico@lecsor.test"], textos["tecnico@lecsor.test"])
            checar("as DUAS linhas de cliente deixaram de ser idênticas",
                   textos["cliente@petrobras.test"] != textos["operacao@petrobras.test"],
                   f'{textos["cliente@petrobras.test"]} != {textos["operacao@petrobras.test"]}')

            print("\n== C. o escopo abre DENTRO da linha")
            checar("nao existe mais o painel no fim da pagina (#escopo-de-acesso)",
                   pag.locator("#escopo-de-acesso").count() == 0)
            checar("e nao existe mais botao 'escopo de acesso' na coluna Ação",
                   pag.locator("#tela tbody button", has_text="escopo de acesso").count() == 0)
            linha_de(pag, "operacao@petrobras.test").click()
            pag.wait_for_selector("tr.linha-detalhe .detalhe-cab", timeout=ESPERA)
            pag.wait_for_timeout(400)
            geo = pag.evaluate("""() => {
                const det = document.querySelector('tr.linha-detalhe');
                const tr = det.previousElementSibling;
                const b = det.getBoundingClientRect(), r = tr.getBoundingClientRect();
                const prox = det.nextElementSibling;
                return {y_det: Math.round(b.y), y_linha: Math.round(r.y), h_linha: Math.round(r.height),
                        y_prox: prox ? Math.round(prox.getBoundingClientRect().y) : null,
                        uid_da_linha: tr.dataset.uid, uid_do_detalhe: det.dataset.uid,
                        cab: det.querySelector('.detalhe-cab').textContent.trim(),
                        mestra: (det.querySelector('.ck-todas input') || {}).checked,
                        caixas: [...det.querySelectorAll('.ck-emb input')].length};
            }""")
            checar("o detalhe nasce LOGO ABAIXO da linha clicada (e antes da próxima)",
                   geo["uid_da_linha"] == geo["uid_do_detalhe"]
                   and abs(geo["y_det"] - (geo["y_linha"] + geo["h_linha"])) <= 2
                   and (geo["y_prox"] is None or geo["y_det"] < geo["y_prox"]), str(geo)[:150])
            checar("com as 4 embarcações da empresa em caixas", geo["caixas"] == 4, str(geo["caixas"]))
            checar("e a caixa mestra DESMARCADA (o cliente tem 2 marcadas)", geo["mestra"] is False)
            pag.locator("tr.linha-detalhe .ck-todas input").first.check()
            pag.wait_for_timeout(250)
            travadas = pag.evaluate(
                "() => [...document.querySelectorAll('tr.linha-detalhe .ck-emb input')].every(c => c.disabled)")
            checar("marcar 'todas as embarcações' desabilita as caixas de embarcação", travadas)

            print("\n== C2. o observador nao tem caixa e diz SOMENTE LEITURA")
            linha_de(pag, "observador@petrobras.test").click()
            pag.wait_for_selector("tr.linha-detalhe .detalhe-cab", timeout=ESPERA)
            pag.wait_for_timeout(400)
            obs = pag.evaluate("""() => {
                const det = document.querySelector('tr.linha-detalhe');
                return {uid: det.dataset.uid, caixas: det.querySelectorAll('input[type=checkbox]').length,
                        texto: det.innerText};
            }""")
            checar("a linha do observador abre o detalhe SEM caixa nenhuma", obs["caixas"] == 0, str(obs["caixas"]))
            checar("e explica que é somente LEITURA (radar e FLIR)",
                   "somente leitura" in obs["texto"].lower() and "flir" in obs["texto"].lower(),
                   obs["texto"][:100].replace("\n", " "))

            print("\n== D. salvar o escopo muda a LINHA (ida e volta com a API)")
            linha_de(pag, "operacao@petrobras.test").click()
            pag.wait_for_selector("tr.linha-detalhe .detalhe-cab", timeout=ESPERA)
            pag.wait_for_timeout(300)
            det = pag.locator("tr.linha-detalhe")
            for i in det.locator(".ck-emb input").all():
                if i.is_checked():
                    i.uncheck()
            det.locator(".ck-emb input").first.check()
            det.locator("button", has_text="Salvar escopo").click()
            try:   # a resposta chega no aviso flutuante (no código antigo, só no recado do topo)
                pag.wait_for_selector(".aviso-flutuante", timeout=4000)
            except Exception:  # noqa: BLE001
                pag.wait_for_selector("#tela .recado", timeout=ESPERA)
            novo = ""
            for _ in range(25):                                        # e a linha se atualiza depois do redesenho
                novo = linha_de(pag, "operacao@petrobras.test").evaluate("""tr => {
                    const c = tr.querySelector('.escopo-cel');
                    return (c.querySelector('b').textContent + ' | ' + (c.querySelector('.pill') || {}).textContent);
                }""")
                if "1 de 4" in novo:
                    break
                pag.wait_for_timeout(200)
            checar("marcar UMA embarcação faz a linha dizer '1 de 4'", "1 de 4" in novo, novo)
            st, corpo, _ = pedir(base + "/api/usuarios/cli-2/embarcacoes", cookie=cookie)
            concedidas = [e["id"] for e in (corpo.get("embarcacoes") or []) if e["concedida"]]
            checar("e o banco tem exatamente UMA concedida", st == 200 and len(concedidas) == 1,
                   f"{st} {concedidas}")

            print("\n== G. as ações da LINHA respondem onde o admin está olhando")
            # RODADA 052 — o dono, 10/12/2026: "estou clicando em redefinir senha e nao consigo, nada
            # acontece". Medido antes da correção: o POST respondia 200 e a senha nova nascia no TOPO da
            # tela (fora da vista) e ainda era APAGADA pelo redesenho do `atualizar()`.
            def esperar_aviso(limite=4000):
                """Espera o aviso flutuante SEM estourar: no código antigo ele não existe, e o defeito tem de
                sair como FALHA nomeada, não como exceção."""
                try:
                    pag.wait_for_selector(".aviso-flutuante", timeout=limite)
                except Exception:  # noqa: BLE001
                    pass

            linha_de(pag, "operacao@petrobras.test").locator("button", has_text="redefinir senha").first.click()
            esperar_aviso()
            pag.wait_for_timeout(1500)
            aviso = pag.evaluate("""() => {
                const a = document.querySelector('.aviso-flutuante');
                if (!a) return null;
                const r = a.getBoundingClientRect();
                const cod = a.querySelector('code');
                return {texto: a.innerText, top: Math.round(r.top), bottom: Math.round(r.bottom),
                        na_area_visivel: r.top >= 0 && r.bottom <= innerHeight,
                        fixo: getComputedStyle(a).position === 'fixed',
                        senha: cod ? cod.textContent.trim() : '',
                        quantos: document.querySelectorAll('.aviso-flutuante').length,
                        tela_redesenhada: document.querySelectorAll('#tela .recado').length >= 1
                                          && !!document.querySelector('#tela table')};
            }""")
            checar("o aviso aparece FIXO e dentro da área visível (não no topo da página)",
                   bool(aviso) and aviso["fixo"] and aviso["na_area_visivel"], str(aviso)[:150])
            checar("com a SENHA NOVA legível (e o texto diz que aparece uma única vez)",
                   bool(aviso) and len(aviso["senha"]) >= 8 and " " not in aviso["senha"]
                   and "uma única vez" in aviso["texto"].lower(), (aviso or {}).get("senha", ""))
            checar("e ele SOBREVIVE ao redesenho da tela (a tela foi redesenhada e ele ficou)",
                   bool(aviso) and aviso["quantos"] == 1 and aviso["tela_redesenhada"])
            if pag.locator(".aviso-flutuante").count():
                pag.locator(".aviso-flutuante button", has_text="fechar").first.click()
                pag.wait_for_timeout(300)
            checar("'fechar' tira o aviso da tela", pag.locator(".aviso-flutuante").count() == 0)

            linha_de(pag, "operacao@petrobras.test").locator("button", has_text="desativar").first.click()
            esperar_aviso()
            pag.wait_for_timeout(1200)
            texto = (pag.locator(".aviso-flutuante").first.inner_text()
                     if pag.locator(".aviso-flutuante").count() else "")
            checar("desativar também responde na hora (e diz que a sessão cai)",
                   "DESATIVADO" in texto and "sessão" in texto, texto[:90])
            ativo = linha_de(pag, "operacao@petrobras.test").evaluate(
                "tr => tr.children[4].innerText.trim()")
            checar("e a linha passa a dizer 'não' em Ativo", ativo.lower().startswith("n"), ativo)
            if pag.locator(".aviso-flutuante").count():
                pag.locator(".aviso-flutuante button", has_text="fechar").first.click()
            pag.wait_for_timeout(200)

            print("\n== E. filtros e os tres numeros da carteira")
            pag.select_option("#us-filtro-empresa", "shell")
            pag.wait_for_timeout(400)
            n_shell = pag.locator("#tela tbody tr.usuario").count()
            checar("o filtro por EMPRESA (Shell) mostra 1 usuário", n_shell == 1, str(n_shell))
            pag.select_option("#us-filtro-empresa", "")
            pag.select_option("#us-filtro-papel", "observador")
            pag.wait_for_timeout(400)
            n_obs = pag.locator("#tela tbody tr.usuario").count()
            checar("o filtro por PAPEL (observador) mostra 1 usuário", n_obs == 1, str(n_obs))
            pag.select_option("#us-filtro-papel", "")
            pag.wait_for_timeout(400)
            nums = pag.evaluate("""() => [...document.querySelectorAll('#tela .numeros .num-card')]
                .map(c => [c.querySelector('.rot').textContent, c.querySelector('.val').textContent])""")
            checar("os tres numeros da carteira estão no topo (usuários / enxergam tudo / empresas)",
                   len(nums) == 3 and nums[0][1] == "7", str(nums))

            print("\n== F. nada estourando e sem erro de javascript")
            estouro = pag.evaluate(MEDIR_ESTOURO)
            checar("nenhum texto estoura a célula ou o cartão de papel", not estouro, str(estouro[:3]))
            checar("nenhum erro de javascript na jornada inteira", not erros, "; ".join(erros[:3]))
            pag.screenshot(path=str(RAIZ / "scratch" / "tela-051-usuarios.png"), full_page=True)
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
        print("RESULTADO: %d falha(s): %s" % (len(falhas), "; ".join(falhas)))
        return 1
    print("RESULTADO: tudo passou — o cadastro é escolha, a coluna 'Onde enxerga' diz total/empresa/"
          "embarcação e o escopo abre dentro da linha.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
