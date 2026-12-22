#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T055b (073 D7) — mede, com dados, o payload REAL das rotas que o front do terra consome.

Regra do dono: nenhum campo inventado. Sobe a API de verdade (papel terra, licenca em ARQUIVO, como em
campo), semeia: cliente/embarcacao/terra/licenca, o ULTIMO RETRATO de saude do bordo (12 min atras, na
regua de `ground/saude_do_bordo.py`) e a ULTIMA DECLARACAO do bordo por camera (`estado_bordo`, com
`gravando`/`gravando_medido`/`atualizado_em`). Imprime e salva em `medicao-t055.json`.

Rode:  python tests/mede-t055b-payloads.py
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
LONGE = tempfile.mkdtemp(prefix="t055-")
BANCO = os.path.join(LONGE, "lado-terra.db")
LIC = os.path.join(LONGE, "licenca.json")
PORT = 8813
BASE = f"http://127.0.0.1:{PORT}"
CHAVE = "ABCD-EFGH-IJKL-MNOP"

RETRATO = {
    "cpu_pct": 42.5, "memoria_pct": 63.1, "uptime_s": 18400,
    "discos": [{"nome": "hd do radar", "caminho": "D:\\", "total_gb": 512.0, "livre_gb": 128.0,
                "usado_pct": 75.0, "pasta": "D:\\lecsor\\hd", "blocos": 33,
                "mais_antigo": "2026-12-20T09:10:00+00:00", "cota_gb": None, "origem_da_escolha": "padrao",
                "gravando": True}],
    "ffmpeg": {"presente": True, "versao": "ffmpeg version 7.1"},
    "agente": {"vivo": True, "desde": "2026-12-22T09:12:00+00:00"},
    "rede": {"enviado_mbps": 8.4, "recebido_mbps": 1.2, "taxa_mbps": 9.6},
}


def pedir(u: str, timeout: float = 10.0):
    try:
        with urllib.request.urlopen(u, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return 0, str(e)


def semear() -> str:
    c = sqlite3.connect(BANCO)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Armador Exemplo',1)")
    c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) "
              "VALUES ('emb-a','emp','OSV Exemplo I','ativa')")
    import terras  # noqa: PLC0415
    tid = terras.criar(c, "Terra do OSV Exemplo I", "fisico")["terra"]["id"]
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id='emb-a'", (tid,))
    import licenca as licenca_modulo  # noqa: PLC0415
    chave = licenca_modulo.normalizar(CHAVE)
    c.execute("INSERT OR REPLACE INTO licencas (id,chave,embarcacao_id,status,chave_hash,chave_ultimos4,"
              "validade_tipo,maquinas_max) VALUES ('lic-emb-a',?,?,'ativa',?,?,'indeterminada',1)",
              (chave, "emb-a", hashlib.sha256(chave.encode()).hexdigest(), chave[-4:]))
    for cid, rot in (("cam-01", "Camera 1 - proa"), ("cam-02", "Camera 2 - popa")):
        c.execute("INSERT OR REPLACE INTO cameras (id,rotulo,embarcacao_id,fluxo_id,ativo) "
                  "VALUES (?,?,'emb-a',?,1)", (cid, rot, cid))
    print("  colunas estado_bordo:", sorted({r[1] for r in c.execute("PRAGMA table_info(estado_bordo)")}))
    for cid in ("cam-01", "cam-02"):
        c.execute("INSERT INTO estado_bordo (camera_id,embarcacao_id,estado,motivo,fluxo_id,desde,gravando,"
                  "gravando_medido,versao_desejo,atualizado_em) VALUES (?,?,?,?,?,?,?,?,?,?)",
                  (cid, "emb-a", "no_ar", "", cid, "2026-12-22T14:00:00+00:00", 1, 1, "0.84.0",
                   "2026-12-22T14:26:00+00:00"))
    c.execute("INSERT OR REPLACE INTO saude_bordo (embarcacao_id,recebido_em,maquina,versao_app,retrato) "
              "VALUES ('emb-a','2026-12-22T14:26:00+00:00','PC-DO-BORDO','0.84.0',?)",
              (json.dumps(RETRATO, ensure_ascii=False),))
    c.commit()
    c.close()
    return tid


log = open(os.path.join(LONGE, "api.log"), "wb")
env = dict(os.environ, LECSOR_BANCO=BANCO, LECSOR_PAPEL="terra", LECSOR_BIND="127.0.0.1",
           LECSOR_PORTA_API=str(PORT), LECSOR_TERRA_ID="terra-1",
           LECSOR_ENDERECO_PUBLICO=f"http://10.9.9.9:{PORT}", PYTHONUNBUFFERED="1")
# O banco nasce no BOOT da API: semeia-se depois de ela subir.
ID_TERRA_PREVISTO = "terra-1"
pathlib.Path(LIC).write_text(json.dumps({"chave": CHAVE, "terra_id": ID_TERRA_PREVISTO,
                                         "embarcacao_id": "emb-a",
                                         "endereco": f"http://10.9.9.9:{PORT}"}), encoding="utf-8")
env["LECSOR_LICENCA"] = LIC
p = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORT)], cwd=str(RAIZ),
                     env=env, stdout=log, stderr=subprocess.STDOUT)
saida = {"gerado_em": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "rotas": {}}
try:
    for _ in range(60):
        if pedir(BASE + "/api/saude", timeout=3)[0] == 200:
            break
        time.sleep(0.5)
    tid = semear()
    saida["terra_id"] = tid
    pathlib.Path(LIC).write_text(json.dumps({"chave": CHAVE, "terra_id": tid, "embarcacao_id": "emb-a",
                                             "endereco": f"http://10.9.9.9:{PORT}"}), encoding="utf-8")
    for r in ["/api/licenca", "/api/saude", "/api/sistema", "/api/bordo/serie?pontos=3",
              "/api/frota-resumo?embarcacao=emb-a", "/api/saude-do-bordo?embarcacao_id=emb-a",
              "/api/cameras?embarcacao=emb-a", "/api/embarcacoes/radar?embarcacao_id=emb-a",
              "/api/terras", "/api/vinculos", "/api/atualizacoes", "/api/auditoria"]:
        st, txt = pedir(BASE + r)
        try:
            corpo = json.loads(txt)
        except Exception:  # noqa: BLE001
            corpo = {"__texto__": txt[:300]}
        saida["rotas"][r] = {"http": st, "corpo": corpo}
        print(f"\n===== {st} {r}")
        print(json.dumps(corpo, ensure_ascii=False, indent=1)[:2200])
finally:
    p.terminate()
    try:
        p.wait(timeout=10)
    except Exception:  # noqa: BLE001
        p.kill()
    log.close()

destino = RAIZ / "_reversa_forward" / "073-instalador-do-terra-windows" / "medicao-t055.json"
destino.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
print("\nMEDICAO salva em", destino, f"({destino.stat().st_size} B)")
