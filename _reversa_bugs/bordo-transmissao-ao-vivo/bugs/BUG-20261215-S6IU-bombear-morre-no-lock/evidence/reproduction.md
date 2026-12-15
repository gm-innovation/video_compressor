# Capsula de reproducao — BUG-20261215-S6IU

- **Commit base:** 4e507c8 (main local)
- **Ambiente:** Windows 11, o app LECSOR (Electron) rodando; ground/api.py + ground/ingestao.py sob o
  Python embutido; banco SQLite db/pipeline.db.
- **Comando/observacao:** o defeito nao e' de comando — e' a excecao no thread do envio, lida do log.
- **Evidencia:** evidence/api-erro.log — Exception in thread Thread-2543 (_bombear) -> ground/ingestao.py:665
  -> sqlite3.OperationalError: database is locked (mtime 14/12 17:30:12).
- **Taxa:** 1/1 ocorrencia medida (o traceback e' um fato gravado). A reproducao deterministica exige
  concorrencia real no SQLite (api/gravadores escrevendo); NAO reproduzida em bancada ate aqui.
- **Gatilho suspeito:** um escritor segurando o lock de escrita alem dos 30 s do busy_timeout.
