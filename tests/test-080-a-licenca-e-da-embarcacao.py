#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""080c — a licença é da EMBARCAÇÃO, não por computador (073, defeito D3 medido pelo dono).

Defeito medido em 22/12/2026, verbatim do dono: *"Gerei a chave da licença e inseri no app bordo e no app terra,
em mais lugar nenhum. No bordo funcionou. No terra surgiu: 'esta licença já está no limite de computadores'."*
Regra do dono: *"a licença é da embarcação, não por computador. Bordo e terra são pontas do mesmo sistema e a
mesma chave pareia todos os equipamentos daquela embarcação com o mesmo terra."*

Casos (runtime, servidor de verdade, banco temporário, papel `terra`):
  (a) PC do bordo ativa com a chave            -> 2xx (registra a máquina);
  (b) SEGUNDO equipamento da MESMA embarcação   -> 2xx, SEM mensagem de limite  [C8];
  (c) o TERRA daquela embarcação com a MESMA chave -> 2xx, SEM mensagem de limite [C8];
  (d) chave de OUTRA embarcação                  -> recusada com erro escrito    [C9];
  (e) o registro `licenca_usos` guarda as máquinas (registro, não porteiro).

Rode:  python tests/test-080-a-licenca-e-da-embarcacao.py
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-080c-")
BANCO = os.path.join(LONGE, "t.db")
LIC = os.path.join(LONGE, "licenca.json")
PORTA = 8793
BASE = f"http://127.0.0.1:{PORTA}"

CHAVE_A = "ABCD-EFGH-IJKL-MNOP"     # embarcacao A (a DESTA maquina)
CHAVE_B = "QRST-UVWX-YZ23-4567"     # embarcacao B (de outro terra)
LIMITE = "limite de computadores"

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def semear() -> tuple[str, str]:
    import terras  # noqa: PLC0415
    c = sqlite3.connect(BANCO)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Empresa',1)")
    for eid, nome in (("emb-a", "Barco A"), ("emb-b", "Barco B")):
        c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) VALUES (?,?,?,'ativa')",
                  (eid, "emp", nome))
    ta = terras.criar(c, "Terra do Barco A", "fisico")["terra"]["id"]
    tb = terras.criar(c, "Terra do Barco B", "fisico")["terra"]["id"]
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id='emb-a'", (ta,))
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id='emb-b'", (tb,))
    for chave, emb in ((CHAVE_A, "emb-a"), (CHAVE_B, "emb-b")):
        c.execute("INSERT OR REPLACE INTO licencas (id,chave,embarcacao_id,status,chave_hash,"
                  "chave_ultimos4,validade_tipo,maquinas_max) VALUES (?,?,?,'ativa',?,?,'indeterminada',1)",
                  ("lic-" + emb, chave, emb, hashlib.sha256(chave.encode()).hexdigest(), chave[-4:]))
    c.commit()
    c.close()
    print(f"  ...  semeado: terra desta maquina = {ta} (Barco A) / outro terra = {tb} (Barco B)")
    return ta, tb


def pedir(rota: str, corpo: dict | None = None) -> tuple[int, dict]:
    req = urllib.request.Request(
        BASE + rota, data=(json.dumps(corpo).encode() if corpo is not None else None),
        headers={"Content-Type": "application/json"}, method="POST" if corpo is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:  # noqa: BLE001
            return e.code, {}


def texto(corpo: dict) -> str:
    return " ".join(str(corpo.get(k) or "") for k in ("erro", "motivo", "dica", "texto"))


env = dict(os.environ,
           LECSOR_BANCO=BANCO, LECSOR_LICENCA=LIC, LECSOR_PAPEL="terra",
           LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(PORTA),
           LECSOR_LADO_TERRA_API=BASE, LECSOR_ENDERECO_PUBLICO="http://10.9.9.9:8085",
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
    terra_a, terra_b = semear()

    print("\n(a) o PC do BORDO ativa com a chave")
    st, corpo = pedir("/api/licenca/ativar", {"chave": CHAVE_A, "maquina": "PC-BORDO"})
    ok(st in (200, 201) and corpo.get("ok") is True,
       f"o PC do bordo ativou com a chave (HTTP {st}) {texto(corpo)}")

    print("\n(b) SEGUNDO equipamento da MESMA embarcacao, com a MESMA chave (C8)")
    st, corpo = pedir("/api/licenca/ativar", {"chave": CHAVE_A, "maquina": "PC-SEGUNDO-EQUIPAMENTO"})
    ok(st in (200, 201) and corpo.get("ok") is True,
       f"o segundo equipamento da mesma embarcacao ativou (HTTP {st}) {texto(corpo)}")
    ok(LIMITE not in texto(corpo), f"nenhuma mensagem de limite ({texto(corpo) or 'sem mensagem'})")

    print("\n(c) O TERRA daquela embarcacao, com a MESMA chave (C8)")
    st, corpo = pedir("/api/licenca/ativar", {"chave": CHAVE_A, "maquina": "PC-TERRA"})
    ok(st in (200, 201) and corpo.get("ok") is True,
       f"o terra ativou com a mesma chave (HTTP {st}) {texto(corpo)}")
    ok(LIMITE not in texto(corpo), f"nenhuma mensagem de limite ({texto(corpo) or 'sem mensagem'})")
    dados = json.loads(pathlib.Path(LIC).read_text(encoding="utf-8")) if os.path.exists(LIC) else {}
    ok(dados.get("terra_id") == terra_a, f"o terra guardou a identidade da embarcacao ({dados.get('terra_id','')})")

    print("\n(d) chave de OUTRA embarcacao: continua recusada (C9)")
    st, corpo = pedir("/api/licenca/ativar", {"chave": CHAVE_B})
    ok(st == 403, f"chave de outra embarcacao recusada (HTTP {st})")
    depois = json.loads(pathlib.Path(LIC).read_text(encoding="utf-8"))
    ok(depois.get("terra_id") == terra_a, "a licenca desta maquina ficou intacta")

    print("\n(e) o registro guarda as maquinas (registro, nao porteiro)")
    c = sqlite3.connect(BANCO)
    maquinas = sorted({r[0] for r in c.execute(
        "SELECT maquina FROM licenca_usos WHERE licenca_id='lic-emb-a'").fetchall()})
    c.close()
    print("  ...  licenca_usos (emb-a):", maquinas)
    ok(len(maquinas) >= 3, f"as tres maquinas ficaram registradas ({maquinas})")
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
