#!/usr/bin/env python3
"""O CATALOGO DO HD GUARDA O ACERVO (dono, 30/11/2026: "onde estao as gravacoes anteriores?").

Antes desta rodada o terra guardava `json.dumps((blocos or [])[-500:])[:200000]`:

  * a CAUDA de 500 blocos (~8 h) — o fim de semana do bordo real tinha 3.998 blocos e nunca aparecia;
  * e o corte por CARACTERE podia produzir JSON INVaLIDO (a lista nao abria na tela do cliente).

Agora o bordo publica o `indice` do ACERVO (uma linha por dia, pequena mesmo com meses de gravacao) e a
lista de blocos e' cortada por ITEM — nunca no meio do JSON.

Provas:
  1) `_json_que_cabe` corta por ITEM: o texto continua JSON valido dentro do teto;
  2) `guardar_catalogo_do_hd` guarda BLOCOS e `indice`;
  3) `catalogo_do_hd` devolve o `indice` (a lista por dia) — e' o que responde "onde estao as anteriores";
  4) a MIGRACAO cria a coluna `indice` numa instalacao que ATUALIZA (tabela antiga, sem a coluna).

    python tests/test-catalogo-do-hd-guarda-o-acervo.py
"""
import json
import os
import pathlib
import sqlite3
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
BASE = pathlib.Path(tempfile.mkdtemp(prefix="catalogo-hd-"))
BANCO = BASE / "pipeline.db"
os.environ["LECSOR_BANCO"] = str(BANCO)
os.environ["LECSOR_SEM_AMBIENTE"] = "1"
sys.path.insert(0, str(RAIZ / "ground"))

falhas = []


def exigir(ok, texto):
    print(("  ok    " if ok else "  FALHA ") + texto)
    if not ok:
        falhas.append(texto)


# A tabela ANTIGA (sem `indice`) existe ANTES do boot: e' a instalacao que ATUALIZA.
with sqlite3.connect(str(BANCO)) as c:
    c.execute("""CREATE TABLE hd_catalogo (
                   embarcacao_id TEXT NOT NULL, camera_id TEXT NOT NULL,
                   resumo TEXT DEFAULT '', blocos TEXT DEFAULT '', atualizado_em TEXT NOT NULL,
                   PRIMARY KEY (embarcacao_id, camera_id))""")

import api          # noqa: E402

print("\n1. A MIGRACAO cria a coluna `indice` na instalacao que ATUALIZA")
api.inicializar()
colunas = {r[1] for r in sqlite3.connect(str(BANCO)).execute("PRAGMA table_info(hd_catalogo)")}
exigir("indice" in colunas, f"hd_catalogo ganhou a coluna `indice` (colunas={sorted(colunas)})")

print("\n2. `_json_que_cabe` corta por ITEM e o texto continua JSON valido")
grande = [{"arquivo": f"bloco-2026112{i % 9}-{i:06d}.mp4", "inicio": f"2026-11-{i % 28 + 1:02d}T10:00:00-03:00",
           "bytes": 11292747} for i in range(5000)]
texto = api._json_que_cabe(grande, 200000)
exigir(len(texto) <= 200000, f"coube no teto ({len(texto)} <= 200000 chars)")
try:
    lido = json.loads(texto)
    ok_json = isinstance(lido, list) and len(lido) > 0
except Exception as e:  # noqa: BLE001
    ok_json, lido = False, []
    print("     erro:", e)
exigir(ok_json, f"o corte por item deu JSON VALIDO ({len(lido)} bloco(s))")
exigir(lido and lido[-1] == grande[-1], "o corte manteve os blocos MAIS NOVOS (o fim da lista)")
exigir(len(lido) < len(grande), f"a lista diminuiu ({len(lido)} < 5000)")
exigir(api._json_que_cabe([], 100) == "[]", "lista vazia vira []")

print("\n3. O catalogo guarda e devolve os BLOCOS e o INDICE (o acervo)")
blocos = [{"arquivo": "bloco-20261130-131300.mp4", "inicio": "2026-11-30T13:13:00-03:00", "bytes": 11181574},
          {"arquivo": "bloco-20261130-131400.mp4", "inicio": "2026-11-30T13:14:00-03:00", "bytes": 11226053}]
indice = [{"dia": "2026-11-27", "blocos": 1180, "bytes": 13_000_000_000,
           "primeiro": "2026-11-27T16:25:10-03:00", "ultimo": "2026-11-27T23:59:00-03:00"},
          {"dia": "2026-11-30", "blocos": 148, "bytes": 1_600_000_000,
           "primeiro": "2026-11-30T10:46:26-03:00", "ultimo": "2026-11-30T13:14:00-03:00"}]
r = api.guardar_catalogo_do_hd("bancada", "radar-de-oleo",
                               {"ligada": True, "acervo_comeca_em": "2026-11-27T16:25:10-03:00"},
                               blocos, indice)
exigir(r.get("ok") and r.get("blocos") == 2 and r.get("dias") == 2, f"guardou blocos e dias {r}")

cat = api.catalogo_do_hd("bancada", "radar-de-oleo")
c0 = (cat.get("catalogos") or [{}])[0]
exigir([b["arquivo"] for b in c0.get("blocos", [])] == [b["arquivo"] for b in blocos],
       "os blocos voltaram inteiros")
exigir([d["dia"] for d in c0.get("indice", [])] == ["2026-11-27", "2026-11-30"],
       f"o indice do acervo voltou por dia ({(c0.get('indice') or []) and [d['dia'] for d in c0['indice']]})")
exigir(c0.get("indice", [{}])[0].get("blocos") == 1180, "o dia 27/11 diz 1.180 blocos no HD do bordo")
exigir((c0.get("resumo") or {}).get("acervo_comeca_em") == "2026-11-27T16:25:10-03:00",
       "o resumo diz onde o acervo comeca (a tela mostra o buraco)")

print("\n" + ("TUDO CERTO — o catalogo guarda o acervo por dia e o corte nunca quebra o JSON."
              if not falhas else f"{len(falhas)} FALHA(S):\n  - " + "\n  - ".join(falhas)))
sys.exit(1 if falhas else 0)
