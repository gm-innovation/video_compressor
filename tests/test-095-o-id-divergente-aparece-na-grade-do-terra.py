"""074 F5 (prova) — a DIVERGENCIA DE ID aparece NOMEADA na grade do terra, sem sessao e sem timer.

O caso real (Muse + dono, 28/12/2026): a grade do terra pedia `cam-01`, `cam-02` e a webcam `0408` a uma
maquina que publica OUTROS ids (`...534d...37f` da Cam1, `...534d...253` da Cam2, `...345f...f69` do radar
HDMI). O bordo DECLARAVA a divergencia — `ground/agente_de_ordens.py` (`divergencia de ID — o terra pede
'cam-01', que NAO existe neste bordo`) — e **ninguem no terra consumia**: a declaracao morria no log.

Decisao do dono (28/12/2026): *"mostrar a linha NOMEADA como divergencia na grade do terra, sem sessao e
sem timer"*. Esta prova mede a cadeia inteira, maquina a maquina:

  (1) o agente DECLARA a divergencia pelo caminho do produto (mesma funcao que o laço chama quando a API
      local responde "camera_nao_encontrada");
  (2) a declaracao sai NOMEADA (camera, motivo, quando e quando reconfere);
  (3) declaracao VENCIDA nao vai para a tela (o agente ja' voltou a conferir — a linha seria mentira);
  (4) o bordo PUBLICA no retrato (`saude_do_bordo.retrato()["divergencias_de_id"]`);
  (5) o terra LEVA ao painel (`api._saude_resumida`) com o retrato gravado no banco;
  (6) a grade do terra (`admin/admin.js`) desenha a linha NOMEADA (`data-divergencia-id` com o id pedido) e
      a linha NAO tem sessao nem timer.

Tem de FALHAR antes do conserto (na base `HEAD` nada disso existe: nem `divergencias_de_id()`, nem o campo
no retrato, nem a linha na grade).
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sqlite3
import sys
import tempfile
import time

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
sys.path.insert(0, str(GROUND))

LONGE = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-f5-"))
CONFIG = LONGE / "config.json"
CONFIG.write_text(json.dumps({"disco": str(LONGE), "pasta": str(LONGE), "cota_gb": 50.0, "origem": "admin",
                              "cameras": ["radar"]}), encoding="utf-8")
os.environ["LECSOR_HD_DIR"] = str(LONGE)
os.environ["LECSOR_HD_CONFIG"] = str(CONFIG)
os.environ["LECSOR_GRAVACAO_CONTINUA"] = "0"
BANCO = LONGE / "terra.db"
os.environ["LECSOR_BANCO"] = str(BANCO)

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


import agente_de_ordens as ag  # noqa: E402

print("(1)+(2) o agente DECLARA a divergencia e ela sai NOMEADA")
CAM_PEDIDA = "cam-01"          # o id que o terra pedia e que nao existe no bordo (caso de 28/12)
try:
    ag._declarar_divergencia(CAM_PEDIDA, 3, "camera nao encontrada na API local do bordo")
except AttributeError as e:
    print(f"  ...  MEDIDO: o agente nao tem `_declarar_divergencia` ({e})")
try:
    divs = ag.divergencias_de_id()
except AttributeError as e:
    divs = []
    print(f"  ...  MEDIDO: o agente NAO expoe `divergencias_de_id` ({e})")
nomeadas = {d.get("camera"): d for d in divs}
print(f"  ...  declaradas agora: {json.dumps(divs, ensure_ascii=False)[:220]}")
ok(CAM_PEDIDA in nomeadas, f"a camera pedida ({CAM_PEDIDA}) aparece NOMEADA na declaracao")
ok(bool((nomeadas.get(CAM_PEDIDA) or {}).get("motivo")),
   f"a declaracao traz o MOTIVO ({(nomeadas.get(CAM_PEDIDA) or {}).get('motivo')!r})")
ok(float((nomeadas.get(CAM_PEDIDA) or {}).get("reconfere_em_s") or 0) > 0,
   "a declaracao diz quando o bordo reconfere (nao e' definitiva)")

print("\n(3) declaracao VENCIDA nao vai para a tela (o agente ja' voltou a conferir)")
try:
    _ttl = ag.TTL_DIVERGENCIA_S
    ag.TTL_DIVERGENCIA_S = 0.01
    time.sleep(0.05)
    vencidas = ag.divergencias_de_id()
    ag.TTL_DIVERGENCIA_S = _ttl
    print(f"  ...  com o TTL vencido, a lista veio com {len(vencidas)} item(ns)")
    ok(vencidas == [], "declaracao vencida sai da lista (nao fica mentira na tela)")
except AttributeError as e:
    falhas.append(f"nao consegui medir o vencimento da declaracao ({e})")
# redeclara para as proximas medidas
ag._declarar_divergencia(CAM_PEDIDA, 4, "camera nao encontrada na API local do bordo")

print("\n(4) o BORDO publica a divergencia no retrato (e' o caminho para o terra)")
import saude_do_bordo as sb  # noqa: E402
try:
    r = sb.retrato()
    pub = r.get("divergencias_de_id")
except Exception as e:  # noqa: BLE001
    r, pub = {}, None
    print(f"  ...  MEDIDO: o retrato nao leva as divergencias ({type(e).__name__}: {e})")
print(f"  ...  retrato.divergencias_de_id = {json.dumps(pub, ensure_ascii=False)[:200]}")
ok(isinstance(pub, list) and any(d.get("camera") == CAM_PEDIDA for d in (pub or [])),
   "o retrato do bordo leva a divergencia (nome + motivo)")

print("\n(5)+(6) o terra LEVA ao painel e a GRADE desenha a linha NOMEADA")
import api as ap  # noqa: E402

# grava o retrato do bordo no banco do terra (o mesmo corpo que sobe de verdade no POST /api/saude-do-bordo)
try:
    ap.inicializar()          # aplica o esquema do produto no banco de prova
except Exception as e:  # noqa: BLE001
    print(f"  ...  aviso: nao consegui inicializar o banco de prova ({type(e).__name__}: {e})")
with ap.conexao() as c:
    try:
        c.execute("INSERT OR REPLACE INTO embarcacoes (id, nome) VALUES ('emb-1', 'Bancada testes')")
    except Exception:  # noqa: BLE001 — o banco pode ja' ter a embarcacao
        pass
    c.execute("""INSERT INTO saude_bordo (embarcacao_id, recebido_em, maquina, versao_app, estado, retrato)
                 VALUES (?,?,?,?,?,?)""",
              ("emb-1", "2026-12-28T10:00:00-03:00", "DESKTOP-78DSH57", "0.87.3", "ok", json.dumps(r)))
try:
    payload = ap._saude_resumida("emb-1")
except AttributeError as e:
    payload = {}
    print(f"  ...  MEDIDO: o terra nao tem a leitura do painel ({e})")
campos = [d.get("camera") for d in (payload.get("divergencias_de_id") or [])]
print(f"  ...  painel do terra: divergencias_de_id = {campos}")
ok(CAM_PEDIDA in campos, f"o painel do terra leva a divergencia NOMEADA (veio {campos})")

front = (RAIZ / "admin" / "admin.js").read_text(encoding="utf-8")
ok("data-divergencia-id" in front, "a grade do terra marca a linha da divergencia (data-divergencia-id)")
i = front.find("const caixaDiv = document.createElement")
# o bloco vai do quadro da divergencia ate' o fim da caixa (o `t.appendChild(caixa);` que fecha a funcao)
j = (front.find("t.appendChild(caixa);", i) if i > 0 else -1)
trecho = front[i:j] if (i > 0 and j > i) else ""
ok(i > 0 and "Divergência de ID — o bordo não tem esta câmera" in trecho,
   "a grade tem o quadro 'Divergência de ID — o bordo não tem esta câmera'")
ok("sem sessão e sem timer" in trecho.lower(), "a tela DECLARA que a linha e' sem sessao e sem timer")
ok("tr.setAttribute('data-divergencia-id', l.camera)" in trecho,
   "cada LINHA leva o nome da camera pedida no data-divergencia-id")
import re as _re
_so_codigo = _re.sub(r"/\*.*?\*/", "", trecho, flags=_re.S)     # comentario nosso nao e' codigo
_limpo = _so_codigo.lower().replace("sem sessão e sem timer", "").replace("sem timer", "")
ok("setinterval" not in _limpo and "abrirsessao" not in _limpo and "timer" not in _limpo,
   "a linha nao abre sessao nem arranca timer nenhum (" + str(len(trecho)) + " caractere(s) de bloco)")
ok("DIVERGENCIA DE ID" in trecho, "a linha NOMEIA o defeito como divergencia de ID")

shutil.rmtree(LONGE, ignore_errors=True)
print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — o bordo declara e publica a divergencia de ID e a grade do terra mostra a "
      "linha NOMEADA, sem sessao e sem timer")
