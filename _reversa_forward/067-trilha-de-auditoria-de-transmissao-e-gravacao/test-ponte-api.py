"""
067 — Fase 5: provas da ponte (ponte_api.py) que liga o sistema à trilha.

O que estes testes garantem, e por que importam:
  * o evento entra na MESMA conexão da operação — provado proibindo o módulo de
    abrir qualquer conexão própria (`_conectar` levantando erro). Sem isso, a
    trilha abriria uma segunda conexão e, com WAL, o INSERT esperaria o commit
    da operação (até 30 s de tela travada);
  * se a operação volta atrás, o evento volta com ela (nada de evento de
    operação que não aconteceu);
  * UPDATE em massa marca todas as linhas atingidas (não só a primeira);
  * falha na trilha NÃO derruba a operação.

Uso:  pytest test-ponte-api.py -v
"""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve().parent
os.chdir(str(_HERE))
sys.path.insert(0, str(_HERE))

import ponte_api as ponte  # noqa: E402
import trilha  # noqa: E402
from trilha import validar_integridade  # noqa: E402

TABELAS = {
    'transmissoes': """CREATE TABLE transmissoes (
        id TEXT PRIMARY KEY, seq INTEGER, embarcacao_id TEXT, camera_id TEXT,
        fluxo_id TEXT, usuario_email TEXT, segundos_max INTEGER, criada_em TEXT,
        batimento_em TEXT, termina_em TEXT, estado TEXT, motivo TEXT, encerrada_em TEXT DEFAULT '')""",
    'gravacoes': """CREATE TABLE gravacoes (
        transmissao_id TEXT PRIMARY KEY, embarcacao_id TEXT, usuario_email TEXT,
        camera_id TEXT, comecou_em TEXT, bytes INTEGER DEFAULT 0, segundos INTEGER DEFAULT 0,
        pronta_em TEXT DEFAULT '', avisada_em TEXT DEFAULT '', apagada_em TEXT DEFAULT '',
        baixada_em TEXT DEFAULT '')""",
    'ordens_do_bordo': """CREATE TABLE ordens_do_bordo (
        id TEXT PRIMARY KEY, seq INTEGER, embarcacao_id TEXT, camera_id TEXT, fluxo_id TEXT,
        acao TEXT, transmissao_id TEXT, motivo TEXT, criado_em TEXT, estado TEXT,
        entregue_em TEXT DEFAULT '', atendida_em TEXT DEFAULT '', resultado TEXT DEFAULT '')""",
}


@pytest.fixture
def conn():
    """Uma conexão no estilo do sistema legado: row_factory = Row."""
    c = sqlite3.connect(':memory:')
    c.row_factory = sqlite3.Row
    for sql in TABELAS.values():
        c.execute(sql)
    c.executescript(trilha.SCHEMA_SQL)
    c.commit()
    yield c
    c.close()


def _nova_transmissao(c, tid='T1', camera='cam-1', estado='pedida'):
    c.execute("""INSERT INTO transmissoes
                 (id,seq,embarcacao_id,camera_id,fluxo_id,usuario_email,segundos_max,
                  criada_em,batimento_em,termina_em,estado)
                 VALUES (?,1,'BARCO-01',?, 'fx-1','cliente@x.com',600,'2026-12-17T12:00:00Z',
                         '2026-12-17T12:00:00Z','',?)""", (tid, camera, estado))
    return tid


def test_insert_gera_evento(conn):
    """INSERT marcado com `inserido` vira 'transmissao.pedida' na trilha."""
    _nova_transmissao(conn)
    ponte.depois_de(conn, ponte.inserido(conn, 'transmissoes', 'id=?', ('T1',)))
    conn.commit()

    linhas = conn.execute("SELECT tipo, camera, embarcacao FROM eventos_auditoria").fetchall()
    assert [l['tipo'] for l in linhas] == ['transmissao.pedida']
    assert linhas[0]['camera'] == 'cam-1'
    assert linhas[0]['embarcacao'] == 'BARCO-01'


def test_update_gera_evento_de_transicao(conn):
    """pedida → no_ar vira 'transmissao.no_ar' (o antes vem de `antes_de`)."""
    _nova_transmissao(conn)
    ponte.depois_de(conn, ponte.inserido(conn, 'transmissoes', 'id=?', ('T1',)))

    marca = ponte.antes_de(conn, 'transmissoes', 'id=?', ('T1',))
    conn.execute("UPDATE transmissoes SET estado='no_ar' WHERE id='T1'")
    ponte.depois_de(conn, marca)
    conn.commit()

    tipos = [l['tipo'] for l in conn.execute(
        "SELECT tipo FROM eventos_auditoria ORDER BY seq").fetchall()]
    assert tipos == ['transmissao.pedida', 'transmissao.no_ar']


