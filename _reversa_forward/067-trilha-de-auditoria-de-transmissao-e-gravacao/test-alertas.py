"""
067 — T016 a T025: provas dos alertas (Fase 3) e das rotas de auto-reparo (T026-T028).

Cenários:
  T022 — lacuna de tempo artificial → alerta dispara (e o limite é respeitado)
  T023 — evento órfão (transmissão sem ordem / ordem sem transmissão) → alerta dispara
  T024 — contagem por severidade confere e a rota /api/trilha/alertas devolve o mesmo
  T025 — reconciliação periódica: alerta some depois do reparo (e a passagem fica na trilha)
  T026 — POST /api/trilha/reparar (quebrada → 200/reparado · íntegra → 409)
  T027 — GET  /api/trilha/sincronizar (sem hash → 400 · com hash → 200 + fragmentos)
  T028 — GET  /api/trilha/fragmento (sem depois_de → 400 · com → 200)

Uso:
    pytest test-alertas.py -v
"""

from __future__ import annotations

import json
import os
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve().parent
os.chdir(str(_HERE))
sys.path.insert(0, str(_HERE))

from trilha import (  # noqa: E402
    EVENTO_ALERTAS,
    ReconciliacaoAlertas,
    _conectar,
    detectar_orfaos,
    obter,
    registrar,
    reparar,
    validar_integridade,
    validar_lacunas,
    verificar_alertas,
)
from audit.cadeia_datas import inserir_com_data  # noqa: E402
from rotas import TrilhaHandler  # noqa: E402

