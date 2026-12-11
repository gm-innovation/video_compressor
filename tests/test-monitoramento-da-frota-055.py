#!/usr/bin/env python3
"""O MONITORAMENTO (FROTA) E A PORTA DE ENTRADA — a prova da rodada 055 (dono, 11/12/2026).

O dono pediu (verbatim): '\"Monitoramento (frota)\" deve vir antes de \"Empresas e configuracao\", o
monitoramento deve ser a tela inicial do app admin ... todos os alertas em tempo real ... o que e'
problema do sistema, o que e' problema de equipamento, o que e' problema de internet (cliente) ...
quantas vezes a tela ficou preta e o nosso sistema conseguiu corrigir' e, ainda: 'preciso poder colapsar
o side bar e deixar o dashboard em tela inteira' + 'o topo fica se movendo ... precisa alterar apenas o
que mudou na atualizacao'.

A regra desta prova e' a mesma do smoke: SEM MEDIDA NAO E' \"OK\". O que se mede aqui, por HTTP:

  1) a ORDEM: no menu do admin, `data-tela="frota"` vem ANTES de `data-tela="empresas"` e a frota e' o
     item que nasce ativo (`class=\"item on\"`) — e a TELA INICIAL (`A.tela` nasce 'frota');
  2) a CAUSA: cada alerta sai com 'sistema' / 'equipamento' / 'internet' (cpu -> equipamento, muda ->
     internet) — e' o que diz DE QUEM e' o problema batendo o olho;
  3) a AUTO-CORRECAO (a \"tela preta\"): `/api/frota-resumo` traz `auto_correcoes` MEDIDO da telemetria
     (`medicoes`); sem telemetria sai `medido: False` (a tela escreve \"nao medido\", nao inventa zero);
  4) o COLAPSAR o menu e a TELA CHEIA existem na tela (botoes) e no CSS;
  5) a ATUALIZACAO INCREMENTAL: o monitoramento muda SO' o bloco que mudou (nao passa pelo `desenhar()`).

    python tests/test-monitoramento-da-frota-055.py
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
SENHA = "senha-do-monitoramento-de-teste"
EMPRESA = "empresa-mon"
EMB = "emb-mon-bordo"
EMB_MUDA = "emb-mon-muda"


def checar(nome: str, cond: bool, detalhe: str = "") -> None:
    print(("  OK   " if cond else "  FALHA") + f" {nome}" + (f" — {detalhe}" if detalhe else ""))
    if not cond:
        falhas.append(nome)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def criar_usuario(banco: pathlib.Path, uid: str, email: str, papel: str, cliente_id=None) -> None:
    con = sqlite3.connect(str(banco))
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,interacoes,ativo)
                   VALUES (?,?,?,?,?,?,?,200000,1)""", (uid, email, uid, papel, cliente_id, senha, salt))
    con.commit()
    con.close()


def retrato(cpu: float, memoria: float) -> str:
    return json.dumps({"cpu_pct": cpu, "memoria_pct": memoria,
                       "discos": [{"nome": "C:", "usado_pct": 20.0, "livre_gb": 90.0}],
                       "rede": {"enviado_mbps": 3.0, "recebido_mbps": 1.0},
                       "ffmpeg": {"presente": True, "versao": "ffmpeg test"},
                       "agente": {"laco_vivo": True, "idade_s": 3},
                       "mediamtx": {"ativo": True, "caminhos": 1},
                       "banco": {"erros_24h": 0},
                       "maquina": "PC-MON", "versao_app": "0.66.0"})


