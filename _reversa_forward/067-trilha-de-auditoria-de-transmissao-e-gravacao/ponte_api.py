"""067 — Fase 5: ponte entre o sistema (ground/api.py) e a trilha de auditoria.

Cada ponto do sistema chama 1 ou 2 destas funções, DENTRO do `with conexao() as c:`
que a operação já usa. O evento entra na MESMA conexão/transação da operação:

  * não há uma segunda conexão disputando o lock de escrita do SQLite (com WAL, o
    registro da trilha esperaria o commit da operação — até 30 s de tela travada);
  * se a operação voltar atrás, o evento volta com ela (a trilha não ganha evento
    de operação que não aconteceu).

Uso nos três formatos que o sistema tem:

    # UPDATE de uma linha (ou poucas):
    _b = ponte.antes_de(c, 'transmissoes', 'id=?', (tid,))
    c.execute("UPDATE transmissoes SET estado=? WHERE id=?", (estado, tid))
    ponte.depois_de(c, _b)

    # INSERT:
    ponte.inserido(c, 'gravacoes', 'transmissao_id=?', (tid,))

    # UPDATE em massa (WHERE casa com N linhas):
    _bs = ponte.linhas(c, 'ordens_do_bordo', "embarcacao_id=? AND estado='pedido'", (emb,))
    c.executemany("UPDATE ordens_do_bordo SET estado='entregue' WHERE id=?", ...)
    ponte.depois_de_todas(c, _bs)

Nenhuma função daqui levanta exceção: se a trilha falhar, a operação de vídeo
segue — o operador perde o evento, nunca o serviço. O erro vai para o log.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence

_AQUI = Path(__file__).resolve().parent
if str(_AQUI) not in sys.path:
    sys.path.insert(0, str(_AQUI))

import hooks as _hooks  # noqa: E402

logger = logging.getLogger('trilha.ponte')

# tabela -> hook que sabe transformar (antes, depois) em evento da trilha
_HOOKS = {
    'transmissoes': _hooks.hook_transmissao,
    'gravacoes': _hooks.hook_gravacao,
    'ordens_do_bordo': _hooks.hook_ordem_bordo,
    'desejo_camera': _hooks.hook_desejo_camera,
    'config_bordo': _hooks.hook_config_bordo,
}

# chave primária de cada tabela vigiada (para reler a linha depois do UPDATE em massa)
_PK = {
    'transmissoes': 'id',
    'gravacoes': 'transmissao_id',
    'ordens_do_bordo': 'id',
    'desejo_camera': 'camera_id',
}


def instalar(db_path: str | Path) -> None:
    """Cria a tabela da trilha no banco do sistema (idempotente). Chamar no boot."""
    _hooks.instalar_trilha(db_path)


# ---------------------------------------------------------------------------
# interno
# ---------------------------------------------------------------------------

def _tem_tabela(conn) -> bool:
    try:
        return conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='eventos_auditoria'"
        ).fetchone() is not None
    except Exception:                                    # noqa: BLE001
        return False


def _preparar(conn) -> bool:
    """Garante a tabela da trilha nesta conexão. False = não dá para registrar."""
    if _tem_tabela(conn):
        return True
    try:
        conn.executescript(_hooks.SCHEMA_SQL)
        return True
    except Exception as exc:                             # noqa: BLE001
        logger.error('trilha: nao consegui criar a tabela eventos_auditoria: %s', exc)
        return False


def _ler(conn, tabela: str, onde: str, params: Sequence[Any]) -> Optional[dict]:
    try:
        linha = conn.execute(f"SELECT * FROM {tabela} WHERE {onde}", params).fetchone()
    except Exception as exc:                             # noqa: BLE001
        logger.error('trilha: leitura de %s falhou (%s): %s', tabela, onde, exc)
        return None
    if linha is None:
        return None
    try:
        return dict(linha)
    except Exception:                                    # noqa: BLE001
        return None


def _aplicar(conn, tabela: str, antes: Optional[dict], depois: dict) -> None:
    hook = _HOOKS.get(tabela)
    if hook is None:
        return
    try:
        with _hooks.usar_conexao(conn):
            # db_path vazio de propósito: com a conexão corrente posta, o registro
            # da trilha usa ESTA conexão (a transação da operação).
            hook('', antes, depois)
    except Exception as exc:                             # noqa: BLE001
        logger.error('trilha: hook de %s falhou: %s', tabela, exc)


# ---------------------------------------------------------------------------
# API usada pelo sistema
# ---------------------------------------------------------------------------

def antes_de(conn, tabela: str, onde: str, params: Sequence[Any] = ()) -> dict:
    """Marca uma linha ANTES de um UPDATE. Devolve a marca para `depois_de`."""
    marca = {'tabela': tabela, 'onde': onde, 'params': tuple(params),
             'antes': None, 'valido': tabela in _HOOKS}
    if not marca['valido'] or not _preparar(conn):
        marca['valido'] = False
        return marca
    marca['antes'] = _ler(conn, tabela, onde, marca['params'])
    return marca


def inserido(conn, tabela: str, onde: str, params: Sequence[Any] = ()) -> dict:
    """Marca um INSERT. Devolve a marca para `depois_de`."""
    marca = {'tabela': tabela, 'onde': onde, 'params': tuple(params),
             'antes': None, 'valido': tabela in _HOOKS}
    if not marca['valido']:
        return marca
    _preparar(conn)
    return marca


def linhas(conn, tabela: str, onde: str, params: Sequence[Any] = ()) -> list[dict]:
    """Marca TODAS as linhas que um UPDATE em massa vai atingir."""
    if tabela not in _HOOKS or not _preparar(conn):
        return []
    pk = _PK.get(tabela)
    try:
        cruas = conn.execute(f"SELECT * FROM {tabela} WHERE {onde}", params).fetchall()
    except Exception as exc:                             # noqa: BLE001
        logger.error('trilha: nao consegui listar %s (%s): %s', tabela, onde, exc)
        return []

    marcas: list[dict] = []
    for linha in cruas:
        antes = dict(linha)
        if pk:
            marcas.append({'tabela': tabela, 'onde': f'{pk}=?',
                           'params': (antes.get(pk),), 'antes': antes, 'valido': True})
        else:
            marcas.append({'tabela': tabela, 'onde': onde, 'params': tuple(params),
                           'antes': antes, 'valido': True})
    return marcas


def depois_de(conn, marca: Optional[dict]) -> None:
    """Fecha a marca: lê a linha como ficou e manda o hook registrar o evento."""
    if not marca or not marca.get('valido'):
        return
    if not _preparar(conn):
        return
    depois = _ler(conn, marca['tabela'], marca['onde'], marca['params'])
    if depois is None:
        return
    _aplicar(conn, marca['tabela'], marca.get('antes'), depois)


def depois_de_todas(conn, marcas: Optional[Iterable[dict]]) -> None:
    for marca in marcas or ():
        depois_de(conn, marca)
