#!/usr/bin/env python3
"""Runner de teste para a suíte de hooks da trilha de auditoria.

Usa unittest (stdlib) — sem dependência externa.
Equivalente a: pytest test-hooks.py -v
"""

import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

# Garante que o diretório atual está no path para importar trilha e hooks
sys.path.insert(0, str(Path(__file__).resolve().parent))

from trilha import registrar, validar_integridade, obter
from hooks import (
    hook_transmissao,
    hook_gravacao,
    hook_ordem_bordo,
    hook_desejo_camera,
    hook_config_bordo,
    instalar_trilha,
)


def _iso() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


class DbMixin:
    """Mixin que fornece db_path fixture via setUp/tearDown."""

    def setUp(self):
        self.db_path = tempfile.mktemp(suffix='.db')
        instalar_trilha(self.db_path)

    def tearDown(self):
        try:
            os.unlink(self.db_path)
        except OSError:
            pass


# ===================================================================
# T037 — Hook transmissoes
# ===================================================================

class TestHookTransmissao(DbMixin, unittest.TestCase):

    def test_insert_gera_pedida(self):
        """INSERT em transmissoes → evento transmissao.pedida."""
        depois = {
            'id': 'tx-001', 'seq': 1,
            'embarcacao_id': 'barc-01', 'camera_id': 'cam-1',
            'fluxo_id': 'fluxo-abc', 'usuario_email': 'cli@x.com',
            'segundos_max': 300, 'estado': 'pedida',
            'criada_em': _iso(), 'batimento_em': _iso(),
        }
        hook_transmissao(self.db_path, antes=None, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]['tipo'], 'transmissao.pedida')
        payload = json.loads(eventos[0]['payload'])
        self.assertEqual(payload['transmissao_id'], 'tx-001')
        self.assertEqual(payload['estado'], 'pedida')

    def test_update_estado_no_ar(self):
        """UPDATE estado pedida→no_ar → evento transmissao.no_ar."""
        antes = {'id': 'tx-001', 'estado': 'pedida', 'camera_id': 'cam-1',
                 'embarcacao_id': 'barc-01', 'criada_em': _iso()}
        depois = {**antes, 'estado': 'no_ar', 'batimento_em': _iso()}
        hook_transmissao(self.db_path, antes=antes, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]['tipo'], 'transmissao.no_ar')

    def test_estado_encerrada_com_duracao(self):
        """Estado final encerrada inclui duracao_segundos."""
        antes = {'id': 'tx-001', 'estado': 'no_ar', 'camera_id': 'cam-1',
                 'embarcacao_id': 'barc-01', 'criada_em': '2026-12-17T10:00:00Z'}
        depois = {**antes, 'estado': 'encerrada',
                  'encerrada_em': '2026-12-17T10:05:00Z', 'motivo': 'fim'}
        hook_transmissao(self.db_path, antes=antes, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 1)
        payload = json.loads(eventos[0]['payload'])
        self.assertEqual(payload['duracao_segundos'], 300)

    def test_batimento(self):
        """UPDATE só de batimento_em → transmissao.batimento."""
        antes = {'id': 'tx-001', 'estado': 'no_ar', 'camera_id': 'cam-1',
                 'embarcacao_id': 'barc-01', 'gravando': 0}
        depois = {**antes, 'batimento_em': _iso(), 'gravando': 1}
        hook_transmissao(self.db_path, antes=antes, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]['tipo'], 'transmissao.batimento')


# ===================================================================
# T038 — Hook gravacoes
# ===================================================================

