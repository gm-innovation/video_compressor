#!/usr/bin/env python3
"""O ENVIO QUE MORREU NAO VIRA "NO AR" (rodada 031, 08/12/2026) — prova da regua, sem servidor.

O dono (08/12/2026): "preciso saber se isso realmente está funcionando corretamente". A resposta tinha dois
defeitos de MEDIDA e um de REGISTRO, todos medidos no retrato real do bordo `DESKTOP-78DSH57`:

  1) `ingestoes_no_ar` contava `estado NOT IN ('parado','fim')` — ou seja, **contava `erro` como "no ar"**.
     O painel dizia 25 "no ar" com ZERO fluxo vivo e o dono nao tinha como saber o que era.
  2) A telemetria por camera/encoder (`_individual`) listava as 25 linhas MORTAS como se fossem do agora.
  3) A queda nao deixava motivo: `COALESCE(erro,'...')` nao cobre `erro=''` — as 25 linhas ficaram mudas
     (`erros_24h = 0`), entao nem olhando o banco se sabia por que caiu.

Esta prova usa um banco de bordo DE VERDADE (tabelas reais, so' as linhas montadas) e mede os numeros:

    python tests/test-a-verdade-do-no-ar.py
"""
from __future__ import annotations

import os
import pathlib
import sqlite3
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
TMP = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-031-"))
# O bordo aponta o banco pelo ambiente ANTES de importar (o modulo le' no import).
os.environ["LECSOR_BANCO"] = str(TMP / "pipeline.db")
os.environ["LECSOR_SAUDE_HISTORICO"] = str(TMP / "historico-da-saude.jsonl")
if str(RAIZ / "ground") not in sys.path:
    sys.path.insert(0, str(RAIZ / "ground"))

falhas: list[str] = []
provas = [0]


def exigir(cond, texto):
    provas[0] += 1
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


# ------------------------------------------------------------------ o banco do bordo (25 mortos reais)
con = sqlite3.connect(os.environ["LECSOR_BANCO"])
con.executescript("""
CREATE TABLE ingestoes (
  id INTEGER PRIMARY KEY, camera_id TEXT, rotulo TEXT, estado TEXT, bitrate_saida_kbps REAL,
  fps REAL, pid INTEGER, codec TEXT, erro TEXT, atualizado_em TEXT, fluxo_id TEXT);
CREATE TABLE cameras (id TEXT PRIMARY KEY, ativo INTEGER);
CREATE TABLE hd_pedidos (id INTEGER PRIMARY KEY, estado TEXT, atualizado_em TEXT);
""")
MEU_PID = os.getpid()
# 25 envios que CAIRAM no bordo de verdade (o retrato de 08/12/2026), todos com `erro` VAZIO
for i in range(25):
    con.execute("INSERT INTO ingestoes VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (1000 + i, "cam-device-%d" % i, "USB Video (1)", "erro", None, None, 11660 + i,
                 "libx264", "", "2026-12-08T11:00:00+00:00", "fluxo-%d" % i))
# 2 fluxos NO AR de verdade (o Radar de Óleo enviando, como o bordo mediu: ~1.5 Mbps a 30 fps)
for i in range(2):
    con.execute("INSERT INTO ingestoes VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (2000 + i, "cam-radar-%d" % i, "Radar de Óleo", "no_ar", 1566.6 if i == 0 else 1579.8,
                 30.0 if i == 0 else 29.9, MEU_PID, "libx264", "", "2026-12-08T11:46:41+00:00", "fluxo-r%d" % i))
# 1 que caiu COM motivo (o lado terra recusou)
con.execute("INSERT INTO ingestoes VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (3000, "cam-recusada", "USB Video (2)", "erro", None, None, 9001, "libx264",
             "o lado terra recusou: 503", "2026-12-08T11:44:00+00:00", "fluxo-x"))
