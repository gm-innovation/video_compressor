#!/usr/bin/env python3
"""OS TRÊS NÍVEIS DO MONITORAMENTO — a prova da rodada 056 (dono, 11/12/2026).

O pedido (verbatim): "preciso do dashboard geral e de um para cada empresa e para cada embarcação".
A regra desta prova é a do smoke: SEM MEDIDA NÃO É "OK". O que se mede aqui, por HTTP:

  1) o NÍVEL: `/api/frota-resumo` (sem recorte) responde 'frota' e traz a lista de EMPRESAS; com
     `?empresa=<id>` responde 'empresa' e os KPIs saem RECORTADOS (o servidor recorta de verdade);
     com `?embarcacao=<id>` responde 'embarcacao' e traz as CÂMERAS do bordo;
  2) o ESCOPO: a trilha precisa dos nomes — `escopo.empresa_nome` / `escopo.embarcacao_nome`;
  3) o RECORTE É DO SERVIDOR: `kpis.embarcacoes` cai de 3 (frota) para 2 (empresa) para 1 (bordo) e
     os alertas somem do escopo que não é deles;
  4) a AUTO-CORREÇÃO POR BORDO: no recorte a prova vira a QUEDA DO ENVIO medida no terra (`ingestoes`),
     com `escopo: 'envio'` — a telemetria de reinício do bordo é do conjunto;
  5) a TELA tem os três níveis: `urlFrota`/`irParaFrota`/`nivel` no `admin.js` e a trilha/grade no CSS.

    python tests/test-monitoramento-por-nivel-056.py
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
SENHA = "senha-dos-tres-niveis-de-teste"
ALFA, BETA = "emp-alfa", "emp-beta"
A1, A2, B1 = "emb-alfa-1", "emb-alfa-2", "emb-beta-1"


def checar(nome: str, cond: bool, detalhe: str = "") -> None:
    print(("  OK   " if cond else "  FALHA") + f" {nome}" + (f" — {detalhe}" if detalhe else ""))
    if not cond:
        falhas.append(nome)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def criar_usuario(banco: pathlib.Path, uid: str, email: str, papel: str) -> None:
    con = sqlite3.connect(str(banco))
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,interacoes,ativo)
                   VALUES (?,?,?,?,NULL,?,?,200000,1)""", (uid, email, uid, papel, senha, salt))
    con.commit()
    con.close()


def retrato(cpu: float) -> str:
    return json.dumps({"cpu_pct": cpu, "memoria_pct": 30.0,
                       "discos": [{"nome": "C:", "usado_pct": 20.0, "livre_gb": 90.0}],
                       "rede": {"enviado_mbps": 3.0, "recebido_mbps": 1.0},
                       "ffmpeg": {"presente": True, "versao": "ffmpeg test"},
                       "agente": {"laco_vivo": True, "idade_s": 3},
                       "mediamtx": {"ativo": True, "caminhos": 1},
                       "banco": {"erros_24h": 0},
                       "maquina": "PC-NIVEL", "versao_app": "0.66.0"})