T0 = datetime(2026, 12, 17, 10, 0, 0, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Fixtures e utilidades
# ---------------------------------------------------------------------------

@pytest.fixture
def db_path():
    tmp = tempfile.mktemp(suffix='.db')
    yield tmp
    for sufixo in ('', '-wal', '-shm'):
        try:
            os.unlink(tmp + sufixo)
        except OSError:
            pass


def _fechar(con):
    con.commit()
    con.close()


@pytest.fixture
def db_com_lacuna(db_path):
    """Cadeia íntegra com um buraco de 40 min no meio (lacuna > 900s)."""
    con = _conectar(db_path)
    inserir_com_data(con, 'transmissao.pedida', 'terra', T0, sessao='S-1')
    inserir_com_data(con, 'transmissao.no_ar', 'bordo', T0 + timedelta(seconds=4), sessao='S-1')
    inserir_com_data(con, 'ordem.pedido', 'terra', T0 + timedelta(seconds=5), sessao='S-1')
    inserir_com_data(con, 'transmissao.encerrada', 'terra', T0 + timedelta(minutes=40), sessao='S-1')
    _fechar(con)
    return db_path


@pytest.fixture
def db_com_orfaos(db_path):
    """Três sessões: uma completa, uma só com transmissão, uma só com ordem."""
    con = _conectar(db_path)
    # S-1 completa (transmissão + ordem)
    inserir_com_data(con, 'transmissao.pedida', 'terra', T0, sessao='S-1')
    inserir_com_data(con, 'transmissao.no_ar', 'bordo', T0 + timedelta(seconds=3), sessao='S-1')
    inserir_com_data(con, 'ordem.pedido', 'terra', T0 + timedelta(seconds=4), sessao='S-1')
    # S-2 sem ordem
    inserir_com_data(con, 'transmissao.pedida', 'terra', T0 + timedelta(minutes=1), sessao='S-2')
    # S-3 sem transmissão
    inserir_com_data(con, 'ordem.atendida', 'bordo', T0 + timedelta(minutes=2), sessao='S-3')
    # sem sessão (não conta como órfão)
    inserir_com_data(con, 'admin.config', 'terra', T0 + timedelta(minutes=3))
    _fechar(con)
    return db_path


@pytest.fixture
def db_quebrado(db_path):
    """Cadeia com um evento do MEIO apagado (o furo que a Fase 2 fechou)."""
    for i in range(6):
        registrar(f'teste.quebra.{i}', 'terra' if i % 2 == 0 else 'bordo',
                  detalhes=json.dumps({'i': i}), db_path=db_path)
    con = _conectar(db_path)
    meio = con.execute(
        "SELECT id FROM eventos_auditoria ORDER BY rowid LIMIT 1 OFFSET 3").fetchone()['id']
    con.execute("DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_delete")
    con.execute("DELETE FROM eventos_auditoria WHERE id = ?", (meio,))
    con.execute("""CREATE TRIGGER trg_eventos_auditoria_no_delete
                   BEFORE DELETE ON eventos_auditoria
                   BEGIN SELECT RAISE(ABORT, 'eventos_auditoria e append-only'); END""")
    _fechar(con)
    return db_path


@contextmanager
def servidor(db_path):
    """Sobe o servidor real da trilha numa porta livre apontando para db_path."""
    from rotas import DEFAULT_DB_PATH
    sock = socket.socket()
    sock.bind(('127.0.0.1', 0))
    porta = sock.getsockname()[1]
    sock.close()

    TrilhaHandler.db_path = db_path
    srv = ThreadingHTTPServer(('127.0.0.1', porta), TrilhaHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.2)
    try:
        yield f'http://127.0.0.1:{porta}'
    finally:
        srv.shutdown()
        srv.server_close()
        TrilhaHandler.db_path = DEFAULT_DB_PATH


def pedir(url, metodo='GET', corpo=None):
    """Faz a chamada e devolve (status, corpo). 4xx/5xx vêm como json também."""
    dados = json.dumps(corpo).encode('utf-8') if corpo is not None else None
    req = urllib.request.Request(url, data=dados, method=metodo)
    if dados:
        req.add_header('Content-Type', 'application/json')
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            texto = r.read().decode('utf-8')
            status = r.status
    except urllib.error.HTTPError as e:
        texto = e.read().decode('utf-8')
        status = e.code
    try:
        return status, json.loads(texto)
    except json.JSONDecodeError:
        return status, texto


# ---------------------------------------------------------------------------
# T022 — lacuna
# ---------------------------------------------------------------------------

def test_T022_lacuna_detectada(db_com_lacuna):
    """O buraco de 40 min entre duas entradas vira lacuna de 2400s."""
    lacunas = validar_lacunas(db_path=db_com_lacuna)
    assert len(lacunas) == 1, f"esperava 1 lacuna, veio {lacunas}"
    buraco = lacunas[0]
    # 40 min entre os carimbos, menos os 5 s que o evento anterior já andou
    assert buraco['segundos'] == pytest.approx(2395, abs=1)
    assert buraco['tipo_antes'] == 'ordem.pedido'
    assert buraco['tipo_depois'] == 'transmissao.encerrada'
    assert buraco['de'] < buraco['para']


def test_T022_limite_e_respeitado(db_com_lacuna):
    """Com limite acima do buraco, nada é alarmado."""
    assert validar_lacunas(db_path=db_com_lacuna, limite_segundos=3600) == []


def test_T022_verificar_alertas_traz_a_lacuna(db_com_lacuna):
    estado = verificar_alertas(db_path=db_com_lacuna)
    tipos = [a['tipo'] for a in estado['alertas']]
    assert tipos == ['lacuna'], f"esperava só a lacuna, veio {tipos}"
    alerta = estado['alertas'][0]
    assert alerta['severidade'] == 'aviso'
    assert estado['por_severidade']['aviso'] == 1
    assert estado['por_severidade']['erro'] == 0


def test_T022_cadeia_sem_buraco_nao_alarma(db_path):
    """Eventos com segundos de diferença não geram lacuna."""
    con = _conectar(db_path)
    for i in range(4):
        inserir_com_data(con, 'teste.curto.' + str(i), 'terra', T0 + timedelta(seconds=i * 5))
    _fechar(con)
    assert validar_lacunas(db_path=db_path) == []


# ---------------------------------------------------------------------------
# T023 — evento órfão
# ---------------------------------------------------------------------------

def test_T023_orfaos_nas_duas_direcoes(db_com_orfaos):
    orfaos = detectar_orfaos(db_path=db_com_orfaos)
    por_sessao = {o['sessao']: o for o in orfaos}
    assert set(por_sessao) == {'S-2', 'S-3'}, f"veio {sorted(por_sessao)}"
    assert por_sessao['S-2']['motivo'] == 'transmissao_sem_ordem'
    assert por_sessao['S-3']['motivo'] == 'ordem_sem_transmissao'
    assert por_sessao['S-3']['tipo'] == 'ordem.atendida'


def test_T023_sessao_completa_e_sem_sessao_nao_alarmam(db_com_orfaos):
    """S-1 tem o par, e o evento sem sessão não entra na conta."""
    orfaos = detectar_orfaos(db_path=db_com_orfaos)
    assert 'S-1' not in [o['sessao'] for o in orfaos]
    assert all(o['sessao'] for o in orfaos)


def test_T023_verificar_alertas_traz_os_orfaos(db_com_orfaos):
    estado = verificar_alertas(db_path=db_com_orfaos)
    tipos = sorted(a['tipo'] for a in estado['alertas'])
    assert tipos == ['evento_orfao', 'evento_orfao']
    assert estado['por_severidade']['aviso'] == 2


# ---------------------------------------------------------------------------
# T024 — contagem do widget confere (e a rota devolve o mesmo)
# ---------------------------------------------------------------------------

def test_T024_contagem_por_severidade_confere(db_quebrado):
    estado = verificar_alertas(db_path=db_quebrado)
    assert estado['total'] == len(estado['alertas'])
    contagem = {'erro': 0, 'aviso': 0, 'info': 0}
    for alerta in estado['alertas']:
        contagem[alerta['severidade']] += 1
        assert alerta['id'] and alerta['titulo'] and alerta['tipo']
    assert estado['por_severidade'] == contagem
    assert estado['por_severidade']['erro'] >= 1


def test_T024_rota_alertas_confere_com_a_funcao(db_quebrado):
    esperado = verificar_alertas(db_path=db_quebrado)
    with servidor(db_quebrado) as url:
        status, dados = pedir(url + '/api/trilha/alertas')
    assert status == 200
    assert dados['total'] == esperado['total']
    assert dados['por_severidade'] == esperado['por_severidade']
    assert [a['id'] for a in dados['alertas']] == [a['id'] for a in esperado['alertas']]


def test_T024_rota_alertas_aceita_lacuna_segundos(db_com_lacuna):
    with servidor(db_com_lacuna) as url:
        status_curto, dados_curto = pedir(url + '/api/trilha/alertas?lacuna_segundos=3600')
        status_longo, dados_longo = pedir(url + '/api/trilha/alertas?lacuna_segundos=60')
    assert (status_curto, status_longo) == (200, 200)
    assert dados_curto['total'] == 0
    assert dados_longo['total'] == 1
    assert dados_longo['alertas'][0]['tipo'] == 'lacuna'


# ---------------------------------------------------------------------------
# T025 — reconciliação periódica: o alerta some depois do reparo
# ---------------------------------------------------------------------------

def test_T025_alerta_some_apos_o_reparo(db_quebrado):
    rec = ReconciliacaoAlertas(db_path=db_quebrado, intervalo=60)

    primeiro = rec.rodar_uma_vez()
    assert [a['tipo'] for a in primeiro['alertas']] == ['chain_quebrada']
    assert primeiro['por_severidade']['erro'] == 1

    # a passada que achou alerta ficou registrada na própria trilha
    marcadores = obter(tipo=EVENTO_ALERTAS, db_path=db_quebrado)
    assert len(marcadores) == 1, f"a reconciliação deveria ter registrado 1 marco, veio {len(marcadores)}"
    assert json.loads(marcadores[0]['detalhes'])['ids'] == ['chain-quebrada']

    assert reparar(db_path=db_quebrado)['reparado'] is True

    segundo = rec.rodar_uma_vez()
    assert segundo['total'] == 0, f"o alerta deveria ter sumido: {segundo['alertas']}"

    # ... e a queda também foi registrada (o histórico dos alertas é auditável)
    marcadores = obter(tipo=EVENTO_ALERTAS, db_path=db_quebrado)
    assert len(marcadores) == 2
    assert json.loads(marcadores[-1]['detalhes'])['ids'] == []


def test_T025_passada_sem_mudanca_nao_polui_a_trilha(db_quebrado):
    rec = ReconciliacaoAlertas(db_path=db_quebrado, intervalo=60)
    rec.rodar_uma_vez()
    antes = len(obter(tipo=EVENTO_ALERTAS, db_path=db_quebrado))
    rec.rodar_uma_vez()  # nada mudou
    depois = len(obter(tipo=EVENTO_ALERTAS, db_path=db_quebrado))
    assert antes == depois == 1, f"marcadores: {antes} -> {depois}"


def test_T025_reconciliacao_nao_alarma_de_si_mesma(db_quebrado):
    """Os marcadores da trilha não podem virar lacuna nem órfão."""
    rec = ReconciliacaoAlertas(db_path=db_quebrado, intervalo=60)
    reparar(db_path=db_quebrado)
    for _ in range(3):
        rec.rodar_uma_vez()
    estado = verificar_alertas(db_path=db_quebrado)
    assert estado['total'] == 0, f"a reconciliação gerou alerta sozinha: {estado['alertas']}"


# ---------------------------------------------------------------------------
# T026 a T028 — rotas de auto-reparo
# ---------------------------------------------------------------------------

def test_T026_rota_reparar_repara_a_chain(db_quebrado):
    ok_antes, falhas_antes = validar_integridade(db_path=db_quebrado)
    assert not ok_antes and falhas_antes

    with servidor(db_quebrado) as url:
        status, dados = pedir(url + '/api/trilha/reparar', metodo='POST', corpo={})

    assert status == 200, dados
    assert dados['reparado'] is True
    assert dados['total_reparado'] >= 1
    assert dados['quebras_originais']
    assert validar_integridade(db_path=db_quebrado)[0] is True


def test_T026_rota_reparar_em_chain_integra_devolve_409(db_com_lacuna):
    with servidor(db_com_lacuna) as url:
        status, dados = pedir(url + '/api/trilha/reparar', metodo='POST', corpo={})
    assert status == 409, dados
    assert dados['reparado'] is False


def test_T027_rota_sincronizar_exige_ultimo_hash(db_com_lacuna):
    with servidor(db_com_lacuna) as url:
        status, dados = pedir(url + '/api/trilha/sincronizar')
    assert status == 400
    assert 'ultimo_hash' in dados['erro']


def test_T027_rota_sincronizar_devolve_fragmentos(db_com_lacuna):
    with servidor(db_com_lacuna) as url:
        status, dados = pedir(url + '/api/trilha/sincronizar?ultimo_hash=GENESIS&limite=2')
        assert status == 200, dados
        assert len(dados['fragmentos']) == 2
        assert dados['ha_mais'] is True
        assert dados['ultimo_hash_terra']

        status2, dados2 = pedir(url + '/api/trilha/sincronizar?ultimo_hash=GENESIS')
    assert status2 == 200
    assert len(dados2['fragmentos']) == 4
    assert dados2['ha_mais'] is False
    # os fragmentos vêm encadeados e conferem com a trilha servida
    assert dados2['fragmentos'][0]['hash_anterior'] == 'GENESIS'
    assert dados2['fragmentos'][1]['hash_anterior'] == dados2['fragmentos'][0]['hash']


def test_T028_rota_fragmento_exige_depois_de(db_com_lacuna):
    with servidor(db_com_lacuna) as url:
        status, dados = pedir(url + '/api/trilha/fragmento')
    assert status == 400
    assert 'depois_de' in dados['erro']


def test_T028_rota_fragmento_devolve_a_partir_do_hash(db_com_lacuna):
    from trilha import obter as _obter
    eventos = _obter(db_path=db_com_lacuna, limite=None, desc=False)
    marco = eventos[0]['hash']

    with servidor(db_com_lacuna) as url:
        status, dados = pedir(url + '/api/trilha/fragmento?depois_de=' + marco)
    assert status == 200, dados
    assert [f['id'] for f in dados['fragmentos']] == [e['id'] for e in eventos[1:]]
