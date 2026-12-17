"""067 — T003: Prova da trilha de auditoria

Cenários:
  (a) Corrente de 3 inserts fecha — cada hash_anterior aponta para o anterior
  (b) Adulterar detalhes -> validar_integridade detecta com hash esperado vs. encontrado
  (c) 5 threads inserindo em paralelo -> corrente integra, sem duplicatas
  (d) UPDATE/DELETE na tabela -> IntegrityError com mensagem do gatilho
  (e) Seq incremental por origem
  (f) Campos de auditoria (empresa, embarcacao, camera, usuario)

Uso:
    pytest test-trilha.py -v
"""

import json
import os
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed

import pytest

from trilha import (
    SCHEMA_SQL,
    _calcular_hash,
    registrar,
    validar_integridade,
    ultimo_hash,
    obter,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def db_path():
    """Cria um banco temporario — cada teste tem o seu."""
    tmp = tempfile.mktemp(suffix='.db')
    yield tmp
    try:
        os.unlink(tmp)
    except OSError:
        pass


# ---------------------------------------------------------------------------
# (a) Corrente de 3 inserts fecha
# ---------------------------------------------------------------------------

def test_corrente_fecha(db_path):
    """3 inserts em sequencia — cada hash_anterior aponta para o anterior."""
    e1 = registrar('transmissao.pedida', 'terra',
                   empresa='ACME', embarcacao='BARCO-01',
                   camera='CAM-01', usuario='joao',
                   detalhes='{"camera":"cam-1"}',
                   db_path=db_path)
    e2 = registrar('transmissao.no_ar', 'bordo',
                   empresa='ACME', embarcacao='BARCO-01',
                   camera='CAM-01', usuario='joao',
                   detalhes='{"camera":"cam-1"}',
                   db_path=db_path)
    e3 = registrar('transmissao.encerrada', 'terra',
                   empresa='ACME', embarcacao='BARCO-01',
                   camera='CAM-01', usuario='joao',
                   motivo='cliente saiu',
                   detalhes='{"camera":"cam-1","motivo":"cliente saiu"}',
                   db_path=db_path)

    # hash_anterior de e2 = hash de e1
    assert e2['hash_anterior'] == e1['hash'], \
        f"e2 anterior {e2['hash_anterior']} != e1 hash {e1['hash']}"

    # hash_anterior de e3 = hash de e2
    assert e3['hash_anterior'] == e2['hash'], \
        f"e3 anterior {e3['hash_anterior']} != e2 hash {e2['hash']}"

    # hash de e1 nao e 'GENESIS' (e calculado)
    assert e1['hash'] != 'GENESIS', "e1 hash nao deveria ser GENESIS"
    assert e1['hash_anterior'] == 'GENESIS', \
        f"e1 anterior deveria ser GENESIS, got {e1['hash_anterior']!r}"

    # A chain esta integra
    ok, falhas = validar_integridade(db_path=db_path)
    assert ok, f"Chain deveria estar integra, falhas: {falhas}"
    assert len(falhas) == 0

    # Ultimo hash = hash de e3
    assert ultimo_hash(db_path=db_path) == e3['hash']

    # Verifica campos do novo schema
    assert e1['seq'] == 1
    assert e2['seq'] == 1  # origem diferente, seq independente
    assert e1['empresa'] == 'ACME'
    assert e1['embarcacao'] == 'BARCO-01'
    assert e1['camera'] == 'CAM-01'
    assert e1['usuario'] == 'joao'
    assert e1['versao'] == '1.0'
    assert 'criado_em' in e1
    assert 'hora_local' in e1
    assert 'desvio_utc' in e1


# ---------------------------------------------------------------------------
# (b) Adulteracao detectada
# ---------------------------------------------------------------------------

def test_adulteracao_detectada(db_path):
    """Alterar detalhes manualmente -> validar_integridade detecta a quebra."""
    e1 = registrar('transmissao.pedida', 'terra',
                   empresa='ACME', embarcacao='BARCO-01',
                   camera='CAM-01', detalhes='{"camera":"cam-1"}',
                   db_path=db_path)
    registrar('transmissao.no_ar', 'bordo',
              empresa='ACME', embarcacao='BARCO-01',
              camera='CAM-01', detalhes='{"camera":"cam-1"}',
              db_path=db_path)

    # Antes da adulteracao: integra
    ok, falhas = validar_integridade(db_path=db_path)
    assert ok

    # Adulterar e1 diretamente no banco — desativa gatilho temporariamente
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript("DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_update")
    conn.execute(
        "UPDATE eventos_auditoria SET detalhes = 'ADULTERADO' WHERE id = ?",
        (e1['id'],)
    )
    conn.commit()
    conn.close()

    # Agora a chain esta quebrada
    ok, falhas = validar_integridade(db_path=db_path)
    assert not ok, "Deveria detectar adulteracao"
    assert len(falhas) >= 1

    # A falha aponta para a linha adulterada
    ids_falhos = {f['linha'] for f in falhas}
    assert e1['id'] in ids_falhos, \
        f"Linha adulterada {e1['id']} deveria estar em falhas: {ids_falhos}"

    # A falha tem o hash esperado (recalculado) vs. encontrado (no banco)
    falha_e1 = next(f for f in falhas if f['linha'] == e1['id'])
    assert falha_e1['hash_esperado'] != falha_e1['hash_encontrado'], \
        "hash_esperado e hash_encontrado deveriam ser diferentes"
    # O hash_encontrado e o original (antes da adulteracao)
    assert falha_e1['hash_encontrado'] == e1['hash']


# ---------------------------------------------------------------------------
# (c) Insercao paralela
# ---------------------------------------------------------------------------

def test_insercao_paralela(db_path):
    """5 threads inserindo em paralelo — corrente integra, sem duplicatas."""
    n_threads = 5
    eventos_por_thread = 10

    def inserir(thread_id):
        resultados = []
        for i in range(eventos_por_thread):
            e = registrar(
                'test.paralelo', 'terra',
                empresa='ACME', embarcacao='BARCO-01',
                camera=f'CAM-{thread_id}',
                detalhes=json.dumps({'thread': thread_id, 'seq': i}),
                db_path=db_path,
            )
            resultados.append(e)
        return resultados

    with ThreadPoolExecutor(max_workers=n_threads) as executor:
        futuros = [executor.submit(inserir, tid) for tid in range(n_threads)]
        todos_resultados = []
        for f in as_completed(futuros):
            todos_resultados.extend(f.result())

    total_esperado = n_threads * eventos_por_thread
    assert len(todos_resultados) == total_esperado, \
        f"Esperado {total_esperado} eventos, got {len(todos_resultados)}"

    # Chain integra
    ok, falhas = validar_integridade(db_path=db_path)
    assert ok, f"Chain quebrada apos insercao paralela: {falhas}"

    # Sem duplicatas de hash
    hashes = [e['hash'] for e in todos_resultados]
    assert len(hashes) == len(set(hashes)), "Hashes duplicados encontrados"

    # Sem duplicatas de id
    ids = [e['id'] for e in todos_resultados]
    assert len(ids) == len(set(ids)), "IDs duplicados encontrados"


# ---------------------------------------------------------------------------
# (d) UPDATE/DELETE bloqueados pelo gatilho
# ---------------------------------------------------------------------------

def test_update_bloqueado(db_path):
    """UPDATE na trilha -> IntegrityError com mensagem do gatilho."""
    registrar('transmissao.pedida', 'terra',
              empresa='ACME', embarcacao='BARCO-01',
              camera='CAM-01', db_path=db_path)

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("UPDATE eventos_auditoria SET detalhes = 'x' WHERE 1=1")
        pytest.fail("UPDATE deveria lancar IntegrityError")
    except sqlite3.IntegrityError as e:
        msg = str(e)
        assert 'UPDATE' in msg or 'INSERT ONLY' in msg, \
            f"Mensagem do erro deveria mencionar UPDATE/INSERT ONLY: {msg}"
    finally:
        conn.close()


def test_delete_bloqueado(db_path):
    """DELETE na trilha -> IntegrityError com mensagem do gatilho."""
    registrar('transmissao.pedida', 'terra',
              empresa='ACME', embarcacao='BARCO-01',
              camera='CAM-01', db_path=db_path)

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("DELETE FROM eventos_auditoria WHERE 1=1")
        pytest.fail("DELETE deveria lancar IntegrityError")
    except sqlite3.IntegrityError as e:
        msg = str(e)
        assert 'DELETE' in msg or 'INSERT ONLY' in msg, \
            f"Mensagem do erro deveria mencionar DELETE/INSERT ONLY: {msg}"
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# (e) Seq incremental por origem
# ---------------------------------------------------------------------------

def test_seq_por_origem(db_path):
    """Seq e incremental por origem — bordo e terra tem seq independentes."""
    # 2 eventos terra
    t1 = registrar('test', 'terra', db_path=db_path)
    t2 = registrar('test', 'terra', db_path=db_path)
    assert t1['seq'] == 1
    assert t2['seq'] == 2

    # 2 eventos bordo
    b1 = registrar('test', 'bordo', db_path=db_path)
    b2 = registrar('test', 'bordo', db_path=db_path)
    assert b1['seq'] == 1  # reinicia para bordo
    assert b2['seq'] == 2

    # Mais um terra
    t3 = registrar('test', 'terra', db_path=db_path)
    assert t3['seq'] == 3


# ---------------------------------------------------------------------------
# Testes adicionais
# ---------------------------------------------------------------------------

def test_origem_invalida(db_path):
    """origem invalida -> ValueError."""
    with pytest.raises(ValueError, match="origem deve ser 'bordo' ou 'terra'"):
        registrar('test', 'lua', db_path=db_path)


def test_obter_com_filtros(db_path):
    """obter() com filtros devolve apenas os eventos correspondentes."""
    registrar('transmissao.pedida', 'terra',
              empresa='ACME', camera='CAM-01', db_path=db_path)
    registrar('gravacao.iniciada', 'bordo',
              empresa='ACME', camera='CAM-01', db_path=db_path)
    registrar('transmissao.encerrada', 'terra',
              empresa='ACME', camera='CAM-01', db_path=db_path)

    # Filtro por tipo
    resultados = obter(tipo='transmissao.pedida', db_path=db_path)
    assert len(resultados) == 1
    assert resultados[0]['tipo'] == 'transmissao.pedida'

    # Filtro por origem
    resultados = obter(origem='bordo', db_path=db_path)
    assert len(resultados) == 1
    assert resultados[0]['origem'] == 'bordo'

    # Filtro por tipo + origem
    resultados = obter(tipo='transmissao.encerrada', origem='terra', db_path=db_path)
    assert len(resultados) == 1

    # Sem filtro = todos
    resultados = obter(db_path=db_path)
    assert len(resultados) == 3

    # Limite
    resultados = obter(limite=2, db_path=db_path)
    assert len(resultados) == 2

    # Filtro por empresa
    resultados = obter(empresa='ACME', db_path=db_path)
    assert len(resultados) == 3

    # Filtro por empresa sem match
    resultados = obter(empresa='OUTRA', db_path=db_path)
    assert len(resultados) == 0


def test_ultimo_hash_vazio(db_path):
    """ultimo_hash em banco vazio devolve 'GENESIS'."""
    assert ultimo_hash(db_path=db_path) == 'GENESIS'


def test_validar_integridade_vazio(db_path):
    """validar_integridade em banco vazio devolve (True, [])."""
    ok, falhas = validar_integridade(db_path=db_path)
    assert ok
    assert falhas == []


def test_schema_criado_so_uma_vez(db_path):
    """SCHEMA_SQL executado multiplas vezes nao causa erro."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA_SQL)
    conn.executescript(SCHEMA_SQL)  # segunda vez
    conn.executescript(SCHEMA_SQL)  # terceira vez
    conn.close()
    # Se nao lancou excecao, passou


def test_hash_consistente():
    """Mesmos inputs produzem o mesmo hash."""
    h1 = _calcular_hash('test', 1, '2026-01-01T00:00:00Z',
                        '2026-01-01T00:00:00', '+00:00',
                        '', '', '', '', '',
                        'terra', '', '1.0', '{}', 'GENESIS')
    h2 = _calcular_hash('test', 1, '2026-01-01T00:00:00Z',
                        '2026-01-01T00:00:00', '+00:00',
                        '', '', '', '', '',
                        'terra', '', '1.0', '{}', 'GENESIS')
    assert h1 == h2
    assert len(h1) == 64  # SHA-256 hex = 64 chars


def test_hash_diferente_para_inputs_diferentes():
    """Inputs diferentes produzem hashes diferentes."""
    h1 = _calcular_hash('test.a', 1, '2026-01-01T00:00:00Z',
                        '2026-01-01T00:00:00', '+00:00',
                        '', '', '', '', '',
                        'terra', '', '1.0', '{}', 'GENESIS')
    h2 = _calcular_hash('test.b', 1, '2026-01-01T00:00:00Z',
                        '2026-01-01T00:00:00', '+00:00',
                        '', '', '', '', '',
                        'terra', '', '1.0', '{}', 'GENESIS')
    assert h1 != h2
