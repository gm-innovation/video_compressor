#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""080b — o papel TERRA ativa com a chave, RECUSA a de outra identidade e anuncia o proprio endereco.

Prova de RUNTIME: servidor de verdade (`ground/api.py`, papel terra), banco temporario, HTTP real.
Cobre os criterios C3/C4/C5 e as regras RN-07/RN-08 da 073 (Bloco B):

  (a) maquina nova ainda nao ativada: a entrada e' a tela da chave;
  (b) chave INVALIDA -> recusa com erro escrito e NADA gravado (C3);
  (c) chave VALIDA -> ativa: guarda a identidade (terra_id), ANUNCIA o proprio endereco
      (ninguem digita IP) e o diretorio registra o anuncio (C4);
  (d) TROCAR por chave de OUTRA identidade -> 403 com erro claro e a chave atual INTACTA (C5);
  (e) RN-07: depois de ativado, o painel DESTA maquina abre SEM credencial (sessao local dispensada);
  (f) RN-08: de OUTRA maquina o login continua sendo exigido (pedido pelo IP da rede, nao loopback).

Rode:  python tests/test-080-o-terra-ativa-com-a-chave.py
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

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-080b-")
BANCO = os.path.join(LONGE, "t.db")
LIC = os.path.join(LONGE, "licenca.json")
PORTA = 8791
BASE = f"http://127.0.0.1:{PORTA}"