# 1 "no ar" cujo processo MORREU e que ainda esta' sem motivo — o caso do `limpar_vivos_mortos`
con.execute("INSERT INTO ingestoes VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (4000, "cam-caiu", "AFN-USB", "no_ar", None, None, 999999, "libx264", "",
             "2026-12-08T11:30:00+00:00", "fluxo-m"))
con.execute("INSERT INTO cameras VALUES ('cam-1', 1)")
con.execute("INSERT INTO hd_pedidos VALUES (1, 'enviado', '2026-12-08T11:00:00+00:00')")
con.commit()
con.close()

import saude_do_bordo as s                     # noqa: E402
import ingestao                                 # noqa: E402

# ------------------------------------------------------------------ 1) o contador nao mente mais
banco = s._banco_resumo()
exigir(banco["ingestoes_no_ar"] == 3,
       "`ingestoes_no_ar` conta 3 (os dois vivos + o que ainda nao foi fechado) — antes contava 29, os mortos inclusos")
exigir(banco["envios_mortos"] == 26,
       "`envios_mortos` existe e conta 26 (25 mudos + 1 com motivo) — o numero que faltava na tela")

# ------------------------------------------------------------------ 2) a telemetria lista o AGORA
individual = s._individual()
exigir(len(individual) == 3 and all(x["estado"] == "no_ar" for x in individual),
       "a telemetria por camera/encoder lista SO o que esta no ar (3), nunca os 26 mortos")
exigir(len([x for x in individual if x["kbps"] is not None]) == 2,
       "os dois vivos vem com kbps medido (1.566,6 / 1.579,8)")

# ------------------------------------------------------------------ 3) o morto tem nome, motivo e hora
mortos = s._envios_mortos()
exigir(len(mortos) == 26, "`_envios_mortos` devolve as 26 linhas caidas")
exigir(all(m["motivo"] for m in mortos), "nenhum morto sai sem motivo (quem nao registrou diz isso na cara)")
exigir(any("o lado terra recusou: 503" in m["motivo"] for m in mortos),
       "o motivo medido aparece na lista ('o lado terra recusou: 503')")
exigir(any("sem motivo registrado" in m["motivo"] for m in mortos),
       "a linha sem motivo NAO vira silencio: diz 'sem motivo registrado'")

# ------------------------------------------------------------------ 4) o retrato inteiro leva os dois
retrato = s.retrato()
exigir(retrato["banco"]["ingestoes_no_ar"] == 3 and retrato["banco"]["envios_mortos"] == 26,
       "o retrato que sobe para o painel leva os DOIS numeros (no ar 3, mortos 26)")
exigir("envios_mortos" in retrato, "o retrato leva a lista dos caidos (campos: motivo, quando)")

# ------------------------------------------------------------------ 5) a queda passa a REGISTRAR motivo
# a linha 4000 esta' 'no_ar' com processo morto e `erro=''`: o limpador tem que fechar a conta COM motivo.
ingestao.limpar_vivos_mortos()
con = sqlite3.connect(os.environ["LECSOR_BANCO"])
con.row_factory = sqlite3.Row
linha = con.execute("SELECT estado, erro FROM ingestoes WHERE id=4000").fetchone()
con.close()
exigir(linha["estado"] == "erro", "o envio vivo com processo morto e' fechado como 'erro' ao subir a API")
exigir(linha["erro"] == "o envio caiu quando o servico foi reiniciado",
       "e a linha fica COM motivo mesmo partindo de `erro=''` (o NULLIF que faltava)")
banco2 = s._banco_resumo()
exigir(banco2["envios_mortos"] == 27 and banco2["ingestoes_no_ar"] == 2,
       "depois do limpador: 27 mortos e SO os 2 vivos no ar (nada de vivo foi derrubado)")

print("")
if falhas:
    print("A-VERDADE-DO-NO-AR_FALHOU — %d de %d provas" % (len(falhas), provas[0]))
    for f in falhas:
        print("  - " + f)
    sys.exit(1)
print("A-VERDADE-DO-NO-AR_OK — %d provas" % provas[0])
