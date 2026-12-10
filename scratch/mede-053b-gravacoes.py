"""A TELA DE GRAVACOES DO OBSERVADOR: da' para escolher DE QUAL embarcacao e' o radar?

O dono (10/12/2026, com print): "a tela de gravacoes do observador esta igual ao do cliente normal, como o
observador vai selecionar qual dos radares de qual embarcacao ele quer visualizar/gravar a linha do tempo?"

Mede, com o servidor de verdade e navegador de verdade, o que a tela oferece ao observador:
  - o seletor de embarcacoes esta VISIVEL na tela de Gravacoes?
  - o seletor de camera: quantas opcoes e quais nomes?
  - o catalogo do HD: quantas embarcacoes e quantos blocos de cada uma;
  - a LINHA DO TEMPO: os blocos de embarcacoes diferentes entram misturados?
  - a lista "Gravado do HD": ela diz de qual embarcacao e' cada trecho?

    python scratch/mede-053b-gravacoes.py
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
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]
from playwright.sync_api import sync_playwright  # noqa: E402

SENHA = "senha-do-observador-053b"
OBS = "observador@demo.test"
TOKEN = "token-do-bordo-053b"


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


def semear(banco: pathlib.Path) -> None:
    con = sqlite3.connect(str(banco))
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('armador','Armador Exemplo')")
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('outra','Outra Empresa')")
    for eid, cid, nome in (("emb-a", "armador", "PSV Exemplo I"), ("emb-b", "armador", "PSV Exemplo II"),
                           ("emb-c", "outra", "AHTS Terceiro")):
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,?,?)", (eid, cid, nome))
    for cid, emb, rot, tipo in (("cam-a-radar", "emb-a", "Radar de óleo", "radar"),
                                ("cam-a-flir", "emb-a", "Câmera FLIR", "flir"),
                                ("cam-b-radar", "emb-b", "Radar de óleo", "radar"),
                                ("cam-b-flir", "emb-b", "Câmera FLIR", "flir"),
                                ("cam-c-radar", "emb-c", "Radar de óleo", "radar")):
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo)
                       VALUES (?,?,?,?,'',1,'','','dshow','',1500,?)""", (cid, emb, rot, cid, tipo))
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,
                   interacoes,ativo) VALUES ('obs',?,'Observador (Petrobras/IBAMA)','observador',NULL,?,?,200000,1)""",
                (OBS, senha, salt))
    con.commit()
    con.close()


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-grav-053b-"))
    banco = tmp / "pipeline.db"
    porta = porta_livre()
    base = f"http://127.0.0.1:{porta}"
    env = dict(os.environ)
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_DESTINO_SRT", "LECSOR_LICENCA"):
        env.pop(k, None)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SEM_AMBIENTE": "1", "LECSOR_TOKEN_INGESTAO": TOKEN,
                "PYTHONIOENCODING": "utf-8"})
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

        # O BORDO PUBLICA O CATALOGO DE CADA EMBARCACAO (radar e FLIR), com blocos no mesmo dia/horario —
        # e' isso que o observador ve somado na tela de Gravacoes.
        catalogo = {}
        for emb, cam, rot, tipo, inicio in (("emb-a", "cam-a-radar", "Radar de óleo", "radar", "16:05"),
                                           ("emb-a", "cam-a-flir", "Câmera FLIR", "flir", "16:06"),
                                           ("emb-b", "cam-b-radar", "Radar de óleo", "radar", "16:07"),
                                           ("emb-c", "cam-c-radar", "Radar de óleo", "radar", "16:08")):
            h, m = inicio.split(":")
            blocos = [{"arquivo": f"{cam}-{i}.mp4", "inicio": f"2026-12-10T{h}:{int(m) + i:02d}:00Z",
                       "segundos": 60, "bytes": 5_000_000 + i} for i in range(3)]
            st, r = pedir("POST", base + "/api/hd/catalogo",
                          {"embarcacao_id": emb, "camera_id": cam,
                           "resumo": {"camera": tipo, "camera_rotulo": rot, "blocos": 3},
                           "blocos": blocos, "indice": []},
                          token=TOKEN)
            catalogo[cam] = st
        print("CATALOGO PUBLICADO PELO BORDO:", catalogo)

        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=_chromium())
            pag = nav.new_page(viewport={"width": 1920, "height": 940})
            pag.goto(base + "/app/")
            pag.fill("#email", OBS)
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            pag.wait_for_timeout(1200)
            pag.click('.lateral .item[data-tela="gravacoes"]')
            pag.wait_for_selector("#hd-camera", timeout=20000)
            pag.wait_for_timeout(2000)
            # o zoom de 24 h cobre o dia inteiro (a janela de 20 min segue o "agora" e poderia nao alcancar
            # os blocos publicados pelo bordo no teste)
            try:
                pag.click('.ldd-zoom button:has-text("24h"), button:has-text("24h")')
                pag.wait_for_timeout(1500)
            except Exception as e:  # noqa: BLE001
                print("nao consegui clicar o zoom de 24h:", e)

            api_direto = pag.evaluate("""async () => {
                const r = await fetch('/api/hd/catalogo', {credentials: 'same-origin'});
                const j = await r.json();
                return {status: r.status, catalogos: (j.catalogos || []).length,
                        detalhe: (j.catalogos || []).map((c) => (c.embarcacao_nome || c.embarcacao_id || '?')
                          + ':' + ((c.resumo || {}).camera || '?') + ':' + ((c.blocos || []).length)),
                        embarcacoes: (j.embarcacoes || []).length};
            }""")
            print("A ROTA /api/hd/catalogo, DO PROPRIO NAVEGADOR:")
            print(json.dumps(api_direto, ensure_ascii=False, indent=1))

            med = pag.evaluate("""() => {
                const sel = document.getElementById('hd-camera');
                const cx = document.getElementById('embarcacao');
                const ctrl = document.getElementById('controles');
                const cat = (window.S && S.hd && S.hd.catalogos) || [];
                const porEmb = {};
                for (const c of cat) {
                    const e = c.embarcacao_nome || c.embarcacao_id || '?';
                    porEmb[e] = (porEmb[e] || 0) + ((c.blocos || []).length);
                }
                const fita = document.getElementById('ldd-fita');
                return {
                    controles_oculto: !!(ctrl && ctrl.classList.contains('oculto')),
                    seletor_emb_visivel: !!(cx && cx.offsetParent !== null),
                    seletor_emb_texto: cx ? cx.innerText.trim() : '(nao existe)',
                    opcoes_de_camera: sel ? [...sel.options].map((o) => o.textContent) : [],
                    catalogos: cat.length,
                    catalogo_detalhe: cat.map((c) => (c.embarcacao_nome || c.embarcacao_id || '?') + ':'
                      + (c.resumo && c.resumo.camera) + ':' + (c.blocos || []).length),
                    blocos_por_embarcacao: porEmb,
                    fita_existe: !!fita,
                    faixas_na_fita: document.querySelectorAll('#ldd-fita .ldd-faixa').length,
                    titulos_das_faixas: [...document.querySelectorAll('#ldd-fita .ldd-faixa')]
                      .map((f) => f.title).slice(0, 4),
                    blocos_da_linha: [...document.querySelectorAll('#ldd-fita .ldd-faixa')]
                      .map((f) => f.dataset.ini + '-' + f.dataset.fim).slice(0, 6),
                    fita_texto: fita ? fita.innerText.slice(0, 200) : '',
                    resumo_linha: (document.getElementById('hd-resumo') || {}).innerText || '',
                    rotulo_da_linha: (document.getElementById('ldd-titulo') || {}).innerText || '',
                    texto_da_linha: (document.getElementById('ldd-fita') || {}).innerText || '',
                    embarcacao_na_linha: /PSV|AHTS|Terceiro|Exemplo/.test(
                        (document.getElementById('ldd-fita') || {}).innerText || ''
                        + ((document.querySelector('.ldd-cabeca, #ldd-cabeca') || {}).innerText || '')),
                };
            }""")
            print("MEDIDO NA TELA DE GRAVACOES DO OBSERVADOR:")
            print(json.dumps(med, ensure_ascii=False, indent=1))

            # a aba "Gravado do HD": ela diz de qual embarcacao e' cada trecho?
            try:
                pag.click('button:has-text("Gravado do HD")')
                pag.wait_for_timeout(1500)
                lista = pag.evaluate("""() => {
                    const t = document.querySelector('#grav-lista-hd table, .cartao-gravacao table');
                    if (!t) return {existe: false, texto: (document.getElementById('grav-lista-hd')||{}).innerText?.slice(0,300) || ''};
                    const cabs = [...t.querySelectorAll('th')].map((x) => x.innerText.trim());
                    const linhas = [...t.querySelectorAll('tbody tr')].map((tr) => tr.innerText.replace(/\\s+/g,' ').slice(0,90));
                    return {existe: true, colunas: cabs, linhas: linhas.slice(0, 6)};
                }""")
                print("ABA 'GRAVADO DO HD':")
                print(json.dumps(lista, ensure_ascii=False, indent=1))
            except Exception as e:  # noqa: BLE001
                print("aba Gravado do HD: nao medi:", e)

            pag.screenshot(path=str(RAIZ / "scratch" / "mede-053b-gravacoes.png"), full_page=True)
            nav.close()
    finally:
        api.terminate()
        try:
            api.wait(timeout=10)
        except Exception:  # noqa: BLE001
            api.kill()
        log.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
