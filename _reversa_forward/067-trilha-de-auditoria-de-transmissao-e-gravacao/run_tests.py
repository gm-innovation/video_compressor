#!/usr/bin/env python3
"""Runner compativel com unittest para os testes da trilha (T003).
Usa unittest.mock para substituir pytest decorators/asserts.
"""
import json
import os
import sqlite3
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed

# Adiciona o diretorio atual ao path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from trilha import (
    SCHEMA_SQL,
    _calcular_hash,
    registrar,
    validar_integridade,
    ultimo_hash,
    obter,
)

erros = 0
total = 0

def testar(nome, fn):
    global total, erros
    total += 1
    try:
        fn()
        print(f"  OK  {nome}")
    except Exception as e:
        erros += 1
        print(f"  FAIL {nome}: {e}")

def db_path():
    tmp = tempfile.mktemp(suffix='.db')
    def cleanup():
        try:
            os.unlink(tmp)
        except OSError:
            pass
    return tmp, cleanup

# (a) Corrente de 3 inserts fecha
def test_corrente_fecha():
    path, clean = db_path()
    try:
        e1 = registrar('transmissao.pedida', 'terra',
                       empresa='ACME', embarcacao='BARCO-01',
                       camera='CAM-01', usuario='joao',
                       detalhes='{"camera":"cam-1"}', db_path=path)
        e2 = registrar('transmissao.no_ar', 'bordo',
                       empresa='ACME', embarcacao='BARCO-01',
                       camera='CAM-01', usuario='joao',
                       detalhes='{"camera":"cam-1"}', db_path=path)
        e3 = registrar('transmissao.encerrada', 'terra',
                       empresa='ACME', embarcacao='BARCO-01',
                       camera='CAM-01', usuario='joao',
                       motivo='cliente saiu',
                       detalhes='{"camera":"cam-1","motivo":"cliente saiu"}',
                       db_path=path)
        assert e2['hash_anterior'] == e1['hash'], f"e2 anterior {e2['hash_anterior']} != e1 hash {e1['hash']}"
        assert e3['hash_anterior'] == e2['hash'], f"e3 anterior {e3['hash_anterior']} != e2 hash {e2['hash']}"
        assert e1['hash'] != 'GENESIS', "e1 hash nao deveria ser GENESIS"
        assert e1['hash_anterior'] == 'GENESIS', f"e1 anterior deveria ser GENESIS"
        ok, falhas = validar_integridade(db_path=path)
        assert ok, f"Chain quebrada: {falhas}"
        assert ultimo_hash(db_path=path) == e3['hash']
        assert e1['seq'] == 1
        assert e1['empresa'] == 'ACME'
        assert e1['embarcacao'] == 'BARCO-01'
        assert 'hora_local' in e1
        assert 'desvio_utc' in e1
    finally:
        clean()

