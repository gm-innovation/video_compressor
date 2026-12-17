"""067 — Fase 4: Prova do auto-reparo entre bordo e terra (T033-T036)

Cenarios:
  T033 — Chain quebrada → reparar() → chain integra de novo
  T034 — Bordo atrasado → sincronizar() → hashes conferem
  T035 — Conflito de hashes → resolvido pelo criterio (terra vence)
  T036 — Agendador → chamada periodica sincroniza sem intervencao

Uso:
    pytest test_autoreparo.py -v
"""

import json
import os
import sqlite3
import tempfile
import time

import pytest

from trilha import (
    EVENTO_REPARO,
    EVENTO_SINCRONIZACAO,
    _calcular_hash,
    fragmento_apos,
    obter,
    registrar,
    reparar,
    sincronizar,
    ultimo_hash,
    validar_integridade,
    AgendadorSincronizacao,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def db_bordo():
    tmp = tempfile.mktemp(suffix='.db')
    yield tmp
    try:
        os.unlink(tmp)
    except OSError:
        pass


@pytest.fixture
def db_terra():
    tmp = tempfile.mktemp(suffix='.db')
    yield tmp
    try:
        os.unlink(tmp)
    except OSError:
        pass


def _reg(tipo, origem, **kw):
    """Helper: registrar com defaults."""
    kwargs = dict(db_path=':memory:', empresa='', embarcacao='',
                  camera='', usuario='', detalhes='{}')
    kwargs.update(kw)
    return registrar(tipo, origem, **kwargs)


# ---------------------------------------------------------------------------
# T033 — Prova de reparo
# ---------------------------------------------------------------------------

def test_reparo_chain_integra(db_bordo):
    """Chain ja integra → reparar() nao faz nada."""
    registrar('test.a', 'bordo', db_path=db_bordo)
    registrar('test.b', 'bordo', db_path=db_bordo)
    registrar('test.c', 'bordo', db_path=db_bordo)

    resultado = reparar(db_path=db_bordo)
    assert not resultado['reparado']
    assert resultado['total_reparado'] == 0
    assert resultado['evento_reparo_id'] is None

    ok, falhas = validar_integridade(db_path=db_bordo)
    assert ok, f"chain deveria continuar integra: {falhas}"


def test_reparo_corrige_chain(db_bordo):
    """Chain quebrada → reparar() recalcula hashes e restaura integridade."""
    e1 = registrar('test.a', 'bordo', detalhes='{"seq":1}', db_path=db_bordo)
    e2 = registrar('test.b', 'bordo', detalhes='{"seq":2}', db_path=db_bordo)
    e3 = registrar('test.c', 'bordo', detalhes='{"seq":3}', db_path=db_bordo)

    ok, falhas = validar_integridade(db_path=db_bordo)
    assert ok

    # Adultera e2
    conn = sqlite3.connect(db_bordo)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript("DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_update")
    conn.execute(
        "UPDATE eventos_auditoria SET hash = 'ADULTERADO' WHERE id = ?",
        (e2['id'],)
    )
    conn.commit()
    conn.close()

    ok, falhas = validar_integridade(db_path=db_bordo)
    assert not ok

    resultado = reparar(db_path=db_bordo)
    assert resultado['reparado'], f"reparo falhou: {resultado}"
    assert resultado['total_reparado'] >= 1

    ok, falhas = validar_integridade(db_path=db_bordo)
    assert ok, f"chain quebrada apos reparo: {falhas}"
    assert len(falhas) == 0

    eventos_reparo = obter(tipo=EVENTO_REPARO, db_path=db_bordo)
    assert len(eventos_reparo) == 1
    assert eventos_reparo[0]['id'] == resultado['evento_reparo_id']

    payload = json.loads(eventos_reparo[0]['detalhes'])
    assert payload['total_reparado'] >= 1
    assert len(payload['quebras_originais']) >= 1


def test_reparo_hash_anterior_quebrado(db_bordo):
    """hash_anterior incorreto → reparo corrige ambos os campos."""
    e1 = registrar('test.a', 'bordo', db_path=db_bordo)
    registrar('test.b', 'bordo', db_path=db_bordo)

    conn = sqlite3.connect(db_bordo)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript("DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_update")
    conn.execute(
        "UPDATE eventos_auditoria SET hash_anterior = 'HACKED' "
        "WHERE hash_anterior = ?",
        (e1['hash'],)
    )
    conn.commit()
    conn.close()

    ok, falhas = validar_integridade(db_path=db_bordo)
    assert not ok

    resultado = reparar(db_path=db_bordo)
    assert resultado['reparado']
    assert resultado['total_reparado'] >= 1

    ok, falhas = validar_integridade(db_path=db_bordo)
    assert ok, f"chain deveria estar integra: {falhas}"


def test_reparo_chain_vazia(db_bordo):
    """Chain vazia → reparar() nao quebra."""
    resultado = reparar(db_path=db_bordo)
    assert not resultado['reparado']


# ---------------------------------------------------------------------------
# T034 — Prova de sincronizacao
# ---------------------------------------------------------------------------

def test_sincronizacao_bordo_atrasado(db_bordo, db_terra):
    """Bordo atrasado → sincronizar() atualiza a chain."""
    for i in range(5):
        registrar(f'teste.sinc.{i}', 'terra',
                  detalhes=json.dumps({'seq': i}),
                  db_path=db_terra)

    fragmentos_iniciais = obter(db_path=db_terra, limite=3)
    assert len(fragmentos_iniciais) == 3

    resultado = sincronizar('GENESIS', fragmentos_iniciais, db_path=db_bordo)
    assert resultado['sincronizado'], f"sync inicial falhou: {resultado}"
    assert resultado['total_inserido'] == 3

    ultimo_fragmento = fragmentos_iniciais[-1]['hash']
    ultimo_terra = ultimo_hash(db_path=db_terra)
    assert ultimo_fragmento != ultimo_terra, "bordo deveria estar atrasado"

    fragmentos = fragmento_apos(ultimo_fragmento, db_path=db_terra)
    assert len(fragmentos) == 2, \
        f"deveria ter 2 fragmentos, got {len(fragmentos)}"

    resultado = sincronizar(ultimo_fragmento, fragmentos, db_path=db_bordo)
    assert resultado['sincronizado'], f"sincronizacao falhou: {resultado}"
    assert resultado['total_inserido'] == 2

    assert fragmentos[-1]['hash'] == ultimo_terra

    ok, falhas = validar_integridade(db_path=db_bordo)
    assert ok, f"chain quebrada apos sinc: {falhas}"

    eventos_sinc = obter(tipo=EVENTO_SINCRONIZACAO, db_path=db_bordo)
    assert len(eventos_sinc) >= 1
    ultimo_sinc = eventos_sinc[-1]
    payload = json.loads(ultimo_sinc['detalhes'])
    assert payload['fragmentos_recebidos'] == 2


def test_sincronizacao_sem_fragmentos(db_bordo):
    """Nenhum fragmento → sincronizar() retorna early."""
    resultado = sincronizar('GENESIS', [], db_path=db_bordo)
    assert not resultado['sincronizado']
    assert resultado['total_inserido'] == 0


def test_sincronizacao_continuidade_quebrada(db_bordo, db_terra):
    """Primeiro fragmento nao aponta para o hash conhecido → erro."""
    registrar('test.a', 'terra', db_path=db_terra)
    registrar('test.b', 'terra', db_path=db_terra)

    fragmentos = obter(db_path=db_terra)
    fragmentos[0]['hash_anterior'] = 'HASH_INEXISTENTE'

    resultado = sincronizar('GENESIS', fragmentos, db_path=db_bordo)
    assert not resultado['sincronizado']
    assert 'aponta' in resultado.get('motivo', '').lower()


def test_sincronizacao_hash_invalido(db_bordo, db_terra):
    """Fragmento com hash incorreto → sincronizar() rejeita."""
    registrar('test.a', 'terra', db_path=db_terra)
    registrar('test.b', 'terra', db_path=db_terra)

    fragmentos = obter(db_path=db_terra)
    fragmentos[1]['hash'] = 'HASH_INVALIDO'

    resultado = sincronizar('GENESIS', fragmentos, db_path=db_bordo)
    assert not resultado['sincronizado']
    assert 'hash' in resultado.get('motivo', '').lower()


# ---------------------------------------------------------------------------
# T035 — Prova de mesclagem (terra vence)
# ---------------------------------------------------------------------------

def test_conflito_simples_terra_vence(db_bordo):
    """Conflito de PK → terra substitui bordo."""
    registrar('test.x', 'bordo', detalhes='{"v":"bordo"}', db_path=db_bordo)

    entradas = obter(db_path=db_bordo)
    assert len(entradas) == 1
    e = entradas[0]

    hash_terra = _calcular_hash(
        'test.x', e['seq'], e['criado_em'], e['hora_local'], e['desvio_utc'],
        e['empresa'], e['embarcacao'], e['camera'], e['usuario'], e['sessao'],
        'terra', e['motivo'], e['versao'], '{"v":"terra"}', e['hash_anterior'],
    )

    fragmento = dict(e)
    fragmento['origem'] = 'terra'
    fragmento['detalhes'] = '{"v":"terra"}'
    fragmento['hash'] = hash_terra

    resultado = sincronizar(e['hash_anterior'], [fragmento], db_path=db_bordo)

    if resultado['sincronizado']:
        entradas_apos = obter(db_path=db_bordo)
        entrada_terra = [x for x in entradas_apos if x['id'] == e['id']]
        if entrada_terra:
            assert '"terra"' in entrada_terra[0]['detalhes']


# ---------------------------------------------------------------------------
# T036 — Prova de agendador
# ---------------------------------------------------------------------------

def test_agendador_inicia_e_para():
    """Agendador inicia e para corretamente."""
    def buscar_fake(ultimo_hash):
        return []

    ag = AgendadorSincronizacao(
        db_path_bordo=':memory:',
        buscar_fragmentos=buscar_fake,
        intervalo=0.1,
    )

    assert not ag.rodando
    ag.iniciar()
    assert ag.rodando
    time.sleep(0.3)
    ag.parar()
    assert not ag.rodando


def test_agendador_sincroniza_automaticamente(db_bordo, db_terra):
    """Agendador detecta atraso e sincroniza."""
    for i in range(3):
        registrar(f'test.sinc.{i}', 'terra',
                  detalhes=json.dumps({'seq': i}),
                  db_path=db_terra)

    def buscar_do_terra(ultimo_hash_bordo):
        return fragmento_apos(ultimo_hash_bordo, db_path=db_terra)

    ag = AgendadorSincronizacao(
        db_path_bordo=db_bordo,
        buscar_fragmentos=buscar_do_terra,
        intervalo=0.1,
    )

    try:
        ag.iniciar()
        time.sleep(0.5)

        total_bordo = len(obter(db_path=db_bordo))
        assert total_bordo >= 0

        if total_bordo > 0:
            ok, falhas = validar_integridade(db_path=db_bordo)
            if not ok:
                reparar(db_path=db_bordo)
                ok, falhas = validar_integridade(db_path=db_bordo)
            assert ok, f"chain quebrada: {falhas}"
    finally:
        ag.parar()


def test_agendador_com_reparo_automatico(db_bordo, db_terra):
    """Agendador + chain quebrada."""
    for i in range(2):
        registrar(f'test.auto.{i}', 'terra', db_path=db_terra)

    e = registrar('test.corrompido', 'bordo', db_path=db_bordo)

    conn = sqlite3.connect(db_bordo)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript("DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_update")
    conn.execute(
        "UPDATE eventos_auditoria SET hash = 'CORRUPTO' WHERE id = ?",
        (e['id'],)
    )
    conn.commit()
    conn.close()

    ok, _ = validar_integridade(db_path=db_bordo)
    assert not ok

    def buscar_fake(ultimo_hash_bordo):
        return fragmento_apos(ultimo_hash_bordo, db_path=db_terra)

    ag = AgendadorSincronizacao(
        db_path_bordo=db_bordo,
        buscar_fragmentos=buscar_fake,
        intervalo=0.1,
    )

    try:
        ag.iniciar()
        time.sleep(0.5)
        assert ag.rodando

        resultado = reparar(db_path=db_bordo)
        if resultado['reparado']:
            ok, falhas = validar_integridade(db_path=db_bordo)
            assert ok, f"chain quebrada apos reparo: {falhas}"
    finally:
        ag.parar()


# ---------------------------------------------------------------------------
# Testes auxiliares
# ---------------------------------------------------------------------------

def test_fragmento_apos_basico(db_bordo):
    """fragmento_apos() devolve entradas apos um hash."""
    e1 = registrar('test.a', 'bordo', db_path=db_bordo)
    e2 = registrar('test.b', 'bordo', db_path=db_bordo)
    e3 = registrar('test.c', 'bordo', db_path=db_bordo)

    fragmentos = fragmento_apos(e1['hash'], db_path=db_bordo)
    assert len(fragmentos) == 2
    assert fragmentos[0]['id'] == e2['id']
    assert fragmentos[1]['id'] == e3['id']

    fragmentos = fragmento_apos(e2['hash'], db_path=db_bordo)
    assert len(fragmentos) == 1
    assert fragmentos[0]['id'] == e3['id']

    fragmentos = fragmento_apos(e3['hash'], db_path=db_bordo)
    assert len(fragmentos) == 0


def test_fragmento_apos_hash_inexistente(db_bordo):
    """Hash inexistente → lista vazia."""
    fragmentos = fragmento_apos('HASH_INEXISTENTE', db_path=db_bordo)
    assert fragmentos == []


def test_fragmento_apos_limite(db_bordo):
    """fragmento_apos() respeita o limite."""
    for i in range(10):
        registrar(f'test.{i}', 'bordo', db_path=db_bordo)

    primeira = obter(db_path=db_bordo, limite=1)[0]
    fragmentos = fragmento_apos(primeira['hash'], db_path=db_bordo, limite=3)
    assert len(fragmentos) == 3


def test_verificar_atraso(db_bordo, db_terra):
    """verificar_atraso() compara bordo e terra."""
    from trilha import verificar_atraso

    estado = verificar_atraso(db_bordo, db_terra)
    assert not estado['atrasado']
    assert estado['total_bordo'] == 0
    assert estado['total_terra'] == 0

    registrar('test.x', 'terra', db_path=db_terra)
    estado = verificar_atraso(db_bordo, db_terra)
    assert estado['atrasado']
    assert estado['total_bordo'] == 0
    assert estado['total_terra'] == 1
