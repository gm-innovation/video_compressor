"""067 — Trilha de auditoria de transmissão e gravação
T002: Motor append-only com hash chain.
Schema: eventos_auditoria (Fase 1).
T029: Mecanismo de reparo local.
T030: Mecanismo de sincronização.
T031: Agendador (a cada 5 min).
T032: Log de reparo na própria trilha.

Uso:
    from trilha import registrar, validar_integridade, ultimo_hash, obter
    from trilha import reparar, sincronizar, fragmento_apos, agendar_sincronizacao

    evento = registrar('transmissao.pedida', 'terra',
                       empresa='ACME', embarcacao='BARCO-01',
                       camera='CAM-01', usuario='joao',
                       detalhes='{"camera_id": "cam-1"}',
                       db_path=':memory:')
    resultado = reparar(db_path=':memory:')
    resultado = sincronizar(ultimo_hash_conhecido, fragmentos, db_path=':memory:')
    fragmentos = fragmento_apos(hash, db_path=':memory:')
"""

import hashlib
import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Optional


# ---------------------------------------------------------------------------
# Configuração do schema
# ---------------------------------------------------------------------------

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS eventos_auditoria (
    id            TEXT PRIMARY KEY,
    seq           INTEGER NOT NULL,
    criado_em     TEXT NOT NULL,
    hora_local    TEXT NOT NULL,
    desvio_utc    TEXT NOT NULL,
    empresa       TEXT NOT NULL DEFAULT '',
    embarcacao    TEXT NOT NULL DEFAULT '',
    camera        TEXT NOT NULL DEFAULT '',
    usuario       TEXT NOT NULL DEFAULT '',
    sessao        TEXT NOT NULL DEFAULT '',
    origem        TEXT NOT NULL CHECK (origem IN ('bordo', 'terra')),
    tipo          TEXT NOT NULL,
    motivo        TEXT NOT NULL DEFAULT '',
    versao        TEXT NOT NULL DEFAULT '1.0',
    detalhes      TEXT NOT NULL DEFAULT '{}',
    hash_anterior TEXT NOT NULL,
    hash          TEXT NOT NULL UNIQUE
);

CREATE TRIGGER IF NOT EXISTS trg_eventos_auditoria_no_update
BEFORE UPDATE ON eventos_auditoria
FOR EACH ROW
BEGIN
    SELECT RAISE(ABORT, 'eventos_auditoria e INSERT ONLY — UPDATE nao permitido');
END;

CREATE TRIGGER IF NOT EXISTS trg_eventos_auditoria_no_delete
BEFORE DELETE ON eventos_auditoria
FOR EACH ROW
BEGIN
    SELECT RAISE(ABORT, 'eventos_auditoria e INSERT ONLY — DELETE nao permitido');
END;

CREATE INDEX IF NOT EXISTS ix_eventos_criado_em     ON eventos_auditoria(criado_em);
CREATE INDEX IF NOT EXISTS ix_eventos_tipo           ON eventos_auditoria(tipo);
CREATE INDEX IF NOT EXISTS ix_eventos_origem         ON eventos_auditoria(origem);
CREATE INDEX IF NOT EXISTS ix_eventos_empresa        ON eventos_auditoria(empresa);
CREATE INDEX IF NOT EXISTS ix_eventos_embarcacao     ON eventos_auditoria(embarcacao);
CREATE INDEX IF NOT EXISTS ix_eventos_camera         ON eventos_auditoria(camera);
CREATE INDEX IF NOT EXISTS ix_eventos_hash_anterior  ON eventos_auditoria(hash_anterior);
CREATE INDEX IF NOT EXISTS ix_eventos_seq_origem     ON eventos_auditoria(origem, seq);
"""

EVENTO_REPARO = 'trilha.reparada'
EVENTO_SINCRONIZACAO = 'trilha.sincronizada'


# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------

def _garantir_wal(conn: sqlite3.Connection) -> None:
    """Converte para WAL de forma tolerante à corrida entre threads.

    Com 5 threads chamando _conectar() ao mesmo tempo, uma delas converte o
    banco e as outras podem receber 'database is locked' no PRAGMA; nesse caso
    o modo já é WAL e seguir em frente é o comportamento correto.
    """
    try:
        conn.execute("PRAGMA journal_mode=WAL")
    except sqlite3.OperationalError:
        pass


def _conectar(db_path: str) -> sqlite3.Connection:
    """Abre conexão e garante que o schema existe."""
    conn = sqlite3.connect(db_path, timeout=30.0)
    _garantir_wal(conn)
    conn.executescript(SCHEMA_SQL)
    conn.row_factory = sqlite3.Row
    return conn


def _conectar_sem_gatilhos(db_path: str) -> sqlite3.Connection:
    """Abre conexão SEM os gatilhos — usado APENAS pelo reparo."""
    conn = sqlite3.connect(db_path, timeout=30.0)
    _garantir_wal(conn)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS eventos_auditoria (
            id            TEXT PRIMARY KEY,
            seq           INTEGER NOT NULL,
            criado_em     TEXT NOT NULL,
            hora_local    TEXT NOT NULL,
            desvio_utc    TEXT NOT NULL,
            empresa       TEXT NOT NULL DEFAULT '',
            embarcacao    TEXT NOT NULL DEFAULT '',
            camera        TEXT NOT NULL DEFAULT '',
            usuario       TEXT NOT NULL DEFAULT '',
            sessao        TEXT NOT NULL DEFAULT '',
            origem        TEXT NOT NULL CHECK (origem IN ('bordo', 'terra')),
            tipo          TEXT NOT NULL,
            motivo        TEXT NOT NULL DEFAULT '',
            versao        TEXT NOT NULL DEFAULT '1.0',
            detalhes      TEXT NOT NULL DEFAULT '{}',
            hash_anterior TEXT NOT NULL,
            hash          TEXT NOT NULL UNIQUE
        )
    """)
    for idx in ['criado_em', 'tipo', 'origem', 'empresa', 'embarcacao',
                'camera', 'hash_anterior', 'origem, seq']:
        name = f"ix_eventos_{idx.replace(', ', '_')}"
        col = idx
        conn.execute(f"CREATE INDEX IF NOT EXISTS {name} ON eventos_auditoria({col})")
    conn.executescript("""
        DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_update;
        DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_delete;
    """)
    conn.row_factory = sqlite3.Row
    return conn