class TestHookGravacao(DbMixin, unittest.TestCase):

    def test_insert_gera_iniciada(self):
        """INSERT em gravacoes → evento gravacao.iniciada."""
        depois = {
            'transmissao_id': 'tx-001',
            'embarcacao_id': 'barc-01',
            'usuario_email': 'cli@x.com',
            'camera_id': 'cam-1',
            'comecou_em': _iso(),
        }
        hook_gravacao(self.db_path, antes=None, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]['tipo'], 'gravacao.iniciada')

    def test_ciclo_completo(self):
        """Ciclo completo: iniciada → pronta → avisada → baixada → apagada."""
        base = {'transmissao_id': 'tx-001', 'camera_id': 'cam-1',
                'embarcacao_id': 'barc-01', 'usuario_email': 'cli@x.com'}

        r1 = {**base, 'comecou_em': _iso(), 'pronta_em': '', 'avisada_em': '',
              'baixada_em': '', 'apagada_em': '', 'bytes': 0, 'segundos': 0}
        hook_gravacao(self.db_path, antes=None, depois=r1)

        r2 = {**r1, 'pronta_em': _iso(), 'bytes': 2048000, 'segundos': 60}
        hook_gravacao(self.db_path, antes=r1, depois=r2)

        r3 = {**r2, 'avisada_em': _iso()}
        hook_gravacao(self.db_path, antes=r2, depois=r3)

        r4 = {**r3, 'baixada_em': _iso()}
        hook_gravacao(self.db_path, antes=r3, depois=r4)

        r5 = {**r4, 'apagada_em': _iso()}
        hook_gravacao(self.db_path, antes=r4, depois=r5)

        eventos = obter(db_path=self.db_path)
        tipos = [e['tipo'] for e in eventos]
        self.assertEqual(tipos, [
            'gravacao.iniciada',
            'gravacao.pronta',
            'gravacao.avisada',
            'gravacao.baixada',
            'gravacao.apagada',
        ])

    def test_campo_ja_preenchido_ignorado(self):
        """Campo já preenchido não gera novo evento."""
        antes = {'transmissao_id': 'tx-001', 'camera_id': 'cam-1',
                 'embarcacao_id': 'barc-01', 'pronta_em': _iso(), 'bytes': 100}
        depois = {**antes, 'bytes': 200}
        hook_gravacao(self.db_path, antes=antes, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 0)


# ===================================================================
# T039 — Hook ordens_do_bordo
# ===================================================================

class TestHookOrdemBordo(DbMixin, unittest.TestCase):

    def test_insert_gera_pedido(self):
        """INSERT → ordem.pedido."""
        depois = {
            'id': 'ord-001', 'seq': 1,
            'embarcacao_id': 'barc-01', 'camera_id': 'cam-1',
            'acao': 'iniciar', 'transmissao_id': 'tx-001',
            'motivo': 'cliente pediu', 'estado': 'pedido',
        }
        hook_ordem_bordo(self.db_path, antes=None, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]['tipo'], 'ordem.pedido')

    def test_transicoes(self):
        """Cada transição de estado gera evento."""
        for estado in ('entregue', 'atendida', 'erro'):
            self.tearDown()
            self.setUp()

            antes = {'id': 'ord-001', 'estado': 'pedido', 'camera_id': 'cam-1',
                     'embarcacao_id': 'barc-01', 'acao': 'iniciar'}
            depois = {**antes, 'estado': estado, 'resultado': 'ok'}
            hook_ordem_bordo(self.db_path, antes=antes, depois=depois)

            eventos = obter(db_path=self.db_path)
            self.assertEqual(len(eventos), 1)
            self.assertEqual(eventos[0]['tipo'], f'ordem.{estado}')

    def test_mesmo_estado_ignorado(self):
        """UPDATE sem mudança de estado não gera evento."""
        antes = {'id': 'ord-001', 'estado': 'pedido', 'camera_id': 'cam-1',
                 'embarcacao_id': 'barc-01', 'resultado': ''}
        depois = {**antes, 'resultado': 'ok'}
        hook_ordem_bordo(self.db_path, antes=antes, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 0)


# ===================================================================
# T040 — Hook desejo_camera
# ===================================================================