# (b) Adulteracao detectada
def test_adulteracao_detectada():
    path, clean = db_path()
    try:
        e1 = registrar('transmissao.pedida', 'terra',
                       empresa='ACME', embarcacao='BARCO-01',
                       camera='CAM-01', detalhes='{"camera":"cam-1"}',
                       db_path=path)
        registrar('transmissao.no_ar', 'bordo',
                  empresa='ACME', embarcacao='BARCO-01',
                  camera='CAM-01', detalhes='{"camera":"cam-1"}',
                  db_path=path)
        ok, falhas = validar_integridade(db_path=path)
        assert ok
        # Adulterar e1 diretamente
        conn = sqlite3.connect(path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript("DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_update")
        conn.execute("UPDATE eventos_auditoria SET detalhes = 'ADULTERADO' WHERE id = ?", (e1['id'],))
        conn.commit()
        conn.close()
        ok, falhas = validar_integridade(db_path=path)
        assert not ok, "Deveria detectar adulteracao"
        ids_falhos = {f['linha'] for f in falhas}
        assert e1['id'] in ids_falhos, f"Linha {e1['id']} deveria estar em falhas"
    finally:
        clean()

# (c) Insercao paralela
def test_insercao_paralela():
    path, clean = db_path()
    try:
        n_threads = 5
        eventos_por_thread = 10
        def inserir(tid):
            res = []
            for i in range(eventos_por_thread):
                e = registrar('test.paralelo', 'terra',
                              empresa='ACME', embarcacao='BARCO-01',
                              camera=f'CAM-{tid}',
                              detalhes=json.dumps({'thread': tid, 'seq': i}),
                              db_path=path)
                res.append(e)
            return res
        with ThreadPoolExecutor(max_workers=n_threads) as ex:
            futuros = [ex.submit(inserir, tid) for tid in range(n_threads)]
            todos = []
            for f in as_completed(futuros):
                todos.extend(f.result())
        assert len(todos) == n_threads * eventos_por_thread
        ok, falhas = validar_integridade(db_path=path)
        assert ok, f"Chain quebrada: {falhas}"
        hashes = [e['hash'] for e in todos]
        assert len(hashes) == len(set(hashes)), "Hashes duplicados"
        ids = [e['id'] for e in todos]
        assert len(ids) == len(set(ids)), "IDs duplicados"
    finally:
        clean()

# (d) UPDATE/DELETE bloqueados
def test_update_bloqueado():
    path, clean = db_path()
    try:
        registrar('transmissao.pedida', 'terra',
                  empresa='ACME', embarcacao='BARCO-01',
                  camera='CAM-01', db_path=path)
        conn = sqlite3.connect(path)
        try:
            conn.execute("UPDATE eventos_auditoria SET detalhes = 'x' WHERE 1=1")
            raise AssertionError("UPDATE deveria lancar excecao")
        except sqlite3.IntegrityError as e:
            msg = str(e)
            assert 'UPDATE' in msg or 'INSERT ONLY' in msg, f"Mensagem: {msg}"
        finally:
            conn.close()
    finally:
        clean()

def test_delete_bloqueado():
    path, clean = db_path()
    try:
        registrar('transmissao.pedida', 'terra',
                  empresa='ACME', embarcacao='BARCO-01',
                  camera='CAM-01', db_path=path)
        conn = sqlite3.connect(path)
        try:
            conn.execute("DELETE FROM eventos_auditoria WHERE 1=1")
            raise AssertionError("DELETE deveria lancar excecao")
        except sqlite3.IntegrityError as e:
            msg = str(e)
            assert 'DELETE' in msg or 'INSERT ONLY' in msg, f"Mensagem: {msg}"
        finally:
            conn.close()
    finally:
        clean()

# (e) Seq por origem
def test_seq_por_origem():
    path, clean = db_path()
    try:
        t1 = registrar('test', 'terra', db_path=path)
        t2 = registrar('test', 'terra', db_path=path)
        assert t1['seq'] == 1
        assert t2['seq'] == 2
        b1 = registrar('test', 'bordo', db_path=path)
        b2 = registrar('test', 'bordo', db_path=path)
        assert b1['seq'] == 1
        assert b2['seq'] == 2
        t3 = registrar('test', 'terra', db_path=path)
        assert t3['seq'] == 3
    finally:
        clean()

# Testes adicionais
def test_origem_invalida():
    path, clean = db_path()
    try:
        try:
            registrar('test', 'lua', db_path=path)
            raise AssertionError("Deveria lancar ValueError")
        except ValueError as e:
            assert "bordo" in str(e) or "terra" in str(e)
    finally:
        clean()

def test_obter_com_filtros():
    path, clean = db_path()
    try:
        registrar('transmissao.pedida', 'terra', empresa='ACME', camera='CAM-01', db_path=path)
        registrar('gravacao.iniciada', 'bordo', empresa='ACME', camera='CAM-01', db_path=path)
        registrar('transmissao.encerrada', 'terra', empresa='ACME', camera='CAM-01', db_path=path)
        r = obter(tipo='transmissao.pedida', db_path=path)
        assert len(r) == 1 and r[0]['tipo'] == 'transmissao.pedida'
        r = obter(origem='bordo', db_path=path)
        assert len(r) == 1 and r[0]['origem'] == 'bordo'
        r = obter(tipo='transmissao.encerrada', origem='terra', db_path=path)
        assert len(r) == 1
        r = obter(db_path=path)
        assert len(r) == 3
        r = obter(limite=2, db_path=path)
        assert len(r) == 2
        r = obter(empresa='ACME', db_path=path)
        assert len(r) == 3
        r = obter(empresa='OUTRA', db_path=path)
        assert len(r) == 0
    finally:
        clean()

def test_ultimo_hash_vazio():
    path, clean = db_path()
    try:
        assert ultimo_hash(db_path=path) == 'GENESIS'
    finally:
        clean()

def test_validar_integridade_vazio():
    path, clean = db_path()
    try:
        ok, falhas = validar_integridade(db_path=path)
        assert ok and falhas == []
    finally:
        clean()

def test_schema_idempotente():
    path, clean = db_path()
    try:
        conn = sqlite3.connect(path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(SCHEMA_SQL)
        conn.executescript(SCHEMA_SQL)
        conn.executescript(SCHEMA_SQL)
        conn.close()
    finally:
        clean()

def test_hash_consistente():
    h1 = _calcular_hash('test', 1, '2026-01-01T00:00:00Z',
                        '2026-01-01T00:00:00', '+00:00',
                        '', '', '', '', '',
                        'terra', '', '1.0', '{}', 'GENESIS')
    h2 = _calcular_hash('test', 1, '2026-01-01T00:00:00Z',
                        '2026-01-01T00:00:00', '+00:00',
                        '', '', '', '', '',
                        'terra', '', '1.0', '{}', 'GENESIS')
    assert h1 == h2
    assert len(h1) == 64

def test_hash_diferente():
    h1 = _calcular_hash('test.a', 1, '2026-01-01T00:00:00Z',
                        '2026-01-01T00:00:00', '+00:00',
                        '', '', '', '', '',
                        'terra', '', '1.0', '{}', 'GENESIS')
    h2 = _calcular_hash('test.b', 1, '2026-01-01T00:00:00Z',
                        '2026-01-01T00:00:00', '+00:00',
                        '', '', '', '', '',
                        'terra', '', '1.0', '{}', 'GENESIS')
    assert h1 != h2

# Executa
testes = [
    ("Corrente de 3 inserts fecha", test_corrente_fecha),
    ("Adulteracao detectada", test_adulteracao_detectada),
    ("Insercao paralela (5 threads x 10 eventos)", test_insercao_paralela),
    ("UPDATE bloqueado", test_update_bloqueado),
    ("DELETE bloqueado", test_delete_bloqueado),
    ("Seq incremental por origem", test_seq_por_origem),
    ("Origem invalida -> ValueError", test_origem_invalida),
    ("obter() com filtros", test_obter_com_filtros),
    ("ultimo_hash vazio = GENESIS", test_ultimo_hash_vazio),
    ("validar_integridade vazio", test_validar_integridade_vazio),
    ("Schema idempotente (3x exec)", test_schema_idempotente),
    ("Hash consistente (mesmo input)", test_hash_consistente),
    ("Hash diferente (input diferente)", test_hash_diferente),
]

print(f"Trilha de Auditoria — T003: Prova ({len(testes)} cenarios)")
print("=" * 60)
for nome, fn in testes:
    testar(nome, fn)
print("=" * 60)
print(f"Resultado: {total - erros}/{total} passaram")
if erros:
    print(f"Falhas: {erros}")
    sys.exit(1)
else:
    print("Todos os testes passaram.")
