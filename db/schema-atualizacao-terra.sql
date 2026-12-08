-- O CANAL DE ATUALIZACAO DO TERRA DO CLIENTE + A TRILHA IMUTAVEL (rodada 030, T014/T015).
--
-- D4 do dono (verbatim, 07/12/2026): *"nos podemos acessar tanto o terra quanto o bordo... no caso do
-- terra, devemos poder enviar atualizacoes e o app cliente autorizar"*. A regra do bordo vale: NADA abre
-- porta. Nos REGISTRAMOS o pedido; o terra do cliente o recebe na RESPOSTA da publicacao do vinculo (T012)
-- e devolve a DECISAO na publicacao seguinte. O app do cliente AUTORIZA antes de instalar.
--
-- A trilha e' APPEND-ONLY e ENCADEADA: cada evento carrega o selo (`sha`) do evento anterior. Apagar ou
-- mudar uma linha quebra a corrente — e' o que `atualizacao.verificar()` mede (T015: quem pediu, a versao,
-- a autorizacao).
CREATE TABLE IF NOT EXISTS atualizacoes_terra (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  pedido_id    INTEGER NOT NULL DEFAULT 0,   -- 0 = a propria linha do pedido; >0 = evento daquele pedido
  evento       TEXT NOT NULL DEFAULT 'pedido', -- pedido | autorizada | recusada | aplicada
  terra_url    TEXT NOT NULL DEFAULT '',
  embarcacao   TEXT NOT NULL DEFAULT '',
  versao_alvo  TEXT NOT NULL DEFAULT '',
  pacote_url   TEXT NOT NULL DEFAULT '',
  quem         TEXT NOT NULL DEFAULT '',      -- quem pediu (nos) / quem autorizou (o cliente)
  quando       TEXT NOT NULL,
  detalhe      TEXT NOT NULL DEFAULT '',
  anterior_sha TEXT NOT NULL DEFAULT '',
  sha          TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_atualizacoes_terra_emb ON atualizacoes_terra(embarcacao, id DESC);
