#!/usr/bin/env python3
"""O FREIO DE MAO DO "LIGAR TODAS" (rodada 054, correcao 3 — Fase 3 do plano da 053, P2).

Plano da 053 (`.hermes/plans/2026-12-10-ligar-todas-no-observador.md`, Fase 3):

> *"um teto por clique (ex.: 12 pedidos), porque 'a frota inteira' num clique pode afogar o bordo; hoje o
> cliente tem poucas câmeras e o observador pode ter muitas."*

O que se prova, com servidor e navegador de verdade (o observador com 14 radares na MESMA embarcacao):

  A. o 1o clique pede NO MAXIMO 12 transmissoes e DIZ quantas ficaram de fora;
  B. o corpo do botao diz o limite (nao ha' corte silencioso);
  C. NENHUM clique passa do teto de 12 (clicar de novo continua de onde parou);
  D. no fim os cliques cobrem as 14 cameras da frota (nenhuma fica faminta) e o botao para de avisar.

  O numero EXATO do 2o clique NAO se prova (ver a NOTA DE MEDICAO no corpo): dentro do navegador cada
  POST leva ~2,5 s (o `atualizar` de 5 s segura o JS), entao as primeiras sessoes do 1o clique passam dos
  30 s e o vigia do servidor as fecha por "sem resposta do bordo". O teto por clique e a cobertura final
  sao mediveis em qualquer corrida.

    python tests/e2e-o-freio-de-mao-do-ligar-todas.py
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

SENHA = "senha-do-freio-054"
OBS = "observador@freio054.test"
TOKEN = "token-do-freio-054"
N_CAMERAS = 14
LIMITE = 12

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


def _usuario(con, uid: str, email: str, papel: str) -> None:
    salt = os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,
                   interacoes,ativo) VALUES (?,?,?,?,NULL,?,?,200000,1)""",
                (uid, email, email, papel, h, salt))