def semear(banco: pathlib.Path) -> None:
    con = sqlite3.connect(str(banco))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,?)", (EMPRESA, "Empresa Mon"))
    for eid, nome in ((EMB, "Bordo Que Reporta"), (EMB_MUDA, "Bordo Mudo")):
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) VALUES (?,?,?,?,'em operacao')",
                    (eid, EMPRESA, nome, ""))
    agora = dt.datetime.now(dt.timezone.utc)
    # o bordo do cpu 93: reportou AGORA -> 'problema' e a UNICA causa e' o cpu (equipamento)
    quando = (agora - dt.timedelta(seconds=40)).isoformat(timespec="seconds")
    con.execute("INSERT INTO saude_bordo (embarcacao_id,recebido_em,maquina,versao_app,estado,retrato)"
                " VALUES (?,?,?,?,?,?)", (EMB, quando, "PC-MON", "0.66.0", "", retrato(93.0, 71.0)))
    # o bordo SUMIDO: reportou ha 30 min (limiar do 'mudo' = 600 s) -> 'mudo_s', causa 'internet'
    quando = (agora - dt.timedelta(minutes=30)).isoformat(timespec="seconds")
    con.execute("INSERT INTO saude_bordo (embarcacao_id,recebido_em,maquina,versao_app,estado,retrato)"
                " VALUES (?,?,?,?,?,?)", (EMB_MUDA, quando, "PC-MON", "0.66.0", "", retrato(15.0, 30.0)))
    # A TELEMETRIA DA AUTO-CORRECAO: o encode caiu 3x e o sistema reiniciou as 3 (a "tela preta" do dono).
    for i in range(3):
        quando = (agora - dt.timedelta(minutes=10 * (i + 1))).isoformat(timespec="seconds")
        con.execute("INSERT INTO medicoes (valor,fonte,data,hardware_versao,comando) VALUES (?,?,?,?,?)",
                    (f"cam-0{i + 1}: reinicio #{i + 1} apos queda do encode", "bordo", quando, "teste", ""))
    con.commit()
    con.close()


def subir(banco: pathlib.Path, tmp: pathlib.Path):
    env = dict(os.environ)
    env["LECSOR_BANCO"] = str(banco)
    env["LECSOR_SENHA_DEMO"] = "senha-de-bancada-nao-usada"
    env["LECSOR_EMBARCACAO"] = "bancada"
    env["PYTHONIOENCODING"] = "utf-8"
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_DESTINO_SRT", "LECSOR_TOKEN_INGESTAO"):
        env.pop(k, None)
    porta = porta_livre()
    log = (tmp / "api.log").open("wb")
    api = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                           cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{porta}"
    for _ in range(80):
        try:
            with urllib.request.urlopen(base + "/api/saude", timeout=3):
                return api, base
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    api.kill()
    raise RuntimeError("a API nao subiu; log em %s" % (tmp / "api.log"))