class TestHookDesejoCamera(DbMixin, unittest.TestCase):

    def test_insert_liga(self):
        """INSERT desejo='ligar' → desejo.ligar."""
        depois = {
            'camera_id': 'cam-1', 'embarcacao_id': 'barc-01',
            'desejo': 'ligar', 'versao': 1,
            'motivo': 'cliente na tela', 'transmissao_id': 'tx-001',
            'manual': '',
        }
        hook_desejo_camera(self.db_path, antes=None, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]['tipo'], 'desejo.ligar')

    def test_insert_para(self):
        """INSERT desejo='parar' → desejo.parar."""
        depois = {
            'camera_id': 'cam-1', 'embarcacao_id': 'barc-01',
            'desejo': 'parar', 'versao': 2,
            'motivo': 'cliente saiu', 'manual': '',
        }
        hook_desejo_camera(self.db_path, antes=None, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]['tipo'], 'desejo.parar')

    def test_mudanca_com_anterior(self):
        """UPDATE parar→ligar inclui desejo_anterior."""
        antes = {'camera_id': 'cam-1', 'embarcacao_id': 'barc-01',
                 'desejo': 'parar', 'versao': 1, 'manual': ''}
        depois = {**antes, 'desejo': 'ligar', 'versao': 2}
        hook_desejo_camera(self.db_path, antes=antes, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 1)
        payload = json.loads(eventos[0]['payload'])
        self.assertEqual(payload['desejo_anterior'], 'parar')

    def test_manual_override(self):
        """Manual mudou → desejo.manual_*."""
        antes = {'camera_id': 'cam-1', 'embarcacao_id': 'barc-01',
                 'desejo': 'parar', 'versao': 1, 'manual': ''}
        depois = {**antes, 'manual': 'ligar'}
        hook_desejo_camera(self.db_path, antes=antes, depois=depois)

        eventos = obter(db_path=self.db_path)
        tipos = {e['tipo'] for e in eventos}
        self.assertIn('desejo.manual_ligar', tipos)

    def test_sem_mudanca_ignorado(self):
        """UPDATE sem mudar desejo nem manual não gera evento."""
        antes = {'camera_id': 'cam-1', 'embarcacao_id': 'barc-01',
                 'desejo': 'parar', 'versao': 1, 'manual': ''}
        depois = {**antes}
        hook_desejo_camera(self.db_path, antes=antes, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 0)


# ===================================================================
# T041 — Hook config_bordo
# ===================================================================

class TestHookConfigBordo(DbMixin, unittest.TestCase):

    def test_insert_gera_publicada(self):
        """INSERT → config.publicada."""
        depois = {
            'embarcacao_id': 'barc-01', 'camera_id': 'cam-1',
            'chave': 'teto_s', 'valor': '300',
            'versao': 1, 'origem': 'admin@x.com',
        }
        hook_config_bordo(self.db_path, antes=None, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]['tipo'], 'config.publicada')

    def test_update_valor_com_anterior(self):
        """UPDATE valor diferente inclui valor_anterior."""
        antes = {'embarcacao_id': 'barc-01', 'camera_id': '',
                 'chave': 'teto_s', 'valor': '300',
                 'versao': 1, 'origem': 'admin@x.com'}
        depois = {**antes, 'valor': '600', 'versao': 2}
        hook_config_bordo(self.db_path, antes=antes, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 1)
        payload = json.loads(eventos[0]['payload'])
        self.assertEqual(payload['valor_anterior'], '300')
        self.assertEqual(payload['valor'], '600')

    def test_mesmo_valor_ignorado(self):
        """UPDATE mesmo valor não gera evento."""
        antes = {'embarcacao_id': 'barc-01', 'camera_id': '',
                 'chave': 'teto_s', 'valor': '300', 'versao': 1,
                 'origem': 'admin@x.com'}
        depois = {**antes, 'versao': 2, 'origem': 'outro@x.com'}
        hook_config_bordo(self.db_path, antes=antes, depois=depois)

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 0)


# ===================================================================
# T042 — Integração completa
# ===================================================================