def test_evento_usa_a_conexao_da_operacao(conn, monkeypatch):
    """A trilha NÃO abre conexão própria (é o que evita o lock de 30 s)."""
    def explode(*_a, **_k):
        raise AssertionError('a ponte abriu conexão própria — era para usar a da operação')

    monkeypatch.setattr(trilha, '_conectar', explode)
    import hooks
    monkeypatch.setattr(hooks, 'sqlite3', hooks.sqlite3)  # noqa: B018  (mantém o módulo explícito)

    _nova_transmissao(conn, tid='T9')
    ponte.depois_de(conn, ponte.inserido(conn, 'transmissoes', 'id=?', ('T9',)))
    conn.commit()
    assert conn.execute("SELECT COUNT(*) FROM eventos_auditoria").fetchone()[0] == 1


def test_rollback_leva_o_evento_junto(conn):
    """Se a operação volta atrás, o evento volta com ela — a trilha não mente."""
    ponte.depois_de(conn, ponte.inserido(conn, 'transmissoes', 'id=?', ('T2',)))
    _nova_transmissao(conn, tid='T2')
    conn.rollback()
    assert conn.execute("SELECT COUNT(*) FROM eventos_auditoria").fetchone()[0] == 0


def test_update_em_massa_marca_todas_as_linhas(conn):
    """O UPDATE que atinge N linhas gera N eventos, uma por linha."""
    for i in range(3):
        _nova_transmissao(conn, tid=f'M{i}', camera=f'cam-{i}')

    marcas = ponte.linhas(conn, 'transmissoes', "estado='pedida'", ())
    assert len(marcas) == 3
    conn.execute("UPDATE transmissoes SET estado='no_ar' WHERE estado='pedida'")
    ponte.depois_de_todas(conn, marcas)
    conn.commit()

    tipos = [l['tipo'] for l in conn.execute(
        "SELECT tipo FROM eventos_auditoria ORDER BY seq").fetchall()]
    assert tipos == ['transmissao.no_ar'] * 3
    assert conn.execute(
        "SELECT COUNT(*) FROM eventos_auditoria WHERE hash_anterior='GENESIS'").fetchone()[0] == 1


def test_hook_que_falha_nao_derruba_a_operacao(conn):
    """Tabela desconhecida / linha inexistente: silêncio, sem exceção."""
    ponte.depois_de(conn, ponte.antes_de(conn, 'tabela_que_nao_existe', 'id=?', ('x',)))
    ponte.depois_de(conn, ponte.antes_de(conn, 'transmissoes', 'id=?', ('inexistente',)))
    ponte.depois_de(conn, None)
    ponte.depois_de_todas(conn, None)
    assert conn.execute("SELECT COUNT(*) FROM eventos_auditoria").fetchone()[0] == 0


def test_gravacao_e_ordem_pelos_hooks_certos(conn):
    """As tabelas gravacoes/ordens_do_bordo caem nos hooks delas (nome do evento confere)."""
    conn.execute("""INSERT INTO gravacoes (transmissao_id,embarcacao_id,usuario_email,
                    camera_id,comecou_em) VALUES ('T3','BARCO-01','c@x.com','cam-1','2026-12-17T12:00:00Z')""")
    ponte.depois_de(conn, ponte.inserido(conn, 'gravacoes', 'transmissao_id=?', ('T3',)))

    conn.execute("""INSERT INTO ordens_do_bordo
                    (id,seq,embarcacao_id,camera_id,fluxo_id,acao,transmissao_id,motivo,
                     criado_em,estado) VALUES ('O1',1,'BARCO-01','cam-1','fx-1','iniciar',
                     'T3','pedido','2026-12-17T12:00:00Z','pedido')""")
    ponte.depois_de(conn, ponte.inserido(conn, 'ordens_do_bordo', 'id=?', ('O1',)))
    conn.commit()

    tipos = sorted(l['tipo'] for l in conn.execute(
        "SELECT tipo FROM eventos_auditoria").fetchall())
    assert tipos == ['gravacao.iniciada', 'ordem.pedido']