def _calcular_hash(
    tipo: str, seq: int, criado_em: str, hora_local: str, desvio_utc: str,
    empresa: str, embarcacao: str, camera: str, usuario: str, sessao: str,
    origem: str, motivo: str, versao: str, detalhes: str, hash_anterior: str,
) -> str:
    """Calcula SHA-256 do JSON ordenado dos campos (excluindo hash)."""
    dados = {
        'tipo': tipo,
        'seq': seq,
        'criado_em': criado_em,
        'hora_local': hora_local,
        'desvio_utc': desvio_utc,
        'empresa': empresa,
        'embarcacao': embarcacao,
        'camera': camera,
        'usuario': usuario,
        'sessao': sessao,
        'origem': origem,
        'motivo': motivo,
        'versao': versao,
        'detalhes': detalhes,
        'hash_anterior': hash_anterior,
    }
    serializado = json.dumps(dados, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(serializado.encode('utf-8')).hexdigest()


def _agora_local() -> tuple[str, str, str]:
    """Devolve (criado_em_utc, hora_local, desvio_utc)."""
    agora_utc = datetime.now(timezone.utc)
    criado_em = agora_utc.strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'
    local_tz = datetime.now(timezone.utc).astimezone().tzinfo
    agora_local = agora_utc.astimezone(local_tz)
    hora_local = agora_local.strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]
    desvio = agora_local.strftime('%z')
    desvio_utc = f'{desvio[:3]}:{desvio[3:]}' if desvio else '+00:00'
    return criado_em, hora_local, desvio_utc


# ---------------------------------------------------------------------------
# API pública — Fase 1 (T002)
# ---------------------------------------------------------------------------

