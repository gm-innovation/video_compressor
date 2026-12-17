"""A TELA DE GRAVACOES POR EMBARCACAO (rodada 054).

O dono (10/12/2026, com print da tela de Gravacoes):
  "a tela de gravacoes do observador esta igual ao do cliente normal, como o observador vai selecionar
   qual dos radares de qual embarcacao ele quer visualizar/gravar a linha do tempo?"
e a solucao que ele aprovou (10/12/2026):
  "e se houvessem sublinks no sidebar? Gravacoes > Empresa1 > Embarcacao1 Embarcacao2 Embarcacao3;
   Empresa2 > Embarcacao1".

O que este teste PROVA, com servidor e navegador de verdade (2 empresas, 4 embarcacoes — uma delas sem
nada publicado — e 9 blocos de 1 min das 16:05 as 16:11 publicados pelo bordo):

  A. a ARVORE existe no menu do observador: as empresas e, dentro de cada uma, as embarcacoes;
  B. a embarcacao SEM HD publicado aparece marcada como tal (nao leva a tela em branco);
  C. em "todas", a faixa NAO afirma "costurados sem emenda" quando junta barcos diferentes;
  D. escolhida a embarcacao na arvore, a linha do tempo e' SO' a dela (blocos, nota e titulo);
  E. o seletor de camera continua sendo radar/FLIR — e so' os da embarcacao escolhida;
  F. o observador NAO tem o seletor do cabecalho na tela de Gravacoes (a arvore e' a fonte da escolha);
  G. "todas as embarcacoes" volta a visao somada;
  H. o CLIENTE com 2+ embarcacoes TEM o seletor no cabecalho na tela de Gravacoes, e a linha do tempo
     obedece ao que esta' marcado (o mesmo defeito, a mesma correcao).

    python tests/e2e-gravacoes-por-embarcacao.py
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import os
import pathlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]
from playwright.sync_api import sync_playwright  # noqa: E402

SENHA = "senha-do-observador-054"
SENHA_CLI = "senha-do-cliente-054"
OBS = "observador@demo.test"
CLI = "cliente@demo.test"
TOKEN = "token-do-bordo-054"

falhas: list[str] = []
ok_n = 0


def ok(nome: str, cond: bool, detalhe: str = "") -> None:
    global ok_n
    if cond:
        ok_n += 1
        print(f"  ok  {nome}" + (f"  [{detalhe}]" if detalhe else ""))
    else:
        falhas.append(nome + (f"  [{detalhe}]" if detalhe else ""))
        print(f"  FALHA  {nome}" + (f"  [{detalhe}]" if detalhe else ""))


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _chromium() -> str | None:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    achados = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(achados[0]) if achados else None


def pedir(metodo: str, url: str, corpo=None, token: str = ""):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    cab = {"Content-Type": "application/json"} if dados else {}
    if token:
        cab["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=dados, method=metodo, headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            return f.status, json.loads(f.read() or b"{}")
    except Exception as e:  # noqa: BLE001
        try:
            return getattr(e, "code", 0), json.loads(e.read() or b"{}")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            return 0, {"erro": str(e)}


def _usuario(con, uid: str, email: str, papel: str, cliente_id, senha: str) -> None:
    salt = os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,
                   interacoes,ativo) VALUES (?,?,?,?,?,?,?,200000,1)""",
                (uid, email, email, papel, cliente_id, h, salt))