def semear(banco: pathlib.Path) -> None:
    con = sqlite3.connect(str(banco))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('arm','Armador do freio')")
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES ('emb-freio','arm','PSV Freio')")
    for i in range(N_CAMERAS):
        cid = f"cam-freio-{i:02d}"
        con.execute("""INSERT OR REPLACE INTO cameras
                       (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo)
                       VALUES (?,?,?,?,'',1,'','','dshow','',1500,'radar')""",
                    (cid, "emb-freio", f"Radar {i:02d}", cid))
    _usuario(con, "obs-freio", OBS, "observador")
    con.commit()
    con.close()


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-freio-054-"))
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

        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=_chromium())
            pag = nav.new_page(viewport={"width": 1920, "height": 940})
            pag.goto(base + "/app/")
            pag.fill("#email", OBS)
            pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            pag.wait_for_timeout(1500)

            def sessoes() -> int:
                return pag.evaluate("() => (window.__lista || []).length")

            def lista() -> list:
                return pag.evaluate("() => window.__lista || []")

            def no_banco() -> dict:
                con = sqlite3.connect(str(banco))
                try:
                    linhas = con.execute("SELECT estado, COUNT(*) FROM transmissoes GROUP BY estado").fetchall()
                    return {e: n for e, n in linhas}
                finally:
                    con.close()

            def comecar_a_contar() -> None:
                """Conta os POSTs de /api/transmissao/iniciar QUE SAEM DO NAVEGADOR: e' a medida direta do
                que o CLIQUE fez (o vigia do servidor fecha sessao sem camera no ar, entao contar sessao
                vivas mediria o vigia, nao o freio)."""
                pag.evaluate("""() => {
                    if (window.__contando) return;
                    window.__contando = true; window.__lista = []; window.__t0 = performance.now();
                    const _f = window.fetch;
                    window.fetch = function (...a) {
                        const alvo = String((a[0] && a[0].url) || a[0] || '');
                        let cam = '';
                        try { cam = JSON.parse((a[1] && a[1].body) || '{}').camera_id || ''; } catch (e) { cam = '?'; }
                        if (alvo.includes('/api/transmissao/iniciar')) {
                            window.__lista.push({ cam: cam, t: Math.round(performance.now() - window.__t0) });
                        }
                        return _f.apply(this, a);
                    };
                }""")

            def esperar_o_botao() -> None:
                """O botao fica `disabled` enquanto o clique corre: esperar ele VOLTAR (o numero de
                cameras pode passar de uma dezena, e cada pedido e' uma ida ao servidor)."""
                pag.wait_for_function("() => { const b = document.getElementById('btn-ligar-todas');"
                                      " return !!b && !b.disabled; }", timeout=120000)
                pag.wait_for_timeout(1200)

            comecar_a_contar()
            visiveis = pag.evaluate("() => (S.cameras || []).length")
            ok(f"o observador enxerga as {N_CAMERAS} cameras do radar", visiveis == N_CAMERAS, str(visiveis))
            ok("o botao 'Ligar todas' esta' a' vista para o observador",
               pag.evaluate("() => { const b = document.getElementById('btn-ligar-todas');"
                            " return !!b && b.offsetParent !== null; }"))

            # ---- os cliques, ate' nao sobrar ninguem "de fora"
            # NOTA DE MEDICAO (sonda `scratch/mede-tempo-iniciar.py`): o /iniciar responde em ~50 ms
            # SOZINHO, mas dentro do navegador cada POST leva ~2,5 s — o ciclo de 5 s do `atualizar`
            # (redesenho da grade de 14 cameras) segura a thread do JS. Sao ~35 s para as 12 sessoes do
            # 1o clique, e o vigia do servidor (30 s sem resposta do bordo) ja' fechou as primeiras. Por
            # isso o que se prova e' o TETO POR CLIQUE (<=12, sempre) e a COBERTURA no fim (nenhuma
            # camera faminta) — nao um numero fixo no 2o clique, que dependeria de quantas envelheceram.
            marcos = [len(lista())]
            textos = []
            for _ in range(8):
                pag.click("#btn-ligar-todas")
                esperar_o_botao()
                textos.append(pag.evaluate(
                    "() => (document.getElementById('btn-ligar-todas') || {}).textContent || ''"))
                marcos.append(len(lista()))
                if "ficaram de fora" not in textos[-1]:
                    break
            um = textos[0]
            tudo = [l["cam"] for l in lista()]
            por_clique = [tudo[marcos[i]:marcos[i + 1]] for i in range(len(marcos) - 1)]
            print("  1o CLIQUE:", json.dumps(um, ensure_ascii=False), "· pedidos que sairam:", marcos[1],
                  "· banco:", no_banco())
            print("    timeline 1o:", [(l["cam"][-2:], l["t"]) for l in lista()][:marcos[1]])
            print("    cliques:", [len(c) for c in por_clique], "· ultimo texto:",
                  json.dumps(textos[-1], ensure_ascii=False))
            ok(f"A. o 1o clique pede {LIMITE} (e nao as {N_CAMERAS} de uma vez)",
               len(por_clique[0]) == LIMITE, str(len(por_clique[0])))
            ok("B. e o botao DIZ que ficaram de fora (nada de corte silencioso)",
               "ficaram de fora" in um and f"limite de {LIMITE}" in um, um)
            ok(f"C. NENHUM clique passa do teto de {LIMITE}",
               all(len(c) <= LIMITE for c in por_clique), str([len(c) for c in por_clique]))
            cobertas = set(tudo)
            ok(f"D. os cliques cobrem as {N_CAMERAS} cameras da frota (nenhuma fica faminta)",
               len(cobertas) == N_CAMERAS, f"{len(cobertas)}/{N_CAMERAS}")
            ok("D. e no fim o botao nao diz mais que 'ficou de fora'",
               "ficaram de fora" not in textos[-1], textos[-1])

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
    print(f"{ok_n} checagens ok — o 'Ligar todas' tem teto de {LIMITE} por clique, avisa o que ficou de "
          f"fora, e repetir o clique cobre a frota inteira sem passar do teto.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
