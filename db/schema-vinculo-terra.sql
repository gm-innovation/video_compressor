-- O VINCULO DO TERRA DO CLIENTE COM A NOSSA OPERACAO (rodada 030, T012/T013).
--
-- Decisao do dono (verbatim, 07/12/2026): *"nos podemos acessar tanto o terra quanto o bordo... no caso do
-- terra, devemos poder enviar atualizacoes e o app cliente autorizar"* (D4 ampliada). E a regra que ja'
-- vale para o bordo (nunca abrir porta), agora do outro lado: o TERRA DO CLIENTE nao abre porta nenhuma
-- na rede dele — ele PUBLICA. De tempo em tempo ele empurra para a nossa operacao quem ele e' (URL +
-- identificacao) e o que ele ve': o estado DELE e o ULTIMO SINAL CONHECIDO do bordo.
--
-- Nada de segredo de camera aqui: e' o retrato de operacao (versao, contagens, estado do bordo).
CREATE TABLE IF NOT EXISTS vinculos_terra (
  terra_url     TEXT NOT NULL,                 -- o endereco publico do terra do cliente (como ele se ve')
  embarcacao    TEXT NOT NULL DEFAULT '',      -- a embarcacao que aquele terra serve ('' = nao declarada)
  empresa       TEXT NOT NULL DEFAULT '',
  versao        TEXT NOT NULL DEFAULT '',      -- a versao do lado terra que publicou
  estado_terra  TEXT NOT NULL DEFAULT '',      -- JSON do que o terra ve' de si (versao, contagens)
  estado_bordo  TEXT NOT NULL DEFAULT '',      -- JSON do ULTIMO SINAL CONHECIDO do bordo (maquina, versao, ha' quanto)
  recebido_em   TEXT NOT NULL,
  PRIMARY KEY (terra_url, embarcacao)
);
CREATE INDEX IF NOT EXISTS ix_vinculos_terra_emb ON vinculos_terra(embarcacao, recebido_em DESC);
