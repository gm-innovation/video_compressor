#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""080e — o painel do TERRA abre sem login NA PROPRIA MAQUINA (073, defeito D5 medido pelo dono).

Verbatim do dono em 22/12/2026: *"No app terra abriu a área do admin com os erros: 'não consegui ler o dashboard:
("erro":"entre no sistema")' e 'não consegui ler a área do cliente: ("erro":"entre no sistema")'. Causa: a D1
aprovada (painel do terra = /admin na própria máquina com sessão local dispensada) ainda não está implementada na
versão instalada."*

Topologia da prova (dois servidores de VERDADE, como em campo):
  [A] o servidor LOCAL do PC do terra (porta 8796) -> encaminha o que nao e' captura para
  [B] o lado terra (porta 8797), que E' quem responde o dashboard e a area do cliente.

Casos:
  (a) `/api/frota-resumo` (dashboard) pelo servidor LOCAL  -> 200 sem login        [C11]
  (b) `/api/empresas`     (area do cliente) pelo LOCAL     -> 200 sem login        [C11]
  (c) as MESMAS rotas direto no lado terra (acesso remoto)  -> 401                 [C12]
  (d) a tela nunca mostra JSON cru de autenticacao                                  [C13]

Rode:  python tests/test-080-o-admin-do-terra-nao-pede-login.py
"""
from __future__ import annotations

import hashlib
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

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-080e-")
BANCO_B = os.path.join(LONGE, "lado-terra.db")     # o "VPS" (lado terra)
BANCO_A = os.path.join(LONGE, "terra-local.db")    # a maquina do terra
LIC_A = os.path.join(LONGE, "licenca.json")
PORTA_A, PORTA_B = 8796, 8797
BASE_A = f"http://127.0.0.1:{PORTA_A}"           # a maquina do terra fala por loopback
# O LADO TERRA e' alcancado pelo IP DE REDE da maquina (em campo, outro endereco): e' assim que o pedido
# deixa de ser loopback do ponto de vista dele — sem isso a prova nao distingue local de remoto.
def _ip_de_rede() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:  # noqa: BLE001
        return "127.0.0.1"
    finally:
        s.close()


IP_REDE = _ip_de_rede()
BASE_B = f"http://{IP_REDE}:{PORTA_B}"
CHAVE_A = "ABCD-EFGH-IJKL-MNOP"
LOGIN = "entre no sistema"

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def pedir(url: str) -> tuple[int, dict]:
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:  # noqa: BLE001
            return e.code, {}
    except Exception:  # noqa: BLE001
        return 0, {}


def semear(caminho: str) -> str:
    c = sqlite3.connect(caminho)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Empresa',1)")
    c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) VALUES ('emb-a','emp','Barco A','ativa')")
    import terras  # noqa: PLC0415
    ta = terras.criar(c, "Terra do Barco A", "fisico")["terra"]["id"]
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id='emb-a'", (ta,))
    # A chave que o produto gera e' CANONICA (sem I/O/L) — a prova usa a mesma forma nos dois lados.
    import licenca as licenca_modulo  # noqa: PLC0415
    global CHAVE_A
    CHAVE_A = licenca_modulo.normalizar(CHAVE_A)
    c.execute("INSERT OR REPLACE INTO licencas (id,chave,embarcacao_id,status,chave_hash,chave_ultimos4,"
              "validade_tipo,maquinas_max) VALUES ('lic-emb-a',?,?,'ativa',?,?,'indeterminada',1)",
              (CHAVE_A, "emb-a", hashlib.sha256(CHAVE_A.encode()).hexdigest(), CHAVE_A[-4:]))
    c.commit()
    c.close()
    return ta


print("subindo o LADO TERRA (o 'VPS') e o servidor LOCAL do terra ...")
env_b = dict(os.environ, LECSOR_BANCO=BANCO_B, LECSOR_PAPEL="terra", LECSOR_BIND="0.0.0.0",
             LECSOR_PORTA_API=str(PORTA_B), PYTHONUNBUFFERED="1")
pb = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA_B)], cwd=str(RAIZ),
                      env=env_b, stdout=open(os.path.join(LONGE, "lado-terra.log"), "wb"),
                      stderr=subprocess.STDOUT)
pa = None
try:
    pronto_b = False
    for _ in range(40):
        if pedir(BASE_B + "/api/saude")[0] == 200:
            pronto_b = True
            break
        time.sleep(0.5)
    ok(pronto_b, "o lado terra subiu")
    terra_a = semear(BANCO_B)
    print(f"  ...  semeado: licenca {CHAVE_A} da embarcacao emb-a (terra {terra_a})")

    pathlib.Path(LIC_A).write_text(json.dumps({
        "chave": CHAVE_A, "terra_id": terra_a, "embarcacao_id": "emb-a",
        "endereco": f"http://10.9.9.9:{PORTA_A}"}), encoding="utf-8")
    env_a = dict(os.environ, LECSOR_BANCO=BANCO_A, LECSOR_LICENCA=LIC_A, LECSOR_PAPEL="terra",
                 LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(PORTA_A),
                 LECSOR_LADO_TERRA_API=BASE_B, LECSOR_ENDERECO_PUBLICO=f"http://10.9.9.9:{PORTA_A}",
                 LECSOR_TERRA_ID=terra_a, PYTHONUNBUFFERED="1")
    pa = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA_A)], cwd=str(RAIZ),
                          env=env_a, stdout=open(os.path.join(LONGE, "terra-local.log"), "wb"),
                          stderr=subprocess.STDOUT)
    pronto_a = False
    for _ in range(40):
        if pedir(BASE_A + "/api/saude")[0] == 200:
            pronto_a = True
            break
        time.sleep(0.5)
    ok(pronto_a, "o servidor LOCAL do terra subiu")

    print("\n(a) o DASHBOARD pela ponte local (dono: sem login)")
    st, corpo = pedir(BASE_A + "/api/frota-resumo")
    ok(st == 200, f"o dashboard abriu pela ponte local (HTTP {st}) {corpo.get('erro', '')}")

    print("\n(b) a AREA DO CLIENTE pela ponte local (dono: sem login)")
    st, corpo = pedir(BASE_A + "/api/empresas")
    ok(st == 200, f"a area do cliente abriu pela ponte local (HTTP {st}) {corpo.get('erro', '')}")

    print(f"\n(c) acesso REMOTO (de outra maquina) CONTINUA exigindo login (C12) — lado terra em {BASE_B}")
    for rota in ("/api/frota-resumo", "/api/empresas"):
        st, corpo = pedir(BASE_B + rota)
        ok(st == 401 and LOGIN in str(corpo.get("erro", "")),
           f"{rota} direto no lado terra continua 401 ({st} {corpo.get('erro', '')})")

    print("\n(d) a tela nao mostra JSON cru de autenticacao (C13)")
    adm = (RAIZ / "admin" / "admin.js").read_text(encoding="utf-8")
    ok("JSON.stringify(r.corpo)" not in adm,
       "nenhuma tela imprime o corpo cru do erro de autenticacao (JSON.stringify(r.corpo))")
    ok(bool(re.search(r"entrar|entre novamente|sua s[eé]ss[ãa]o|fa[çc]a login", adm, re.I)),
       "a tela diz, em portugues, o que fazer quando falha a autenticacao")
finally:
    for p in (pa, pb):
        if p is not None:
            p.terminate()
            try:
                p.wait(timeout=10)
            except Exception:  # noqa: BLE001
                p.kill()

print("\nRESULTADO:", "tudo passou" if not falhas else f"{len(falhas)} falha(s):")
for f in falhas:
    print("  -", f)
print("(logs:", LONGE, ")")
sys.exit(1 if falhas else 0)
