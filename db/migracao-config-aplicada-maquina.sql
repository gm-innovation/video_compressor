-- A RESPOSTA DO BORDO PASSA A SER POR MAQUINA (dono, 07/12/2026).
--
-- Duas maquinas reportando como bordo da MESMA embarcacao (um notebook de teste com app antigo rodando
-- como PC de captura) faziam a resposta de uma sobrescrever a do PC de captura de verdade: o painel do
-- HD mostrava o disco e o "chave desconhecida" do notebook. Sem a `maquina` na chave nao da' para
-- saber de quem e' a resposta.
--
-- SQLite nao altera a PRIMARY KEY no lugar: a tabela e' recriada preservando TODAS as linhas (as
-- antigas ficam com maquina '' e continuam valendo enquanto o PC de captura nao se identificar).
-- Rodado pelo `inicializar()` da API quando ele ve' que a coluna `maquina` nao existe — assim toda
-- instalacao que atualiza se conserta sozinha, sem passo manual. Rodar duas vezes nao faz mal.
PRAGMA foreign_keys = OFF;
BEGIN;
CREATE TABLE config_aplicada_bordo_novo (
  embarcacao_id  TEXT NOT NULL,
  camera_id      TEXT NOT NULL DEFAULT '',
  chave          TEXT NOT NULL,
  valor          TEXT NOT NULL DEFAULT '',
  versao         INTEGER NOT NULL DEFAULT 0,
  motivo         TEXT DEFAULT '',
  atualizado_em  TEXT NOT NULL,
  maquina        TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (embarcacao_id, camera_id, chave, maquina)
);
INSERT INTO config_aplicada_bordo_novo
  (embarcacao_id,camera_id,chave,valor,versao,motivo,atualizado_em,maquina)
  SELECT embarcacao_id,camera_id,chave,valor,versao,motivo,atualizado_em,'' FROM config_aplicada_bordo;
DROP TABLE config_aplicada_bordo;
ALTER TABLE config_aplicada_bordo_novo RENAME TO config_aplicada_bordo;
COMMIT;
PRAGMA foreign_keys = ON;