def registrar(
    tipo: str,
    origem: str,
    empresa: str = '',
    embarcacao: str = '',
    camera: str = '',
    usuario: str = '',
    sessao: str = '',
    motivo: str = '',
    detalhes: str = '{}',
    versao: str = '1.0',
    db_path: str = ':memory:',
) -> dict[str, Any]:
    """Registra um evento na trilha de auditoria."""
    if origem not in ('bordo', 'terra'):
        raise ValueError(f"origem deve ser 'bordo' ou 'terra', got {origem!r}")

    conn = _conectar(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        evento = registrar_na_conexao(
            conn, tipo, origem,
            empresa=empresa, embarcacao=embarcacao, camera=camera,
            usuario=usuario, sessao=sessao, motivo=motivo,
            detalhes=detalhes, versao=versao,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return evento


def registrar_na_conexao(
    conn: sqlite3.Connection,
    tipo: str,
    origem: str,
    empresa: str = '',
    embarcacao: str = '',
    camera: str = '',
    usuario: str = '',
    sessao: str = '',
    motivo: str = '',
    detalhes: str = '{}',
    versao: str = '1.0',
) -> dict[str, Any]:
    """Igual a `registrar()`, mas escreve na conexão de QUEM CHAMA.

    É o caminho usado quando a trilha é registrada de dentro de uma operação do
    sistema (os hooks da Fase 5): o evento entra na MESMA transação da operação —
    se a operação voltar atrás, o evento volta com ela — e não há segunda conexão
    disputando o lock de escrita do SQLite (que, com WAL, faria a trilha esperar
    o commit da operação, até 30 s).

    NÃO abre transação e NÃO faz commit: quem chama manda.
    Lê a cadeia por índice numérico, para funcionar com qualquer row_factory.
    """
    if origem not in ('bordo', 'terra'):
        raise ValueError(f"origem deve ser 'bordo' ou 'terra', got {origem!r}")

    row = conn.execute(
        "SELECT hash FROM eventos_auditoria ORDER BY rowid DESC LIMIT 1"
    ).fetchone()
    hash_anterior = (row[0] if row else None) or 'GENESIS'

    row_seq = conn.execute(
        "SELECT COALESCE(MAX(seq), 0) + 1 FROM eventos_auditoria WHERE origem = ?",
        (origem,)
    ).fetchone()
    seq = int(row_seq[0])

    evento_id = str(uuid.uuid4())
    criado_em, hora_local, desvio_utc = _agora_local()

    hash_atual = _calcular_hash(
        tipo, seq, criado_em, hora_local, desvio_utc,
        empresa, embarcacao, camera, usuario, sessao,
        origem, motivo, versao, detalhes, hash_anterior,
    )

    conn.execute(
        """INSERT INTO eventos_auditoria
        (id, seq, criado_em, hora_local, desvio_utc,
         empresa, embarcacao, camera, usuario, sessao,
         origem, tipo, motivo, versao, detalhes,
         hash_anterior, hash)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?)""",
        (evento_id, seq, criado_em, hora_local, desvio_utc,
         empresa, embarcacao, camera, usuario, sessao,
         origem, tipo, motivo, versao, detalhes,
         hash_anterior, hash_atual)
    )

    return {
        'id': evento_id, 'seq': seq,
        'criado_em': criado_em, 'hora_local': hora_local, 'desvio_utc': desvio_utc,
        'empresa': empresa, 'embarcacao': embarcacao, 'camera': camera,
        'usuario': usuario, 'sessao': sessao,
        'origem': origem, 'tipo': tipo, 'motivo': motivo, 'versao': versao,
        'detalhes': detalhes, 'hash_anterior': hash_anterior, 'hash': hash_atual,
    }


def _costura_de_sincronizacao(anterior, linha) -> bool:
    """Reconhece a emenda intencional entre o marcador e o primeiro fragmento.

    A trilha local não é um espelho perfeito da outra ponta: ao adotar
    fragmentos de terra, o marcador 'trilha.sincronizada' fica ANTES do
    primeiro fragmento e a cadeia ganha uma emenda. A emenda é legítima —
    e verificável — quando o hash_anterior do fragmento é exatamente o hash
    que o marcador declarou conhecer (e não um elo perdido qualquer).
    """
    if anterior['tipo'] != EVENTO_SINCRONIZACAO:
        return False
    try:
        dados = json.loads(anterior['detalhes'] or '{}')
    except (TypeError, ValueError):
        return False
    return dados.get('ultimo_hash_conhecido') == linha['hash_anterior']


def validar_integridade(db_path: str = ':memory:') -> tuple[bool, list[dict]]:
    """Percorre toda a hash chain e devolve (ok, falhas)."""
    conn = _conectar(db_path)
    try:
        rows = conn.execute(
            """SELECT id, tipo, seq, criado_em, hora_local, desvio_utc,
                      empresa, embarcacao, camera, usuario, sessao,
                      origem, motivo, versao, detalhes,
                      hash_anterior, hash
               FROM eventos_auditoria
               ORDER BY rowid ASC"""
        ).fetchall()

        falhas: list[dict] = []
        anterior = None
        for row in rows:
            hash_calculado = _calcular_hash(
                row['tipo'], row['seq'], row['criado_em'],
                row['hora_local'], row['desvio_utc'],
                row['empresa'], row['embarcacao'],
                row['camera'], row['usuario'], row['sessao'],
                row['origem'], row['motivo'], row['versao'],
                row['detalhes'], row['hash_anterior'],
            )
            if hash_calculado != row['hash']:
                falhas.append({
                    'linha': row['id'],
                    'motivo': 'hash_alterado',
                    'hash_esperado': hash_calculado,
                    'hash_encontrado': row['hash'],
                    'criado_em': row['criado_em'],
                })
            # O encadeamento: o hash_anterior tem de ser o hash da linha precedente.
            # Sem isto, apagar/inserir/trocar um evento do meio passaria despercebido.
            if anterior is None:
                if row['hash_anterior'] != 'GENESIS':
                    falhas.append({
                        'linha': row['id'],
                        'motivo': 'elo_quebrado',
                        'hash_esperado': 'GENESIS',
                        'hash_encontrado': row['hash_anterior'],
                        'criado_em': row['criado_em'],
                    })
            elif row['hash_anterior'] != anterior['hash'] and not _costura_de_sincronizacao(anterior, row):
                falhas.append({
                    'linha': row['id'],
                    'motivo': 'elo_quebrado',
                    'hash_esperado': anterior['hash'],
                    'hash_encontrado': row['hash_anterior'],
                    'criado_em': row['criado_em'],
                })
            anterior = row

        return (len(falhas) == 0, falhas)
    finally:
        conn.close()


def ultimo_hash(db_path: str = ':memory:') -> str:
    """Devolve o hash da última entrada, ou 'GENESIS' se vazia."""
    conn = _conectar(db_path)
    try:
        row = conn.execute(
            "SELECT hash FROM eventos_auditoria "
            "ORDER BY rowid DESC LIMIT 1"
        ).fetchone()
        return row['hash'] if row else 'GENESIS'
    finally:
        conn.close()


def _where(tipo: Optional[str] = None, desde: Optional[str] = None,
           ate: Optional[str] = None, origem: Optional[str] = None,
           empresa: Optional[str] = None, embarcacao: Optional[str] = None,
           camera: Optional[str] = None,
           tipo_like: bool = False) -> tuple[list[str], list[Any]]:
    """Monta o WHERE e os parâmetros dos filtros (usado por obter() e contar())."""
    where: list[str] = []
    params: list[Any] = []

    if tipo is not None:
        where.append("tipo LIKE ?" if tipo_like else "tipo = ?")
        params.append(tipo)
    if desde is not None:
        where.append("criado_em >= ?")
        params.append(desde)
    if ate is not None:
        where.append("criado_em <= ?")
        params.append(ate)
    if origem is not None:
        where.append("origem = ?")
        params.append(origem)
    if empresa is not None:
        where.append("empresa = ?")
        params.append(empresa)
    if embarcacao is not None:
        where.append("embarcacao = ?")
        params.append(embarcacao)
    if camera is not None:
        where.append("camera = ?")
        params.append(camera)
    return where, params


def obter(
    db_path: str = ':memory:',
    tipo: Optional[str] = None,
    desde: Optional[str] = None,
    ate: Optional[str] = None,
    origem: Optional[str] = None,
    empresa: Optional[str] = None,
    embarcacao: Optional[str] = None,
    camera: Optional[str] = None,
    limite: Optional[int] = 100,
    offset: int = 0,
    desc: bool = False,
    tipo_like: bool = False,
) -> list[dict[str, Any]]:
    """Consulta a trilha com filtros opcionais.

    limite=None devolve tudo; desc=True traz o mais recente primeiro;
    tipo_like=True trata `tipo` como padrão LIKE ('transmissao.%').
    """
    conn = _conectar(db_path)
    try:
        where, params = _where(tipo=tipo, desde=desde, ate=ate, origem=origem,
                               empresa=empresa, embarcacao=embarcacao, camera=camera,
                               tipo_like=tipo_like)

        sql = (
            """SELECT id, seq, criado_em, hora_local, desvio_utc,
                      empresa, embarcacao, camera, usuario, sessao,
                      origem, tipo, motivo, versao, detalhes,
                      hash_anterior, hash
               FROM eventos_auditoria"""
        )
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY rowid DESC" if desc else " ORDER BY rowid ASC"
        if limite is not None:
            sql += " LIMIT ? OFFSET ?"
            params.extend([int(limite), int(offset or 0)])

        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def contar(db_path: str = ':memory:', tipo: Optional[str] = None,
           desde: Optional[str] = None, ate: Optional[str] = None,
           origem: Optional[str] = None, empresa: Optional[str] = None,
           embarcacao: Optional[str] = None, camera: Optional[str] = None,
           tipo_like: bool = False) -> int:
    """Conta as entradas que satisfazem os filtros (mesmos critérios de obter())."""
    conn = _conectar(db_path)
    try:
        where, params = _where(tipo=tipo, desde=desde, ate=ate, origem=origem,
                               empresa=empresa, embarcacao=embarcacao, camera=camera,
                               tipo_like=tipo_like)
        sql = "SELECT COUNT(*) AS n FROM eventos_auditoria"
        if where:
            sql += " WHERE " + " AND ".join(where)
        return int(conn.execute(sql, params).fetchone()['n'])
    finally:
        conn.close()


def tipos_distintos(db_path: str = ':memory:') -> list[str]:
    """Tipos presentes na trilha, em ordem alfabética (dropdown da página)."""
    conn = _conectar(db_path)
    try:
        rows = conn.execute(
            "SELECT DISTINCT tipo FROM eventos_auditoria ORDER BY tipo ASC"
        ).fetchall()
        return [r['tipo'] for r in rows]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# API pública — Fase 4: Auto-reparo (T029-T032)
# ---------------------------------------------------------------------------

def _registrar_reparo(tipo_evento: str, payload: dict,
                      db_path: str, origem: str = 'terra') -> dict:
    """Registra evento de reparo/sincronizacao na trilha."""
    return registrar(
        tipo_evento, origem,
        empresa='__sistema__', embarcacao='__sistema__',
        camera='__sistema__', usuario='__sistema__',
        detalhes=json.dumps(payload, ensure_ascii=False),
        db_path=db_path,
    )


def reparar(db_path: str = ':memory:',
            ate_hash: Optional[str] = None) -> dict[str, Any]:
    """Repara a hash chain local, recalculando hashes a partir do último íntegro.

    1. Valida a chain para encontrar quebras.
    2. Se não houver quebras, retorna early.
    3. Encontra o último hash íntegro antes da primeira quebra.
    4. Recalcula hashes de todas as entradas a partir desse ponto.
    5. Registra um evento 'trilha.reparada' na trilha.

    Returns:
        Dict com resultado.
    """
    ok, falhas = validar_integridade(db_path=db_path)

    if ok:
        return {
            'reparado': False,
            'total_reparado': 0,
            'ultimo_hash_apos_reparo': ultimo_hash(db_path=db_path),
            'quebras_originais': [],
            'evento_reparo_id': None,
            'motivo': 'chain ja esta integra',
        }

    conn = _conectar_sem_gatilhos(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")

        rows = conn.execute(
            """SELECT id, tipo, seq, criado_em, hora_local, desvio_utc,
                      empresa, embarcacao, camera, usuario, sessao,
                      origem, motivo, versao, detalhes,
                      hash_anterior, hash
               FROM eventos_auditoria
               ORDER BY rowid ASC"""
        ).fetchall()

        if not rows:
            raise ValueError("chain vazia — nada a reparar")

        ultimo_hash_integro = None
        indice_primeira_quebra = None
        hash_anterior_calculado = 'GENESIS'

        for i, row in enumerate(rows):
            if row['hash_anterior'] != hash_anterior_calculado:
                indice_primeira_quebra = i
                break

            hash_calculado = _calcular_hash(
                row['tipo'], row['seq'], row['criado_em'],
                row['hora_local'], row['desvio_utc'],
                row['empresa'], row['embarcacao'],
                row['camera'], row['usuario'], row['sessao'],
                row['origem'], row['motivo'], row['versao'],
                row['detalhes'], row['hash_anterior'],
            )
            if hash_calculado != row['hash']:
                indice_primeira_quebra = i
                break

            hash_anterior_calculado = row['hash']
            ultimo_hash_integro = row['hash']

        if indice_primeira_quebra is None:
            conn.rollback()
            return {
                'reparado': False,
                'total_reparado': 0,
                'ultimo_hash_apos_reparo': ultimo_hash(db_path=db_path),
                'quebras_originais': falhas,
                'evento_reparo_id': None,
                'motivo': 'inconsistencia',
            }

        total_reparado = 0
        hash_anterior = ultimo_hash_integro if ultimo_hash_integro else 'GENESIS'

        for i in range(indice_primeira_quebra, len(rows)):
            row = rows[i]

            if ate_hash is not None and row['hash'] == ate_hash:
                break

            novo_hash = _calcular_hash(
                row['tipo'], row['seq'], row['criado_em'],
                row['hora_local'], row['desvio_utc'],
                row['empresa'], row['embarcacao'],
                row['camera'], row['usuario'], row['sessao'],
                row['origem'], row['motivo'], row['versao'],
                row['detalhes'], hash_anterior,
            )

            if novo_hash != row['hash'] or hash_anterior != row['hash_anterior']:
                conn.execute(
                    "UPDATE eventos_auditoria SET hash = ?, hash_anterior = ? "
                    "WHERE id = ?",
                    (novo_hash, hash_anterior, row['id'])
                )
                total_reparado += 1

            hash_anterior = novo_hash

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.executescript("""
            CREATE TRIGGER IF NOT EXISTS trg_eventos_auditoria_no_update
            BEFORE UPDATE ON eventos_auditoria
            FOR EACH ROW
            BEGIN
                SELECT RAISE(ABORT, 'eventos_auditoria e INSERT ONLY — UPDATE nao permitido');
            END;
            CREATE TRIGGER IF NOT EXISTS trg_eventos_auditoria_no_delete
            BEFORE DELETE ON eventos_auditoria
            FOR EACH ROW
            BEGIN
                SELECT RAISE(ABORT, 'eventos_auditoria e INSERT ONLY — DELETE nao permitido');
            END;
        """)
        conn.close()

    evento = _registrar_reparo(EVENTO_REPARO, {
        'total_reparado': total_reparado,
        'quebras_originais': falhas,
        'ultimo_hash_integro': ultimo_hash_integro,
    }, db_path)

    return {
        'reparado': True,
        'total_reparado': total_reparado,
        'ultimo_hash_apos_reparo': ultimo_hash(db_path=db_path),
        'quebras_originais': falhas,
        'evento_reparo_id': evento['id'],
    }


def fragmento_apos(hash_ref: str,
                   db_path: str = ':memory:',
                   limite: int = 1000) -> list[dict[str, Any]]:
    """Devolve entradas da trilha a partir de um hash (exclusive).

    Usa rowid (ordem de inserção) para ordenação determinística.
    """
    conn = _conectar(db_path)
    try:
        if hash_ref == 'GENESIS':
            # 'GENESIS' não é o hash de nenhuma linha: é o elo ANTERIOR à primeira.
            # Pedir a partir dele é pedir a trilha desde o começo — é o que o bordo faz
            # na primeira sincronização, quando ainda não registrou nada.
            rowid_ref = 0
        else:
            row = conn.execute(
                "SELECT rowid FROM eventos_auditoria "
                "WHERE hash = ? LIMIT 1",
                (hash_ref,)
            ).fetchone()
            if not row:
                return []
            rowid_ref = row['rowid']

        rows = conn.execute(
            """SELECT id, seq, criado_em, hora_local, desvio_utc,
                      empresa, embarcacao, camera, usuario, sessao,
                      origem, tipo, motivo, versao, detalhes,
                      hash_anterior, hash
               FROM eventos_auditoria
               WHERE rowid > ?
               ORDER BY rowid ASC LIMIT ?""",
            (rowid_ref, limite)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def sincronizar(ultimo_hash_conhecido: str,
                fragmentos: list[dict[str, Any]],
                db_path: str = ':memory:') -> dict[str, Any]:
    """Sincroniza a trilha local com fragmentos recebidos de terra.

    Regras:
        - O primeiro fragmento deve ter hash_anterior = ultimo_hash_conhecido.
        - Cada fragmento tem seu hash verificado antes de inserir.
        - Conflito de PK: terra vence (INSERT OR REPLACE).
        - Um evento 'trilha.sincronizada' é registrado ao final.
    """
    if not fragmentos:
        return {
            'sincronizado': False,
            'total_inserido': 0,
            'total_conflito': 0,
            'ultimo_hash': ultimo_hash(db_path=db_path),
            'evento_sinc_id': None,
            'motivo': 'nenhum fragmento recebido',
        }

    primeiro = fragmentos[0]
    if primeiro['hash_anterior'] != ultimo_hash_conhecido:
        return {
            'sincronizado': False,
            'total_inserido': 0,
            'total_conflito': 0,
            'ultimo_hash': ultimo_hash(db_path=db_path),
            'evento_sinc_id': None,
            'motivo': (
                f"primeiro fragmento aponta para "
                f"{primeiro['hash_anterior']!r}, "
                f"mas ultimo hash conhecido e {ultimo_hash_conhecido!r}"
            ),
        }

    # O marcador entra ANTES dos fragmentos: ele se encadeia ao fim local e o
    # primeiro fragmento importado se encadeia ao hash que o marcador declara
    # conhecer. É essa emenda única — e verificável — que mantém a cadeia válida
    # e deixa o último hash local igual ao da outra ponta a cada sincronização.
    evento = _registrar_reparo(EVENTO_SINCRONIZACAO, {
        'ultimo_hash_conhecido': ultimo_hash_conhecido,
        'fragmentos_recebidos': len(fragmentos),
    }, db_path, origem='bordo')

    conn = _conectar(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")

        total_inserido = 0
        total_conflito = 0

        for frag in fragmentos:
            hash_calculado = _calcular_hash(
                frag['tipo'], frag['seq'], frag['criado_em'],
                frag['hora_local'], frag['desvio_utc'],
                frag['empresa'], frag['embarcacao'],
                frag['camera'], frag['usuario'], frag['sessao'],
                frag['origem'], frag['motivo'], frag['versao'],
                frag['detalhes'], frag['hash_anterior'],
            )
            if hash_calculado != frag['hash']:
                conn.rollback()
                return {
                    'sincronizado': False,
                    'total_inserido': total_inserido,
                    'total_conflito': total_conflito,
                    'ultimo_hash': ultimo_hash(db_path=db_path),
                    'evento_sinc_id': None,
                    'motivo': (
                        f"hash do fragmento {frag.get('id', '?')} "
                        f"nao confere: esperado {hash_calculado}, "
                        f"encontrado {frag['hash']}"
                    ),
                }

            try:
                conn.execute(
                    """INSERT INTO eventos_auditoria
                    (id, seq, criado_em, hora_local, desvio_utc,
                     empresa, embarcacao, camera, usuario, sessao,
                     origem, tipo, motivo, versao, detalhes,
                     hash_anterior, hash)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                            ?, ?, ?, ?, ?, ?, ?)""",
                    (frag['id'], frag['seq'], frag['criado_em'],
                     frag['hora_local'], frag['desvio_utc'],
                     frag['empresa'], frag['embarcacao'],
                     frag['camera'], frag['usuario'], frag['sessao'],
                     frag['origem'], frag['tipo'], frag['motivo'],
                     frag['versao'], frag['detalhes'],
                     frag['hash_anterior'], frag['hash'])
                )
                total_inserido += 1
            except sqlite3.IntegrityError:
                conn.rollback()

                conn2 = _conectar_sem_gatilhos(db_path)
                try:
                    conn2.execute("BEGIN IMMEDIATE")
                    conn2.execute(
                        """INSERT OR REPLACE INTO eventos_auditoria
                        (id, seq, criado_em, hora_local, desvio_utc,
                         empresa, embarcacao, camera, usuario, sessao,
                         origem, tipo, motivo, versao, detalhes,
                         hash_anterior, hash)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                                ?, ?, ?, ?, ?, ?, ?)""",
                        (frag['id'], frag['seq'], frag['criado_em'],
                         frag['hora_local'], frag['desvio_utc'],
                         frag['empresa'], frag['embarcacao'],
                         frag['camera'], frag['usuario'], frag['sessao'],
                         frag['origem'], frag['tipo'], frag['motivo'],
                         frag['versao'], frag['detalhes'],
                         frag['hash_anterior'], frag['hash'])
                    )
                    conn2.commit()
                finally:
                    conn2.close()
                total_conflito += 1

                conn = _conectar(db_path)
                conn.execute("BEGIN IMMEDIATE")

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return {
        'sincronizado': True,
        'total_inserido': total_inserido,
        'total_conflito': total_conflito,
        'ultimo_hash': ultimo_hash(db_path=db_path),
        'evento_sinc_id': evento['id'],
    }


def verificar_atraso(db_path_bordo: str,
                     db_path_terra: str = ':memory:') -> dict[str, Any]:
    """Compara o último hash do bordo com o do terra."""
    hash_bordo = ultimo_hash(db_path=db_path_bordo)
    hash_terra = ultimo_hash(db_path=db_path_terra)

    conn_bordo = _conectar(db_path_bordo)
    conn_terra = _conectar(db_path_terra)
    try:
        total_bordo = conn_bordo.execute(
            "SELECT count(*) FROM eventos_auditoria"
        ).fetchone()[0]
        total_terra = conn_terra.execute(
            "SELECT count(*) FROM eventos_auditoria"
        ).fetchone()[0]
    finally:
        conn_bordo.close()
        conn_terra.close()

    return {
        'ultimo_hash_bordo': hash_bordo,
        'ultimo_hash_terra': hash_terra,
        'atrasado': hash_bordo != hash_terra,
        'total_bordo': total_bordo,
        'total_terra': total_terra,
    }


# ---------------------------------------------------------------------------
# API pública — Fase 3: Alertas (T016-T021)
# ---------------------------------------------------------------------------

EVENTO_ALERTAS = 'trilha.alertas'

SEVERIDADE_ERRO = 'erro'
SEVERIDADE_AVISO = 'aviso'
SEVERIDADE_INFO = 'info'

# 15 min: o bordo publica a cada 5 min; abaixo disso seria alarme falso.
LACUNA_PADRAO_SEGUNDOS = 900

FAMILIA_TRANSMISSAO = 'transmissao.'
FAMILIA_ORDEM = 'ordem.'


def _eh_evento_de_sistema(tipo: str) -> bool:
    """Marcadores da própria trilha (reparo, sincronização, alertas)."""
    return bool(tipo) and tipo.startswith('trilha.')


def _epoch(criado_em: str) -> Optional[float]:
    """Converte o carimbo da trilha ('...T14:49:36.154Z') em epoch UTC."""
    texto = (criado_em or '').strip().rstrip('Z')
    if not texto:
        return None
    for formato in ('%Y-%m-%dT%H:%M:%S.%f', '%Y-%m-%dT%H:%M:%S'):
        try:
            return datetime.strptime(texto, formato).replace(
                tzinfo=timezone.utc).timestamp()
        except ValueError:
            continue
    return None


def validar_lacunas(db_path: str = ':memory:',
                    limite_segundos: int = LACUNA_PADRAO_SEGUNDOS,
                    limite: int = 100) -> list[dict]:
    """Lacunas na trilha: buracos de tempo entre entradas consecutivas.

    Um buraco maior que `limite_segundos` significa que a trilha ficou sem
    registrar nada naquele intervalo — janela em que um evento pode ter se
    perdido sem deixar rastro. Os marcadores da própria trilha não contam
    (senão a reconciliação viraria alarme de si mesma).
    """
    conn = _conectar(db_path)
    try:
        rows = conn.execute(
            """SELECT id, tipo, origem, criado_em
               FROM eventos_auditoria ORDER BY rowid ASC"""
        ).fetchall()
    finally:
        conn.close()

    lacunas: list[dict] = []
    anterior = None
    for row in rows:
        atual = _epoch(row['criado_em'])
        if anterior is not None and atual is not None:
            segundos = atual - anterior['epoch']
            if (segundos > limite_segundos
                    and not _eh_evento_de_sistema(anterior['tipo'])
                    and not _eh_evento_de_sistema(row['tipo'])):
                lacunas.append({
                    'id': f"lacuna-{anterior['id']}-{row['id']}",
                    'de': anterior['criado_em'],
                    'para': row['criado_em'],
                    'segundos': round(segundos, 3),
                    'tipo_antes': anterior['tipo'],
                    'tipo_depois': row['tipo'],
                    'origem_antes': anterior['origem'],
                    'origem_depois': row['origem'],
                })
                if len(lacunas) >= limite:
                    break
        anterior = {'id': row['id'], 'tipo': row['tipo'], 'origem': row['origem'],
                    'criado_em': row['criado_em'], 'epoch': atual}
    return lacunas


def detectar_orfaos(db_path: str = ':memory:', limite: int = 100) -> list[dict]:
    """Evento de transmissão sem ordem correspondente — ou o contrário.

    A correspondência é pela `sessao`: numa sessão de operação, transmissão e
    ordem de câmera andam juntas. Sessão com uma família e sem a outra indica
    evento perdido (a trilha registrou meio par). Sessões vazias ficam de fora:
    nem todo evento nasce dentro de uma sessão de operação.
    """
    conn = _conectar(db_path)
    try:
        rows = conn.execute(
            """SELECT id, tipo, sessao, origem, criado_em
               FROM eventos_auditoria
               WHERE sessao IS NOT NULL AND sessao <> ''
               ORDER BY rowid ASC"""
        ).fetchall()
    finally:
        conn.close()

    por_sessao: dict[str, dict[str, list[dict]]] = {}
    for row in rows:
        if row['tipo'].startswith(FAMILIA_TRANSMISSAO):
            familia = 'transmissao'
        elif row['tipo'].startswith(FAMILIA_ORDEM):
            familia = 'ordem'
        else:
            continue
        por_sessao.setdefault(row['sessao'], {'transmissao': [], 'ordem': []})
        por_sessao[row['sessao']][familia].append({
            'id': row['id'], 'tipo': row['tipo'],
            'origem': row['origem'], 'criado_em': row['criado_em'],
        })

    orfaos: list[dict] = []
    for sessao in sorted(por_sessao):
        familias = por_sessao[sessao]
        tem_transmissao = bool(familias['transmissao'])
        tem_ordem = bool(familias['ordem'])
        if tem_transmissao == tem_ordem:
            continue
        evento = (familias['transmissao'] or familias['ordem'])[0]
        orfaos.append({
            'id': f"orfao-{sessao}-{'transmissao' if tem_transmissao else 'ordem'}",
            'sessao': sessao,
            'motivo': 'transmissao_sem_ordem' if tem_transmissao else 'ordem_sem_transmissao',
            'evento_id': evento['id'],
            'tipo': evento['tipo'],
            'origem': evento['origem'],
            'criado_em': evento['criado_em'],
        })
        if len(orfaos) >= limite:
            break
    return orfaos


def verificar_alertas(db_path: str = ':memory:',
                      limite_segundos: int = LACUNA_PADRAO_SEGUNDOS) -> dict[str, Any]:
    """Consolida os alertas ativos da trilha (chain, lacunas e órfãos)."""
    alertas: list[dict] = []

    ok, falhas = validar_integridade(db_path=db_path)
    if not ok:
        alertas.append({
            'id': 'chain-quebrada',
            'tipo': 'chain_quebrada',
            'severidade': SEVERIDADE_ERRO,
            'titulo': f"Chain quebrada — {len(falhas)} quebra(s)",
            'detalhe': '; '.join(
                f"{f.get('motivo', '?')} em {str(f.get('linha'))[:8]}" for f in falhas[:3]),
            'quantidade': len(falhas),
            'dados': falhas[:20],
        })

    for lacuna in validar_lacunas(db_path=db_path, limite_segundos=limite_segundos):
        alertas.append({
            'id': lacuna['id'],
            'tipo': 'lacuna',
            'severidade': SEVERIDADE_AVISO,
            'titulo': f"Lacuna de {int(lacuna['segundos'])}s na trilha",
            'detalhe': (f"{lacuna['tipo_antes']} → {lacuna['tipo_depois']} "
                        f"({lacuna['de']} → {lacuna['para']})"),
            'quantidade': 1,
            'dados': lacuna,
        })

    for orfao in detectar_orfaos(db_path=db_path):
        alertas.append({
            'id': orfao['id'],
            'tipo': 'evento_orfao',
            'severidade': SEVERIDADE_AVISO,
            'titulo': ('Transmissão sem ordem correspondente'
                       if orfao['motivo'] == 'transmissao_sem_ordem'
                       else 'Ordem sem transmissão correspondente'),
            'detalhe': (f"sessão {orfao['sessao']} · evento {orfao['tipo']} "
                        f"({str(orfao['evento_id'])[:8]})"),
            'quantidade': 1,
            'dados': orfao,
        })

    por_severidade = {SEVERIDADE_ERRO: 0, SEVERIDADE_AVISO: 0, SEVERIDADE_INFO: 0}
    for alerta in alertas:
        por_severidade[alerta['severidade']] = por_severidade.get(alerta['severidade'], 0) + 1

    return {
        'total': len(alertas),
        'por_severidade': por_severidade,
        'alertas': alertas,
        'limite_segundos': limite_segundos,
        'verificado_em': _agora_local()[0],
    }


class ReconciliacaoAlertas:
    """Reconciliação periódica dos alertas (T021).

    A cada passada verifica os alertas ativos e, quando o CONJUNTO muda, registra
    um evento 'trilha.alertas' na própria trilha — o histórico dos alertas fica
    auditável como todo o resto.
    """

    def __init__(self, db_path: str = ':memory:',
                 intervalo: int = 60,
                 limite_segundos: int = LACUNA_PADRAO_SEGUNDOS):
        self.db_path = db_path
        self.intervalo = intervalo
        self.limite_segundos = limite_segundos
        self.ultimo_estado: Optional[dict] = None
        self.novos: list[dict] = []
        self._thread: Optional[threading.Thread] = None
        self._ativo = threading.Event()

    def rodar_uma_vez(self, registrar_evento: bool = True) -> dict:
        estado = verificar_alertas(db_path=self.db_path,
                                   limite_segundos=self.limite_segundos)
        estado_anterior = self.ultimo_estado
        antes = sorted(a['id'] for a in estado_anterior['alertas']) if estado_anterior else []
        agora = sorted(a['id'] for a in estado['alertas'])

        self.novos = [] if estado_anterior is None else [
            a for a in estado['alertas'] if a['id'] not in antes]

        if registrar_evento and antes != agora:
            _registrar_reparo(EVENTO_ALERTAS, {
                'total': estado['total'],
                'por_severidade': estado['por_severidade'],
                'ids': agora,
                'novos': [a['id'] for a in self.novos],
            }, self.db_path, origem='bordo')

        self.ultimo_estado = estado
        return estado

    def _loop(self):
        while not self._ativo.is_set():
            try:
                self.rodar_uma_vez()
            except Exception as e:  # nunca derruba quem chamou
                import sys
                print(f"[ReconciliacaoAlertas] erro: {e}", file=sys.stderr)
            self._ativo.wait(timeout=self.intervalo)

    def iniciar(self):
        if self._thread and self._thread.is_alive():
            return
        self._ativo.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def parar(self):
        self._ativo.set()
        if self._thread:
            self._thread.join(timeout=10)

    @property
    def rodando(self) -> bool:
        return self._thread is not None and self._thread.is_alive()


def reconciliar_alertas(db_path: str = ':memory:',
                        intervalo: int = 60,
                        limite_segundos: int = LACUNA_PADRAO_SEGUNDOS) -> ReconciliacaoAlertas:
    """Liga a reconciliação periódica de alertas e devolve o reconciliador."""
    rec = ReconciliacaoAlertas(db_path=db_path, intervalo=intervalo,
                               limite_segundos=limite_segundos)
    rec.iniciar()
    return rec


# ---------------------------------------------------------------------------
# Agendador (T031)
# ---------------------------------------------------------------------------

class AgendadorSincronizacao:
    """Agendador que verifica e sincroniza a trilha periodicamente."""

    def __init__(self,
                 db_path_bordo: str,
                 buscar_fragmentos: callable,
                 intervalo: int = 300):
        self.db_path_bordo = db_path_bordo
        self.buscar_fragmentos = buscar_fragmentos
        self.intervalo = intervalo
        self._thread: Optional[threading.Thread] = None
        self._ativo = threading.Event()

    def _loop(self):
        while not self._ativo.is_set():
            try:
                ultimo = ultimo_hash(db_path=self.db_path_bordo)
                fragmentos = self.buscar_fragmentos(ultimo)
                if fragmentos:
                    sincronizar(ultimo, fragmentos, db_path=self.db_path_bordo)
            except Exception as e:
                import sys
                print(f"[AgendadorSincronizacao] erro: {e}", file=sys.stderr)
            self._ativo.wait(timeout=self.intervalo)

    def iniciar(self):
        if self._thread and self._thread.is_alive():
            return
        self._ativo.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def parar(self):
        self._ativo.set()
        if self._thread:
            self._thread.join(timeout=10)

    @property
    def rodando(self) -> bool:
        return self._thread is not None and self._thread.is_alive()


def agendar_sincronizacao(db_path_bordo: str,
                          buscar_fragmentos: callable,
                          intervalo: int = 300) -> AgendadorSincronizacao:
    ag = AgendadorSincronizacao(
        db_path_bordo=db_path_bordo,
        buscar_fragmentos=buscar_fragmentos,
        intervalo=intervalo,
    )
    ag.iniciar()
    return ag
