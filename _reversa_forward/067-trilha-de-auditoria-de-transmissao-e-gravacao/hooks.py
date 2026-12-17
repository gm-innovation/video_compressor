"""067 — T037 a T041: Hooks de integração com eventos reais.

Cada hook recebe o estado *antes* e *depois* da mudança em uma tabela do sistema
e registra o evento correspondente na trilha de auditoria.

Uso (dentro de ground/api.py):

    from hooks import (
        hook_transmissao, hook_gravacao, hook_ordem_bordo,
        hook_desejo_camera, hook_config_bordo,
        instalar_trilha,
    )

    # No startup da API (uma vez):
    instalar_trilha(BANCO)

    # Após INSERT/UPDATE em transmissoes:
    def apos_mudar_transmissao(tid, antes, depois):
        hook_transmissao(BANCO, antes, depois)

    # ... padrão similar para as outras tabelas.

Regra: hooks nunca quebram a operação — se o registro na trilha falhar,
o hook loga o erro e deixa a operação principal prosseguir.
"""

import json
import logging
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Optional

from trilha import registrar, registrar_na_conexao, SCHEMA_SQL

logger = logging.getLogger("trilha.hooks")


# ---------------------------------------------------------------------------
# Instalação do schema da trilha no banco do sistema
# ---------------------------------------------------------------------------

def instalar_trilha(db_path: str | Path) -> None:
    """Garante que a tabela eventos_auditoria existe no banco do sistema.

    Chamar uma vez no startup da API, antes de qualquer hook.
    É idempotente (CREATE TABLE IF NOT EXISTS).
    """
    conn = sqlite3.connect(str(db_path))
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
        logger.info("Schema eventos_auditoria instalado em %s", db_path)
    except Exception as exc:
        logger.error("Falha ao instalar schema trilha: %s", exc)
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Helper: registrar com proteção (nunca quebra a operação principal)
# ---------------------------------------------------------------------------

# A trilha pode ser registrada por dentro de uma operação do sistema (Fase 5): nesse
# caso o evento tem de entrar na MESMA conexão/transação da operação. Quem chama abre
# `usar_conexao(c)` e o registro daqui obedece; sem isso, abre conexão própria.
_conexao_corrente = threading.local()


@contextmanager
def usar_conexao(conn: sqlite3.Connection):
    """Faz os registros da trilha usarem a conexão dada (a transação de quem chama)."""
    anterior = getattr(_conexao_corrente, 'conn', None)
    _conexao_corrente.conn = conn
    try:
        yield conn
    finally:
        _conexao_corrente.conn = anterior


def _registrar_seguro(db_path: str | Path, tipo: str, payload: dict,
                      origem: str = 'terra') -> None:
    """Registra na trilha. Se falhar, loga e não propaga a exceção."""
    corrente = getattr(_conexao_corrente, 'conn', None)
    campos = dict(
        empresa=str(payload.get('empresa') or ''),
        embarcacao=str(payload.get('embarcacao_id')
                       or payload.get('embarcacao') or ''),
        camera=str(payload.get('camera_id') or payload.get('camera') or ''),
        usuario=str(payload.get('usuario') or payload.get('usuario_email') or ''),
        motivo=str(payload.get('motivo') or ''),
        detalhes=json.dumps(payload, ensure_ascii=False),
    )
    try:
        if corrente is not None:
            registrar_na_conexao(corrente, tipo, origem, **campos)
        else:
            registrar(tipo, origem, db_path=str(db_path), **campos)
    except Exception as exc:
        logger.error("Falha ao registrar '%s' na trilha: %s", tipo, exc)


# ---------------------------------------------------------------------------
# T037 — Hook em transmissoes
# ---------------------------------------------------------------------------

ESTADOS_TRANSMISSAO = {
    'pedida':    'transmissao.pedida',
    'no_ar':     'transmissao.no_ar',
    'encerrada': 'transmissao.encerrada',
    'expirada':  'transmissao.expirada',
    'sem_sinal': 'transmissao.sem_sinal',
    'erro':      'transmissao.erro',
}

ESTADOS_FINAIS_TRANSMISSAO = {'encerrada', 'expirada', 'sem_sinal', 'erro'}


