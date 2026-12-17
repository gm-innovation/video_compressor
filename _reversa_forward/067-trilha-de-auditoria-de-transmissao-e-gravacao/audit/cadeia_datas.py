"""067 — Ajuda de teste/prova: escrever na trilha com data escolhida.

`registrar()` carimba sempre "agora". Para provar lacuna e órfão é preciso
controlar o tempo e a sessão — este helper monta a linha com a MESMA função de
hash do motor, então a cadeia continua válida.

Uso:
    from audit.cadeia_datas import inserir_com_data
    inserir_com_data(con, 'transmissao.pedida', 'terra', datetime(...), sessao='S-1')
"""

import uuid
from datetime import timedelta, timezone

from trilha import _calcular_hash

FUSO_BORDO = timezone(timedelta(hours=-3))
EMPRESA = 'LECSOR'
EMBARCACAO = 'BARCO-01'
CAMERA = 'cam-1'
VERSAO = '1.0'


def _carimbo(quando) -> tuple[str, str, str]:
    """(criado_em UTC, hora_local, desvio_utc) no formato do motor."""
    utc = quando.astimezone(timezone.utc)
    local = quando.astimezone(FUSO_BORDO)
    criado_em = utc.strftime('%Y-%m-%dT%H:%M:%S.') + f'{utc.microsecond // 1000:03d}Z'
    hora_local = local.strftime('%Y-%m-%dT%H:%M:%S.') + f'{local.microsecond // 1000:03d}'
    return criado_em, hora_local, '-03:00'


def inserir_com_data(con, tipo: str, origem: str, quando, sessao: str = '',
                     detalhes: str = '{}', usuario: str = 'teste') -> str:
    """Insere um evento na cadeia com data/sessão escolhidas. Devolve o hash."""
    anterior = con.execute(
        "SELECT hash FROM eventos_auditoria ORDER BY rowid DESC LIMIT 1").fetchone()
    hash_anterior = anterior[0] if anterior else 'GENESIS'

    seq = con.execute(
        "SELECT COALESCE(MAX(seq), 0) + 1 FROM eventos_auditoria WHERE origem = ?",
        (origem,)).fetchone()[0]

    criado_em, hora_local, desvio_utc = _carimbo(quando)
    hash_atual = _calcular_hash(
        tipo, seq, criado_em, hora_local, desvio_utc,
        EMPRESA, EMBARCACAO, CAMERA, usuario, sessao,
        origem, '', VERSAO, detalhes, hash_anterior,
    )
    con.execute(
        """INSERT INTO eventos_auditoria
           (id, seq, criado_em, hora_local, desvio_utc,
            empresa, embarcacao, camera, usuario, sessao,
            origem, tipo, motivo, versao, detalhes, hash_anterior, hash)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), seq, criado_em, hora_local, desvio_utc,
         EMPRESA, EMBARCACAO, CAMERA, usuario, sessao,
         origem, tipo, '', VERSAO, detalhes, hash_anterior, hash_atual))
    return hash_atual