def semear(banco: pathlib.Path) -> None:
    con = sqlite3.connect(str(banco))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('armador','Armador Exemplo')")
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('outra','Outra Empresa')")
    for eid, cid, nome in (("emb-a", "armador", "PSV Exemplo I"),
                           ("emb-b", "armador", "PSV Exemplo II"),
                           ("emb-d", "armador", "PSV Sem HD"),
                           ("emb-c", "outra", "AHTS Terceiro")):
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,?,?)", (eid, cid, nome))
    for cid, emb, rot, tipo in (("cam-a-radar", "emb-a", "Radar de óleo", "radar"),
                                ("cam-a-flir", "emb-a", "Câmera FLIR", "flir"),
                                ("cam-b-radar", "emb-b", "Radar de óleo", "radar"),
                                ("cam-d-radar", "emb-d", "Radar de óleo", "radar"),
                                # A CAMERA COMUM (nao e' radar nem FLIR): a gravacao dela e' do CLIENTE.
                                # E' a que vazava para o observador (dono, 10/12/2026) e a que este
                                # teste passou a medir.
                                ("cam-a-cam1", "emb-a", "Câmera 1", "camera"),
                                ("cam-c-radar", "emb-c", "Radar de óleo", "radar")):
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo)
                       VALUES (?,?,?,?,'',1,'','','dshow','',1500,?)""", (cid, emb, rot, cid, tipo))
    _usuario(con, "obs", OBS, "observador", None, SENHA)
    _usuario(con, "cli", CLI, "cliente", "armador", SENHA_CLI)
    con.commit()
    con.close()


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-grav-054-"))
    banco = tmp / "pipeline.db"
    porta = porta_livre()
    base = f"http://127.0.0.1:{porta}"
    env = dict(os.environ)
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_DESTINO_SRT", "LECSOR_LICENCA"):
        env.pop(k, None)
    hd_do_teste = tmp / "hd"
    hd_do_teste.mkdir(parents=True, exist_ok=True)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SEM_AMBIENTE": "1", "LECSOR_TOKEN_INGESTAO": TOKEN,
                "LECSOR_HD_DIR": str(hd_do_teste), "PYTHONIOENCODING": "utf-8"})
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

        # O BORDO PUBLICA: emb-a (radar + FLIR), emb-b (radar) e emb-c (radar) — 3 blocos de 1 min cada,
        # das 16:05 as 16:11. A emb-d NAO publica nada (e' a que tem de aparecer como "sem HD").
        for emb, cam, rot, tipo, inicio in (("emb-a", "cam-a-radar", "Radar de óleo", "radar", "16:05"),
                                           ("emb-a", "cam-a-flir", "Câmera FLIR", "flir", "16:06"),
                                           ("emb-b", "cam-b-radar", "Radar de óleo", "radar", "16:07"),
                                           ("emb-a", "cam-a-cam1", "Câmera 1", "camera", "16:09"),
                                           ("emb-c", "cam-c-radar", "Radar de óleo", "radar", "16:08")):
            h, m = inicio.split(":")
            # A DATA E' A DE HOJE (T014b, 16/12/2026): a tela de Gravacoes desenha o dia do CAMPO DA DATA,
            # que abre em hoje. Com a data FIXA no passado ("2026-12-10", escrita na rodada 054, quando
            # aquele dia ERA hoje) a fita ficava vazia — catalogo certo, faixa vazia — e a prova acusava
            # defeito de produto onde havia prova podre por data fixa. Medido: `audit/A003-sonda-20261216.txt`.
            hoje = datetime.date.today().isoformat()
            data_do_nome = hoje.replace("-", "")
            # O NOME E' O DO BORDO DE VERDADE (16/12/2026): `bloco-AAAAMMDD-HHMMSS.mp4` — e' o unico formato
            # que a rota de PEDIDO aceita (`pedir_trecho_do_hd`, `ground/api.py:1239`). Com o nome da fixture
            # (`cam-a-radar-0.mp4`) o pedido que a tela dispara sozinha ao marcar voltava 422 e o caminho do
            # pedido ficava sem prova (medido ao montar a T005).
            blocos = [{"arquivo": f"bloco-{data_do_nome}-{h}{int(m) + i:02d}00.mp4",
                       "inicio": f"{hoje}T{h}:{int(m) + i:02d}:00Z",
                       "segundos": 60, "bytes": 5_000_000 + i} for i in range(3)]
            pedir("POST", base + "/api/hd/catalogo",
                  {"embarcacao_id": emb, "camera_id": cam,
                   "resumo": {"camera": tipo, "camera_rotulo": rot, "blocos": 3},
                   "blocos": blocos, "indice": []}, token=TOKEN)

        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=_chromium())

            # ------------------------------------------------------------------ o OBSERVADOR
            pag = nav.new_page(viewport={"width": 1920, "height": 940})
            pag.goto(base + "/app/")
            pag.fill("#email", OBS)
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            pag.wait_for_timeout(1200)
            ok("F. no Radar ao vivo o seletor do cabecalho esta' a' vista",
               pag.evaluate("() => { const x = document.getElementById('embarcacao');"
                            " return !!x && x.offsetParent !== null; }"))
            ok("A. e no Radar ao vivo NAO ha' arvore de Gravacoes",
               pag.evaluate("() => { const x = document.getElementById('arvore-grav');"
                            " return !x || x.offsetParent === null; }"))

            pag.click('.lateral .item[data-tela="gravacoes"]')
            pag.wait_for_selector("#hd-camera", timeout=20000)
            try:
                pag.wait_for_selector("#arvore-grav .arvore-empresa", timeout=8000)
            except Exception:  # noqa: BLE001  (no codigo antigo a arvore nao existe: FALHA nomeada, nao excecao)
                pass
            pag.wait_for_timeout(1200)
            try:
                pag.click('.ldd-zoom button:has-text("24h")')
            except Exception:  # noqa: BLE001
                pass
            pag.wait_for_timeout(1500)

            def arvore_agora():
                return pag.evaluate("""() => {
                    const cx = document.getElementById('arvore-grav');
                    if (!cx) return {visivel: false, empresas: [], embarcacoes: [], vazias: [],
                                     todas: false, abertas: []};
                    return {
                      visivel: !!cx && cx.offsetParent !== null,
                      empresas: [...cx.querySelectorAll('.arvore-empresa')].map((g) => g.textContent.trim()),
                      embarcacoes: [...cx.querySelectorAll('.arvore-embarcacao')]
                        .map((b) => b.textContent.trim()),
                      vazias: [...cx.querySelectorAll('.arvore-embarcacao.vazia')]
                        .map((b) => b.textContent.trim()),
                      abertas: [...cx.querySelectorAll('.arvore-empresa.aberta')]
                        .map((b) => b.dataset.empresa),
                      todas: !!cx.querySelector('.arvore-todas'),
                    };
                }""")

            arvore = arvore_agora()
            print("A ARVORE DO OBSERVADOR (FECHADA):", json.dumps(arvore, ensure_ascii=False))
            pag.screenshot(path=str(RAIZ / "scratch" / "054-arvore-fechada.png"))
            ok("A. clicado 'Gravacoes', a arvore esta' a' vista no menu", arvore["visivel"])
            ok("A. as EMPRESAS sao sublinks da arvore",
               all(any(x in e for e in arvore["empresas"]) for x in ("Armador Exemplo", "Outra Empresa")),
               str(arvore["empresas"]))
            ok("A. e a arvore abre FECHADA: nenhuma embarcacao a' vista antes do clique",
               arvore["embarcacoes"] == [] and arvore["abertas"] == [],
               str(arvore["embarcacoes"]))
            ok("A. 'todas as embarcacoes' continua sendo o primeiro link", arvore["todas"])

            # A2. clicar na EMPRESA abre os sublinks das embarcacoes DELA — e so' as dela
            try:
                pag.click('.lateral .arvore-empresa[data-empresa="Outra Empresa"]')
            except Exception:  # noqa: BLE001
                pass
            pag.wait_for_timeout(600)
            aberta = arvore_agora()
            print("CLICADA A EMPRESA 'Outra Empresa':", json.dumps(aberta, ensure_ascii=False))
            ok("A. clicar na empresa abre as embarcacoes DELA",
               len(aberta["embarcacoes"]) == 1 and "AHTS Terceiro" in aberta["embarcacoes"][0],
               str(aberta["embarcacoes"]))
            ok("A. e so' as dela (as outras empresas seguem fechadas)",
               aberta["abertas"] == ["Outra Empresa"], str(aberta["abertas"]))

            # A3. clicar de novo FECHA
            try:
                pag.click('.lateral .arvore-empresa[data-empresa="Outra Empresa"]')
            except Exception:  # noqa: BLE001
                pass
            pag.wait_for_timeout(600)
            fechada = arvore_agora()
            ok("A. clicar de novo FECHA a empresa",
               fechada["embarcacoes"] == [] and fechada["abertas"] == [],
               f"{fechada['embarcacoes']} / {fechada['abertas']}")

            # B. aberta a empresa do armador, a embarcacao SEM HD publicado esta' marcada como tal
            try:
                pag.click('.lateral .arvore-empresa[data-empresa="Armador Exemplo"]')
            except Exception:  # noqa: BLE001
                pass
            pag.wait_for_timeout(600)
            doArmador = arvore_agora()
            print("CLICADA A EMPRESA 'Armador Exemplo':", json.dumps(doArmador, ensure_ascii=False))
            pag.screenshot(path=str(RAIZ / "scratch" / "054-arvore-aberta.png"))
            ok("B. a embarcacao SEM HD publicado esta' marcada como tal",
               any("PSV Sem HD" in v and "sem HD publicado" in v for v in doArmador["vazias"]),
               str(doArmador["vazias"]))
            ok("B. as embarcacoes do armador estao sob a empresa dele",
               all(any(nome in x for x in doArmador["embarcacoes"])
                   for nome in ("PSV Exemplo I", "PSV Exemplo II", "PSV Sem HD")),
               str(doArmador["embarcacoes"]))

            # C. em "todas" e no RADAR (o tipo que existe em 3 embarcacoes diferentes): a faixa junta
            # barcos e NAO pode dizer "sem emenda". E' a tela do dono: o radar de todas elas.
            try:
                pag.select_option("#hd-camera", "radar")
            except Exception:  # noqa: BLE001
                pass
            pag.wait_for_timeout(1500)
            pag.click('.ldd-zoom button:has-text("24h")')
            pag.wait_for_timeout(1200)
            todas = pag.evaluate("""() => {
                const faixas = [...document.querySelectorAll('#ldd-fita .ldd-faixa')];
                const conta = (document.getElementById('ldd-conta') || {}).innerText || '';
                const sel = document.getElementById('hd-camera');
                const cat = (S.hd && S.hd.catalogos) || [];
                return {faixas: faixas.length, titulos: faixas.map((f) => f.title), conta,
                        camera_escolhida: S.cameraDoHd,
                        opcoes: sel ? [...sel.options].map((o) => o.textContent) : [],
                        catalogo: cat.map((c) => c.camera_id + ':' + ((c.resumo || {}).camera)
                                          + ':' + (c.blocos || []).length)};
            }""")
            print("EM 'TODAS AS EMBARCACOES':", json.dumps(todas, ensure_ascii=False))
            ok("C. em 'todas' a faixa diz que sao embarcacoes diferentes",
               any("embarcações diferentes" in t or "embarcações (" in t for t in todas["titulos"]),
               str(todas["titulos"]))
            ok("C. em 'todas' a faixa NAO afirma 'costurados sem emenda'",
               not any("costurados sem emenda" in t for t in todas["titulos"]), str(todas["titulos"]))
            ok("C. a nota do dia lista as embarcacoes somadas",
               "embarcações:" in todas["conta"], todas["conta"])

            # D/E/F. escolhe o AHTS Terceiro (Outra Empresa) na arvore
            try:
                pag.click('.lateral .arvore-empresa[data-empresa="Outra Empresa"]')
                pag.wait_for_timeout(500)
                pag.click('.lateral .arvore-embarcacao:has-text("AHTS Terceiro")')
            except Exception:  # noqa: BLE001
                pass
            pag.wait_for_timeout(2000)
            try:
                pag.click('.ldd-zoom button:has-text("24h")')
            except Exception:  # noqa: BLE001
                pass
            pag.wait_for_timeout(1200)
            dele = pag.evaluate("""() => {
                const faixas = [...document.querySelectorAll('#ldd-fita .ldd-faixa')];
                const sel = document.getElementById('hd-camera');
                const cx = document.getElementById('embarcacao');
                const cat = (S.hd && S.hd.catalogos) || [];
                return {
                  embarcacoes_no_catalogo: [...new Set(cat.map((c) => c.embarcacao_nome || ''))],
                  titulos: faixas.map((f) => f.title),
                  opcoes_de_camera: sel ? [...sel.options].map((o) => o.textContent) : [],
                  subtitulo: (document.getElementById('sub-tela') || {}).innerText || '',
                  seletor_cabecalho: !!(cx && cx.offsetParent !== null),
                  on: [...document.querySelectorAll('.arvore-embarcacao.on')].map((b) => b.textContent.trim()),
                };
            }""")
            print("ESCOLHIDO O 'AHTS Terceiro':", json.dumps(dele, ensure_ascii=False))
            ok("D. a linha do tempo e' SO' da embarcacao escolhida",
               dele["embarcacoes_no_catalogo"] == ["AHTS Terceiro"], str(dele["embarcacoes_no_catalogo"]))
            ok("D. a faixa diz o nome da embarcacao escolhida",
               bool(dele["titulos"]) and all("AHTS Terceiro" in t for t in dele["titulos"]),
               str(dele["titulos"]))
            ok("D. a tela diz de qual embarcacao sao as gravacoes",
               "AHTS Terceiro" in dele["subtitulo"], dele["subtitulo"])
            ok("D. a arvore marca a embarcacao escolhida",
               any("AHTS Terceiro" in x for x in dele["on"]), str(dele["on"]))
            ok("E. o seletor de camera segue radar/FLIR (o limite do observador)",
               all(o in ("Radar de óleo", "Câmera FLIR") for o in dele["opcoes_de_camera"]),
               str(dele["opcoes_de_camera"]))
            ok("F. o observador NAO tem o seletor do cabecalho em Gravacoes",
               dele["seletor_cabecalho"] is False)

            # G. "todas as embarcacoes" volta a visao somada
            try:
                pag.click("#arvore-grav .arvore-todas")
            except Exception:  # noqa: BLE001
                pass
            pag.wait_for_timeout(2000)
            voltou = pag.evaluate("""() => {
                const cat = (S.hd && S.hd.catalogos) || [];
                return [...new Set(cat.map((c) => c.embarcacao_nome || ''))].sort();
            }""")
            ok("G. 'todas as embarcacoes' volta a somar as 3 que publicaram",
               voltou == ["AHTS Terceiro", "PSV Exemplo I", "PSV Exemplo II"], str(voltou))

            # -------------------------------------- T009b — TROCAR SEM PERDER A SELECAO E O PLAYER (revisao do Muse)
            # O que se mede: com um TRECHO MARCADO, trocar camera / dia / zoom / embarcacao.
            #
            # O QUE O DONO DECIDIU (a regra e' dele, e vai citada — antes esta prova cobrava o CONTRARIO,
            # "trocar a camera nao perde a selecao", que e' uma regra que o produto nunca teve):
            #   - trocar a CAMERA FECHA o trecho aberto: 036, dono 09/12/2026, verbatim no Print 2 da tela de
            #     Gravacoes ("fica aparecendo ainda a primeira na tela sem nenhum aviso") e decisao
            #     "1. sim" ("a troca de camara fecha o trecho aberto") — note
            #     `20-runbooks/2026-12-09-a-troca-de-camera-avisa-036.md`; codigo `app/app.js:3568`.
            #   - trocar o DIA FECHA o trecho: 039 — "o trecho pertence ao dia" (o `fecharOTrechoDoDia()` no
            #     `change` do dia, no `<`/`>` e no hoje) — note `20-runbooks/2026-12-09-o-trecho-do-dia-
            #     escolhido-nao-abre-039.md`; codigo `app/app.js:1310`/`:3544`/`:3560`.
            #   - trocar o ZOOM e trocar a EMBARCACAO PRESERVAM a marcacao (medido, e nao ha' regra fechando).
            def est(pagina) -> dict:
                return pagina.evaluate("""() => ({
                    selecao: S.selecao || null, cursor: S.cursor, camera: S.cameraDoHd || '',
                    dia: (document.getElementById('hd-de-data') || {}).value || '',
                    tocando: (S.tocando || {}).arquivo || null,
                    titulo: (document.getElementById('hd-trecho-h') || {}).textContent || '',
                    janela: S.janela
                })""")

            campo = pag.evaluate("""() => { const e = document.getElementById('ldd-trilha');
                if (!e) return null; const r = e.getBoundingClientRect();
                return {l: r.left, t: r.top, w: r.width, h: r.height}; }""")
            ok("T009b. a fita esta' na tela para marcar o trecho", bool(campo) and campo["w"] > 50, str(campo)[:80])

            def marcar(pagina, c) -> dict:
                """Marca um trecho na fita e devolve o estado — o ponto de partida de cada troca."""
                yy = c["t"] + c["h"] / 2
                pagina.mouse.move(c["l"] + c["w"] * 0.35, yy)
                pagina.mouse.down()
                pagina.mouse.move(c["l"] + c["w"] * 0.55, yy, steps=12)
                pagina.mouse.up()
                pagina.wait_for_timeout(900)
                return est(pagina)

            if campo:
                # O PLAYER: nesta prova os blocos do catalogo NAO tem bytes em terra (so' o catalogo foi
                # publicado), entao o "assistir dali" nao abre bloco — a invariante do PLAYER fica para a
                # prova do cliente (onde o bordo ja' mandou o trecho) e aqui se mede o que da' para medir:
                # a SELECAO. Fica registrado, sem virar verde mentiroso.
                antes = marcar(pag, campo)
                print("T009b ANTES:  %s" % (antes,))
                print("T009b (o player fica sem medicao aqui: os blocos do catalogo nao tem bytes em terra)")
                ok("T009b. a fita ACEITA a marcacao do trecho (o ponto de partida das trocas)",
                   bool(antes["selecao"]), str(antes["selecao"]))
                sel_inicial = dict(antes["selecao"] or {})

                # (a) CAMERA: trocar o tipo de camera (radar -> FLIR) — com a selecao marcada de novo
                marcar(pag, campo)
                try:
                    pag.select_option("#hd-camera", "flir")
                except Exception:  # noqa: BLE001
                    pass
                pag.wait_for_timeout(1500)
                cam = est(pag)
                print("T009b CAMERA: %s" % (cam,))
                ok("T009b. trocar a CAMERA FECHA o trecho aberto (regra do dono, 036) — a selecao some",
                   (not cam["selecao"]) and (not cam["tocando"]),
                   "antes=%s depois=%s tocando=%s" % (sel_inicial, cam["selecao"], cam["tocando"]))

                # (b) ZOOM: 24 h -> 1 h (a selecao marcada de novo antes da troca)
                try:
                    pag.select_option("#hd-camera", "radar")
                except Exception:  # noqa: BLE001
                    pass
                pag.wait_for_timeout(1200)
                marcar(pag, campo)
                try:
                    pag.click('#ldd-zoom button[data-janela="60"]', timeout=8000)
                except Exception:  # noqa: BLE001
                    pass
                pag.wait_for_timeout(1500)
                zoom = est(pag)
                print("T009b ZOOM: %s" % (zoom,))
                ok("T009b. trocar o ZOOM nao perde a selecao marcada", bool(zoom["selecao"]), str(zoom["selecao"]))

                # (c) EMBARCACAO: 'todas' -> o armador -> PSV Exemplo I (marcada de novo antes da troca)
                try:
                    pag.click('#ldd-zoom button[data-janela="1440"]', timeout=8000)
                except Exception:  # noqa: BLE001
                    pass
                pag.wait_for_timeout(1200)
                marcar(pag, campo)
                try:
                    pag.click('.lateral .arvore-empresa[data-empresa="Armador Exemplo"]')
                    pag.wait_for_timeout(500)
                    pag.click('.lateral .arvore-embarcacao:has-text("PSV Exemplo I")')
                except Exception:  # noqa: BLE001
                    pass
                pag.wait_for_timeout(2500)
                emb = est(pag)
                print("T009b EMBARCACAO: %s" % (emb,))
                ok("T009b. trocar a EMBARCACAO nao perde a selecao marcada", bool(emb["selecao"]), str(emb["selecao"]))

                # (d) DIA: a volta para 'todas' + um dia sem gravacao (marcada de novo antes da troca)
                try:
                    pag.click(".lateral .arvore-todas")
                except Exception:  # noqa: BLE001
                    pass
                pag.wait_for_timeout(1500)
                campo2 = pag.evaluate("""() => { const e = document.getElementById('ldd-trilha');
                    if (!e) return null; const r = e.getBoundingClientRect();
                    return {l: r.left, t: r.top, w: r.width, h: r.height}; }""")
                if campo2:
                    marcar(pag, campo2)
                try:
                    pag.fill("#hd-de-data", "2026-12-15")
                    pag.dispatch_event("#hd-de-data", "change")
                except Exception:  # noqa: BLE001
                    pass
                pag.wait_for_timeout(2000)
                dia = est(pag)
                print("T009b DIA: %s" % (dia,))
                ok("T009b. trocar o DIA FECHA o trecho aberto (regra do dono, 039 — o trecho pertence ao dia) — a selecao some",
                   (not dia["selecao"]) and (not dia["tocando"]),
                   "marcada antes=%s depois=%s tocando=%s" % (sel_inicial, dia["selecao"], dia["tocando"]))
                try:                                            # devolve a tela ao estado do resto da prova
                    pag.click(".lateral .arvore-todas")
                    pag.fill("#hd-de-data", "")
                    pag.dispatch_event("#hd-de-data", "change")
                    pag.select_option("#hd-camera", "radar")
                except Exception:  # noqa: BLE001
                    pass
                pag.wait_for_timeout(1500)


            # ------------------------------------------- T009c — DIA / FUSO E A MEIA-NOITE (REVISAO DO MUSE)
            # O FUSO ja' tem prova propria e verde (`tests/test-o-fuso-do-bloco-e-do-dono.py`: o `inicio` do
            # bloco carrega o fuso, catalogo velho cai na hora do bordo, `LECSOR_FUSO_BORDO` manda). O que
            # ainda NAO tinha prova e' a VIRADA DO DIA: o bloco que COMECA ontem 23:58 e TERMINA hoje 00:03.
            ontem = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
            hoje = datetime.date.today().isoformat()
            # NA MESMA EMBARCACAO DO LADO DE FORA (emb-c/AHTS Terceiro): assim a lista do CLIENTE nao ganha
            # embarcacao nova e o "PSV Sem HD" continua sem HD (as checagens H e a nota do dia seguem valendo).
            pedir("POST", base + "/api/hd/catalogo",
                  {"embarcacao_id": "emb-c", "camera_id": "cam-c-radar",
                   "resumo": {"camera": "radar", "camera_rotulo": "Radar de óleo", "blocos": 5},
                   "blocos": [{"arquivo": f"bloco-{hoje.replace('-', '')}-16{8 + i:02d}00.mp4",
                               "inicio": f"{hoje}T16:{8 + i:02d}:00Z",
                               "segundos": 60, "bytes": 5_000_000 + i} for i in range(3)]
                             + [{"arquivo": f"bloco-{ontem.replace('-', '')}-235800.mp4",
                                 "inicio": f"{ontem}T23:58:00-03:00",
                                 "segundos": 300, "bytes": 9_000_000},       # 23:58 -> 00:03 (cruza!)
                                {"arquivo": f"bloco-{hoje.replace('-', '')}-000100.mp4",
                                 "inicio": f"{hoje}T00:01:00-03:00",
                                 "segundos": 60, "bytes": 9_000_100}], "indice": []}, token=TOKEN)

            def ver_o_dia(dia_alvo: str) -> dict:
                """Escolhe a embarcacao da meia-noite, poe o DIA pedido e le' a fita."""
                try:
                    pag.click('.lateral .arvore-empresa[data-empresa="Outra Empresa"]')
                    pag.wait_for_timeout(400)
                    pag.click('.lateral .arvore-embarcacao:has-text("AHTS Terceiro")')
                except Exception:  # noqa: BLE001
                    pass
                pag.wait_for_timeout(1500)
                if dia_alvo == hoje:
                    try:
                        pag.fill("#hd-de-data", "")
                        pag.dispatch_event("#hd-de-data", "change")
                    except Exception:  # noqa: BLE001
                        pass
                else:
                    try:
                        pag.fill("#hd-de-data", dia_alvo)
                        pag.dispatch_event("#hd-de-data", "change")
                    except Exception:  # noqa: BLE001
                        pass
                pag.wait_for_timeout(2500)
                return pag.evaluate("""() => {
                    const faixas = [...document.querySelectorAll('#ldd-fita .ldd-faixa')];
                    const cat = (S.hd && S.hd.catalogos) || [];
                    return {dia: S.diaEscolhido || '',
                            titulos: faixas.map((f) => f.title || ''),
                            arquivos_no_catalogo: cat.flatMap((c) => (c.blocos || []).map((b) => b.arquivo)),
                            conta: (document.getElementById('conta-do-dia') || {}).innerText || ''};
                }""")

            no_ontem = ver_o_dia(ontem)
            print("T009c NO DIA DE ONTEM: %s" % (json.dumps(no_ontem, ensure_ascii=False),))
            ok("T009c. no dia de ONTEM aparece o bloco que comecou 23:58 (o dia do `inicio` e' o dono do bloco)",
               any("2358" in t for t in no_ontem["titulos"])
               or any("23:58" in t for t in no_ontem["titulos"]), str(no_ontem["titulos"]))
            ok("T009c. no dia de ONTEM o bloco das 00:01 de HOJE nao invade a fita",
               not any("00:01" in t for t in no_ontem["titulos"]), str(no_ontem["titulos"]))

            no_hoje = ver_o_dia(hoje)
            print("T009c NO DIA DE HOJE: %s" % (json.dumps(no_hoje, ensure_ascii=False),))
            ok("T009c. no dia de HOJE aparece o bloco das 00:01",
               any("00:01" in t for t in no_hoje["titulos"]), str(no_hoje["titulos"]))
            ok("T009c. no dia de HOJE o bloco de ONTEM 23:58 nao invade a fita",
               not any("23:58" in t for t in no_hoje["titulos"]), str(no_hoje["titulos"]))
            print("T009c (a virada: o bloco que comeca ontem 23:58 e termina hoje 00:03 e' do dia de ONTEM;"
                  " no dia de HOJE a fita comeca em 00:01 — o vao de 00:00 a 00:01 e' o pedaco do bloco"
                  " que ficou no dia anterior)")

            try:                                            # devolve a tela ao estado do resto da prova
                pag.fill("#hd-de-data", "")
                pag.dispatch_event("#hd-de-data", "change")
                pag.click(".lateral .arvore-todas")
            except Exception:  # noqa: BLE001
                pass
            pag.wait_for_timeout(1500)

            # -------------------------------------------------- A SELECAO DO TRECHO NO SEGUNDO (T004)
            # O que se mede: clicar/arrastar na fita tem de marcar NO SEGUNDO (feature 019, 03/12/2026) — nao
            # no minuto cheio — e o tamanho do trecho (quantos blocos) tem de sair da marcação real.
            campo4 = pag.evaluate("""() => { const e = document.getElementById('ldd-campo');
                if (!e) return null; const r = e.getBoundingClientRect();
                return {l: r.left, t: r.top, w: r.width, h: r.height, janela: Number(S.janela) || 1440}; }""")
            ok("T004. a fita esta' na tela com a janela de 24 h para marcar", bool(campo4), str(campo4)[:100])
            if campo4:
                # alvo: 31 s depois do minuto 504 do dia (um SEGUNDO IMPAR, que o minuto cheio nao representaria)
                alvo_de = 504 + 31 / 60.0
                alvo_ate = 505 + 47 / 60.0
                x1 = campo4["l"] + campo4["w"] * (alvo_de / campo4["janela"])
                x2 = campo4["l"] + campo4["w"] * (alvo_ate / campo4["janela"])
                yy4 = campo4["t"] + campo4["h"] / 2
                pag.mouse.move(x1, yy4)
                pag.mouse.down()
                pag.mouse.move(x2, yy4, steps=14)
                pag.mouse.up()
                pag.wait_for_timeout(1200)
                marc = pag.evaluate("""() => {
                    const sel = S.selecao || null;
                    const rot = document.querySelector('.ldd-int-rotulo');
                    return {selecao: sel, rotulo: rot ? rot.textContent : '',
                            cursor: S.cursor,
                            tem_assistir: !!document.querySelector('#ldd-intervalo button'),
                            assistir_desabilitado: (() => { const b = document.querySelector('#ldd-intervalo button');
                                return b ? !!b.disabled : null; })()};
                }""")
                print("T004 A MARCAÇÃO: %s" % (json.dumps(marc, ensure_ascii=False),))
                sel4 = (marc.get("selecao") or {})
                ok("T004. o arrasto marcou um trecho na fita", bool(sel4), str(sel4)[:120])
                if sel4:
                    de_seg, ate_seg = sel4.get("de", 0) * 60, sel4.get("ate", 0) * 60
                    ok("T004. a marcação sai no SEGUNDO (nao no minuto cheio): 16:24:31 -> 16:25:47",
                       abs(de_seg - round(de_seg)) < 0.02 and abs(ate_seg - round(ate_seg)) < 0.02
                       and round(de_seg) % 60 == 31 and round(ate_seg) % 60 == 47,
                       "de=%.4f min (%.1f s) ate=%.4f min (%.1f s)" % (sel4.get("de", 0), de_seg,
                                                                       sel4.get("ate", 0), ate_seg))
                    ok("T004. a agulha/clique ficou no SEGUNDO pedido (o de=504 min 31 s)",
                       abs(de_seg - round(de_seg)) < 0.02 and abs(round(de_seg) - (504 * 60 + 31)) <= 1,
                       str(marc.get("cursor")))
                    esperado = max(1, min(120, (math.ceil(sel4["ate"]) - math.floor(sel4["de"])) or 1))
                    ok("T004. e a tela diz o TAMANHO certo do trecho (o nº de blocos que cobrem a marcação)",
                       ("(%d min)" % esperado) in (marc.get("rotulo") or ""),
                       "esperado=%d rotulo=%s" % (esperado, marc.get("rotulo")))
                    ok("T004. o rótulo mostra a marcação com os SEGUNDOS (hh:mm:ss), não o minuto cheio",
                       ":31" in (marc.get("rotulo") or "") and ":47" in (marc.get("rotulo") or ""),
                       str(marc.get("rotulo")))
            pag.wait_for_timeout(400)


            # de oleo e camera flir, mas esta' dando a opcao de camera normal tambem, so' porque a cam1
            # esta' gravando tambem, mas essa gravacao so' quem tem acesso e' o cliente").
            try:
                pag.click('.lateral .arvore-empresa[data-empresa="Armador Exemplo"]')
                pag.wait_for_timeout(500)
                pag.click('.lateral .arvore-embarcacao:has-text("PSV Exemplo I")')
            except Exception:  # noqa: BLE001
                pass
            pag.wait_for_timeout(2000)
            comum = pag.evaluate("""() => {
                const sel = document.getElementById('hd-camera');
                const cat = (S.hd && S.hd.catalogos) || [];
                return {
                  opcoes_de_camera: sel ? [...sel.options].map((o) => o.textContent) : [],
                  cameras: [...new Set(cat.map((c) => c.camera_id))],
                };
            }""")
            print("A EMBARCACAO COM CAMERA COMUM (PSV Exemplo I):", json.dumps(comum, ensure_ascii=False))
            pag.screenshot(path=str(RAIZ / "scratch" / "054c-gravacoes-sem-camera-comum.png"))
            ok("J. a camera comum NAO chega ao observador (o servidor nao manda)",
               "cam-a-cam1" not in comum["cameras"], str(comum["cameras"]))
            ok("J. e o seletor de camera NAO oferece a camera comum",
               "Câmera 1" not in comum["opcoes_de_camera"], str(comum["opcoes_de_camera"]))
            ok("J. mas o radar de oleo e a FLIR da embarcacao continuam la'",
               sorted(comum["opcoes_de_camera"]) == sorted(["Radar de óleo", "Câmera FLIR"]),
               str(comum["opcoes_de_camera"]))

            # I. AS ABAS DE GRAVACOES NAO SAO DA TELA AO VIVO (dono, 10/12/2026: "na transmissao ao vivo
            # tem aba 'Linha do tempo' e 'Gravado do HD' que nao funcionam, elas sao apenas da tela
            # 'Gravacoes'"). O defeito so' aparece DEPOIS de visitar a tela de Gravacoes: as abas ficavam
            # visiveis para sempre (nada as escondia ao sair).
            try:
                pag.click('.lateral .item[data-tela="visualizar"]')
            except Exception:  # noqa: BLE001
                pass
            pag.wait_for_timeout(1800)
            pag.screenshot(path=str(RAIZ / "scratch" / "054c-ao-vivo-sem-abas.png"))
            ok("I. de volta ao Radar ao vivo as abas de Gravacoes NAO aparecem",
               pag.evaluate("() => { const x = document.getElementById('grav-abas');"
                            " return !x || x.offsetParent === null; }"))
            ok("I. e o Radar ao vivo continua mostrando a grade (a tela nao ficou vazia)",
               pag.evaluate("() => { const g = document.getElementById('palco');"
                            " return !!g && g.offsetParent !== null; }"))

            # ------------------------------------------------------------------ o CLIENTE (H)
            ctx = nav.new_context(viewport={"width": 1600, "height": 900})
            pagc = ctx.new_page()
            pagc.goto(base + "/app/")
            pagc.fill("#email", CLI)
            pagc.fill("#senha", SENHA_CLI)
            pagc.click("form#form-entrar button[type=submit]")
            pagc.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            pagc.wait_for_timeout(1200)
            pagc.click('.lateral .item[data-tela="gravacoes"]')
            pagc.wait_for_selector("#hd-camera", timeout=20000)
            pagc.wait_for_timeout(1500)
            cli = pagc.evaluate("""() => {
                const cx = document.getElementById('embarcacao');
                const cat = (S.hd && S.hd.catalogos) || [];
                return {
                  seletor: !!(cx && cx.offsetParent !== null),
                  texto: cx ? cx.innerText.trim().replace(/\\s+/g, ' ') : '',
                  embarcacoes_no_catalogo: [...new Set(cat.map((c) => c.embarcacao_nome || ''))].sort(),
                  cameras: [...new Set(cat.map((c) => c.camera_id))],
                };
            }""")
            print("O CLIENTE COM 2+ EMBARCACOES, EM GRAVACOES:", json.dumps(cli, ensure_ascii=False))
            ok("H. o cliente com 2+ embarcacoes TEM o seletor na tela de Gravacoes", cli["seletor"],
               cli["texto"][:80])
            ok("H. o HD do cliente e' so' o da empresa dele (nao vaza a outra)",
               "AHTS Terceiro" not in cli["embarcacoes_no_catalogo"],
               str(cli["embarcacoes_no_catalogo"]))
            ok("H. o cliente VE a gravacao da CAMERA COMUM (ela e' dele, nao do observador)",
               "cam-a-cam1" in cli["cameras"], str(cli["cameras"]))
            # desmarca a PSV Exemplo II -> a linha do tempo passa a ser so' da I
            try:
                pagc.click("#embarcacao-btn")
                pagc.wait_for_timeout(400)
                pagc.click('#embarcacao-lista input[data-emb="emb-b"]')
            except Exception:  # noqa: BLE001  (no codigo antigo o seletor esta' escondido: FALHA nomeada)
                pass
            pagc.wait_for_timeout(2000)
            depois = pagc.evaluate("""() => [...new Set(((S.hd && S.hd.catalogos) || [])
                .map((c) => c.embarcacao_nome || ''))].sort()""")
            ok("H. desmarcar a embarcacao tira os trechos dela da linha do tempo",
               depois == ["PSV Exemplo I"], str(depois))

            # ---------------------------------------------------------------- ISOLAMENTO NO PEDIDO (T009f)
            # NAO BASTA A LISTA ESCONDER: o PEDIDO (e o abrir/baixar do trecho) tem de recusar por si. Estes
            # pedidos saem da SESSAO de verdade do cliente (fetch no contexto dele, com o cookie da sessao).
            def pedir_na_sessao(pagina, cam_id: str, arquivo: str):
                return pagina.evaluate("""async ([cam, arq]) => {
                    const r = await fetch('/api/hd/pedir', {method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({camera_id: cam, arquivo: arq})});
                    return {status: r.status, corpo: (await r.text()).slice(0, 200)};
                }""", [cam_id, arquivo])

            meu = pedir_na_sessao(pagc, "cam-a-radar", "bloco-20261210-160500.mp4")
            alheio = pedir_na_sessao(pagc, "cam-c-radar", "bloco-20261210-160800.mp4")
            print("PEDIDO DO CLIENTE: minha=%s alheia=%s" % (meu, alheio))
            ok("T009f. o cliente PEDE o trecho do radar da empresa dele (o caminho bom continua bom)",
               meu.get("status") in (200, 201), str(meu)[:160])
            ok("T009f. o cliente NAO PEDE o trecho do radar de OUTRA empresa (403 no PEDIDO, nao so' na lista)",
               alheio.get("status") == 403, str(alheio)[:160])

            # E O TRECHO PEDIDO POR OUTRA PESSOA: o observador pede um radar da 'outra' (o escopo dele, por
            # desenho) e o CLIENTE tenta abrir o MESMO id — o id sozinho nao pode dar acesso (IDOR).
            obs_ped = pedir_na_sessao(pag, "cam-c-radar", "bloco-20261210-160800.mp4")
            pid_alheio = ""
            try:
                pid_alheio = (json.loads(obs_ped.get("corpo") or "{}") or {}).get("id") or ""
            except Exception:  # noqa: BLE001
                pid_alheio = ""
            ok("T009f. o observador pede o radar de outra empresa (e' o escopo dele)",
               obs_ped.get("status") in (200, 201) and bool(pid_alheio), str(obs_ped)[:160])
            if pid_alheio:
                olhos = pagc.evaluate("""async (pid) => {
                    const r = await fetch('/api/hd/tocar?id=' + pid);
                    return {status: r.status, corpo: (await r.text()).slice(0, 160)};
                }""", pid_alheio)
                print("O CLIENTE TENTANDO ABRIR O TRECHO DO OUTRO: %s" % (olhos,))
                ok("T009f. o cliente NAO abre o trecho pedido por outra pessoa (o id sozinho nao basta)",
                   olhos.get("status") == 403, str(olhos)[:160])

            # ---------------------------------------------------- OS 3 ESTADOS DO PEDIDO (T009d)
            # O dono pediu os tres caminhos medidos: o pedido REPETIDO, o pedido em ERRO e o pedido EXPIRADO
            # (o "chegando..." que travava, 26/11/2026). O que se mede e' o ESTADO que a tela le'.
            def pedidos_da_camera(pagina, cam_id: str) -> dict:
                return pagina.evaluate("""async (cam) => {
                    const r = await fetch('/api/hd/catalogo?camera_id=' + cam);
                    const j = await r.json();
                    return {status: r.status, limite: j.limite_sem_resposta_s,
                            pedidos: (j.pedidos || []).map((p) => ({id: p.id, estado: p.estado,
                                motivo: p.motivo || '', arquivo: p.arquivo, ha_segundos: p.ha_segundos}))};
                }""", cam_id)

            # (1) REPETIDO: pedir o MESMO trecho duas vezes nao pode criar DOIS pedidos para o bordo.
            arq_rep = "bloco-20261216-090900.mp4"
            p1 = pedir_na_sessao(pagc, "cam-a-radar", arq_rep)
            p2 = pedir_na_sessao(pagc, "cam-a-radar", arq_rep)
            id_rep = (json.loads(p1.get("corpo") or "{}") or {}).get("id") or ""
            j2 = json.loads(p2.get("corpo") or "{}") or {}
            print("PEDIDO REPETIDO: 1o=%s 2o=%s" % (p1.get("status"), j2))
            ok("T009d. pedir o MESMO trecho duas vezes NAO cria dois pedidos (o 2o devolve o mesmo id)",
               p1.get("status") in (200, 201) and bool(id_rep) and bool(j2.get("ja_tinha"))
               and j2.get("id") == id_rep, "1o=%s 2o=%s" % (str(p1)[:80], str(j2)[:120]))

            # (2) ERRO: o bordo responde COM MOTIVO (o bloco saiu do HD) -> o pedido vira 'erro' com o motivo.
            _st, _corpo = pedir("POST", base + "/api/hd/trecho?id=%s&motivo=o_bloco_saiu_do_HD_do_bordo" % id_rep,
                                None, token=TOKEN)
            dep = pedidos_da_camera(pagc, "cam-a-radar")
            o_erro = [p for p in dep["pedidos"] if p["id"] == id_rep]
            print("PEDIDO EM ERRO: %s" % (o_erro[:1],))
            ok("T009d. o pedido vira 'erro' com o MOTIVO quando o bordo responde com motivo",
               bool(o_erro) and o_erro[0]["estado"] == "erro" and "saiu" in o_erro[0]["motivo"].lower(),
               str(o_erro[:1]))

            # (3) EXPIRADO: o pedido que o bordo NAO respondeu no prazo vira 'sem_resposta' com motivo, e a
            # tela volta a oferecer "pedir" (nada e' apagado). Envelhece o pedido no banco (11 min > os 10
            # min do prazo) MANTENDO o batimento de agora: quem fecha e' a regra do SEM RESPOSTA, nao a da
            # tela ausente (60 s).
            arq_exp = "bloco-20261216-091000.mp4"
            id_exp = (json.loads(pedir_na_sessao(pagc, "cam-a-radar", arq_exp).get("corpo") or "{}") or {}).get("id") or ""
            agora_utc = datetime.datetime.now(datetime.timezone.utc)
            con = sqlite3.connect(str(banco))
            con.execute("UPDATE hd_pedidos SET criado_em=?, batimento_em=? WHERE id=?",
                        ((agora_utc - datetime.timedelta(minutes=11)).isoformat(timespec="seconds"),
                         agora_utc.isoformat(timespec="seconds"), id_exp))
            con.commit()
            con.close()
            dep2 = pedidos_da_camera(pagc, "cam-a-radar")
            o_exp = [p for p in dep2["pedidos"] if p["id"] == id_exp]
            print("PEDIDO EXPIRADO: limite=%ss %s" % (dep2.get("limite"), o_exp[:1]))
            ok("T009d. o pedido que o bordo nao respondeu vira 'sem_resposta' (nao fica 'chegando...' para sempre)",
               bool(o_exp) and o_exp[0]["estado"] == "sem_resposta", str(o_exp[:1]))
            ok("T009d. e a tela sabe dizer POR QUE (o motivo vem escrito)",
               bool(o_exp) and "nao respondeu" in o_exp[0]["motivo"], str(o_exp[:1])[:160])
            ok("T009d. o pedido expirado NAO e' apagado (historico e auditoria ficam)",
               bool(o_exp) and bool(o_exp[0]["arquivo"]) and o_exp[0]["ha_segundos"] is not None,
               str(o_exp[:1])[:160])

            # ---------------------------------------- DOWNLOAD PARCIAL E O BLOCO ILEGIVEL (T009e)
            # (a) O BLOCO ILEGIVEL: o bordo manda um mp4 CORTADO (uma caixa passa do fim do arquivo). A terra
            # NAO pode aceitar: o pedido vira 'erro' com o motivo e o lixo NAO pode ser servido ao cliente.
            def enviar_cru(url: str, corpo: bytes, token: str):
                req = urllib.request.Request(url, data=corpo, method="POST",
                                             headers={"Content-Type": "application/octet-stream",
                                                      "Authorization": f"Bearer {token}"})
                try:
                    with urllib.request.urlopen(req, timeout=30) as f:
                        return f.status, json.loads(f.read() or b"{}")
                except Exception as e:  # noqa: BLE001
                    try:
                        return getattr(e, "code", 0), json.loads(e.read() or b"{}")  # type: ignore[attr-defined]
                    except Exception:  # noqa: BLE001
                        return 0, {"erro": str(e)}

            arq_ruim = "bloco-20261216-120000.mp4"
            id_ruim = (json.loads(pedir_na_sessao(pagc, "cam-a-radar", arq_ruim).get("corpo") or "{}")
                       or {}).get("id") or ""
            cortado = b"\x00\x00\x00\x04junk" + b"x" * 64        # a 1a caixa diz 4 B (< 8): nao e' mp4 que fecha
            st_ruim, r_ruim = enviar_cru(base + "/api/hd/trecho?id=%s&arquivo=%s" % (id_ruim, arq_ruim),
                                         cortado, TOKEN)
            print("BLOCO ILEGIVEL (mp4 cortado): %s %s" % (st_ruim, r_ruim))
            ok("T009e. o trecho CORTADO nao vira trecho pronto (a terra recusa e diz por que)",
               st_ruim == 200 and "cortado" in str(r_ruim.get("motivo") or "").lower(), str(r_ruim)[:200])
            dep_i = pedidos_da_camera(pagc, "cam-a-radar")
            o_i = [p for p in dep_i["pedidos"] if p["id"] == id_ruim]
            ok("T009e. e o pedido do bloco ilegivel fica em 'erro' (nunca em 'enviado')",
               bool(o_i) and o_i[0]["estado"] == "erro", str(o_i[:1])[:200])
            lixo = pagc.evaluate("""async (pid) => {
                const a = await fetch('/api/hd/baixar?id=' + pid);
                const b = await fetch('/api/hd/tocar?id=' + pid);
                return {baixar: a.status, tocar: b.status, recado: (await b.text()).slice(0, 120)};
            }""", id_ruim)
            print("O BLOCO ILEGIVEL NA MAO DO CLIENTE: %s" % (lixo,))
            ok("T009e. o bloco ilegivel NAO e' baixavel (nao vira um arquivo ruim na mao do cliente)",
               lixo.get("baixar") == 404, str(lixo))
            ok("T009e. e o player tambem recusa o bloco ilegivel, com o motivo escrito",
               lixo.get("tocar") == 409, str(lixo))

            # (b) DOWNLOAD PARCIAL — (b1) o trecho que o bordo AINDA nao mandou nao e' baixavel pela metade:
            arq_meio = "bloco-20261216-120100.mp4"
            id_meio = (json.loads(pedir_na_sessao(pagc, "cam-a-radar", arq_meio).get("corpo") or "{}")
                       or {}).get("id") or ""
            chegando = pagc.evaluate("""async (pid) => {
                const r = await fetch('/api/hd/baixar?id=' + pid);
                return {status: r.status, recado: (await r.text()).slice(0, 120)};
            }""", id_meio)
            print("O TRECHO QUE AINDA ESTA' CHEGANDO: %s" % (chegando,))
            ok("T009e. o trecho que ainda esta' chegando NAO e' baixavel (nada de arquivo pela metade)",
               chegando.get("status") == 404, str(chegando))

            # (b2) E O DOWNLOAD PARCIAL DO TRECHO PRONTO: o bordo manda um mp4 INTEIRO (36 B, com ftyp+moov+
            # avcC, o minimo que passa no `_trecho_inteiro`) e o cliente pede um PEDACO (Range).
            arq_ok = "bloco-20261216-120200.mp4"
            id_ok = (json.loads(pedir_na_sessao(pagc, "cam-a-radar", arq_ok).get("corpo") or "{}")
                     or {}).get("id") or ""
            inteiro = (b"\x00\x00\x00\x10ftypmp42" + b"\x00\x00\x00\x00"        # ftyp: 16 B
                       + b"\x00\x00\x00\x14moov" + b"\x00\x00\x00\x14avcC" + b"\x00\x00\x00\x00")  # moov: 20 B
            st_ok, r_ok = enviar_cru(base + "/api/hd/trecho?id=%s&arquivo=%s" % (id_ok, arq_ok), inteiro, TOKEN)
            print("O TRECHO INTEIRO (36 B): %s %s" % (st_ok, r_ok))
            ok("T009e. o trecho INTEIRO e' aceito e o pedido fica 'enviado' (o caminho bom continua bom)",
               st_ok == 200 and (r_ok.get("estado") or "") == "enviado", str(r_ok)[:160])
            baixa = pagc.evaluate("""async (pid) => {
                const a = await fetch('/api/hd/baixar?id=' + pid);
                const ab = await a.arrayBuffer();
                const b = await fetch('/api/hd/baixar?id=' + pid, {headers: {'Range': 'bytes=0-15'}});
                const bb = await b.arrayBuffer();
                const c = await fetch('/api/hd/tocar?id=' + pid, {headers: {'Range': 'bytes=0-15'}});
                const cb = await c.arrayBuffer();
                return {baixar_tudo: a.status, bytes_tudo: ab.byteLength,
                        baixar_parcial: b.status, bytes_baixar_parcial: bb.byteLength,
                        faixa: b.headers.get('Content-Range') || '',
                        tocar: c.status, bytes_tocar: cb.byteLength};
            }""", id_ok)
            print("DOWNLOAD PARCIAL: %s" % (baixa,))
            ok("T009e. o cliente BAIXA o trecho pronto inteiro",
               baixa.get("baixar_tudo") == 200 and baixa.get("bytes_tudo") == len(inteiro), str(baixa))
            ok("T009e. o PLAYER entrega o PEDACO pedido (Range/206: a barra do tempo avanca sem baixar tudo)",
               baixa.get("tocar") == 206 and baixa.get("bytes_tocar") == 16, str(baixa))
            ok("T009e. e o BAIXAR entrega o trecho inteiro mesmo com um Range pedido (sem download parcial)",
               baixa.get("baixar_parcial") == 200 and baixa.get("bytes_baixar_parcial") == len(inteiro),
               "status=%s bytes=%s faixa=%s" % (baixa.get("baixar_parcial"),
                                                baixa.get("bytes_baixar_parcial"), baixa.get("faixa")))

            # ------------------------------------------------- REFRESH NO MEIO DO DOWNLOAD (T009g)
            # O que se mede: o cliente esta' BAIXANDO um trecho e a pagina recarrega (F5). O download em curso
            # morre com a pagina; o que NAO pode morrer e' o PEDIDO (o estado mora no servidor) nem o trecho
            # (o abort nao pode deixar um arquivo pela metade mentindo que esta' pronto).
            def visao_do_pedido(pagina, pid: str) -> dict:
                return pagina.evaluate("""async (pid) => {
                    const r = await fetch('/api/hd/catalogo?camera_id=cam-a-radar');
                    const j = await r.json();
                    const t = (j.pedidos || []).find((x) => x.id === pid) || null;
                    const d = (((S.hd || {}).pedidos) || []).find((x) => x.id === pid) || null;
                    return {terra: t ? {estado: t.estado, motivo: t.motivo || '', bytes: t.bytes || 0} : null,
                            tela: d ? {estado: d.estado, motivo: d.motivo || ''} : null,
                            em_voo: (((S.hd || {}).pedidos) || []).filter(
                                (x) => x.estado === 'pedido' || x.estado === 'pedindo').length,
                            em_voo_terra: (j.pedidos || []).filter(
                                (x) => x.estado === 'pedido' || x.estado === 'pedindo').length};
                }""", pid)

            antes_g = visao_do_pedido(pagc, id_ok)
            print("T009g ANTES DO REFRESH: %s" % (antes_g,))
            ok("T009g. partimos com o trecho PRONTO na terra (o pedido existe e o arquivo esta' la')",
               (antes_g.get("terra") or {}).get("estado") == "enviado", str(antes_g)[:200])
            em_voo_antes = antes_g.get("em_voo")

            pagc.evaluate("""(pid) => { window.__baixando = fetch('/api/hd/baixar?id=' + pid); }""", id_ok)
            pagc.reload(wait_until="domcontentloaded")
            pagc.wait_for_timeout(1500)
            try:                                                # volta para Gravacoes, que e' onde o pedido vive
                pagc.click('.lateral .item[data-tela="gravacoes"]')
            except Exception:  # noqa: BLE001
                pass
            pagc.wait_for_timeout(3000)
            depois_g = visao_do_pedido(pagc, id_ok)
            print("T009g DEPOIS DO REFRESH: %s" % (depois_g,))
            ok("T009g. o PEDIDO sobrevive ao refresh no meio do download (o estado mora no servidor)",
               (depois_g.get("terra") or {}).get("estado") == "enviado"
               and (depois_g.get("terra") or {}).get("bytes") == (antes_g.get("terra") or {}).get("bytes"),
               "antes=%s depois=%s" % (antes_g.get("terra"), depois_g.get("terra")))
            ok("T009g. e a TELA volta a enxergar o pedido depois do refresh (nao some do historico)",
               (depois_g.get("tela") or {}).get("estado") == "enviado", str(depois_g.get("tela"))[:160])
            ok("T009g. depois do refresh a TELA e a TERRA contam os MESMOS pedidos em voo (a tela sincroniza)",
               depois_g.get("em_voo") == depois_g.get("em_voo_terra"),
               "tela=%s terra=%s (antes do refresh a tela tinha %s)" % (
                   depois_g.get("em_voo"), depois_g.get("em_voo_terra"), em_voo_antes))

            pos_refresh = pagc.evaluate("""async (pid) => {
                const r = await fetch('/api/hd/baixar?id=' + pid);
                const b = await r.arrayBuffer();
                return {status: r.status, bytes: b.byteLength};
            }""", id_ok)
            print("T009g O DOWNLOAD REFEITO: %s" % (pos_refresh,))
            ok("T009g. o download refeito depois do refresh vem INTEIRO (o abort nao deixou arquivo pela metade)",
               pos_refresh.get("status") == 200 and pos_refresh.get("bytes") == len(inteiro), str(pos_refresh))

            # ----------------------------------------------------- O CUSTO REAL DO PEDIDO (T009h = T003)
            # O que se mede: quantos pedidos a prova fez, o ESTADO de cada um e o que cada um CUSTOU de
            # trafego — o pedido que nao chegou pode ter custado zero, e o que chegou custa O BLOCO, nao o
            # acervo. E o custo do ACOMPANHAMENTO (o que a tela polla) para comparar.
            custo = pagc.evaluate("""async () => {
                const r = await fetch('/api/hd/catalogo?camera_id=cam-a-radar');
                const texto = await r.text();
                const j = JSON.parse(texto);
                const ps = (j.pedidos || []).map((p) => ({estado: p.estado, bytes: p.bytes || 0,
                                                          arquivo: p.arquivo, motivo: p.motivo || ''}));
                const por_estado = {};
                for (const p of ps) por_estado[p.estado] = (por_estado[p.estado] || 0) + 1;
                return {bytes_da_consulta: texto.length, pedidos: ps.length, por_estado: por_estado,
                        bytes_enviados: ps.filter((p) => p.estado === 'enviado')
                                          .reduce((s, p) => s + p.bytes, 0),
                        bytes_dos_que_nao_chegaram: ps.filter((p) => p.estado !== 'enviado')
                                          .reduce((s, p) => s + (p.bytes || 0), 0),
                        blocos_no_catalogo: ((j.catalogos || [])[0] || {}).blocos
                                             ? (j.catalogos[0].blocos || []).length : 0};
            }""")
            print("O CUSTO REAL DO PEDIDO: %s" % (json.dumps(custo, ensure_ascii=False),))
            ok("T009h. a prova fez pedidos e TODOS os estados sao os previstos (nenhum estado inventado)",
               custo["pedidos"] > 0 and all(e in ("pedido", "pedindo", "enviado", "erro", "sem_resposta")
                                            for e in custo["por_estado"]),
               str(custo["por_estado"]))
            ok("T009h. o pedido que NAO chegou custa ZERO byte (nenhum trafego desperdicado)",
               custo["bytes_dos_que_nao_chegaram"] == 0,
               "os que nao chegaram somam %s B (de %s pedido(s))" % (
                   custo["bytes_dos_que_nao_chegaram"], custo["pedidos"]))
            ok("T009h. o pedido que chegou custa O BLOCO, nao o acervo (36 B de 1 bloco, nao os 14 do catalogo)",
               custo["bytes_enviados"] == len(inteiro) and custo["blocos_no_catalogo"] >= 2,
               "enviados=%s B x blocos=%s" % (custo["bytes_enviados"], custo["blocos_no_catalogo"]))
            ok("T009h. e o ACOMPANHAMENTO (o que a tela polla) custa menos que UM trecho por consulta",
               custo["bytes_da_consulta"] < 60_000, "%s B por consulta" % (custo["bytes_da_consulta"],))
            print("T009h (leitura do custo: %d pedido(s) — %s; trafego dos trechos que chegaram: %d B;"
                  " cada consulta de acompanhamento: %d B) — um pedido que morre nao custa trafego, e um"
                  " pedido que chega custa o BLOCO e nao o acervo."
                  % (custo["pedidos"], json.dumps(custo["por_estado"], ensure_ascii=False),
                     custo["bytes_enviados"], custo["bytes_da_consulta"]))

            # --------------------------------------------- O DOWNLOAD SO' SAI COM O ARQUIVO EM TERRA (T005)
            # A tela NAO pode dar download de um trecho que nao esta' em terra: sem arquivo, o link do player
            # fica SEM href (e o clique pede); e a rota responde o 404 "trecho nao esta' pronto em terra".
            # Com o arquivo em terra, o link SAI com o href do baixar daquele pedido.
            def link_do_player(pagina) -> dict:
                return pagina.evaluate("""() => {
                    const a = document.querySelector('#hd-trecho a[data-papel="baixarTrecho"]');
                    return {tem_link: !!a, href: a ? (a.getAttribute('href') || '') : '',
                            aria_disabled: a ? (a.getAttribute('aria-disabled') || '') : '',
                            texto: a ? (a.textContent || '').trim() : '',
                            tocando: (S.tocando || {}).arquivo || null};
                }""")

            bloco_do_cliente = pagc.evaluate("""() => {
                const cat = (S.hd && S.hd.catalogos) || [];
                const cam = cat.find((c) => c.camera_id === 'cam-a-radar') || (cat[0] || {});
                const b = (cam.blocos || [])[0] || {};
                return {camera_id: cam.camera_id || '', arquivo: b.arquivo || '',
                        inicio: b.inicio || '', bytes: b.bytes || 0};
            }""")
            print("T005 O BLOCO DO CATALOGO DO CLIENTE: %s" % (bloco_do_cliente,))
            ok("T005. a tela do cliente tem um bloco de verdade no catalogo para pedir",
               bool(bloco_do_cliente.get("arquivo")), str(bloco_do_cliente))

            arq5 = bloco_do_cliente.get("arquivo") or ""
            cam5 = bloco_do_cliente.get("camera_id") or "cam-a-radar"
            _p5 = pedir_na_sessao(pagc, cam5, arq5)
            print("T005 O PEDIDO DO TRECHO: %s" % (_p5,))
            id5 = (json.loads(_p5.get("corpo") or "{}") or {}).get("id") or ""
            pagc.evaluate("() => { carregarHd().then(() => desenharTela()); }")
            pagc.wait_for_timeout(1200)
            pagc.evaluate("([cam, arq]) => tocarTrecho(cam, arq)", [cam5, arq5])   # o app abrindo o trecho
            pagc.wait_for_timeout(1200)
            sem_arquivo = link_do_player(pagc)
            print("T005 SEM O ARQUIVO: %s" % (sem_arquivo,))
            ok("T005. sem o arquivo em terra o link do player NAO tem href (nao da' para baixar o que nao existe)",
               bool(sem_arquivo["tem_link"]) and not sem_arquivo["href"], str(sem_arquivo))
            ok("T005. e o link AVISA que esta' esperando o barco (nao fica mudo)",
               "aguardando o barco" in sem_arquivo["texto"], str(sem_arquivo["texto"]))
            nao_pronto = pagc.evaluate("""async (pid) => {
                const r = await fetch('/api/hd/baixar?id=' + pid);
                return {status: r.status, corpo: (await r.text()).slice(0, 120)};
            }""", id5)
            print("T005 O BAIXAR SEM O ARQUIVO: %s" % (nao_pronto,))
            ok("T005. e a rota responde 404 'trecho nao esta' pronto em terra' (o servidor tambem nao entrega)",
               nao_pronto.get("status") == 404 and "pronto em terra" in (nao_pronto.get("corpo") or ""),
               str(nao_pronto))

            st5, r5 = enviar_cru(base + "/api/hd/trecho?id=%s&arquivo=%s" % (id5, arq5), inteiro, TOKEN)
            print("T005 O BORDO MANDOU O BLOCO: %s %s" % (st5, r5))
            pagc.evaluate("() => { carregarHd().then(() => desenharTela()); }")
            pagc.wait_for_timeout(1200)
            pagc.evaluate("([cam, arq]) => tocarTrecho(cam, arq)", [cam5, arq5])
            pagc.wait_for_timeout(1500)
            com_arquivo = link_do_player(pagc)
            print("T005 COM O ARQUIVO: %s" % (com_arquivo,))
            ok("T005. com o arquivo em terra o link SAI com o href do baixar",
               (com_arquivo.get("href") or "").startswith("/api/hd/baixar?id="), str(com_arquivo))
            ok("T005. e o href aponta para O PEDIDO daquele trecho (nao para outro)",
               bool(id5) and id5 in (com_arquivo.get("href") or ""),
               "href=%s id=%s" % (com_arquivo.get("href"), id5))
            baixado = pagc.evaluate("""async (href) => {
                if (!href) return {status: 0, bytes: -1};       // sem href nao se baixa nada (nao pega a pagina)
                const r = await fetch(href);
                const b = await r.arrayBuffer();
                return {status: r.status, bytes: b.byteLength};
            }""", com_arquivo.get("href") or "")
            print("T005 O DOWNLOAD PELO LINK DA TELA: %s" % (baixado,))
            ok("T005. e o link da propria tela entrega o arquivo (200, o bloco inteiro)",
               baixado.get("status") == 200 and baixado.get("bytes") == len(inteiro), str(baixado))
            pagc.evaluate("() => { S.tocando = null; desenharTrecho(); }")
            pagc.wait_for_timeout(500)

            # --------------------------- A AGULHA ONDE SE CLICA E O VIDEO NAO PUXA A AGULHA (T006)
            # O dono (03/12/2026): "clico em uma posicao e a agulha fica ao lado, nao onde eu cliquei".
            # A regra (feature 021): o clique poe a agulha NO SEGUNDO clicado e o FILME nao puxa a agulha
            # (`S.agulhaDoUsuario` = true); quando o <video> TROCA de bloco, a agulha volta a ser do filme.
            def ler_agulha(pagina) -> dict:
                return pagina.evaluate("""() => {
                    const cur = document.getElementById('ldd-cursor');
                    const rot = cur ? ((cur.querySelector('b') || {}).textContent || '') : '';
                    return {cursor: S.cursor, agulha_do_usuario: !!S.agulhaDoUsuario,
                            esquerda: cur ? (cur.style.left || '') : '', rotulo: rot,
                            janela: Number(S.fitaJanela) || Number(S.janela) || 0,
                            ini: (S.fitaIni === null || S.fitaIni === undefined) ? null : Number(S.fitaIni),
                            tocando: (S.tocando || {}).arquivo || null, tela: S.tela};
                }""")

            pagc.evaluate("([cam, arq]) => tocarTrecho(cam, arq)", [cam5, arq5])
            pagc.wait_for_timeout(1800)
            do_filme = ler_agulha(pagc)
            print("T006 COM O TRECHO ABERTO (a agulha e' do FILME): %s" % (do_filme,))
            ok("T006. aberto o trecho, a agulha e' do FILME (o bloco trocou: `agulhaDoUsuario` cai)",
               do_filme["tocando"] == arq5 and do_filme["agulha_do_usuario"] is False, str(do_filme))

            box6 = pagc.evaluate("""() => { const e = document.getElementById('ldd-campo');
                const r = e.getBoundingClientRect();
                return {l: r.left, t: r.top, w: r.width, h: r.height,
                        ini: (S.fitaIni === null || S.fitaIni === undefined) ? 0 : Number(S.fitaIni),
                        janela: Number(S.fitaJanela) || Number(S.janela) || 1440}; }""")
            # O ponto ONDE se clica sai da JANELA aberta (abrir o trecho poe a fita em 20 min, centrada no
            # "agora": um minuto absoluto como 16:05 cairia FORA do campo e o clique viraria um clique no vazio).
            # ...e num SEGUNDO QUEBRADO (:24), nao num minuto redondo: e' o que separa "agulha no segundo"
            # de "agulha arredondada para o minuto do lado" (`Math.round` antigo, feature 019).
            alvo6 = box6["ini"] + box6["janela"] * 0.6 + 24 / 60.0
            x6 = box6["l"] + box6["w"] * ((alvo6 - box6["ini"]) / box6["janela"])
            esperado6 = box6["ini"] + ((x6 - box6["l"]) / box6["w"]) * box6["janela"]
            # O CLIQUE TEM DE PEGAR A TRILHA (a caixa da fita tem rotulos e marcadores por cima): tenta
            # alguns pontos da ALTURA e confere pelo ESTADO do app (`agulhaDoUsuario`) se o clique pegou.
            # Medido: numa rodada o ponto do meio caiu em cima de um rotulo e o clique nao fez nada.
            do_usuario = {"agulha_do_usuario": False}
            for frac in (0.5, 0.28, 0.72, 0.88):
                pagc.mouse.click(x6, box6["t"] + box6["h"] * frac)
                pagc.wait_for_timeout(800)
                do_usuario = ler_agulha(pagc)
                if do_usuario["agulha_do_usuario"]:
                    print("T006 o clique pegou a trilha a %.0f%% da altura" % (frac * 100))
                    break
            print("T006 DEPOIS DO CLIQUE (a agulha e' do USUARIO): %s" % (do_usuario,))

            def hhmmss(minuto: float) -> str:
                t = int(round((minuto or 0) * 60))
                return "%02d:%02d:%02d" % (t // 3600, (t % 3600) // 60, t % 60)

            ok("T006. o clique leva a agulha ONDE se clicou (no SEGUNDO, nao no minuto do lado)",
               abs((do_usuario["cursor"] or 0) * 60 - round(esperado6 * 60)) <= 1.5,
               "clicou em %.1f s da fita (%.4f min), a agulha foi para %.4f min" % (
                   round(esperado6 * 60), esperado6, do_usuario["cursor"] or -1))
            ok("T006. e a agulha passa a ser do USUARIO (`agulhaDoUsuario` = true)",
               do_usuario["agulha_do_usuario"] is True, str(do_usuario["agulha_do_usuario"]))
            esperado_pct = ((do_usuario["cursor"] - box6["ini"]) / box6["janela"]) * 100
            try:
                desenhada = float(str(do_usuario["esquerda"]).replace("%", ""))
            except ValueError:
                desenhada = -999.0
            ok("T006. o DESENHO da agulha (`#ldd-cursor`) esta' na posicao do cursor",
               abs(desenhada - esperado_pct) < 0.6,
               "left=%s esperado=%.2f%%" % (do_usuario["esquerda"], esperado_pct))
            ok("T006. e o balao da agulha conta o SEGUNDO clicado",
               do_usuario["rotulo"] == hhmmss(do_usuario["cursor"]),
               "balao=%s cursor=%s" % (do_usuario["rotulo"], hhmmss(do_usuario["cursor"])))

            quadro = pagc.evaluate("""() => {
                const s = S.cursor, u = !!S.agulhaDoUsuario;
                agulhaDoVideo(PLAYER && PLAYER.ativo ? PLAYER.ativo : 0);   // o MESMO que o `timeupdate` chama
                return {antes: s, depois: S.cursor, agulha_do_usuario: !!S.agulhaDoUsuario};
            }""")
            print("T006 O QUADRO DO VIDEO: %s" % (quadro,))
            ok("T006. o desenho do VIDEO nao sobrescreve `S.cursor` (o quadro passa e a agulha fica)",
               quadro["depois"] == quadro["antes"] and quadro["agulha_do_usuario"] is True, str(quadro))

            # ------------------------- O PLAY DO BLOCO QUE CRESCE E A RECUPERACAO DO PLAYER (T007)
            # O dono (27/11/2026, D4 = "do bordo em tempo real"): o player tem de tocar o trecho QUE AINDA
            # ESTA' CHEGANDO do bordo — o bloco e' mp4 FRAGMENTADO, entao o prefixo ja' decodifica. E, se o
            # <video> montar com 0 byte, o erro de midia fica PEGADO (007): a terra responde 409 em vez de
            # um corpo vazio, e o cliente so' monta quando ha' bytes.
            import http.client
            import struct
            import threading
            import time as _time
            from urllib.parse import urlparse as _urlparse

            def ler_size_tocar(pid: str) -> dict:
                return pagc.evaluate("""async (pid) => {
                    const r = await fetch('/api/hd/tocar?id=' + pid, {headers: {'Range': 'bytes=0-15'}});
                    const b = await r.arrayBuffer();
                    return {status: r.status, bytes: b.byteLength,
                            cr: r.headers.get('Content-Range') || '',
                            corpo: r.status >= 400 ? (new TextDecoder().decode(b)).slice(0, 90) : ''};
                }""", pid)

            arq_g = "bloco-20261216-163000.mp4"
            id_g = (json.loads(pedir_na_sessao(pagc, "cam-a-radar", arq_g).get("corpo") or "{}")
                    or {}).get("id") or ""
            pagc.evaluate("() => { carregarHd().then(() => desenharTela()); }")
            pagc.wait_for_timeout(1000)
            antes_do_bordo = ler_size_tocar(id_g)
            print("T007 SEM O BORDO MANDAR NADA: %s" % (antes_do_bordo,))
            ok("T007. com o arquivo em 0 byte a rota do play responde 409 (nao um corpo vazio que gruda erro)",
               antes_do_bordo["status"] == 409 and "nao comecou a chegar" in antes_do_bordo["corpo"],
               str(antes_do_bordo))
            nao_monta = pagc.evaluate("""([cam, arq]) => {
                const p = pedidoDoTrecho(cam, arq);
                const semBytes = !trechoTemBytes(p);
                tocarTrecho(cam, arq);                    // o cliente abre o trecho do "agora"
                const arqs = (PLAYER ? PLAYER.vids : []).map((v) => v.dataset.arquivo || '');
                return {tem_bytes: !semBytes, arquivos: arqs, tocando: (S.tocando || {}).arquivo || null};
            }""", ["cam-a-radar", arq_g])
            print("T007 O CLIENTE COM O TRECHO DE 0 BYTE: %s" % (nao_monta,))
            ok("T007. e a tela NAO monta <video> para um trecho de 0 byte (o erro pegajoso nao nasce)",
               not nao_monta["tem_bytes"] and arq_g not in nao_monta["arquivos"], str(nao_monta))

            grande = inteiro + struct.pack(">I", 8 + 3_000_000) + b"mdat" + b"\x00" * 3_000_000
            resultado_env = {}
            def _enviar_em_pedacos() -> None:
                u = _urlparse(base + "/api/hd/trecho?id=%s&arquivo=%s" % (id_g, arq_g))
                con = http.client.HTTPConnection(u.hostname, u.port, timeout=90)
                con.putrequest("POST", u.path + ("?" + u.query if u.query else ""))
                con.putheader("Content-Type", "application/octet-stream")
                con.putheader("Authorization", "Bearer " + TOKEN)
                con.putheader("Content-Length", str(len(grande)))
                con.endheaders()
                ped = 1 << 20
                for i in range(0, len(grande), ped):
                    con.send(grande[i:i + ped])
                    _time.sleep(0.35)                     # o bordo MANDANDO: da' janela para a tela ler
                rr = con.getresponse()
                resultado_env["status"] = rr.status
                resultado_env["corpo"] = rr.read()

            _t0 = _time.time()
            th = threading.Thread(target=_enviar_em_pedacos, daemon=True)
            th.start()
            vistos = []
            for _ in range(60):
                v = ler_size_tocar(id_g)
                tamanho = 0
                if v["cr"].startswith("bytes 0-15/"):
                    try:
                        tamanho = int(v["cr"].split("/")[1])
                    except ValueError:
                        tamanho = 0
                vistos.append({"status": v["status"], "tamanho": tamanho,
                               "em": round(_time.time() - _t0, 2)})
                if tamanho >= len(grande):
                    break
                pagc.wait_for_timeout(200)
            th.join(90)
            tamanhos = [x["tamanho"] for x in vistos]
            print("T007 O BLOCO ENQUANTO CHEGA (tamanho servido por leitura): %s" % (vistos[:8],))
            print("T007 ... e o fim do envio: %s %s" % (resultado_env.get("status"),
                                                        (resultado_env.get("corpo") or b"")[:120]))
            ok("T007. o trecho QUE AINDA CHEGA ja' da' play (206 no meio do envio, com o prefixo em terra)",
               any(x["status"] == 206 and 0 < x["tamanho"] < len(grande) for x in vistos), str(vistos[:6]))
            ok("T007. e o arquivo CRESCE enquanto o bordo manda (a tela le' tamanhos diferentes)",
               len([t for t in tamanhos if t]) >= 2 and max(tamanhos) > min([t for t in tamanhos if t]),
               "leituras: %s" % (tamanhos[:10],))
            fim = ler_size_tocar(id_g)
            print("T007 DEPOIS DO ENVIO INTEIRO: %s" % (fim,))
            ok("T007. terminado o envio, o play entrega o bloco inteiro (206 do comeco, 3 MB)",
               fim["status"] == 206 and fim["cr"].endswith("/%d" % len(grande)), str(fim))
            _p = pagc.evaluate("""async () => { await carregarHd(); return null; }""")
            pagc.wait_for_timeout(800)
            pagc.wait_for_timeout(2500)          # o <video> tenta abrir o bloco de teste e o app conta a falha
            url_g = pagc.evaluate("""([cam, arq]) => {
                const contadas = TENTATIVAS[arq] || 0;     // a RE-MONTAGEM que o proprio app ja' contou
                delete TENTATIVAS[arq];
                const u = urlDoTrecho({camera_id: cam, arquivo: arq});   // 1a montagem: sem `t`
                TENTATIVAS[arq] = 1;
                const u2 = urlDoTrecho({camera_id: cam, arquivo: arq});  // re-montagem: com `t`
                TENTATIVAS[arq] = contadas;                  // devolve o contador como estava
                return {u: u, u2: u2, contadas: contadas};
            }""", ["cam-a-radar", arq_g])
            print("T007 A URL DO TRECHO: %s" % (url_g,))
            ok("T007. a URL do play leva o pedido e o quanto ja' chegou (`q=<bytes>`)",
               ("id=%s" % id_g) in (url_g["u"] or "") and "q=" in (url_g["u"] or ""), str(url_g["u"]))
            ok("T007. e a RE-MONTAGEM muda a URL (o cache-buster `t`), que e' como o player sai do erro",
               "t=1" in (url_g["u2"] or "") and "t=1" not in (url_g["u"] or ""), str(url_g))
            ok("T007. o proprio app JA' contou a re-montagem do bloco que nao abre (`TENTATIVAS` >= 1)",
               (url_g["contadas"] or 0) >= 1, "TENTATIVAS=%s" % (url_g["contadas"],))
            pagc.evaluate("() => { S.tocando = null; if (PLAYER) { PLAYER.vids.forEach((v) => { v.pause(); v.removeAttribute('src'); v.load(); }); } }")
            pagc.wait_for_timeout(400)

            # ------------------------------- O FIM DO TRECHO (o `ate`) SEM O "AGORA" INVADIR (T008)
            # O intervalo pedido tem de FECHAR no `ate` marcado: `_blocos_do_intervalo` corta em
            # `[de, de+minutos)` (`ground/api.py:3048-3064`). Se o "agora" invadisse, o pedido arrastaria os
            # blocos que existem DEPOIS do `ate` (ate' o agora). Esta prova poe blocos DEPOIS do `ate` no
            # catalogo de proposito: se o pedido fechar no `ate`, eles ficam de fora.
            def janela8() -> dict:
                return pagc.evaluate("""() => { const e = document.getElementById('ldd-campo');
                    if (!e) return null; const r = e.getBoundingClientRect();
                    return {l: r.left, t: r.top, w: r.width, h: r.height,
                            ini: (S.fitaIni === null || S.fitaIni === undefined) ? 0 : Number(S.fitaIni),
                            janela: Number(S.fitaJanela) || Number(S.janela) || 1440}; }""")

            def nome8(minuto: int) -> str:
                return "bloco-%s-%02d%02d00.mp4" % (hoje.replace("-", ""), minuto // 60, minuto % 60)

            def iso8(minuto: int) -> str:
                return "%sT%02d:%02d:00Z" % (hoje, minuto // 60, minuto % 60)

            def _minuto_iso(iso: str):
                """O minuto do dia da parte do RELOGIO do `inicio` (e' o que a fita desenha) — None se nao der."""
                try:
                    hh, mm = str(iso)[11:16].split(":")
                    return int(hh) * 60 + int(mm)
                except (ValueError, IndexError):
                    return None

            # A TELA DO CLIENTE TEM UMA CAMERA ESCOLHIDA (o seletor e' por TIPO): o catalogo do teste tem de
            # ser publicado NESSA camera — senao a fita (que so' desenha a camera em foco) fica sem os blocos
            # e o "sem gravacao neste trecho" nao diz nada do produto. Medido ao montar esta prova.
            alvo8 = pagc.evaluate("""() => {
                const tipo = S.cameraDoHd || '';
                const cats = ((S.hd || {}).catalogos) || [];
                const c = cats.find((x) => ((x.resumo || {}).camera || '') === tipo)
                    || cats.find((x) => x.camera_id === 'cam-a-radar') || cats[0] || {};
                return {tipo: (c.resumo || {}).camera || tipo, camera_id: c.camera_id || '',
                        emb: c.embarcacao_id || '', resumo: c.resumo || {}};
            }""")
            j8 = janela8()
            base8 = int(math.ceil(j8["ini"] + 1))          # um minuto inteiro, com folga dentro da janela
            cobertos8, fora8 = [base8, base8 + 1, base8 + 2], [base8 + 5, base8 + 6]
            todos8 = cobertos8 + fora8
            resumo8 = dict(alvo8.get("resumo") or {})
            resumo8["blocos"] = len(todos8)
            st8, r8 = pedir("POST", base + "/api/hd/catalogo",
                            {"embarcacao_id": alvo8.get("emb"), "camera_id": alvo8.get("camera_id"),
                             "resumo": resumo8,
                             "blocos": [{"arquivo": nome8(m), "inicio": iso8(m), "segundos": 60,
                                         "bytes": 5_000_000 + i} for i, m in enumerate(todos8)],
                             "indice": []}, token=TOKEN)
            print("T008 A CAMERA EM FOCO NA TELA: %s" % (json.dumps(alvo8, ensure_ascii=False),))
            print("T008 O CATALOGO DO TESTE (%d blocos, %s..%s cobrindo e %s DEPOIS do `ate`): %s %s"
                  % (len(todos8), iso8(cobertos8[0]), iso8(cobertos8[-1]), [iso8(m) for m in fora8], st8, r8))
            ok("T008. o catalogo de teste ficou com blocos ANTES e DEPOIS do `ate` (a prova tem como ver a invasao)",
               st8 == 200 and bool(r8.get("ok", True)), str(r8)[:160])

            pagc.evaluate("() => { carregarHd().then(() => desenharTela()); }")
            pagc.wait_for_timeout(1500)
            estado8 = pagc.evaluate("""() => ({
                dia: S.diaEscolhido, campo_data: ((document.getElementById('hd-de-data') || {}).value || ''),
                camera: S.cameraDoHd || '', janela: Number(S.janela) || 0,
                fita_ini: S.fitaIni, fita_janela: S.fitaJanela,
                no_hd: (((S.hd || {}).catalogos) || []).map((c) => ({cam: c.camera_id,
                    blocos: (c.blocos || []).map((b) => b.inicio)})),
                do_dia: (S.blocosDoDia || []).map((b) => b.inicio || b.arquivo),
            })""")
            print("T008 O QUE A TELA TEM CARREGADO: %s" % (json.dumps(estado8, ensure_ascii=False),))
            j8b = janela8()
            alvo_de8, alvo_ate8 = base8 + 0.5, base8 + 2.5     # dentro do 1o e do 3o bloco do trecho
            x_de8 = j8b["l"] + j8b["w"] * ((alvo_de8 - j8b["ini"]) / j8b["janela"])
            x_ate8 = j8b["l"] + j8b["w"] * ((alvo_ate8 - j8b["ini"]) / j8b["janela"])
            yy8 = j8b["t"] + j8b["h"] / 2
            pagc.mouse.move(x_de8, yy8)
            pagc.mouse.down()
            pagc.mouse.move(x_ate8, yy8, steps=14)
            pagc.mouse.up()
            pagc.wait_for_timeout(1200)
            marc8 = pagc.evaluate("""() => {
                const sel = S.selecao || null;
                const rot = document.querySelector('.ldd-int-rotulo');
                const bts = Array.from(document.querySelectorAll('#ldd-intervalo button')).map((b) => b.textContent);
                return {selecao: sel, rotulo: rot ? rot.textContent : '', botoes: bts,
                        minutos_do_app: sel ? minutosDaSelecao(sel) : 0};
            }""")
            print("T008 A MARCACAO: %s" % (json.dumps(marc8, ensure_ascii=False),))
            sel8 = marc8.get("selecao") or {}
            ok("T008. o arrasto marcou o trecho de teste na fita", bool(sel8), str(sel8)[:120])
            if sel8:
                minutos8 = max(1, min(120, (math.ceil(sel8["ate"]) - math.floor(sel8["de"])) or 1))
                ok("T008. o rotulo e o botao contam o trecho MARCADO (3 min), nao a distancia ate' o agora",
                   ("(%d min)" % minutos8) in marc8["rotulo"]
                   and any(("baixar o trecho (%d min)" % minutos8) in b for b in marc8["botoes"]),
                   "rotulo=%s botoes=%s" % (marc8["rotulo"], marc8["botoes"]))
                # CLICA o "baixar o trecho": e' o caminho da tela que pede o intervalo ao bordo
                pagc.evaluate("""() => { const b = Array.from(document.querySelectorAll('#ldd-intervalo button'))
                    .find((x) => x.textContent.indexOf('baixar o trecho') === 0); if (b) b.click(); }""")
                pagc.wait_for_timeout(1600)
                it8 = pagc.evaluate("""() => (S.intervalo ? Object.assign({}, S.intervalo) : null)""")
                print("T008 O INTERVALO PEDIDO PELA TELA: %s" % (json.dumps(it8, ensure_ascii=False),))
                it8 = it8 or {}
                agora8 = pagc.evaluate("""() => minutosDoAgora()""")
                ok("T008. o pedido fecha no `ate` marcado (os minutos sao os do trecho, nao os %d ate' o agora)"
                   % int(round(agora8 - (base8 + 0.5))),
                   (it8.get("minutos") or 0) == minutos8 and (it8.get("minutos") or 0) <= 5,
                   "minutos pedidos=%s (marcados=%s, ate' o agora=%d)" % (it8.get("minutos"), minutos8,
                                                                          int(round(agora8 - base8))))
                cat8 = pagc.evaluate("""async (cam) => {
                    const r = await fetch('/api/hd/catalogo?camera_id=' + cam);
                    const j = await r.json();
                    const c = ((j && j.catalogos) || []).find((x) => x.camera_id === cam) || {};
                    return (c.blocos || []).map((b) => b.inicio);
                }""", alvo8["camera_id"])
                de8_iso = (it8.get("de") or "")
                dentro8 = [x for x in cat8 if _minuto_iso(x) is not None
                           and _minuto_iso(de8_iso) is not None
                           and _minuto_iso(de8_iso) <= _minuto_iso(x) < _minuto_iso(de8_iso) + (it8.get("minutos") or 0)]
                print("T008 O CATALOGO (%d blocos) E OS QUE CAEM NO INTERVALO (%s): %s"
                      % (len(cat8), len(dentro8), cat8))
                ok("T008. o pedido leva SO' os blocos que cobrem o trecho marcado",
                   (it8.get("total") or 0) == len(dentro8) == len(cobertos8), str(it8)[:180])
                ok("T008. os blocos DEPOIS do `ate` ficaram FORA (o agora nao invadiu o pedido)",
                   all(_minuto_iso(iso8(m)) not in [_minuto_iso(x) for x in dentro8] for m in fora8),
                   "fora=%s dentro=%s" % ([iso8(m) for m in fora8], dentro8))
                # CONTROLE: o mesmo pedido com minutos que alcancam os blocos de fora traz os 5 — logo os de
                # fora EXISTEM no catalogo e so' ficaram de fora porque a janela fecha no `ate`.
                dif8 = (pagc.evaluate("""async ([cam, de, min]) => {
                    const r = await fetch('/api/hd/intervalo', {method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({camera_id: cam, de: de, minutos: min})});
                    const j = await r.json();
                    return {status: r.status, total: j.total, minutos: j.minutos, erro: j.erro || ''};
                }""", [alvo8["camera_id"], de8_iso, len(todos8) + 2]))
                print("T008 CONTROLE (o mesmo `de` com minutos maiores): %s" % (dif8,))
                ok("T008. CONTROLE: com minutos maiores os blocos de fora ENTRAM (eles existem; so' nao invadem)",
                   (dif8.get("total") or 0) == len(todos8), str(dif8))
                pagc.evaluate("() => { S.selecao = null; desenharLinhaDoDia(); }")
                pagc.wait_for_timeout(500)

            # ------------------- A VARREDURA VISUAL COMO SINTOMA MEDIDO (T009, P2): TELA CHEIA, CABER, PISCAR
            # O que o Muse pediu: a varredura visual (tela cheia, caber na tela, o piscar) NAO e' prova por si
            # — aqui ela entra como NUMERO medido pelo navegador: (a) a tela nao estoura a largura em duas
            # resolucoes; (b) a fita cabe e aparece; (c) o tique de 1 s move SO' o marcador do "agora" e NAO
            # redesenha a fita (o piscar) — nem com o player aberto e pedido vivo (o unico movimento DENTRO
            # da fita e' o rotulo da agulha, que o video reescreve a cada quadro); (e) a tela cheia do player
            # realmente entra (o navegador confirma), e o que muda DENTRO da fita fica medido, nao suposto.
            def medida9(pagina) -> dict:
                return pagina.evaluate("""() => {
                    const d = document.documentElement;
                    const campo = document.getElementById('ldd-campo');
                    const r = campo ? campo.getBoundingClientRect() : null;
                    return {largo: window.innerWidth, alto: window.innerHeight,
                            estoura: Math.max(0, d.scrollWidth - d.clientWidth),
                            doc: d.scrollWidth, visivel: d.clientWidth,
                            campo: r ? {l: Math.round(r.left), t: Math.round(r.top),
                                        w: Math.round(r.width), h: Math.round(r.height)} : null};
                }""")

            v9 = medida9(pagc)
            print("T009 O CLIENTE EM 1920x940: %s" % (v9,))
            ok("T009. a tela NAO estoura a largura (o corpo nao rola para o lado)",
               v9["estoura"] <= 1, "scrollWidth=%s clientWidth=%s" % (v9["doc"], v9["visivel"]))
            ok("T009. e a fita CABE na tela (dentro da janela, com altura de verdade)",
               bool(v9["campo"]) and v9["campo"]["w"] > 200 and v9["campo"]["h"] > 0
               and v9["campo"]["l"] >= -1 and v9["campo"]["l"] + v9["campo"]["w"] <= v9["largo"] + 1,
               str(v9["campo"]))
            pagc.set_viewport_size({"width": 1024, "height": 768})
            pagc.wait_for_timeout(900)
            v9b = medida9(pagc)
            print("T009 O CLIENTE EM 1024x768: %s" % (v9b,))
            ok("T009. em 1024x768 a tela tambem nao estoura e a fita continua dentro da janela",
               v9b["estoura"] <= 1 and bool(v9b["campo"]) and v9b["campo"]["w"] > 200
               and v9b["campo"]["l"] + v9b["campo"]["w"] <= v9b["largo"] + 1, str(v9b))
            pagc.set_viewport_size({"width": 1920, "height": 940})
            pagc.wait_for_timeout(900)

            # DOIS OBSERVADORES, cada um medindo UMA coisa (medido ao montar esta prova: com `subtree: true`
            # no container, o texto do rotulo da agulha — que o app reescreve a cada quadro do video — contava
            # como "redesenho da fita" e a leitura dizia 378 num tique de 1 s; nao era a fita). Aqui:
            # (a) `reconstrucoes` = os FILHOS DIRETOS do `#hd-linha-do-dia` (o que um redesenho troca);
            # (b) `marcador` = o `style` do `#ldd-agora` (o marcador do "agora" andando).
            pagc.evaluate("""() => {
                window.__obsFita = {filhos: 0, internos: 0, marcador: 0};
                const cx = document.getElementById('hd-linha-do-dia');
                window.__moFita = new MutationObserver((ms) => { window.__obsFita.filhos += ms.length; });
                window.__moFita.observe(cx, {childList: true});                 // o REDESENHO da fita
                window.__moInterno = new MutationObserver((ms) => { window.__obsFita.internos += ms.length; });
                window.__moInterno.observe(cx, {childList: true, subtree: true});   // o que mexe DENTRO dela
                const ag = document.getElementById('ldd-agora');
                window.__moMarcador = new MutationObserver((ms) => { window.__obsFita.marcador += ms.length; });
                if (ag) window.__moMarcador.observe(ag, {attributes: true, attributeFilter: ['style']});
            }""")
            pagc.wait_for_timeout(9000)                    # 9 tiques do "agora" (1 s cada) sem nada chegando
            quieto9 = pagc.evaluate("() => Object.assign({}, window.__obsFita)")
            print("T009 9 s DE TIQUES (o 'agora' anda de 1 em 1 s): %s" % (quieto9,))
            ok("T009. o tique do 'agora' move o marcador (o 1 s dele roda)",
               (quieto9["marcador"] or 0) >= 5, str(quieto9))
            ok("T009. e NAO redesenha a fita (o piscar nao vem do tique)",
               (quieto9["filhos"] or 0) <= 1, str(quieto9))

            pagc.evaluate("([cam, arq]) => tocarTrecho(cam, arq)", ["cam-a-radar", "bloco-20261216-160500.mp4"])
            pagc.wait_for_timeout(1500)
            pagc.evaluate("""() => {
                window.__obsFita = {filhos: 0, internos: 0, marcador: 0};
                const b = Array.from(document.querySelectorAll('button'))
                    .find((x) => (x.textContent || '').indexOf('tela cheia') >= 0);
                window.__btnCheia = !!b;
                if (b) b.click();
            }""")
            pagc.wait_for_timeout(900)
            cheia9 = pagc.evaluate("""() => {
                const el = document.fullscreenElement;
                return {tem_botao: !!window.__btnCheia, cheio: !!el,
                        alvo: el ? (el.id || el.className || el.tagName) : '',
                        tem_fita: !!(el && el.querySelector && el.querySelector('#ldd-campo'))};
            }""")
            print("T009 A TELA CHEIA DO PLAYER: %s" % (cheia9,))
            ok("T009. o player tem o botao de TELA CHEIA e ele entra mesmo (o navegador confirma)",
               cheia9["tem_botao"] and cheia9["cheio"] and cheia9["tem_fita"], str(cheia9))
            pagc.evaluate("() => { if (document.fullscreenElement) document.exitFullscreen(); }")
            pagc.wait_for_timeout(600)

            pagc.wait_for_timeout(7000)                    # o player aberto + pedidos vivos: o relogio de 3 s
            cheio9 = pagc.evaluate("() => Object.assign({}, window.__obsFita)")
            print("T009 7 s COM O PLAYER ABERTO E PEDIDO VIVO (relogio de 3 s): %s" % (cheio9,))
            ok("T009. com o player aberto e pedido vivo a FITA tambem nao e' redesenhada (o piscar nao e' a fita)",
               (cheio9["filhos"] or 0) <= 1,
               "filhos=%s internos=%s (o que mexe dentro da fita e' o rotulo da agulha, "
               "que o video reescreve a cada quadro)" % (cheio9.get("filhos"), cheio9.get("internos")))
            pagc.evaluate("""() => {                if (window.__moFita) window.__moFita.disconnect();
                if (window.__moMarcador) window.__moMarcador.disconnect();
                S.tocando = null; if (PLAYER) { PLAYER.vids.forEach((v) => { v.pause();
                    v.removeAttribute('src'); v.load(); }); } }""")
            pagc.wait_for_timeout(400)


            pag.screenshot(path=str(RAIZ / "scratch" / "e2e-gravacoes-por-embarcacao.png"), full_page=True)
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
        print(f"{len(falhas)} FALHA(S) de {ok_n + len(falhas)} checagens:")
        for f in falhas:
            print("  -", f)
        return 1
    print(f"{ok_n} checagens ok — a tela de Gravacoes e' POR EMBARCACAO: a arvore no menu do observador, "
          f"a linha do tempo so' da escolhida, e o cliente com 2+ embarcacoes com o seletor no cabecalho.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