def hook_transmissao(db_path: str | Path,
                     antes: Optional[dict[str, Any]],
                     depois: dict[str, Any]) -> None:
    """Registra evento na trilha para cada mudança de estado em transmissoes.

    Args:
        db_path: Caminho do banco SQLite.
        antes:  Estado da linha ANTES da mudança (None se INSERT).
        depois: Estado da linha DEPOIS da mudança.
    """
    tid = depois.get('id', '?')
    camera_id = depois.get('camera_id', '')
    embarcacao_id = depois.get('embarcacao_id', '')

    if antes is None:
        # INSERT — nova transmissão pedida
        payload = {
            'transmissao_id': tid,
            'camera_id': camera_id,
            'embarcacao_id': embarcacao_id,
            'fluxo_id': depois.get('fluxo_id', ''),
            'usuario': depois.get('usuario_email', ''),
            'segundos_max': depois.get('segundos_max', 0),
            'estado': 'pedida',
        }
        _registrar_seguro(db_path, 'transmissao.pedida', payload)
        return

    estado_antes = antes.get('estado', '')
    estado_depois = depois.get('estado', '')

    if estado_antes == estado_depois:
        # Batimento (só batimento_em mudou) — evento opcional
        payload = {
            'transmissao_id': tid,
            'camera_id': camera_id,
            'embarcacao_id': embarcacao_id,
            'batimento_em': depois.get('batimento_em', ''),
            'gravando': depois.get('gravando', 0),
        }
        _registrar_seguro(db_path, 'transmissao.batimento', payload)
        return

    # Mudança de estado
    tipo_evento = ESTADOS_TRANSMISSAO.get(estado_depois)
    if tipo_evento is None:
        logger.warning("Estado desconhecido em transmissoes: %s", estado_depois)
        return

    payload = {
        'transmissao_id': tid,
        'camera_id': camera_id,
        'embarcacao_id': embarcacao_id,
        'estado_anterior': estado_antes,
        'estado': estado_depois,
        'motivo': depois.get('motivo', ''),
        'encerrada_em': depois.get('encerrada_em', ''),
    }
    if estado_depois in ESTADOS_FINAIS_TRANSMISSAO:
        payload['duracao_segundos'] = _calcular_duracao(antes, depois)

    _registrar_seguro(db_path, tipo_evento, payload)


def _calcular_duracao(antes: dict, depois: dict) -> int:
    """Calcula duração aproximada em segundos entre criada_em e encerrada_em."""
    from datetime import datetime
    inicio = antes.get('criada_em', '')
    fim = depois.get('encerrada_em', '')
    if inicio and fim:
        try:
            fmt = '%Y-%m-%dT%H:%M:%S'
            t0 = datetime.strptime(inicio[:19], fmt)
            t1 = datetime.strptime(fim[:19], fmt)
            return max(0, int((t1 - t0).total_seconds()))
        except ValueError:
            pass
    return 0


# ---------------------------------------------------------------------------
# T038 — Hook em gravacoes
# ---------------------------------------------------------------------------

def hook_gravacao(db_path: str | Path,
                  antes: Optional[dict[str, Any]],
                  depois: dict[str, Any]) -> None:
    """Registra evento na trilha para cada mudança em gravacoes.

    Campos monitorados:
      - INSERT → gravacao.iniciada
      - pronta_em  (vazio → preenchido) → gravacao.pronta
      - avisada_em (vazio → preenchido) → gravacao.avisada
      - baixada_em (vazio → preenchido) → gravacao.baixada
      - apagada_em (vazio → preenchido) → gravacao.apagada
    """
    tid = depois.get('transmissao_id', '?')
    camera_id = depois.get('camera_id', '')
    embarcacao_id = depois.get('embarcacao_id', '')

    if antes is None:
        # INSERT — nova gravação iniciada
        payload = {
            'transmissao_id': tid,
            'camera_id': camera_id,
            'embarcacao_id': embarcacao_id,
            'usuario': depois.get('usuario_email', ''),
            'comecou_em': depois.get('comecou_em', ''),
        }
        _registrar_seguro(db_path, 'gravacao.iniciada', payload)
        return

    campos = [
        ('pronta_em',  'gravacao.pronta',  'pronta'),
        ('avisada_em', 'gravacao.avisada', 'avisada'),
        ('baixada_em', 'gravacao.baixada', 'baixada'),
        ('apagada_em', 'gravacao.apagada', 'apagada'),
    ]

    for campo, tipo_evento, rotulo in campos:
        valor_antes = antes.get(campo, '') or ''
        valor_depois = depois.get(campo, '') or ''
        if not valor_antes and valor_depois:
            payload = {
                'transmissao_id': tid,
                'camera_id': camera_id,
                'embarcacao_id': embarcacao_id,
                'usuario': depois.get('usuario_email', ''),
                'campo': campo,
                'valor': valor_depois,
                'bytes': depois.get('bytes', 0),
                'segundos': depois.get('segundos', 0),
            }
            _registrar_seguro(db_path, tipo_evento, payload)


# ---------------------------------------------------------------------------
# T039 — Hook em ordens_do_bordo
# ---------------------------------------------------------------------------

ESTADOS_ORDEM = {
    'pedido':   'ordem.pedido',
    'entregue': 'ordem.entregue',
    'atendida': 'ordem.atendida',
    'erro':     'ordem.erro',
}


