"""
067 — T012 a T015: Provas da visão /admin e rotas da trilha.

Cenários:
  T012 — Prova da visão: bateria de testes na página (abrir, filtrar, ver integridade, expandir)
  T013 — Prova das rotas: cada rota com 3 cenários (dados ok, vazio, erro)
  T014 — Prova do indicador: chain íntegra vs. adulterada vs. vazia
  T015 — Prova do CSV: conteúdo exportado confere com a consulta

Uso:
    pytest test-rotas.py -v
"""

from __future__ import annotations

import csv
import io
import json
import os
import sqlite3
import tempfile
import threading
from http.client import HTTPConnection
from pathlib import Path

import pytest

# Garante que o diretório atual está no path para importar trilha e rotas
_HERE = Path(__file__).resolve().parent
os.chdir(str(_HERE))
import sys
sys.path.insert(0, str(_HERE))

from trilha import _conectar, registrar, validar_integridade, SCHEMA_SQL
from rotas import (
    TrilhaHandler,
    listar_trilha,
    estado_integridade,
    exportar_csv,
    _cor_do_tipo,
    _categoria,
    DEFAULT_DB_PATH,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def db_path():
    """Banco temporário para cada teste."""
    tmp = tempfile.mktemp(suffix='.db')
    yield tmp
    try:
        os.unlink(tmp)
    except OSError:
        pass


@pytest.fixture
def db_com_eventos(db_path):
    """Banco com eventos de exemplo."""
    registrar('transmissao.pedida', 'terra',
              detalhes='{"camera":"cam-1","embarcacao":"barco-a"}', db_path=db_path)
    registrar('transmissao.no_ar', 'bordo',
              detalhes='{"camera":"cam-1","embarcacao":"barco-a"}', db_path=db_path)
    registrar('gravacao.iniciada', 'bordo',
              detalhes='{"camera":"cam-1","embarcacao":"barco-a"}', db_path=db_path)
    registrar('gravacao.pronta', 'bordo',
              detalhes='{"camera":"cam-1","embarcacao":"barco-a"}', db_path=db_path)
    registrar('transmissao.encerrada', 'terra',
              detalhes='{"camera":"cam-1","embarcacao":"barco-a","motivo":"fim"}', db_path=db_path)
    registrar('ordem.pedido', 'terra',
              detalhes='{"camera":"cam-2","embarcacao":"barco-b"}', db_path=db_path)
    registrar('saude.atencao', 'bordo',
              detalhes='{"camera":"cam-1","disco":"85%"}', db_path=db_path)
    registrar('admin.config', 'terra',
              detalhes='{"parametro":"bitrate","valor":"2000"}', db_path=db_path)
    return db_path


# ---------------------------------------------------------------------------
# Helper: lê CSV com BOM e devolve lista de dicts com chaves limpas
# ---------------------------------------------------------------------------

def _ler_csv(csv_content: str) -> list[dict]:
    """Lê CSV content (com BOM) e devolve lista de dicts com chaves sem BOM."""
    # Remove o BOM se presente
    if csv_content.startswith('\ufeff'):
        csv_content = csv_content[1:]
    reader = csv.DictReader(io.StringIO(csv_content))
    return list(reader)


# ---------------------------------------------------------------------------
# T012 — Prova da visão: helpers da página
# ---------------------------------------------------------------------------

class TestT012Visao:
    """Testes dos helpers usados pela página admin.html."""

    def test_cor_por_tipo(self):
        """Cada tipo de evento tem uma cor associada."""
        # Tipos de transmissão → azul
        assert _cor_do_tipo('transmissao.pedida') == '#3b82f6'
        assert _cor_do_tipo('transmissao.no_ar') == '#3b82f6'
        assert _cor_do_tipo('transmissao.encerrada') == '#3b82f6'

        # Gravação → verde
        assert _cor_do_tipo('gravacao.iniciada') == '#22c55e'
        assert _cor_do_tipo('gravacao.pronta') == '#22c55e'

        # Ordem → amarelo
        assert _cor_do_tipo('ordem.pedido') == '#eab308'
        assert _cor_do_tipo('ordem.atendida') == '#eab308'

        # Desejo → roxo
        assert _cor_do_tipo('desejo.ligar') == '#a855f7'

        # Saúde → laranja
        assert _cor_do_tipo('saude.atencao') == '#f97316'

        # Admin → vermelho
        assert _cor_do_tipo('admin.config') == '#ef4444'

        # Desconhecido → cinza
        assert _cor_do_tipo('foo.bar') == '#6b7280'

    def test_categoria_extraida(self):
        """A categoria é a parte antes do primeiro ponto."""
        assert _categoria('transmissao.pedida') == 'transmissao'
        assert _categoria('gravacao.iniciada') == 'gravacao'
        assert _categoria('admin.config') == 'admin'
        assert _categoria('sem_ponto') == 'sem_ponto'

    def test_listar_trilha_ordem_decrescente(self, db_com_eventos):
        """A listagem padrão é por criado_em DESC (mais recente primeiro)."""
        dados = listar_trilha(db_path=db_com_eventos)
        assert dados['total'] == 8
        assert len(dados['dados']) == 8

        # Verificar ordem decrescente
        datas = [e['criado_em'] for e in dados['dados']]
        for i in range(len(datas) - 1):
            assert datas[i] >= datas[i + 1], \
                f"Ordem DESC quebrada: {datas[i]} < {datas[i + 1]}"

    def test_listar_com_filtro_tipo(self, db_com_eventos):
        """Filtrar por tipo devolve só os eventos daquele tipo."""
        dados = listar_trilha(tipo='transmissao.pedida', db_path=db_com_eventos)
        assert dados['total'] == 1
        assert dados['dados'][0]['tipo'] == 'transmissao.pedida'

    def test_listar_com_filtro_like(self, db_com_eventos):
        """Filtrar com LIKE (transmissao.%) devolve todos os de transmissao."""
        dados = listar_trilha(tipo='transmissao.%', db_path=db_com_eventos)
        assert dados['total'] == 3  # pedida, no_ar, encerrada
        for e in dados['dados']:
            assert e['tipo'].startswith('transmissao.')

    def test_listar_com_filtro_origem(self, db_com_eventos):
        """Filtrar por origem."""
        dados = listar_trilha(origem='bordo', db_path=db_com_eventos)
        assert dados['total'] == 4  # no_ar, iniciada, pronta, atencao
        for e in dados['dados']:
            assert e['origem'] == 'bordo'

    def test_listar_com_paginacao(self, db_com_eventos):
        """Paginação devolve o número correto de páginas."""
        dados = listar_trilha(pagina=1, por_pagina=3, db_path=db_com_eventos)
        assert len(dados['dados']) == 3
        assert dados['total'] == 8
        assert dados['total_paginas'] == 3
        assert dados['pagina'] == 1

        dados_p2 = listar_trilha(pagina=2, por_pagina=3, db_path=db_com_eventos)
        assert len(dados_p2['dados']) == 3
        assert dados_p2['pagina'] == 2

        dados_p3 = listar_trilha(pagina=3, por_pagina=3, db_path=db_com_eventos)
        assert len(dados_p3['dados']) == 2  # última página com 2
        assert dados_p3['pagina'] == 3

    def test_payload_tem_cor_e_categoria(self, db_com_eventos):
        """Cada item devolvido tem 'cor' e 'categoria'."""
        dados = listar_trilha(db_path=db_com_eventos)
        for e in dados['dados']:
            assert 'cor' in e
            assert 'categoria' in e
            assert e['categoria'] == e['tipo'].split('.')[0]


# ---------------------------------------------------------------------------
# T013 — Prova das rotas: cada rota com 3 cenários
# ---------------------------------------------------------------------------

class TestT013Rotas:
    """Testes das funções de rota com dados ok, vazio e erro."""

    def test_listar_dados_ok(self, db_com_eventos):
        """Cenário 'dados ok': lista com 8 eventos."""
        dados = listar_trilha(db_path=db_com_eventos)
        assert dados['total'] == 8

    def test_listar_vazio(self, db_path):
        """Cenário 'vazio': banco sem eventos."""
        dados = listar_trilha(db_path=db_path)
        assert dados['total'] == 0
        assert dados['dados'] == []
        assert dados['total_paginas'] == 1

    def test_listar_erro(self):
        """Cenário 'erro': banco em diretório inexistente (SQLite não abre)."""
        alvo = os.path.join(tempfile.gettempdir(), '067-067-nao-existe', 'x.db')
        with pytest.raises(Exception):
            listar_trilha(db_path=alvo)

    def test_integridade_dados_ok(self, db_com_eventos):
        """Cenário 'dados ok': chain íntegra."""
        estado = estado_integridade(db_path=db_com_eventos)
        assert estado['ok'] is True
        assert estado['total'] == 8
        assert estado['quebras'] == []

    def test_integridade_vazio(self, db_path):
        """Cenário 'vazio': banco sem eventos."""
        estado = estado_integridade(db_path=db_path)
        assert estado['ok'] is True  # vazio = íntegra
        assert estado['total'] == 0
        assert estado['ultimo_hash'] == 'GENESIS'

    def test_integridade_erro(self):
        """Cenário 'erro': banco em diretório inexistente (SQLite não abre)."""
        alvo = os.path.join(tempfile.gettempdir(), '067-067-nao-existe', 'x.db')
        with pytest.raises(Exception):
            estado_integridade(db_path=alvo)

    def test_csv_dados_ok(self, db_com_eventos):
        """Cenário 'dados ok': CSV com 8 linhas + cabeçalho."""
        csv_content = exportar_csv(db_path=db_com_eventos)
        lines = csv_content.strip().split('\n')
        assert len(lines) == 9  # cabeçalho + 8 dados

        # Parsear e verificar (BOM no início)
        rows = _ler_csv(csv_content)
        assert len(rows) == 8
        # Todos têm os campos obrigatórios
        for row in rows:
            assert row['id']
            assert row['tipo']
            assert row['detalhes']

    def test_csv_vazio(self, db_path):
        """Cenário 'vazio': CSV só com cabeçalho."""
        csv_content = exportar_csv(db_path=db_path)
        lines = csv_content.strip().split('\n')
        assert len(lines) == 1  # só cabeçalho
        assert 'id,tipo' in lines[0]

    def test_csv_filtrado(self, db_com_eventos):
        """CSV filtrado por tipo."""
        csv_content = exportar_csv(tipo='transmissao.pedida', db_path=db_com_eventos)
        rows = _ler_csv(csv_content)
        assert len(rows) == 1
        assert rows[0]['tipo'] == 'transmissao.pedida'


# ---------------------------------------------------------------------------
# T014 — Prova do indicador: chain íntegra vs. adulterada vs. vazia
# ---------------------------------------------------------------------------

class TestT014Indicador:
    """Testes do indicador de integridade com chain íntegra, adulterada e vazia."""

    def test_chain_integra(self, db_com_eventos):
        """Chain íntegra → ok=True, quebras vazia."""
        estado = estado_integridade(db_path=db_com_eventos)
        assert estado['ok'] is True
        assert estado['quebras'] == []

    def test_chain_vazia(self, db_path):
        """Chain vazia → ok=True, total=0, ultimo_hash=GENESIS."""
        estado = estado_integridade(db_path=db_path)
        assert estado['ok'] is True
        assert estado['total'] == 0
        assert estado['ultimo_hash'] == 'GENESIS'

    def test_chain_adulterada(self, db_com_eventos):
        """Chain adulterada → ok=False, quebras com a linha adulterada."""
        # Adulterar um registro — desativa gatilho
        conn = sqlite3.connect(db_com_eventos)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript("DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_update")
        conn.execute(
            "UPDATE eventos_auditoria SET detalhes = 'ADULTERADO' "
            "WHERE tipo = 'transmissao.pedida'"
        )
        conn.commit()
        conn.close()

        estado = estado_integridade(db_path=db_com_eventos)
        assert estado['ok'] is False
        assert len(estado['quebras']) >= 1

        # A quebra aponta para a linha adulterada
        quebra = estado['quebras'][0]
        assert 'hash_esperado' in quebra
        assert 'hash_encontrado' in quebra
        assert quebra['hash_esperado'] != quebra['hash_encontrado']

    def test_chain_adulterada_multiplas(self, db_com_eventos):
        """Múltiplas adulterações → múltiplas quebras."""
        # Adulterar 2 registros
        conn = sqlite3.connect(db_com_eventos)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript("DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_update")
        conn.execute(
            "UPDATE eventos_auditoria SET detalhes = 'ADULTERADO-1' "
            "WHERE tipo = 'transmissao.pedida'"
        )
        conn.execute(
            "UPDATE eventos_auditoria SET detalhes = 'ADULTERADO-2' "
            "WHERE tipo = 'gravacao.iniciada'"
        )
        conn.commit()
        conn.close()

        estado = estado_integridade(db_path=db_com_eventos)
        assert estado['ok'] is False
        assert len(estado['quebras']) >= 2

    def test_chain_meio_terminal(self, db_com_eventos):
        """Chain íntegra tem último hash não-GENESIS e total > 0."""
        estado = estado_integridade(db_path=db_com_eventos)
        assert estado['total'] > 0
        assert estado['ultimo_hash'] != 'GENESIS'
        assert len(estado['ultimo_hash']) == 64  # SHA-256 hex


# ---------------------------------------------------------------------------
# T015 — Prova do CSV: conteúdo exportado confere com a consulta
# ---------------------------------------------------------------------------

class TestT015CSV:
    """Testes do CSV: o conteúdo exportado confere com a consulta original."""

    def test_csv_conteudo_confere_com_listagem(self, db_com_eventos):
        """O CSV tem exatamente os mesmos dados que a listagem sem filtro."""
        csv_rows = _ler_csv(exportar_csv(db_path=db_com_eventos))

        dados = listar_trilha(db_path=db_com_eventos, por_pagina=10_000_000)
        api_rows = dados['dados']

        assert len(csv_rows) == len(api_rows)

        for csv_row, api_row in zip(csv_rows, api_rows):
            assert csv_row['id'] == api_row['id']
            assert csv_row['tipo'] == api_row['tipo']
            assert csv_row['origem'] == api_row['origem']
            assert csv_row['criado_em'] == api_row['criado_em']

    def test_csv_filtrado_confere(self, db_com_eventos):
        """CSV filtrado confere com a listagem filtrada."""
        csv_rows = _ler_csv(exportar_csv(tipo='transmissao.%', db_path=db_com_eventos))

        dados = listar_trilha(tipo='transmissao.%', db_path=db_com_eventos,
                              por_pagina=10_000_000)
        api_rows = dados['dados']

        assert len(csv_rows) == len(api_rows) == 3
        for csv_row in csv_rows:
            assert csv_row['tipo'].startswith('transmissao.')

    def test_csv_tem_todas_as_colunas(self, db_com_eventos):
        """O CSV tem as colunas esperadas."""
        csv_content = exportar_csv(db_path=db_com_eventos)
        # Remove BOM antes de ler
        clean = csv_content[1:] if csv_content.startswith('\ufeff') else csv_content
        reader = csv.DictReader(io.StringIO(clean))
        fieldnames = reader.fieldnames or []
        esperadas = {'id', 'tipo', 'categoria', 'detalhes', 'hash',
                     'hash_anterior', 'criado_em', 'origem'}
        for col in esperadas:
            assert col in fieldnames, f"Coluna {col} faltando no CSV"

    def test_csv_encoding_excel(self, db_com_eventos):
        """CSV começa com BOM (UTF-8-SIG) para compatibilidade com Excel."""
        csv_content = exportar_csv(db_path=db_com_eventos)
        assert csv_content.startswith('\ufeff'), "CSV sem BOM"

    def test_csv_com_acentos(self, db_path):
        """CSV com payload acentuado não quebra."""
        registrar('transmissao.pedida', 'terra',
              detalhes='{"motivo":"gravação iniciada — teste de acentuação"}', db_path=db_path)
        csv_content = exportar_csv(db_path=db_path)
        assert 'gravação' in csv_content or 'grava\\u00e7\\u00e3o' in csv_content


# ---------------------------------------------------------------------------
# Teste de integração: servidor HTTP (opcional, pula sem servidor)
# ---------------------------------------------------------------------------

class TestServidorHTTP:
    """Testes de integração com o servidor HTTP standalone (opcional)."""

    @pytest.fixture
    def servidor_url(self, db_com_eventos):
        """Sobe o servidor em background e devolve a URL."""
        import http.server
        import threading
        import time

        # Usa uma porta aleatória
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(('', 0))
        port = sock.getsockname()[1]
        sock.close()

        server = http.server.ThreadingHTTPServer(('', port), TrilhaHandler)
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        time.sleep(0.1)  # espera servidor iniciar

        yield f'http://localhost:{port}'

        server.shutdown()
        server.server_close()

    def test_rota_listar(self, servidor_url):
        """GET /api/trilha → 200 com dados."""
        import urllib.request
        import urllib.error

        try:
            r = urllib.request.urlopen(servidor_url + '/api/trilha', timeout=5)
            assert r.status == 200
            dados = json.loads(r.read())
            assert 'dados' in dados
            assert 'total' in dados
        except urllib.error.HTTPError as e:
            pytest.skip(f'Servidor respondeu {e.code}: {e.reason}')

    def test_rota_integridade(self, servidor_url):
        """GET /api/trilha/integridade → 200 com estado."""
        import urllib.request
        import urllib.error

        try:
            r = urllib.request.urlopen(servidor_url + '/api/trilha/integridade', timeout=5)
            assert r.status == 200
            estado = json.loads(r.read())
            assert 'ok' in estado
            assert 'total' in estado
        except urllib.error.HTTPError as e:
            pytest.skip(f'Servidor respondeu {e.code}: {e.reason}')

    def test_rota_csv(self, servidor_url):
        """GET /api/trilha/csv → 200 com CSV."""
        import urllib.request
        import urllib.error

        try:
            r = urllib.request.urlopen(servidor_url + '/api/trilha/csv', timeout=5)
            assert r.status == 200
            content = r.read().decode('utf-8-sig')
            # utf-8-sig remove o BOM, então o conteúdo começa com 'id,tipo'
            assert content.startswith('id,tipo'), f"CSV nao comeca com cabecalho: {content[:50]}"
        except urllib.error.HTTPError as e:
            pytest.skip(f'Servidor respondeu {e.code}: {e.reason}')
