-- Fase 4: fronts do cliente (app/) e do admin (admin/) + preparacao da Fase 5 (analises).
-- Mesma forma do alvo Postgres: sessao por usuario, auditoria de acesso ao video e evento de analise.

CREATE TABLE IF NOT EXISTS clientes (
  id     TEXT PRIMARY KEY,
  nome   TEXT NOT NULL,
  ativo  INTEGER NOT NULL DEFAULT 1,
  -- O ENDERECO DO LADO TERRA PADRAO DA EMPRESA (dono, 09/12/2026 — rodada 045): vale para as
  -- embarcacoes dela que nao tiverem o proprio endereco; vazio = o endereco da instalacao.
  terra_url TEXT DEFAULT '',
  -- A LOGO DA EMPRESA (rodada 048, dono 10/12/2026: "quero inserir a logo da empresa no card da
  -- empresa"). A imagem fica AQUI, no banco (BLOB) — o backup cobre e nao nasce caminho novo em disco.
  -- `logo_tipo` guarda o Content-Type medido na assinatura do arquivo; `logo_em` a hora da troca.
  logo      BLOB,
  logo_tipo TEXT DEFAULT '',
  logo_em   TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS embarcacoes (
  id         TEXT PRIMARY KEY,
  cliente_id TEXT NOT NULL REFERENCES clientes(id),
  nome       TEXT NOT NULL,
  imo        TEXT DEFAULT '',
  -- O ENDERECO DO LADO TERRA DESTA EMBARCACAO (dono, 07/12/2026 — rodada 030, decisao D1+D3): o lado
  -- terra pode ser a nossa VPS, um servidor ou um NAS do cliente. Vazio = o endereco da instalacao.
  terra_url  TEXT DEFAULT '',
  estado     TEXT NOT NULL DEFAULT 'em operacao',
  -- RADAR desta embarcacao (Fase 6, 17/11/2026): cada embarcacao pode ter o SEU radar. A fonte e' um
  -- arquivo de sinal (.drq) ou o radar pela rede (tcp://host:porta); o modo e a taxa sao os do dono
  -- (PPI/cru, 1 imagem por volta/30 fps) e o alvo sai da lista fechada de qualidade.
  radar_fonte TEXT DEFAULT '',
  radar_modo  TEXT DEFAULT 'ppi',
  radar_taxa  TEXT DEFAULT '30fps',
  radar_alvo  TEXT DEFAULT '',
  -- A FOTO DA EMBARCACAO (rodada 048, dono 10/12/2026: "quero poder inserir a foto da embarcacao").
  -- Mesmo desenho da logo da empresa: a imagem no banco (BLOB), o tipo medido na assinatura e a hora.
  foto      BLOB,
  foto_tipo TEXT DEFAULT '',
  foto_em   TEXT DEFAULT ''
);

-- camera do produto: aponta para o fluxo que o lado terra publica. NAO guarda segredo de camera.
-- O endereco (ip/porta/protocolo/canal) fica aqui so' para a OPERACAO consultar em
-- `/api/cameras/detalhe`; `GET /api/cameras` (tela do cliente) nunca devolve esses campos.
CREATE TABLE IF NOT EXISTS cameras (
  id            TEXT PRIMARY KEY,
  embarcacao_id TEXT NOT NULL REFERENCES embarcacoes(id),
  rotulo        TEXT NOT NULL,
  fluxo_id      TEXT NOT NULL,
  local         TEXT DEFAULT '',
  ativo         INTEGER NOT NULL DEFAULT 1,
  ip            TEXT DEFAULT '',
  porta         TEXT DEFAULT '',
  protocolo     TEXT DEFAULT 'rtsp',
  canal         TEXT DEFAULT '',
  -- alvo de bitrate DESTA camera: duas cenas diferentes nao precisam do mesmo alvo (e' o que
  -- aparecia como "a cam-02 perde qualidade" sem numero nenhum para comparar).
  alvo          TEXT DEFAULT '',
  -- TIPO (dono, 25/11/2026): 'camera' | 'radar' | 'flir'. E' o que decide o que o observador
  -- (Petrobras/IBAMA) ve de todas as empresas: o radar de oleo e a FLIR (se houver), e nada mais.
  tipo          TEXT NOT NULL DEFAULT 'camera',
  -- TIPO DECIDIDO PELO ADMIN (plano unico, 25/11/2026): 0 = o bordo ainda propoe o tipo no anuncio;
  -- 1 = o admin escolheu no cartao da camera e o anuncio do bordo nao sobrescreve mais.
  tipo_definido_pelo_admin INTEGER NOT NULL DEFAULT 0,
  -- ATIVO DECIDIDO PELO ADMIN (rodada 046, dono 10/12/2026): "na area do admin eu devo poder marcar a
  -- camera se transmite ou nao". 1 = o admin marcou (transmite / nao transmite) e o anuncio do bordo
  -- NAO sobrescreve mais o `ativo` (era o que fazia a camera desativada voltar em ~3 min).
  ativo_definido_pelo_admin INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS usuarios (
  id         TEXT PRIMARY KEY,
  email      TEXT NOT NULL UNIQUE,
  nome       TEXT NOT NULL,
  papel      TEXT NOT NULL CHECK (papel IN ('cliente','operador','admin','tecnico','observador')),
  cliente_id TEXT REFERENCES clientes(id),   -- cliente so ve a propria empresa
  senha_hash TEXT NOT NULL,
  salt       TEXT NOT NULL,
  interacoes INTEGER NOT NULL DEFAULT 200000,
  ativo      INTEGER NOT NULL DEFAULT 1,
  criado_em  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sessoes (
  token      TEXT PRIMARY KEY,
  usuario_id TEXT NOT NULL REFERENCES usuarios(id),
  criado_em  TEXT NOT NULL DEFAULT (datetime('now')),
  expira_em  TEXT NOT NULL,
  user_agent TEXT DEFAULT ''
);

-- quem viu qual camera, quando (LGPD: imagem de pessoa identificavel)
CREATE TABLE IF NOT EXISTS auditoria_acesso (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  usuario_id TEXT,
  email      TEXT,
  acao       TEXT NOT NULL,
  alvo       TEXT NOT NULL,
  em         TEXT NOT NULL DEFAULT (datetime('now')),
  ip         TEXT DEFAULT ''
);

-- modulo de acompanhamento: documento que o admin exporta pelo proprio sistema
CREATE TABLE IF NOT EXISTS documentos (
  slug         TEXT PRIMARY KEY,
  titulo       TEXT NOT NULL,
  caminho      TEXT NOT NULL,
  versao       TEXT NOT NULL,
  status       TEXT NOT NULL DEFAULT 'atual' CHECK (status IN ('atual','desatualizado','obsoleto')),
  atualizado_em TEXT NOT NULL
);

-- Fase 5: o agente de analise a bordo sobe EVENTO e CONTAGEM (nao o video)
CREATE TABLE IF NOT EXISTS analytics_eventos (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  camera_id  TEXT NOT NULL REFERENCES cameras(id),
  tipo       TEXT NOT NULL,                 -- ex.: contagem, zona_restrita, sem_epi
  inicio     TEXT NOT NULL,
  fim        TEXT,
  confianca  REAL,
  clipe      TEXT DEFAULT '',
  metadados  TEXT NOT NULL DEFAULT '{}',
  criado_em  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS analytics_contagens (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  camera_id    TEXT NOT NULL REFERENCES cameras(id),
  janela_inicio TEXT NOT NULL,
  janela_fim    TEXT NOT NULL,
  entrou       INTEGER NOT NULL DEFAULT 0,
  saiu         INTEGER NOT NULL DEFAULT 0,
  pico         INTEGER NOT NULL DEFAULT 0,
  fonte        TEXT NOT NULL DEFAULT '',   -- medicao/evidencia que sustenta o numero
  criado_em    TEXT NOT NULL DEFAULT (datetime('now'))
);

-- decisoes (ADR) registradas pelo admin: o plano e o codigo consultam a mesma fonte
CREATE TABLE IF NOT EXISTS decisoes (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  data     TEXT NOT NULL,
  titulo   TEXT NOT NULL,
  texto    TEXT NOT NULL,
  autor    TEXT NOT NULL,
  fase_id  TEXT REFERENCES fases(id),
  criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);