def hook_ordem_bordo(db_path: str | Path,
                     antes: Optional[dict[str, Any]],
                     depois: dict[str, Any]) -> None:
    """Registra evento na trilha para cada mudança em ordens_do_bordo.

    Args:
        db_path: Caminho do banco SQLite.
        antes:  Estado ANTES da mudança (None se INSERT).
        depois: Estado DEPOIS da mudança.
    """
    oid = depois.get('id', '?')
    camera_id = depois.get('camera_id', '')
    embarcacao_id = depois.get('embarcacao_id', '')

    if antes is None:
        # INSERT — nova ordem
        payload = {
            'ordem_id': oid,
            'camera_id': camera_id,
            'embarcacao_id': embarcacao_id,
            'fluxo_id': depois.get('fluxo_id', ''),
            'acao': depois.get('acao', ''),
            'transmissao_id': depois.get('transmissao_id', ''),
            'motivo': depois.get('motivo', ''),
            'estado': 'pedido',
        }
        _registrar_seguro(db_path, 'ordem.pedido', payload)
        return

    estado_antes = antes.get('estado', '')
    estado_depois = depois.get('estado', '')
    if estado_antes == estado_depois:
        return

    tipo_evento = ESTADOS_ORDEM.get(estado_depois)
    if tipo_evento is None:
        logger.warning("Estado desconhecido em ordens_do_bordo: %s", estado_depois)
        return

    payload = {
        'ordem_id': oid,
        'camera_id': camera_id,
        'embarcacao_id': embarcacao_id,
        'acao': depois.get('acao', ''),
        'estado_anterior': estado_antes,
        'estado': estado_depois,
        'resultado': depois.get('resultado', ''),
        'transmissao_id': depois.get('transmissao_id', ''),
    }
    _registrar_seguro(db_path, tipo_evento, payload)


# ---------------------------------------------------------------------------
# T040 — Hook em desejo_camera
# ---------------------------------------------------------------------------

def hook_desejo_camera(db_path: str | Path,
                       antes: Optional[dict[str, Any]],
                       depois: dict[str, Any]) -> None:
    """Registra evento na trilha para cada mudança em desejo_camera.

    Detecta:
      - INSERT / desejo mudou → desejo.ligar / desejo.parar
      - manual mudou → desejo.manual_ligar / desejo.manual_parar
    """
    camera_id = depois.get('camera_id', '')
    embarcacao_id = depois.get('embarcacao_id', '')

    desejo_antes = antes.get('desejo', '') if antes else None
    desejo_depois = depois.get('desejo', '')
    versao = depois.get('versao', 0)

    if desejo_antes is None or desejo_antes != desejo_depois:
        # Novo desejo ou mudança de desejo
        tipo = f"desejo.{desejo_depois}" if desejo_depois in ('ligar', 'parar') else 'desejo.desconhecido'
        payload = {
            'camera_id': camera_id,
            'embarcacao_id': embarcacao_id,
            'desejo': desejo_depois,
            'versao': versao,
            'motivo': depois.get('motivo', ''),
            'transmissao_id': depois.get('transmissao_id', ''),
        }
        if desejo_antes is not None:
            payload['desejo_anterior'] = desejo_antes
        _registrar_seguro(db_path, tipo, payload)

    # Manual override
    manual_antes = antes.get('manual', '') if antes else ''
    manual_depois = depois.get('manual', '')
    if manual_antes != manual_depois and manual_depois:
        tipo_manual = f"desejo.manual_{manual_depois}"
        payload = {
            'camera_id': camera_id,
            'embarcacao_id': embarcacao_id,
            'manual': manual_depois,
            'manual_anterior': manual_antes,
            'versao': versao,
        }
        _registrar_seguro(db_path, tipo_manual, payload)


# ---------------------------------------------------------------------------
# T041 — Hook em config_bordo
# ---------------------------------------------------------------------------

def hook_config_bordo(db_path: str | Path,
                      antes: Optional[dict[str, Any]],
                      depois: dict[str, Any]) -> None:
    """Registra evento na trilha para cada publicação em config_bordo.

    Detecta:
      - INSERT → config.publicada
      - UPDATE (valor mudou) → config.publicada
    """
    camera_id = depois.get('camera_id', '')
    embarcacao_id = depois.get('embarcacao_id', '')
    chave = depois.get('chave', '')
    valor = depois.get('valor', '')
    versao = depois.get('versao', 0)
    origem = depois.get('origem', '')

    if antes is None:
        # INSERT — nova config
        payload = {
            'embarcacao_id': embarcacao_id,
            'camera_id': camera_id,
            'chave': chave,
            'valor': valor,
            'versao': versao,
            'origem': origem,
        }
        _registrar_seguro(db_path, 'config.publicada', payload)
        return

    valor_antes = antes.get('valor', '')
    if valor_antes != valor:
        payload = {
            'embarcacao_id': embarcacao_id,
            'camera_id': camera_id,
            'chave': chave,
            'valor_anterior': valor_antes,
            'valor': valor,
            'versao': versao,
            'origem': origem,
        }
        _registrar_seguro(db_path, 'config.publicada', payload)