CHAVE_A = "ABCD-EFGH-IJKL-MNOP"          # da embarcacao A (o terra DESTA maquina)
CHAVE_B = "QRST-UVWX-YZ23-4567"          # da embarcacao B (de OUTRO terra)
CHAVE_X = "ZZZZ-ZZZZ-ZZZZ-ZZZZ"          # nao existe no diretorio

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def meu_ip() -> str:
    """O IP desta maquina na rede — o MESMO caminho que o app usa para se anunciar."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:  # noqa: BLE001
        return ""
    finally:
        s.close()


# D8/RN-20 (dono, 22/12/2026: "Terra anuncia somente endereco onde realmente atende"): o endereco desta
# maquina e' o que ela ATENDE — o mesmo `PORTA` em que o servidor sobe. Antes esta prova declarava a 8085
# fixa enquanto o servidor subia na `PORTA`: um endereco anunciado onde nada escuta (foi esse o defeito
# medido no PC do terra — "BORDO NUNCA VISTO").
ENDERECO = f"http://{meu_ip() or '10.9.9.9'}:{PORTA}"
FORA = f"http://{meu_ip()}:{PORTA}" if meu_ip() else ""


def semear() -> str:
    import terras  # noqa: PLC0415
    c = sqlite3.connect(BANCO)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Empresa',1)")
    c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) "
              "VALUES ('emb-a','emp','Barco A','ativa')")
    c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) "
              "VALUES ('emb-b','emp','Barco B','ativa')")
    dono = terras.criar(c, "Terra do Barco A", "fisico")["terra"]["id"]      # o terra DESTA maquina
    outro = terras.criar(c, "Terra do Barco B", "fisico")["terra"]["id"]
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id='emb-a'", (dono,))
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id='emb-b'", (outro,))
    for chave, emb in ((CHAVE_A, "emb-a"), (CHAVE_B, "emb-b")):
        c.execute("INSERT OR REPLACE INTO licencas (id,chave,embarcacao_id,status,chave_hash,"
                  "chave_ultimos4,validade_tipo) VALUES (?,?,?,'ativa',?,?, 'indeterminada')",
                  ("lic-" + emb, chave, emb, hashlib.sha256(chave.encode()).hexdigest(), chave[-4:]))
    c.commit()
    c.close()
    print(f"  ...  semeado: o terra desta maquina = {dono} / endereco medido = {ENDERECO}")
    return dono


def pedir(rota: str, corpo: dict | None = None, de_fora: bool = False) -> tuple[int, dict]:
    alvo = (FORA or BASE) if de_fora else BASE
    req = urllib.request.Request(
        alvo + rota, data=(json.dumps(corpo).encode() if corpo is not None else None),
        headers={"Content-Type": "application/json"}, method="POST" if corpo is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:  # noqa: BLE001
            return e.code, {}


env = dict(os.environ,
           LECSOR_BANCO=BANCO, LECSOR_LICENCA=LIC, LECSOR_PAPEL="terra",
           LECSOR_BIND="0.0.0.0", LECSOR_PORTA_API=str(PORTA),
           LECSOR_LADO_TERRA_API=BASE,                        # esta maquina E' o lado terra
           LECSOR_ENDERECO_PUBLICO=ENDERECO,                  # o que a maquina sabe de si mesma
           # D8/RN-21: a ativacao PROVISIONA o token de ingestao e o grava no `ambiente.json` desta
           # instalacao. Numa prova isso NAO pode ser o arquivo do repositorio — o token de bancada
           # ficaria la' e faria OUTRAS provas verem um token que nao e' delas (medido em 22/12/2026).
           LECSOR_AMBIENTE_ARQUIVO=os.path.join(LONGE, "ambiente.json"),
           LECSOR_TERRA_ID="", PYTHONUNBUFFERED="1")
print(f"\nsubindo o servidor (LECSOR_PAPEL=terra) em {BASE} ...")
proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA)],
                        cwd=str(RAIZ), env=env,
                        stdout=open(os.path.join(LONGE, "servidor.log"), "wb"),
                        stderr=subprocess.STDOUT)
try:
    pronto = False
    for _ in range(40):
        try:
            if pedir("/api/saude")[0] == 200:
                pronto = True
                break
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.5)
    ok(pronto, "o servidor do lado terra subiu")
    terra_esperado = semear()

    print("\n(a) antes de ativar: a entrada e' a TELA DA CHAVE")
    st, corpo = pedir("/api/licenca")
    ok(st == 200 and corpo.get("tem") is False,
       f"a maquina ainda nao esta' ativada ({corpo.get('texto','')})")

    print("\n(b) chave INVALIDA: recusa com erro escrito e NADA gravado (C3)")
    st, corpo = pedir("/api/licenca/ativar", {"chave": CHAVE_X})
    ok(st in (403, 404), f"chave inexistente recusada (HTTP {st}: {corpo.get('erro') or corpo.get('motivo')})")
    ok(not os.path.exists(LIC), "o `licenca.json` NAO nasceu com a chave invalida")

    print("\n(c) chave VALIDA: ativa, guarda a identidade e ANUNCIA o proprio endereco (C4)")
    st, corpo = pedir("/api/licenca/ativar", {"chave": CHAVE_A})
    ok(st == 200 and corpo.get("ok") is True, f"a chave valida ativou (HTTP {st})")
    dados = json.loads(pathlib.Path(LIC).read_text(encoding="utf-8")) if os.path.exists(LIC) else {}
    ok(dados.get("terra_id") == terra_esperado,
       f"a identidade do terra ficou guardada localmente ({dados.get('terra_id','')})")
    ok(dados.get("embarcacao_id") == "emb-a", "a licenca guardada e' a da embarcacao da chave")
    anun = corpo.get("anuncio") or {}
    ok(bool(anun.get("ok")), f"o terra anunciou o proprio endereco ({anun.get('endereco','')} / "
                             f"{anun.get('motivo','')})")
    ok(anun.get("endereco") == ENDERECO, "o endereco anunciado e' o desta maquina, nao digitado")
    c = sqlite3.connect(BANCO)
    linha = c.execute("SELECT endereco,estado FROM terras WHERE id=?", (terra_esperado,)).fetchone()
    c.close()
    ok(bool(linha) and linha[0] == ENDERECO and linha[1] == "anunciado",
       f"o diretorio registrou o anuncio ({linha})")

    print("\n(d) TROCAR por chave de OUTRA identidade: recusa e a chave atual fica INTACTA (C5)")
    antes = json.loads(pathlib.Path(LIC).read_text(encoding="utf-8"))
    st, corpo = pedir("/api/licenca/ativar", {"chave": CHAVE_B})
    ok(st == 403, f"chave de outra embarcacao recusada (HTTP {st})")
    depois = json.loads(pathlib.Path(LIC).read_text(encoding="utf-8"))
    ok(depois == antes and depois.get("terra_id") == terra_esperado and depois.get("embarcacao_id") == "emb-a",
       "a licenca atual ficou intacta (nada foi sobrescrito)")

    print("\n(d2) o mesmo pela rota de TROCA da tela da chave (`/api/licenca/trocar`)")
    st, corpo = pedir("/api/licenca/trocar", {"chave": CHAVE_B})
    ok(st == 403, f"troca por chave de outra identidade recusada (HTTP {st})")
    depois2 = json.loads(pathlib.Path(LIC).read_text(encoding="utf-8"))
    ok(depois2 == antes, "a licenca seguia intacta depois da tentativa de troca")
    st, corpo = pedir("/api/licenca/trocar", {"chave": CHAVE_X})
    ok(st in (403, 404), f"troca por chave inexistente recusada (HTTP {st})")
    ok(json.loads(pathlib.Path(LIC).read_text(encoding="utf-8")) == antes,
       "e a licenca seguia intacta tambem com a chave inexistente")

    print("\n(e) RN-07: o painel desta maquina abre SEM credencial (sessao local dispensada)")
    st, eu = pedir("/api/eu")
    ok(st == 200 and eu.get("autenticado") is True and eu.get("local") is True,
       f"pedido do proprio app (loopback) entra como sessao local ({eu.get('email','')})")
    st, _ = pedir("/api/embarcacoes")
    ok(st == 200, f"o painel desta maquina le os dados sem login (HTTP {st})")

    print("\n(f) RN-08: de OUTRA maquina o login continua sendo exigido")
    if not FORA:
        ok(False, "nao medi o IP desta maquina na rede — nao consegui provar o acesso remoto")
    else:
        st, eu = pedir("/api/eu", de_fora=True)
        ok(st == 200 and eu.get("autenticado") is not True and eu.get("local") is not True,
           f"pedido vindo da rede NAO ganha sessao local ({eu})")
        st, corpo = pedir("/api/embarcacoes", de_fora=True)
        ok(st == 401, f"o painel remoto exige login (HTTP {st})")
    fonte = (RAIZ / "ground" / "api.py").read_text(encoding="utf-8")
    trecho = fonte[fonte.find("def _sessao("): fonte.find("def _cors(")]
    ok("self._local()" in trecho and "sou_o_lado_terra()" in trecho,
       "a dispensa so' vale para pedido de LOOPBACK (esta' presa em `_sessao`)")
finally:
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except Exception:  # noqa: BLE001
        proc.kill()

print("\nRESULTADO:", "tudo passou" if not falhas else f"{len(falhas)} falha(s):")
for f in falhas:
    print("  -", f)
print("(log do servidor:", os.path.join(LONGE, "servidor.log"), ")")
sys.exit(1 if falhas else 0)
