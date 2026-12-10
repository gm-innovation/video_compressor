#!/usr/bin/env python3
"""LIGAR TODAS NO OBSERVADOR (rodada 053).

Palavras do dono (10/12/2026, verbatim, com print da tela do observador):

> "na área do observador é onde é mais importante poder ligar todas as transmissões ao mesmo tempo"

> "só precisa deixar claro que o observador só enxerga as imagens do radar de óleo e câmera flir"

Sobe a API de verdade (banco proprio) e abre a tela `/app` num navegador de verdade como OBSERVADOR. O que se
prova, olhando a tela e o banco:

  1) os dois botoes ("Ligar todas" / "Desligar todas") estao VISIVEIS para o observador (antes o
     `abrirObservador()` os escondia);
  2) a tela DIZ o que ele enxerga: o subtitulo e o chip da conta falam "radar de óleo e a câmera FLIR";
  3) a grade dele so' tem radar e FLIR — a camera comum nunca aparece;
  4) "Ligar todas" pede TODAS as cameras do tipo dele das embarcacoes MARCADAS (nao a frota do mundo), o
     servidor aceita (201) e as sessoes nascem no nome dele;
  5) "Desligar todas" encerra SO' as sessoes dele;
  6) desmarcando uma embarcacao, o clique seguinte pede so' o que ficou marcado;
  7) com NADA marcado ele avisa e nao pede nada.

    python tests/e2e-ligar-todas-no-observador.py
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

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SENHA = "senha-do-observador-053"
OBS = "observador@demo.test"
ESPERA = 20000
falhas: list[str] = []


def checar(nome: str, cond: bool, detalhe: str = "") -> None:
    print(("  OK   " if cond else "  FALHA") + f" {nome}" + (f" — {detalhe}" if detalhe else ""))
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


def semear(banco: pathlib.Path) -> None:
    """1 empresa, 2 embarcacoes e as cameras dos TRES tipos — mais o observador."""
    con = sqlite3.connect(str(banco))
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('armador','Armador Exemplo')")
    for eid, nome in (("emb-a", "PSV Exemplo I"), ("emb-b", "PSV Exemplo II")):
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,?,?)",
                    (eid, "armador", nome))
    for cid, emb, rot, tipo in (
            ("cam-a-radar", "emb-a", "Radar de óleo", "radar"),
            ("cam-a-flir", "emb-a", "Câmera FLIR", "flir"),
            ("cam-a-comum", "emb-a", "Câmera do convés", "camera"),
            ("cam-b-radar", "emb-b", "Radar de óleo", "radar")):
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo)
                       VALUES (?,?,?,?,'',1,'','','dshow','',1500,?)""", (cid, emb, rot, cid, tipo))
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,
                   interacoes,ativo) VALUES ('obs',?,'Observador (Petrobras/IBAMA)','observador',NULL,?,?,200000,1)""",
                (OBS, senha, salt))
    con.commit()
    con.close()


def _guardar_aviso(d, avisos: list[str]) -> None:
    avisos.append(d.message)
    d.accept()


def sessoes_abertas(banco: pathlib.Path) -> list[str]:
    con = sqlite3.connect(str(banco))
    try:
        return [r[0] for r in con.execute(
            "SELECT camera_id FROM transmissoes WHERE usuario_email=? AND estado IN ('pedida','no_ar')",
            (OBS,)).fetchall()]
    finally:
        con.close()


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-obs-053-"))
    banco = tmp / "pipeline.db"
    porta = porta_livre()
    base = f"http://127.0.0.1:{porta}"
    env = dict(os.environ)
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_DESTINO_SRT", "LECSOR_TOKEN_INGESTAO", "LECSOR_LICENCA"):
        env.pop(k, None)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SEM_AMBIENTE": "1", "PYTHONIOENCODING": "utf-8"})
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

        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=_chromium())
            pag = nav.new_page(viewport={"width": 1440, "height": 900})
            avisos: list[str] = []
            erros: list[str] = []
            pag.on("dialog", lambda d: _guardar_aviso(d, avisos))
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.goto(base + "/app/")
            pag.fill("#email", OBS)
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=ESPERA)
            pag.wait_for_selector(".janela", timeout=ESPERA)
            pag.wait_for_timeout(1500)

            print("\n== 1. o observador tem os dois botoes e a tela diz o que ele enxerga\n")
            botoes = pag.evaluate("""() => ['btn-ligar-todas','btn-desligar-todas'].map((id) => {
                const el = document.getElementById(id);
                return {id: id, existe: !!el, visivel: !!el && el.offsetParent !== null,
                        texto: el ? el.innerText.trim() : '', titulo: el ? el.title : ''};
            })""")
            checar("os DOIS botoes existem e estao VISIVEIS para o observador",
                   all(b["existe"] and b["visivel"] for b in botoes), json.dumps(botoes, ensure_ascii=False)[:180])
            checar("e o titulo do 'Ligar todas' diz o que ele alcanca (radar de óleo e FLIR)",
                   "radar de óleo" in botoes[0]["titulo"] and "FLIR" in botoes[0]["titulo"],
                   botoes[0]["titulo"])
            sub = pag.locator("#sub-tela").inner_text()
            checar("o subtitulo da tela diz 'radar de óleo e a câmera FLIR'",
                   "radar de óleo" in sub and "FLIR" in sub, sub)
            chip = pag.locator("#conta-papel").inner_text()
            checar("o chip da conta repete o limite (radar de óleo e FLIR de todas as empresas)",
                   "radar de óleo" in chip and "FLIR" in chip, chip)

            print("\n== 2. a grade dele so' tem radar e FLIR\n")
            cards = pag.evaluate("""() => [...document.querySelectorAll('.janela')].map(
                (j) => (j.querySelector('.nome, [data-papel="nome"]') || {}).textContent || j.innerText.slice(0, 40))""")
            checar("a camera COMUM do convés NAO aparece na grade dele",
                   not any("convés" in (c or "") for c in cards), str(cards)[:180])
            checar("aparecem o radar e a FLIR das DUAS embarcacoes marcadas (3 cameras)",
                   len(cards) == 3, f"{len(cards)} {str(cards)[:140]}")

            print("\n== 3. 'Ligar todas' pede o que ele enxerga, das embarcacoes marcadas\n")
            pag.click("#btn-ligar-todas")
            fim = time.time() + 25
            while time.time() < fim and len(sessoes_abertas(banco)) < 3:
                pag.wait_for_timeout(400)
            abertas = sorted(sessoes_abertas(banco))
            checar("as 3 cameras do tipo dele nascem como sessoes DELE (radar/FLIR das duas marcadas)",
                   abertas == ["cam-a-flir", "cam-a-radar", "cam-b-radar"], str(abertas))
            checar("e a camera comum NAO virou sessao (o servidor recusa por TIPO)",
                   "cam-a-comum" not in abertas, str(abertas))
            resumo = pag.locator("#btn-ligar-todas").inner_text()
            checar("o botao devolve o resumo do que aconteceu", "no ar" in resumo or "já estava" in resumo, resumo)

            print("\n== 4. 'Desligar todas' encerra so' as sessoes dele\n")
            pag.click("#btn-desligar-todas")
            fim = time.time() + 25
            while time.time() < fim and sessoes_abertas(banco):
                pag.wait_for_timeout(400)
            checar("nenhuma sessao dele fica aberta depois de 'Desligar todas'",
                   sessoes_abertas(banco) == [], str(sessoes_abertas(banco)))

            print("\n== 5. desmarcar uma embarcacao muda o que o clique alcanca\n")
            pag.click("#embarcacao-btn")
            pag.wait_for_timeout(300)
            pag.uncheck('input[data-emb="emb-b"]')
            pag.wait_for_timeout(1200)
            pag.click("#btn-ligar-todas")
            fim = time.time() + 25
            while time.time() < fim and len(sessoes_abertas(banco)) < 2:
                pag.wait_for_timeout(400)
            abertas = sorted(sessoes_abertas(banco))
            checar("com so' a emb-a marcada, o radar e a FLIR DELA sobem — e o da emb-b NAO",
                   abertas == ["cam-a-flir", "cam-a-radar"], str(abertas))
            pag.click("#btn-desligar-todas")
            fim = time.time() + 25
            while time.time() < fim and sessoes_abertas(banco):
                pag.wait_for_timeout(400)

            print("\n== 6. com NADA marcado ele avisa e nao pede nada\n")
            pag.click("#embarcacao-btn")
            pag.wait_for_timeout(300)
            pag.click(".seletor-emb-atalhos button:has-text('nenhuma')")
            pag.wait_for_timeout(1200)
            avisos.clear()
            pag.click("#btn-ligar-todas")
            pag.wait_for_timeout(2500)
            checar("ele avisa que precisa marcar uma embarcacao",
                   any("marque pelo menos uma embarca" in a for a in avisos), str(avisos)[:160])
            checar("e NENHUMA sessao nasce", sessoes_abertas(banco) == [], str(sessoes_abertas(banco)))

            checar("nenhum erro de javascript na tela do observador", not erros, str(erros)[:160])
            pag.screenshot(path=str(RAIZ / "scratch" / "mede-053-observador.png"))
            nav.close()
    finally:
        api.terminate()
        try:
            api.wait(timeout=10)
        except Exception:  # noqa: BLE001
            api.kill()
        log.close()

    if falhas:
        print(f"\nFALHOU: {len(falhas)} verificacao(oes) — {falhas}")
        return 1
    print("\nRESULTADO: o observador liga o radar de óleo e a FLIR de uma vez — e a tela diz o que ele enxerga.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