def entrar(base: str, email: str) -> str:
    req = urllib.request.Request(base + "/api/entrar", method="POST",
                                 data=json.dumps({"email": email, "senha": SENHA}).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as r:
        return (r.headers.get("Set-Cookie") or "").split(";")[0]


def pedir(base: str, rota: str, cookie: str = ""):
    cab = {"Cookie": cookie} if cookie else {}
    rq = urllib.request.Request(base + rota, headers=cab)
    try:
        with urllib.request.urlopen(rq, timeout=8) as r:
            corpo = r.read().decode("utf-8", "replace")
            try:
                return r.status, json.loads(corpo or "{}")
            except json.JSONDecodeError:
                return r.status, corpo
    except urllib.error.HTTPError as e:
        corpo = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(corpo or "{}")
        except json.JSONDecodeError:
            return e.code, corpo


def principal() -> int:
    print("== o monitoramento da frota e' a porta de entrada e a medida vem do bordo ==")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-mon-"))
    banco = tmp / "pipeline.db"
    api, base = subir(banco, tmp)
    try:
        criar_usuario(banco, "admin", "admin@lecsor.test", "admin")
        semear(banco)
        cookie = entrar(base, "admin@lecsor.test")
        s, d = pedir(base, "/api/frota-resumo", cookie)
        checar("com sessao de admin: 200", s == 200, f"veio {s}")
        if s != 200 or not isinstance(d, dict):
            return resumo_final()

        # ---- a CAUSA de cada alerta (sistema / equipamento / internet) --------------------------
        alertas = d.get("alertas") or []
        causas = {a.get("causa") for a in alertas}
        checar("cada alerta traz a CAUSA", bool(alertas) and all(a.get("causa") for a in alertas),
               json.dumps([(a.get("sinal"), a.get("causa")) for a in alertas])[:160])
        checar("a causa e' sempre sistema/equipamento/internet",
               causas <= {"sistema", "equipamento", "internet"}, json.dumps(sorted(causas)))
        por_id = {e["id"]: e for e in (d.get("embarcacoes") or [])}
        cpu_do_doente = [a for a in alertas if a.get("embarcacao_id") == EMB and a.get("sinal") == "cpu_pct"]
        checar("cpu 93 -> alerta de causa 'equipamento'",
               bool(cpu_do_doente) and cpu_do_doente[0].get("causa") == "equipamento",
               json.dumps(cpu_do_doente[:1])[:140])
        a_muda = [a for a in alertas if a.get("embarcacao_id") == EMB_MUDA and a.get("sinal") == "mudo_s"]
        checar("o bordo mudo -> alerta de causa 'internet' (e' problema do cliente)",
               bool(a_muda) and a_muda[0].get("causa") == "internet", json.dumps(a_muda[:1])[:140])

        # ---- a AUTO-CORRECAO (a "tela preta" do dono) -------------------------------------------
        ac = d.get("auto_correcoes") or {}
        checar("a resposta traz `auto_correcoes`", "auto_correcoes" in d)
        checar("auto_correcoes: MEDIDO da telemetria (nao inventa)",
               ac.get("medido") is True, json.dumps(ac)[:160])
        checar("auto_correcoes: contou as 3 quedas", ac.get("caiu") == 3, str(ac.get("caiu")))
        checar("auto_correcoes: o sistema corrigiu as 3 (100%)", ac.get("corrigidas") == 3,
               str(ac.get("corrigidas")))
        checar("auto_correcoes: a porcentagem bate", ac.get("pct") == 100, str(ac.get("pct")))
        checar("auto_correcoes: o dado de HOJE saiu", ac.get("hoje") == 3, str(ac.get("hoje")))

        s, _ = pedir(base, "/api/frota-resumo")   # sem sessao
        checar("sem sessao: 401 (o painel ainda e' do admin)", s == 401, f"veio {s}")

        # ---- a ORDEM do menu e a TELA INICIAL (a tela do admin servida) -------------------------
        print("== a tela: ordem do menu, o ativo, o colapsar e a tela cheia ==")
        s, html = pedir(base, "/admin")
        h = str(html)
        checar("a tela do admin carrega", s == 200, f"veio {s}")
        pos_frota = h.find('data-tela="frota"')
        pos_empresas = h.find('data-tela="empresas"')
        checar("'Monitoramento (frota)' existe no menu", pos_frota >= 0)
        checar("'Empresas e configuracao' existe no menu", pos_empresas >= 0)
        checar("a frota vem ANTES de 'Empresas e configuracao'",
               0 <= pos_frota < pos_empresas, f"frota={pos_frota} empresas={pos_empresas}")
        trecho = h[max(0, pos_frota - 40):pos_frota + 30]
        checar("o item da frota nasce ATIVO (class=\"item on\")", 'class="item on"' in trecho, trecho.strip()[:90])
        checar("existe o botao de COLAPSAR o menu (id=\"btn-recolher\")", 'id="btn-recolher"' in h)
        checar("existe o botao de TELA CHEIA (id=\"btn-tela-cheia\")", 'id="btn-tela-cheia"' in h)

        s, js = pedir(base, "/admin/admin.js")
        j = str(js)
        checar("o admin.js carrega", s == 200, f"veio {s}")
        checar("a tela inicial nasce 'frota' (A.tela: 'frota')", "tela: 'frota'" in j)
        checar("ha a atualizacao INCREMENTAL do monitoramento (atualizarFrota)",
               "function atualizarFrota(" in j and "function aplicarFrota(" in j)
        checar("o monitoramento NAO passa pelo desenhar() (so atualiza o que mudou)",
               "A.tela === 'frota' && A.frota" in j, "o ramo em atualizar()/atualizarDoRelogio()")
        checar("ha o mapa de CAUSAS na tela", "const CAUSAS" in j and "'dash-causas'" in j)
        checar("ha o recolher/tela cheia no JS", "tela-cheia" in j and "lecsor.menu-recolhido" in j)
        checar("o auto-refresh de 5 s do monitoramento existe",
               "atualizarFrota().catch" in j or "atualizarFrota(" in j and "}, 5000)" in j)

        s, css = pedir(base, "/fronts/dashboard.css")
        c = str(css)
        checar("o dashboard.css carrega", s == 200, f"veio {s}")
        checar("o CSS tem a faixa de CAUSAS (.dash-causas/.dash-causa)",
               ".dash-causas" in c and ".dash-causa" in c)
        checar("o CSS tem a TELA CHEIA (body.tela-cheia)",
               "body.tela-cheia" in c and "body.tela-cheia .lateral" in c)
        checar("o CSS tem o topo ESTAVEL (altura minima no titulo)",
               ".dash-topo .titulo{min-height" in c)
    finally:
        api.kill()
        try:
            api.wait(timeout=5)
        except Exception:  # noqa: BLE001
            pass
    return resumo_final()


def resumo_final() -> int:
    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} verificacao(oes): " + "; ".join(falhas))
        return 1
    print("OK — o monitoramento e' a porta de entrada, com a causa de cada alerta e a auto-correcao medida.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
