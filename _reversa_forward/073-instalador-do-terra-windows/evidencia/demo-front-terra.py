#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sobe um par de servidores de VERDADE (terra local + lado terra) com dados de exemplo, para olhar o
front do terra no navegador. Uso de bancada — nada disto entra no pacote.

  [B] 127.0.0.1:8799  o lado terra (a VPS, em campo): embarcacao, licenca, bordo que reporta, cameras
  [A] 127.0.0.1:8798  o servidor LOCAL do terra (o front fica aqui) e encaminha o resto para B

O front: http://127.0.0.1:8798/terra
Para ver o estado ERRADO (bordo sem sinal), rode com  --sem-sinal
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
import time
import urllib.request

RAIZ = pathlib.Path(r"C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video")
LONGE = pathlib.Path(os.environ["LOCALAPPDATA"]) / "hermes" / "cache" / "scratch" / "demo-terra"
LONGE.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(RAIZ / "ground"))
BANCO_B = str(LONGE / "lado-terra.db")
BANCO_A = str(LONGE / "terra-local.db")
LIC_A = str(LONGE / "licenca.json")
PORTA_A, PORTA_B = 8798, 8799
CHAVE = "ABCD-EFGH-IJKL-MNOP"
SEM_SINAL = "--sem-sinal" in sys.argv
AGORA = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
ULTIMO = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(time.time() - (12 * 60 if SEM_SINAL else 18)))
RETRATO = {
    "cpu_pct": 41.0, "memoria_pct": 62.0, "uptime_s": 18400,
    "discos": [{"nome": "hd do radar", "caminho": "D:\\", "total_gb": 512.0, "livre_gb": 128.0,
                "usado_pct": 75.0, "pasta": "D:\\lecsor\\hd", "blocos": 33,
                "mais_antigo": "2026-12-20T09:10:00+00:00", "gravando": True}],
    "ffmpeg": {"presente": True, "versao": "ffmpeg version 7.1"},
    "agente": {"vivo": True}, "rede": {"enviado_mbps": 8.4},
}
for p in (BANCO_B, BANCO_A, LIC_A):
    try:
        os.remove(p)
    except OSError:
        pass

# --- [B] sobe primeiro (o banco nasce no boot), depois semeia
envb = dict(os.environ, LECSOR_BANCO=BANCO_B, LECSOR_PAPEL="terra", LECSOR_BIND="0.0.0.0",
            LECSOR_PORTA_API=str(PORTA_B), PYTHONUNBUFFERED="1")
pb = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA_B)], cwd=str(RAIZ),
                      env=envb, stdout=open(LONGE / "b.log", "wb"), stderr=subprocess.STDOUT)
base_b = f"http://127.0.0.1:{PORTA_B}"
def banco_pronto(caminho: str) -> bool:
    try:
        cc = sqlite3.connect(caminho)
        try:
            cc.execute("SELECT count(*) FROM clientes").fetchone()
            return True
        finally:
            cc.close()
    except Exception:  # noqa: BLE001
        return False

for _ in range(120):
    if banco_pronto(BANCO_B):
        try:
            urllib.request.urlopen(base_b + "/api/saude", timeout=3)
            break
        except Exception:  # noqa: BLE001
            pass
    time.sleep(0.5)

c = sqlite3.connect(BANCO_B)
c.row_factory = sqlite3.Row
c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Armador Exemplo',1)")
c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) "
          "VALUES ('emb-a','emp','OSV Exemplo I','ativa')")
import terras  # noqa: E402
tid = terras.criar(c, "Terra do OSV Exemplo I", "fisico")["terra"]["id"]
c.execute("UPDATE embarcacoes SET terra_id=? WHERE id='emb-a'", (tid,))
import licenca as lic  # noqa: E402
chave = lic.normalizar(CHAVE)
c.execute("INSERT OR REPLACE INTO licencas (id,chave,embarcacao_id,status,chave_hash,chave_ultimos4,"
          "validade_tipo,maquinas_max) VALUES ('lic-emb-a',?,?,'ativa',?,?,'indeterminada',1)",
          (chave, "emb-a", hashlib.sha256(chave.encode()).hexdigest(), chave[-4:]))
for cid, rot in (("cam-01", "Câmera 1 · proa"), ("cam-02", "Câmera 2 · popa"), ("radar-hd", "Radar · banda X")):
    c.execute("INSERT OR REPLACE INTO cameras (id,rotulo,embarcacao_id,fluxo_id,ativo) "
              "VALUES (?,?,'emb-a',?,1)", (cid, rot, cid))
for cid in ("cam-01", "cam-02", "radar-hd"):
    c.execute("INSERT INTO estado_bordo (camera_id,embarcacao_id,estado,motivo,fluxo_id,desde,gravando,"
              "gravando_medido,versao_desejo,atualizado_em) VALUES (?,?,?,?,?,?,?,?,?,?)",
              (cid, "emb-a", "no_ar", "", cid, ULTIMO, 1, 1, "0.85.0", ULTIMO))
c.execute("INSERT INTO saude_bordo (embarcacao_id,recebido_em,maquina,versao_app,retrato) "
          "VALUES ('emb-a',?,'PC-DO-BORDO','0.85.0',?)", (ULTIMO, json.dumps(RETRATO, ensure_ascii=False)))
c.execute("INSERT INTO auditoria_acesso (usuario_id,email,acao,alvo,em,ip) VALUES "
          "(NULL,'','licenca_recusada_de_outra_embarcacao','embarcacao PSV-2 · chave ...7Q4Z',?, '10.9.9.40')",
          (time.strftime("%Y-%m-%d %H:%M:%S"),))
c.commit()
c.close()

# --- [A] o servidor LOCAL do terra (o front)
pathlib.Path(LIC_A).write_text(json.dumps({"chave": CHAVE, "terra_id": tid, "embarcacao_id": "emb-a",
                                           "endereco": f"http://10.9.9.9:{PORTA_A}"}), encoding="utf-8")
enva = dict(os.environ, LECSOR_BANCO=BANCO_A, LECSOR_LICENCA=LIC_A, LECSOR_PAPEL="terra",
            LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(PORTA_A), LECSOR_LADO_TERRA_API=base_b,
            LECSOR_ENDERECO_PUBLICO=f"http://10.9.9.9:{PORTA_A}", LECSOR_TERRA_ID=tid,
            PYTHONUNBUFFERED="1")
pa = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA_A)], cwd=str(RAIZ),
                      env=enva, stdout=open(LONGE / "a.log", "wb"), stderr=subprocess.STDOUT)
for _ in range(60):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORTA_A}/api/saude", timeout=3)
        break
    except Exception:
        time.sleep(0.5)

print(f"FRONT: http://127.0.0.1:{PORTA_A}/terra   ({'SEM SINAL do bordo' if SEM_SINAL else 'bordo reportando'})")
print("para derrubar: mata os PIDs", pa.pid, pb.pid)
