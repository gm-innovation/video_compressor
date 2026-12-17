-- 067 — Trilha de auditoria de transmissao e gravacao
-- T001: Schema SQLite da trilha append-only com hash chain
-- Schema: eventos_auditoria (Fase 1, correcao de supervisao)
--
-- Regras:
--   * INSERT ONLY — nenhum UPDATE ou DELETE e permitido (gatilhos abaixo)
--   * hash = SHA-256 do JSON ordenado de todos os campos (excluindo hash)
--   * hash_anterior = hash da linha anterior (por criado_em, desempate por id)
--   * Primeira entrada: hash_anterior = 'GENESIS'
--   * Origem: 'bordo' | 'terra'
--   * Seq: incremental por origem (bordo e terra tem sequencias independentes)
--   * Empresa/embarcacao: chaves estaveis (A001 - cross-check audit)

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

-- Gatilho: impede UPDATE
CREATE TRIGGER IF NOT EXISTS trg_eventos_auditoria_no_update
BEFORE UPDATE ON eventos_auditoria
FOR EACH ROW
BEGIN
    SELECT RAISE(ABORT, 'eventos_auditoria e INSERT ONLY — UPDATE nao permitido');
END;

-- Gatilho: impede DELETE
CREATE TRIGGER IF NOT EXISTS trg_eventos_auditoria_no_delete
BEFORE DELETE ON eventos_auditoria
FOR EACH ROW
BEGIN
    SELECT RAISE(ABORT, 'eventos_auditoria e INSERT ONLY — DELETE nao permitido');
END;

-- Indices para consulta
CREATE INDEX IF NOT EXISTS ix_eventos_criado_em     ON eventos_auditoria(criado_em);
CREATE INDEX IF NOT EXISTS ix_eventos_tipo           ON eventos_auditoria(tipo);
CREATE INDEX IF NOT EXISTS ix_eventos_origem         ON eventos_auditoria(origem);
CREATE INDEX IF NOT EXISTS ix_eventos_empresa        ON eventos_auditoria(empresa);
CREATE INDEX IF NOT EXISTS ix_eventos_embarcacao     ON eventos_auditoria(embarcacao);
CREATE INDEX IF NOT EXISTS ix_eventos_camera         ON eventos_auditoria(camera);
CREATE INDEX IF NOT EXISTS ix_eventos_hash_anterior  ON eventos_auditoria(hash_anterior);
CREATE INDEX IF NOT EXISTS ix_eventos_seq_origem     ON eventos_auditoria(origem, seq);
