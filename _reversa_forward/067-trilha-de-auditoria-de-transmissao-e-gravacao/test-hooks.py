"""067 — T042: Suíte completa de testes dos hooks de integração.

Cobre T037-T041 (5 hooks) + integração com trilha + cenários de borda.

Uso:
    pytest test-hooks.py -v
"""

import json
import os
import sqlite3
import tempfile
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from trilha import (
    SCHEMA_SQL,
    registrar,
    validar_integridade,
    obter,
)
from hooks import (
    hook_transmissao,
    hook_gravacao,
    hook_ordem_bordo,
    hook_desejo_camera,
    hook_config_bordo,
    instalar_trilha,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def db_path():
    """Banco temporário com schema trilha instalado."""
    tmp = tempfile.mktemp(suffix='.db')
    instalar_trilha(tmp)
    yield tmp
    try:
        os.unlink(tmp)
    except OSError:
        pass


def _iso() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


# ===================================================================
# T037 — Hook transmissoes
# ===================================================================

class TestHookTransmissao:

    def test_insert_gera_pedida(self, db_path):
        """INSERT em transmissoes → evento transmissao.pedida."""
        depois = {
            'id': 'tx-001', 'seq': 1,
            'embarcacao_id': 'barc-01', 'camera_id': 'cam-1',
            'fluxo_id': 'fluxo-abc', 'usuario_email': 'cli@x.com',
            'segundos_max': 300, 'estado': 'pedida',
            'criada_em': _iso(), 'batimento_em': _iso(),
        }
        hook_transmissao(db_path, antes=None, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        assert eventos[0]['tipo'] == 'transmissao.pedida'
        payload = json.loads(eventos[0]['detalhes'])
        assert payload['transmissao_id'] == 'tx-001'
        assert payload['camera_id'] == 'cam-1'
        assert payload['estado'] == 'pedida'

    def test_update_estado_no_ar(self, db_path):
        """UPDATE estado pedida→no_ar → evento transmissao.no_ar."""
        antes = {'id': 'tx-001', 'estado': 'pedida', 'camera_id': 'cam-1',
                 'embarcacao_id': 'barc-01', 'criada_em': _iso()}
        depois = {**antes, 'estado': 'no_ar', 'batimento_em': _iso()}
        hook_transmissao(db_path, antes=antes, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        assert eventos[0]['tipo'] == 'transmissao.no_ar'
        payload = json.loads(eventos[0]['detalhes'])
        assert payload['estado_anterior'] == 'pedida'

    @pytest.mark.parametrize('estado_final', ['encerrada', 'expirada', 'sem_sinal', 'erro'])
    def test_estados_finais(self, db_path, estado_final):
        """Cada estado final gera evento correspondente com duração."""
        antes = {'id': 'tx-001', 'estado': 'no_ar', 'camera_id': 'cam-1',
                 'embarcacao_id': 'barc-01', 'criada_em': '2026-12-17T10:00:00Z'}
        depois = {**antes, 'estado': estado_final,
                  'encerrada_em': '2026-12-17T10:05:00Z', 'motivo': 'teste'}
        hook_transmissao(db_path, antes=antes, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        assert eventos[0]['tipo'] == f'transmissao.{estado_final}'
        payload = json.loads(eventos[0]['detalhes'])
        assert payload['duracao_segundos'] == 300  # 5 min

    def test_batimento_nao_muda_estado(self, db_path):
        """UPDATE só de batimento_em (mesmo estado) → transmissao.batimento."""
        antes = {'id': 'tx-001', 'estado': 'no_ar', 'camera_id': 'cam-1',
                 'embarcacao_id': 'barc-01', 'gravando': 0}
        depois = {**antes, 'batimento_em': _iso(), 'gravando': 1}
        hook_transmissao(db_path, antes=antes, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        assert eventos[0]['tipo'] == 'transmissao.batimento'
        payload = json.loads(eventos[0]['detalhes'])
        assert payload['gravando'] == 1


# ===================================================================
# T038 — Hook gravacoes
# ===================================================================

class TestHookGravacao:

    def test_insert_gera_iniciada(self, db_path):
        """INSERT em gravacoes → evento gravacao.iniciada."""
        depois = {
            'transmissao_id': 'tx-001',
            'embarcacao_id': 'barc-01',
            'usuario_email': 'cli@x.com',
            'camera_id': 'cam-1',
            'comecou_em': _iso(),
        }
        hook_gravacao(db_path, antes=None, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        assert eventos[0]['tipo'] == 'gravacao.iniciada'

    def test_pronta_em_preenchido(self, db_path):
        """UPDATE pronta_em → gravacao.pronta."""
        antes = {'transmissao_id': 'tx-001', 'camera_id': 'cam-1',
                 'embarcacao_id': 'barc-01', 'usuario_email': 'cli@x.com',
                 'pronta_em': '', 'bytes': 0, 'segundos': 0}
        depois = {**antes, 'pronta_em': _iso(), 'bytes': 1024000, 'segundos': 30}
        hook_gravacao(db_path, antes=antes, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        assert eventos[0]['tipo'] == 'gravacao.pronta'
        payload = json.loads(eventos[0]['detalhes'])
        assert payload['bytes'] == 1024000

    def test_todos_os_campos_ciclo_completo(self, db_path):
        """Ciclo completo: iniciada → pronta → avisada → baixada → apagada."""
        base = {'transmissao_id': 'tx-001', 'camera_id': 'cam-1',
                'embarcacao_id': 'barc-01', 'usuario_email': 'cli@x.com'}

        # INSERT
        r1 = {**base, 'comecou_em': _iso(), 'pronta_em': '', 'avisada_em': '',
              'baixada_em': '', 'apagada_em': '', 'bytes': 0, 'segundos': 0}
        hook_gravacao(db_path, antes=None, depois=r1)

        # pronta
        r2 = {**r1, 'pronta_em': _iso(), 'bytes': 2048000, 'segundos': 60}
        hook_gravacao(db_path, antes=r1, depois=r2)

        # avisada
        r3 = {**r2, 'avisada_em': _iso()}
        hook_gravacao(db_path, antes=r2, depois=r3)

        # baixada
        r4 = {**r3, 'baixada_em': _iso()}
        hook_gravacao(db_path, antes=r3, depois=r4)

        # apagada
        r5 = {**r4, 'apagada_em': _iso()}
        hook_gravacao(db_path, antes=r4, depois=r5)

        eventos = obter(db_path=db_path)
        tipos = [e['tipo'] for e in eventos]
        assert tipos == [
            'gravacao.iniciada',
            'gravacao.pronta',
            'gravacao.avisada',
            'gravacao.baixada',
            'gravacao.apagada',
        ]

    def test_campo_vazio_nao_gera_evento(self, db_path):
        """Campo que já estava preenchido não gera novo evento."""
        antes = {'transmissao_id': 'tx-001', 'camera_id': 'cam-1',
                 'embarcacao_id': 'barc-01', 'pronta_em': _iso(), 'bytes': 100}
        depois = {**antes, 'bytes': 200}  # bytes mudou, mas pronta_em já estava
        hook_gravacao(db_path, antes=antes, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 0  # nenhum campo de evento mudou


# ===================================================================
# T039 — Hook ordens_do_bordo
# ===================================================================

class TestHookOrdemBordo:

    def test_insert_gera_pedido(self, db_path):
        """INSERT em ordens_do_bordo → evento ordem.pedido."""
        depois = {
            'id': 'ord-001', 'seq': 1,
            'embarcacao_id': 'barc-01', 'camera_id': 'cam-1',
            'fluxo_id': '', 'acao': 'iniciar',
            'transmissao_id': 'tx-001', 'motivo': 'cliente pediu',
            'estado': 'pedido',
        }
        hook_ordem_bordo(db_path, antes=None, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        assert eventos[0]['tipo'] == 'ordem.pedido'
        payload = json.loads(eventos[0]['detalhes'])
        assert payload['acao'] == 'iniciar'

    @pytest.mark.parametrize('estado', ['entregue', 'atendida', 'erro'])
    def test_transicoes_de_estado(self, db_path, estado):
        """Cada transição de estado gera evento correspondente."""
        antes = {'id': 'ord-001', 'estado': 'pedido', 'camera_id': 'cam-1',
                 'embarcacao_id': 'barc-01', 'acao': 'iniciar'}
        depois = {**antes, 'estado': estado, 'resultado': 'ok'}
        hook_ordem_bordo(db_path, antes=antes, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        assert eventos[0]['tipo'] == f'ordem.{estado}'

    def test_mesmo_estado_ignorado(self, db_path):
        """UPDATE sem mudança de estado não gera evento."""
        antes = {'id': 'ord-001', 'estado': 'pedido', 'camera_id': 'cam-1',
                 'embarcacao_id': 'barc-01', 'resultado': ''}
        depois = {**antes, 'resultado': 'ok'}
        hook_ordem_bordo(db_path, antes=antes, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 0


# ===================================================================
# T040 — Hook desejo_camera
# ===================================================================

class TestHookDesejoCamera:

    def test_insert_liga(self, db_path):
        """INSERT com desejo='ligar' → evento desejo.ligar."""
        depois = {
            'camera_id': 'cam-1', 'embarcacao_id': 'barc-01',
            'desejo': 'ligar', 'versao': 1,
            'motivo': 'cliente na tela', 'transmissao_id': 'tx-001',
            'manual': '',
        }
        hook_desejo_camera(db_path, antes=None, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        assert eventos[0]['tipo'] == 'desejo.ligar'
        payload = json.loads(eventos[0]['detalhes'])
        assert payload['desejo'] == 'ligar'
        assert payload['versao'] == 1

    def test_insert_para(self, db_path):
        """INSERT com desejo='parar' → evento desejo.parar."""
        depois = {
            'camera_id': 'cam-1', 'embarcacao_id': 'barc-01',
            'desejo': 'parar', 'versao': 2,
            'motivo': 'cliente saiu',
            'manual': '',
        }
        hook_desejo_camera(db_path, antes=None, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        assert eventos[0]['tipo'] == 'desejo.parar'

    def test_mudanca_de_desejo(self, db_path):
        """UPDATE desejo parar→ligar → evento desejo.ligar com desejo_anterior."""
        antes = {'camera_id': 'cam-1', 'embarcacao_id': 'barc-01',
                 'desejo': 'parar', 'versao': 1, 'manual': ''}
        depois = {**antes, 'desejo': 'ligar', 'versao': 2}
        hook_desejo_camera(db_path, antes=antes, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        assert eventos[0]['tipo'] == 'desejo.ligar'
        payload = json.loads(eventos[0]['detalhes'])
        assert payload['desejo_anterior'] == 'parar'

    def test_manual_override(self, db_path):
        """Manual mudou → evento desejo.manual_*."""
        antes = {'camera_id': 'cam-1', 'embarcacao_id': 'barc-01',
                 'desejo': 'parar', 'versao': 1, 'manual': ''}
        depois = {**antes, 'manual': 'ligar'}
        hook_desejo_camera(db_path, antes=antes, depois=depois)

        eventos = obter(db_path=db_path)
        tipos = {e['tipo'] for e in eventos}
        assert 'desejo.manual_ligar' in tipos

    def test_sem_mudanca_ignorado(self, db_path):
        """UPDATE sem mudar desejo nem manual não gera evento."""
        antes = {'camera_id': 'cam-1', 'embarcacao_id': 'barc-01',
                 'desejo': 'parar', 'versao': 1, 'manual': ''}
        depois = {**antes, 'versao': 1}
        hook_desejo_camera(db_path, antes=antes, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 0


# ===================================================================
# T041 — Hook config_bordo
# ===================================================================

class TestHookConfigBordo:

    def test_insert_gera_publicada(self, db_path):
        """INSERT em config_bordo → evento config.publicada."""
        depois = {
            'embarcacao_id': 'barc-01', 'camera_id': 'cam-1',
            'chave': 'teto_s', 'valor': '300',
            'versao': 1, 'origem': 'admin@x.com',
        }
        hook_config_bordo(db_path, antes=None, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        assert eventos[0]['tipo'] == 'config.publicada'
        payload = json.loads(eventos[0]['detalhes'])
        assert payload['chave'] == 'teto_s'
        assert payload['valor'] == '300'

    def test_update_valor_gera_publicada(self, db_path):
        """UPDATE com valor diferente → evento config.publicada com valor_anterior."""
        antes = {'embarcacao_id': 'barc-01', 'camera_id': '',
                 'chave': 'teto_s', 'valor': '300',
                 'versao': 1, 'origem': 'admin@x.com'}
        depois = {**antes, 'valor': '600', 'versao': 2}
        hook_config_bordo(db_path, antes=antes, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 1
        payload = json.loads(eventos[0]['detalhes'])
        assert payload['valor_anterior'] == '300'
        assert payload['valor'] == '600'

    def test_mesmo_valor_ignorado(self, db_path):
        """UPDATE com mesmo valor não gera evento."""
        antes = {'embarcacao_id': 'barc-01', 'camera_id': '',
                 'chave': 'teto_s', 'valor': '300', 'versao': 1,
                 'origem': 'admin@x.com'}
        depois = {**antes, 'versao': 2, 'origem': 'outro@x.com'}
        hook_config_bordo(db_path, antes=antes, depois=depois)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 0


# ===================================================================
# T042 — Integração: hooks + trilha + chain integrity
# ===================================================================

class TestIntegracaoCompleta:

    def test_cenario_transmissao_completa(self, db_path):
        """Cenário completo: pedir → no_ar → encerrar com gravação."""
        # 1. Cliente pede transmissão
        r1 = {
            'id': 'tx-001', 'seq': 1,
            'embarcacao_id': 'barc-01', 'camera_id': 'cam-1',
            'fluxo_id': 'fluxo-abc', 'usuario_email': 'cli@x.com',
            'segundos_max': 300, 'estado': 'pedida',
            'criada_em': '2026-12-17T10:00:00Z',
            'batimento_em': '2026-12-17T10:00:00Z',
        }
        hook_transmissao(db_path, antes=None, depois=r1)

        # 2. Gravação inicia
        hook_gravacao(db_path, antes=None, depois={
            'transmissao_id': 'tx-001',
            'embarcacao_id': 'barc-01',
            'usuario_email': 'cli@x.com',
            'camera_id': 'cam-1',
            'comecou_em': '2026-12-17T10:00:05Z',
        })

        # 3. Transmissão vai ao ar
        r2 = {**r1, 'estado': 'no_ar', 'batimento_em': '2026-12-17T10:00:05Z'}
        hook_transmissao(db_path, antes=r1, depois=r2)

        # 4. Ordem de iniciar é criada e atendida
        hook_ordem_bordo(db_path, antes=None, depois={
            'id': 'ord-001', 'seq': 1,
            'embarcacao_id': 'barc-01', 'camera_id': 'cam-1',
            'acao': 'iniciar', 'transmissao_id': 'tx-001',
            'estado': 'pedido',
        })
        hook_ordem_bordo(db_path,
                         antes={'id': 'ord-001', 'estado': 'pedido'},
                         depois={'id': 'ord-001', 'estado': 'atendida',
                                 'acao': 'iniciar', 'resultado': 'ok'})

        # 5. Gravação fica pronta
        r3 = {'transmissao_id': 'tx-001', 'camera_id': 'cam-1',
              'embarcacao_id': 'barc-01', 'usuario_email': 'cli@x.com',
              'pronta_em': '', 'avisada_em': '',
              'baixada_em': '', 'apagada_em': '',
              'bytes': 0, 'segundos': 0}
        r4 = {**r3, 'pronta_em': '2026-12-17T10:02:00Z', 'bytes': 52428800, 'segundos': 120}
        hook_gravacao(db_path, antes=r3, depois=r4)

        # 6. Transmissão encerrada
        r5 = {**r2, 'estado': 'encerrada',
              'encerrada_em': '2026-12-17T10:05:00Z', 'motivo': 'cliente saiu'}
        hook_transmissao(db_path, antes=r2, depois=r5)

        # Verifica: 7 eventos (1 por mudança de estado do cenário), chain íntegra
        eventos = obter(db_path=db_path)
        assert len(eventos) == 7, f"Esperado 7 eventos, got {len(eventos)}"
        tipos = [e['tipo'] for e in eventos]
        assert tipos == [
            'transmissao.pedida',
            'gravacao.iniciada',
            'transmissao.no_ar',
            'ordem.pedido',
            'ordem.atendida',
            'gravacao.pronta',
            'transmissao.encerrada',
        ], f"Ordem inesperada: {tipos}"

        ok, falhas = validar_integridade(db_path=db_path)
        assert ok, f"Chain quebrada: {falhas}"

    def test_chain_integridade_apos_multiplos_hooks(self, db_path):
        """Múltiplos hooks em sequência — hash chain permanece íntegra."""
        # 5 transmissoes em sequência
        for i in range(5):
            antes = None
            depois = {
                'id': f'tx-{i:03d}', 'seq': i + 1,
                'embarcacao_id': 'barc-01', 'camera_id': f'cam-{i}',
                'estado': 'pedida',
                'criada_em': _iso(), 'batimento_em': _iso(),
            }
            hook_transmissao(db_path, antes=antes, depois=depois)

            # Vai ao ar
            antes2 = depois
            depois2 = {**depois, 'estado': 'no_ar'}
            hook_transmissao(db_path, antes=antes2, depois=depois2)

            # Encerra
            antes3 = depois2
            depois3 = {**depois2, 'estado': 'encerrada',
                       'encerrada_em': _iso(), 'motivo': 'fim'}
            hook_transmissao(db_path, antes=antes3, depois=depois3)

        eventos = obter(db_path=db_path)
        assert len(eventos) == 15  # 5 × 3 eventos

        ok, falhas = validar_integridade(db_path=db_path)
        assert ok, f"Chain quebrada apos 5 transmissoes: {falhas}"

    def test_hook_nao_quebra_operacao_em_erro(self, db_path):
        """Hook com erro no registro não propaga exceção (não quebra a operação principal)."""
        # Simula falha no registrar forçando um banco readonly
        ro_path = tempfile.mktemp(suffix='.db')
        instalar_trilha(ro_path)
        # Torna o banco readonly
        os.chmod(ro_path, 0o444)

        # O hook deve logar o erro e não propagar
        try:
            hook_transmissao(ro_path, antes=None, depois={
                'id': 'tx-001', 'estado': 'pedida',
                'camera_id': 'cam-1', 'embarcacao_id': 'barc-01',
            })
            # Se chegou aqui, o hook não quebrou — OK
        except Exception:
            pytest.fail("Hook propagou exceção — deveria logar e seguir")
        finally:
            os.chmod(ro_path, 0o644)
            os.unlink(ro_path)


# ===================================================================
# Teste de instalação do schema
# ===================================================================

class TestInstalarTrilha:

    def test_instalar_cria_tabela(self):
        """instalar_trilha() cria a tabela e os triggers."""
        tmp = tempfile.mktemp(suffix='.db')
        conn = None
        try:
            instalar_trilha(tmp)
            conn = sqlite3.connect(tmp)
            # Tabela existe
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='eventos_auditoria'"
            ).fetchall()
            assert len(rows) == 1
            # Triggers existem
            triggers = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' "
                "AND name LIKE 'trg_eventos_auditoria%'"
            ).fetchall()
            assert len(triggers) == 2
        finally:
            if conn is not None:
                conn.close()
            try:
                os.unlink(tmp)
            except OSError:
                pass

    def test_instalar_idempotente(self):
        """instalar_trilha() pode ser chamada múltiplas vezes."""
        tmp = tempfile.mktemp(suffix='.db')
        try:
            instalar_trilha(tmp)
            instalar_trilha(tmp)
            instalar_trilha(tmp)  # 3x — sem erro
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass