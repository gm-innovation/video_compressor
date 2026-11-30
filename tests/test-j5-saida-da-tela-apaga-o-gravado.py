#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""J5 — A TELA FECHADA APAGA O QUE FOI GRAVADO EM TERRA (regra do dono, 18/11/2026):

    "só mantém na vps o que for gravado, ao final da gravação, precisa avisar ao cliente para ele
     fazer o download do vídeo, quando ele desligar o sistema ou sair da tela os arquivos serão
     apagados".

O FURO MEDIDO (30/11/2026). No `pagehide` a tela manda DUAS saidas seguidas: a do "encerrar" (a
transmissao) e a do "sair" (a tela em si). O lado terra guarda **UMA saida por e-mail**
(`SAIDAS_PENDENTES`, chave = e-mail): a ultima que chegou sobrescreve a outra. Quando a que
sobreviveu foi a do **"encerrar"**, o ramo `tipo != "sair"` de `_executar_saida` fechava a
transmissao e **nao apagava o arquivo gravado em terra** nem auditava `cliente_saiu_da_tela` — o
arquivo do cliente ficava para tras na VPS, contra a regra J5.

O QUE ESTE TESTE PROVA (prova vermelha antes da correcao):
  1. o ramo "encerrar" APAGA o arquivo gravado em terra do cliente;
  2. marca `gravacoes.apagada_em` (o HISTORICO fica — a linha nao some);
  3. audita `cliente_saiu_da_tela` (a trilha imutavel: "sempre saber quais acoes foram tomadas e por
     quem") e a contagem de byte apagado;
  4. fecha a transmissao.

    python tests/test-j5-saida-da-tela-apaga-o-gravado.py
"""
import os
import pathlib
import sqlite3
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
BASE = pathlib.Path(tempfile.mkdtemp(prefix="j5-tela-"))
os.environ["LECSOR_BANCO"] = str(BASE / "pipeline.db")
os.environ["LECSOR_GRAVACOES_DIR"] = str(BASE / "gravacoes")
os.environ["LECSOR_SEM_AMBIENTE"] = "1"
sys.path.insert(0, str(RAIZ / "ground"))

falhas = []


def exigir(ok, texto):
    print(("  ok   " if ok else "  FALHA") + " " + texto)
    if not ok:
        falhas.append(texto)


import api          # noqa: E402
import gravacao     # noqa: E402

# O MESMO caminho do boot: cria schema + faz as migracoes (o teste NAO pode montar as tabelas a mao
# e provar um banco que a producao nao tem — foi assim que o defeito de campo passou nos testes).
api.inicializar()

TID = "transmissao-j5-1"
EMAIL = "cliente@exemplo.test"
EMB = "emb-1"
CAM = "radar-de-oleo"

print("\n1. Monta o cenario: uma transmissao no ar, uma gravacao PRONTA e o arquivo no disco")
with api.conexao() as c:
    c.execute("""INSERT INTO transmissoes
                 (id,embarcacao_id,camera_id,fluxo_id,usuario_email,criada_em,batimento_em,estado)
                 VALUES (?,?,?,?,?,?,?, 'no_ar')""",
              (TID, EMB, CAM, "fluxo-radar", EMAIL, api.em_iso(), api.em_iso()))
    c.execute("""INSERT INTO gravacoes
                 (transmissao_id,embarcacao_id,usuario_email,camera_id,comecou_em,bytes,segundos,pronta_em)
                 VALUES (?,?,?,?,?,?,?,?)""",
              (TID, EMB, EMAIL, CAM, api.em_iso(), 4000, 12, api.em_iso()))

arquivo = gravacao.arquivo(TID)
arquivo.write_bytes(b"\x00" * 4000)
exigir(arquivo.exists(), f"o arquivo gravado existe antes ({arquivo.name})")

print("\n2. A tela fecha e o pedido de saida que sobreviveu e' o do 'encerrar' (o furo original)")
api.registrar_gravacao_pronta(TID, {"bytes": 4000, "segundos": 12})
api._executar_saida({"email": EMAIL, "tipo": "encerrar", "ids": [TID], "embarcacao": EMB,
                     "ip": "127.0.0.1"})

print("\n3. Verifica o servico inteiro do J5")
exigir(not arquivo.exists(), "o arquivo gravado em terra foi APAGADO")

with sqlite3.connect(str(BASE / "pipeline.db")) as c:
    c.row_factory = sqlite3.Row
    g = c.execute("SELECT apagada_em FROM gravacoes WHERE transmissao_id=?", (TID,)).fetchone()
    t = c.execute("SELECT estado FROM transmissoes WHERE id=?", (TID,)).fetchone()
    acoes = [x[0] for x in c.execute(
        "SELECT acao FROM auditoria_acesso WHERE email=? ORDER BY id", (EMAIL,)).fetchall()]
exigir(g is not None and bool(g["apagada_em"]), "gravacoes.apagada_em marcado (o historico FICA)")
exigir(t is not None and t["estado"] == "encerrada", f"transmissao encerrada (estado={t['estado'] if t else '?'})")
exigir("cliente_saiu_da_tela" in acoes, "auditado 'cliente_saiu_da_tela' (a trilha imutavel)")
exigir("gravacoes_apagadas" in acoes, "auditado 'gravacoes_apagadas' (quanto foi apagado)")

print("\n" + ("TUDO CERTO — J5 coberto no ramo 'encerrar'." if not falhas
              else f"{len(falhas)} FALHA(S):\n  - " + "\n  - ".join(falhas)))
sys.exit(1 if falhas else 0)