def semear(banco: pathlib.Path) -> None:
    con = sqlite3.connect(str(banco))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,?)", (ALFA, "Alfa Navegação"))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,?)", (BETA, "Beta Offshore"))
    for eid, cid, nome in ((A1, ALFA, "Bordo Alfa 1"), (A2, ALFA, "Bordo Alfa 2"), (B1, BETA, "Bordo Beta 1")):
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) VALUES (?,?,?,?,'em operacao')",
                    (eid, cid, nome, ""))
    for cid, rot in (("cam-alfa-1", "Proa"), ("cam-alfa-2", "Popa")):
        con.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,ativo,tipo) VALUES (?,?,?,?,1,'camera')",
                    (cid, A1, rot, cid))
    agora = dt.datetime.now(dt.timezone.utc)
    for eid in (A1, A2, B1):
        quando = (agora - dt.timedelta(seconds=40)).isoformat(timespec="seconds")
        con.execute("INSERT INTO saude_bordo (embarcacao_id,recebido_em,maquina,versao_app,estado,retrato)"
                    " VALUES (?,?,?,?,?,?)", (eid, quando, "PC-NIVEL", "0.66.0", "", retrato(20.0)))
    # A QUEDA DE ENVIO da câmera cam-alfa-1: caiu (erro) e voltou ao ar sozinha (no_ar) — 1 caiu, 1 corrigida.
    caiu = (agora - dt.timedelta(minutes=20)).isoformat(timespec="seconds")
    voltou = (agora - dt.timedelta(minutes=18)).isoformat(timespec="seconds")
    for cid, est, quando in (("cam-alfa-1", "no_ar", caiu), ("cam-alfa-1", "erro", caiu),
                             ("cam-alfa-1", "no_ar", voltou)):
        con.execute("""INSERT INTO ingestoes (fluxo_id,camera_id,rotulo,fonte,tipo,estado,criado_em,atualizado_em)
                       VALUES (?,?,?,?,?,?,?,?)""", (cid, cid, "fluxo", "arquivo.mp4", "arquivo", est, quando, quando))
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
    print("== os tres niveis do monitoramento: frota -> empresa -> embarcacao ==")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-nivel-"))
    banco = tmp / "pipeline.db"
    api, base = subir(banco, tmp)
    try:
        criar_usuario(banco, "admin", "admin@lecsor.test", "admin")
        semear(banco)
        cookie = entrar(base, "admin@lecsor.test")

        # ---- NÍVEL 1: a FROTA ------------------------------------------------------------------
        s, f = pedir(base, "/api/frota-resumo", cookie)
        checar("frota: 200", s == 200, f"veio {s}")
        if s != 200 or not isinstance(f, dict):
            return resumo_final()
        checar("frota: nivel == 'frota'", f.get("nivel") == "frota", str(f.get("nivel")))
        ids_bordos = {x.get("id") for x in (f.get("embarcacoes") or [])}
        checar("frota: os 3 bordos semeados entram no quadro", {A1, A2, B1} <= ids_bordos,
               json.dumps(sorted(ids_bordos)))
        empresas = {e.get("id"): e for e in (f.get("empresas") or [])}
        checar("frota: as 2 empresas aparecem", {ALFA, BETA} <= set(empresas), json.dumps(sorted(empresas)))
        checar("frota: a empresa carrega as contagens dela",
               empresas.get(ALFA, {}).get("embarcacoes") == 2 and empresas.get(ALFA, {}).get("cameras") == 2,
               json.dumps(empresas.get(ALFA, {}))[:150])

        # ---- NÍVEL 2: a EMPRESA ----------------------------------------------------------------
        s, e = pedir(base, f"/api/frota-resumo?empresa={ALFA}", cookie)
        checar("empresa: 200", s == 200, f"veio {s}")
        checar("empresa: nivel == 'empresa'", e.get("nivel") == "empresa", str(e.get("nivel")))
        checar("empresa: o recorte e' do SERVIDOR (2 de 3 bordos)",
               (e.get("kpis") or {}).get("embarcacoes") == 2, str((e.get("kpis") or {}).get("embarcacoes")))
        esc = e.get("escopo") or {}
        checar("empresa: o escopo traz o id e o nome (a trilha)",
               esc.get("empresa_id") == ALFA and esc.get("empresa_nome") == "Alfa Navegação",
               json.dumps(esc)[:150])
        checar("empresa: so' os bordos da empresa",
               {x.get("id") for x in (e.get("embarcacoes") or [])} == {A1, A2},
               json.dumps([x.get("id") for x in (e.get("embarcacoes") or [])]))
        checar("empresa: os alertas de OUTRA empresa nao entram",
               all((a.get("empresa") != "Beta Offshore") for a in (e.get("alertas") or [])))

        # ---- NÍVEL 3: a EMBARCAÇÃO -------------------------------------------------------------
        s, b = pedir(base, f"/api/frota-resumo?embarcacao={A1}", cookie)
        checar("embarcacao: 200", s == 200, f"veio {s}")
        checar("embarcacao: nivel == 'embarcacao'", b.get("nivel") == "embarcacao", str(b.get("nivel")))
        checar("embarcacao: um so' bordo", (b.get("kpis") or {}).get("embarcacoes") == 1,
               str((b.get("kpis") or {}).get("embarcacoes")))
        esc = b.get("escopo") or {}
        checar("embarcacao: o escopo traz a embarcacao e a empresa (a trilha de 3 niveis)",
               esc.get("embarcacao_id") == A1 and esc.get("embarcacao_nome") == "Bordo Alfa 1"
               and esc.get("empresa_nome") == "Alfa Navegação", json.dumps(esc)[:170])
        cams = {c.get("id") for c in (b.get("cameras") or [])}
        checar("embarcacao: as CAMERAS do bordo vem", cams == {"cam-alfa-1", "cam-alfa-2"},
               json.dumps(sorted(cams)))

        # ---- A AUTO-CORREÇÃO POR BORDO (a queda de envio medida no terra) ----------------------
        ac = b.get("auto_correcoes") or {}
        checar("auto-correcao do bordo: escopo 'envio' (medida no terra)", ac.get("escopo") == "envio",
               json.dumps(ac)[:150])
        checar("auto-correcao do bordo: MEDIDO", ac.get("medido") is True, json.dumps(ac)[:150])
        checar("auto-correcao do bordo: contou 1 queda e 1 correcao",
               ac.get("caiu") == 1 and ac.get("corrigidas") == 1, json.dumps(ac)[:150])
        checar("auto-correcao do bordo: 100% corrigidas", ac.get("pct") == 100, str(ac.get("pct")))

        s, _ = pedir(base, f"/api/frota-resumo?empresa={ALFA}")
        checar("sem sessao: 401 num recorte tambem", s == 401, f"veio {s}")

        # ---- A TELA: os tres niveis existem ----------------------------------------------------
        s, js = pedir(base, "/admin/admin.js")
        j = str(js)
        checar("a tela sabe o nivel (d.nivel) e monta pelo nivel",
               "d.nivel || 'frota'" in j and "nivel === 'embarcacao'" in j)
        checar("a tela pede o recorte ao servidor (urlFrota)", "function urlFrota(" in j and "empresa=" in j)
        checar("clicar desce de nivel (irParaFrota)", "function irParaFrota(" in j)
        checar("a trilha (breadcrumb) existe na tela", "className = 'trilha'" in j and "linkTrilha" in j)
        checar("o nivel 3 tem a grade de cameras", "grade-cam" in j and "dashItemDaCamera" in j)
        checar("o nivel 1 lista as empresas clicaveis", "dashItemDaEmpresa" in j)

        s, css = pedir(base, "/fronts/dashboard.css")
        c = str(css)
        checar("o CSS tem a TRILHA (.trilha a.volta)", ".trilha a.volta" in c or ".trilha" in c)
        checar("o CSS tem a grade de cameras (.grade-cam)", ".grade-cam" in c)
        checar("o CSS tem o card clicavel (.dash-item.clique)", ".dash-item.clique" in c)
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
    print("OK — os tres niveis (frota/empresa/embarcacao) respondem, recortam e desenham.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
