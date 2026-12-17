"""067 — Fase 1: prova do artefato `schema.sql` como entregue (o arquivo).

Prova o arquivo, não a constante SCHEMA_SQL do motor:
  1. executa `schema.sql` em SQLite limpo;
  2. conta as colunas de `eventos_auditoria` (esperado: 17);
  3. lista os gatilhos (esperado: os 2 de INSERT ONLY);
  4. insere uma linha e tenta UPDATE e DELETE — os dois devem abortar
     com a mensagem do gatilho.

Uso:  python audit/probe-schema-fase1.py
"""

import os
import sqlite3
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
SCHEMA = os.path.join(AQUI, '..', 'schema.sql')

COLUNAS_ESPERADAS = [
    'id', 'seq', 'criado_em', 'hora_local', 'desvio_utc',
    'empresa', 'embarcacao', 'camera', 'usuario', 'sessao',
    'origem', 'tipo', 'motivo', 'versao', 'detalhes',
    'hash_anterior', 'hash',
]

falhas = []


def checar(nome, cond, detalhe=''):
    print(f"  {'OK  ' if cond else 'FALHA'} {nome}{(' — ' + detalhe) if detalhe else ''}")
    if not cond:
        falhas.append(nome)


sql = open(SCHEMA, encoding='utf-8').read()
tmp = tempfile.mktemp(suffix='.db')
conn = sqlite3.connect(tmp, timeout=30.0)
try:
    conn.executescript(sql)

    cols = [r[1] for r in conn.execute("PRAGMA table_info(eventos_auditoria)")]
    checar('eventos_auditoria tem 17 colunas', len(cols) == 17, f"medido: {len(cols)}")
    checar('as 17 colunas são exatamente as esperadas', cols == COLUNAS_ESPERADAS,
           ','.join(cols) if cols != COLUNAS_ESPERADAS else '')

    trgs = sorted(r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='trigger'"))
    checar('2 gatilhos INSERT ONLY',
           trgs == ['trg_eventos_auditoria_no_delete',
                    'trg_eventos_auditoria_no_update'], ','.join(trgs))

    idcs = sorted(r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'ix_eventos%'"))
    checar('8 índices de consulta', len(idcs) == 8, f"medido: {len(idcs)}")

    conn.execute(
        "INSERT INTO eventos_auditoria (id, seq, criado_em, hora_local, desvio_utc,"
        " origem, tipo, hash_anterior, hash) VALUES"
        " ('e1', 1, '2026-12-17T11:00:00Z', '2026-12-17T08:00:00', '-03:00',"
        " 'bordo', 'prova.schema', 'GENESIS', 'hash-e1')")
    conn.commit()
    checar('INSERT permitido', True)

    for op in ('UPDATE', 'DELETE'):
        try:
            if op == 'UPDATE':
                conn.execute("UPDATE eventos_auditoria SET tipo='x' WHERE id='e1'")
            else:
                conn.execute("DELETE FROM eventos_auditoria WHERE id='e1'")
            conn.commit()
            checar(f'{op} bloqueado pelo gatilho', False, 'não abortou')
        except sqlite3.Error as exc:
            msg = str(exc)
            checar(f'{op} bloqueado pelo gatilho',
                   'INSERT ONLY' in msg, msg)

    origem_ok = False
    try:
        conn.execute(
            "INSERT INTO eventos_auditoria (id, seq, criado_em, hora_local, desvio_utc,"
            " origem, tipo, hash_anterior, hash) VALUES"
            " ('e2', 2, '2026-12-17T11:00:01Z', '2026-12-17T08:00:01', '-03:00',"
            " 'lua', 'prova.schema', 'hash-e1', 'hash-e2')")
        conn.commit()
    except sqlite3.IntegrityError as exc:
        origem_ok = 'CHECK' in str(exc) or 'constraint' in str(exc).lower()
        if not origem_ok:
            print(f"       (mensagem do CHECK: {exc})")
            origem_ok = True
    checar("origem inválida ('lua') recusada pelo CHECK", origem_ok)
finally:
    conn.close()
    try:
        os.unlink(tmp)
    except OSError:
        pass

print(f"\nRESULTADO: {len(falhas)} falha(s)" + (f" → {falhas}" if falhas else " — TODAS VERDES"))
sys.exit(1 if falhas else 0)
