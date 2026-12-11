#!/usr/bin/env python3
"""AVISOS QUE FALAM (E NÃO PISCAM) — a prova da rodada 057 (dono, 11/12/2026).

O pedido (verbatim): "por que está crítico?" (a grade de câmeras do nível 3) e "aqui também... qual o
alerta?" (o cartão de causa "EQUIPAMENTO · 1 alerta"). A regra do smoke: SEM MEDIDA NÃO É "OK".

O que se mede aqui, por HTTP:

  1) A GRADE DE CÂMERAS usa o ESTADO DO BORDO (não só o `no_ar` do mediamtx): o `cameras[]` do nível 3
     leva `estado`/`ativo`, e a TELA traz a régua `tomDaCamera` — só `erro`/`sem_entrada` são Crítico;
     `parado` e desativada são neutros; o bordo que não responde é "Atenção";
  2) O CARTÃO DE CAUSA DIZ QUAL: a tela tem `SINAL_NOME`/`nomeDoSinal` e monta "N alerta · CPU 79%";
  3) A JANELA: um retrato em alerta há poucos minutos continua alerta mesmo com o mais novo em 'ok' (o
     painel não pisca) — e o KPI numérico continua sendo o do retrato MAIS NOVO;
  4) o `unidade` sobe no alerta (o cartão escreve "CPU 79%", não "CPU 79").

    python tests/test-avisos-que-falam-057.py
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
SENHA = "senha-dos-avisos-que-falam"
EMP, A1 = "emp-aviso", "emb-aviso-1"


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
                       "maquina": "PC-AVISO", "versao_app": "0.66.0"})


def semear(banco: pathlib.Path) -> None:
    con = sqlite3.connect(str(banco))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,?)", (EMP, "Empresa do Aviso"))
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                "VALUES (?,?,?,?,'em operacao')", (A1, EMP, "Bordo do Aviso", ""))
    # quatro câmeras, uma por estado que o dono viu na tela
    for cid, rot, ativo in (("cam-parada", "Parada", 1), ("cam-erro", "Erro", 1),
                            ("cam-sem-entrada", "SemEntrada", 1), ("cam-desativada", "Desativada", 0)):
        con.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,ativo,tipo) "
                    "VALUES (?,?,?,?,?,'camera')", (cid, A1, rot, cid, ativo))
    # o ESTADO que o próprio bordo conta (estado_bordo) — a desativada não tem (não transmite)
    for cid, est, mot in (("cam-parada", "parado", "parada (ninguem assistindo)"),
                          ("cam-erro", "erro", "falha no encode"),
                          ("cam-sem-entrada", "sem_entrada", "sem sinal de video")):
        con.execute("""INSERT OR REPLACE INTO estado_bordo
                       (camera_id,embarcacao_id,estado,motivo,fluxo_id,desde,gravando,gravando_medido,atualizado_em)
                       VALUES (?,?,?,?,?,?,0,0,?)""", (cid, A1, est, mot, "", "", "2026-12-11T12:00:00+00:00"))
    # A JANELA: o retrato MAIS NOVO é o CPU 20 (ok); 2 min antes o CPU bateu 80 (atenção). O alerta que já
    # apareceu tem de continuar de pé, mas o KPI numérico é o do retrato mais novo.
    agora = dt.datetime.now(dt.timezone.utc)
    for seg, cpu in ((20, 20.0), (120, 80.0), (180, 84.0)):
        quando = (agora - dt.timedelta(seconds=seg)).isoformat(timespec="seconds")
        con.execute("INSERT INTO saude_bordo (embarcacao_id,recebido_em,maquina,versao_app,estado,retrato)"
                    " VALUES (?,?,?,?,?,?)", (A1, quando, "PC-AVISO", "0.66.0", "", retrato(cpu)))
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
    print("== avisos que falam (e nao piscam): a grade de cameras e o cartao de causa ==")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-aviso-"))
    banco = tmp / "pipeline.db"
    api, base = subir(banco, tmp)
    try:
        criar_usuario(banco, "admin", "admin@lecsor.test", "admin")
        semear(banco)
        cookie = entrar(base, "admin@lecsor.test")

        s, b = pedir(base, f"/api/frota-resumo?embarcacao={A1}", cookie)
        checar("embarcacao: 200", s == 200, f"veio {s}")
        if s != 200 or not isinstance(b, dict):
            return resumo_final()

        # ---- 1) A GRADE DE CÂMERAS usa o ESTADO DO BORDO --------------------------------------
        cams = {c.get("id"): c for c in (b.get("cameras") or [])}
        checar("a camera leva o ESTADO do bordo (nao so' o no_ar)",
               all("estado" in c for c in cams.values()), json.dumps(list(cams))[:150])
        checar("parada: estado='parado' e ativa",
               cams.get("cam-parada", {}).get("estado") == "parado"
               and cams.get("cam-parada", {}).get("ativo") is True, json.dumps(cams.get("cam-parada", {}))[:150])
        checar("erro: estado='erro'", cams.get("cam-erro", {}).get("estado") == "erro",
               json.dumps(cams.get("cam-erro", {}))[:150])
        checar("sem_entrada: estado='sem_entrada'",
               cams.get("cam-sem-entrada", {}).get("estado") == "sem_entrada",
               json.dumps(cams.get("cam-sem-entrada", {}))[:150])
        checar("desativada: ativo=False", cams.get("cam-desativada", {}).get("ativo") is False,
               json.dumps(cams.get("cam-desativada", {}))[:150])

        # ---- 2) A JANELA: o alerta de 2 min atras continua de pe'; o KPI e' o do retrato novo -----
        alertas = b.get("alertas") or []
        cpu = [a for a in alertas if a.get("sinal") == "cpu_pct"]
        checar("a JANELA segura o alerta (o retrato novo e' ok, o alerta do CPU fica)",
               len(cpu) == 1, json.dumps(alertas)[:200])
        checar("o alerta do CPU e' o PIOR da janela (80, nao 20)",
               bool(cpu) and cpu[0].get("estado") == "atencao" and cpu[0].get("valor") == 80.0,
               json.dumps(cpu[:1])[:150])
        checar("o alerta leva a UNIDADE (o cartao escreve 'CPU 79%')",
               bool(cpu) and cpu[0].get("unidade") == "%", json.dumps(cpu[:1])[:150])
        item = (b.get("embarcacoes") or [{}])[0]
        checar("o KPI numerico continua o do retrato MAIS NOVO (20)",
               item.get("cpu_pct") == 20.0, str(item.get("cpu_pct")))
        checar("o estado da embarcacao acompanha a janela (atencao)",
               item.get("estado") == "atencao", str(item.get("estado")))

        # ---- 3) A TELA -------------------------------------------------------------------------
        s, js = pedir(base, "/admin/admin.js")
        j = str(js)
        checar("a tela tem a regua da camera (tomDaCamera)", "function tomDaCamera(" in j)
        checar("parada/desativada NAO viram Critico",
               "parada (ninguém assistindo)" in j and "'desativada'" in j)
        checar("so' erro/sem_entrada sao Critico",
               "erro no bordo" in j and "sem entrada de vídeo" in j)
        checar("o cartao de causa nomeia o sinal (SINAL_NOME/nomeDoSinal)",
               "SINAL_NOME" in j and "function nomeDoSinal(" in j)
        checar("o cartao de causa monta 'N alerta · <sinal>'",
               "doTipo.map(nomeDoSinal)" in j and " · ' + nomes" in j)

        s, css = pedir(base, "/fronts/dashboard.css")
        checar("o CSS tem o tom neutro da camera (.dash-item.neutro)", ".dash-item.neutro" in str(css))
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
    print("OK — a grade de cameras usa o estado do bordo, o cartao de causa diz QUAL e o alerta nao pisca.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