class TestIntegracaoCompleta(DbMixin, unittest.TestCase):

    def test_cenario_transmissao_completa(self):
        """Cenário completo: pedir → no_ar → encerrar com gravação e ordem."""
        # 1. Cliente pede transmissão
        r1 = {
            'id': 'tx-001', 'seq': 1,
            'embarcacao_id': 'barc-01', 'camera_id': 'cam-1',
            'fluxo_id': 'fluxo-abc', 'usuario_email': 'cli@x.com',
            'segundos_max': 300, 'estado': 'pedida',
            'criada_em': '2026-12-17T10:00:00Z',
            'batimento_em': '2026-12-17T10:00:00Z',
        }
        hook_transmissao(self.db_path, antes=None, depois=r1)

        # 2. Gravação inicia
        hook_gravacao(self.db_path, antes=None, depois={
            'transmissao_id': 'tx-001',
            'embarcacao_id': 'barc-01',
            'usuario_email': 'cli@x.com',
            'camera_id': 'cam-1',
            'comecou_em': '2026-12-17T10:00:05Z',
        })

        # 3. Transmissão vai ao ar
        r2 = {**r1, 'estado': 'no_ar', 'batimento_em': '2026-12-17T10:00:05Z'}
        hook_transmissao(self.db_path, antes=r1, depois=r2)

        # 4. Ordem de iniciar é criada e atendida
        hook_ordem_bordo(self.db_path, antes=None, depois={
            'id': 'ord-001', 'seq': 1,
            'embarcacao_id': 'barc-01', 'camera_id': 'cam-1',
            'acao': 'iniciar', 'transmissao_id': 'tx-001',
            'estado': 'pedido',
        })
        hook_ordem_bordo(self.db_path,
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
        hook_gravacao(self.db_path, antes=r3, depois=r4)

        # 6. Transmissão encerrada
        r5 = {**r2, 'estado': 'encerrada',
              'encerrada_em': '2026-12-17T10:05:00Z', 'motivo': 'cliente saiu'}
        hook_transmissao(self.db_path, antes=r2, depois=r5)

        # Verifica: 7 eventos, chain íntegra
        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 7)
        tipos = [e['tipo'] for e in eventos]
        self.assertEqual(tipos, [
            'transmissao.pedida',
            'gravacao.iniciada',
            'transmissao.no_ar',
            'ordem.pedido',
            'ordem.atendida',
            'gravacao.pronta',
            'transmissao.encerrada',
        ])

        ok, falhas = validar_integridade(db_path=self.db_path)
        self.assertTrue(ok, f"Chain quebrada: {falhas}")

    def test_chain_apos_multiplas_transmissoes(self):
        """5 transmissoes em sequência — chain íntegra."""
        for i in range(5):
            antes = None
            depois = {
                'id': f'tx-{i:03d}', 'seq': i + 1,
                'embarcacao_id': 'barc-01', 'camera_id': f'cam-{i}',
                'estado': 'pedida',
                'criada_em': _iso(), 'batimento_em': _iso(),
            }
            hook_transmissao(self.db_path, antes=antes, depois=depois)
            hook_transmissao(self.db_path, antes=depois,
                             depois={**depois, 'estado': 'no_ar'})
            hook_transmissao(self.db_path,
                             antes={**depois, 'estado': 'no_ar'},
                             depois={**depois, 'estado': 'encerrada',
                                     'encerrada_em': _iso(), 'motivo': 'fim'})

        eventos = obter(db_path=self.db_path)
        self.assertEqual(len(eventos), 15)

        ok, falhas = validar_integridade(db_path=self.db_path)
        self.assertTrue(ok, f"Chain quebrada: {falhas}")

    def test_hook_nao_propaga_erro(self):
        """Hook com erro no registro não quebra a operação principal."""
        ro_path = tempfile.mktemp(suffix='.db')
        try:
            instalar_trilha(ro_path)
            os.chmod(ro_path, 0o444)

            try:
                hook_transmissao(ro_path, antes=None, depois={
                    'id': 'tx-001', 'estado': 'pedida',
                    'camera_id': 'cam-1', 'embarcacao_id': 'barc-01',
                })
            except Exception:
                self.fail("Hook propagou exceção — deveria logar e seguir")
        finally:
            os.chmod(ro_path, 0o644)
            os.unlink(ro_path)


# ===================================================================
# Teste de instalação
# ===================================================================

class TestInstalarTrilha(unittest.TestCase):

    def test_instalar_cria_tabela(self):
        """instalar_trilha() cria a tabela e triggers."""
        tmp = tempfile.mktemp(suffix='.db')
        try:
            instalar_trilha(tmp)
            conn = sqlite3.connect(tmp)
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='trilha_auditoria'"
            ).fetchall()
            self.assertEqual(len(rows), 1)
            triggers = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'trg_trilha%'"
            ).fetchall()
            self.assertEqual(len(triggers), 2)
            conn.close()
        finally:
            os.unlink(tmp)

    def test_instalar_idempotente(self):
        """instalar_trilha() pode ser chamada múltiplas vezes."""
        tmp = tempfile.mktemp(suffix='.db')
        try:
            instalar_trilha(tmp)
            instalar_trilha(tmp)
            instalar_trilha(tmp)  # 3x
        finally:
            os.unlink(tmp)


# ===================================================================
# Main
# ===================================================================

if __name__ == '__main__':
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Ordem: testes individuais primeiro, integração no final
    for cls in [TestInstalarTrilha,
                TestHookTransmissao,
                TestHookGravacao,
                TestHookOrdemBordo,
                TestHookDesejoCamera,
                TestHookConfigBordo,
                TestIntegracaoCompleta]:
        suite.addTests(loader.loadTestsFromTestCase(cls))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)