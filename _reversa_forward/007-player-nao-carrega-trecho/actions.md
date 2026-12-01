# Ações — 007: o player não carrega o trecho que chega DEPOIS

| # | Ação | Onde | Estado |
|---|------|------|--------|
| A-01 | Medir a causa com o bloco REAL da VPS (10:46:37 → 10:46:43) e reproduzir o erro de mídia | bancada (Chrome) | ✅ |
| A-02 | `trechoTemBytes(p)` — o trecho só é jogável com bytes em terra | `app/app.js` | ✅ |
| A-03 | `desenharTrecho()` monta o `<video>` só com bytes (`temBytes`) | `app/app.js` | ✅ |
| A-04 | `pintaEstadoDoTrecho()` esconde a caixa sem bytes + texto "o bordo está enviando…" | `app/app.js` | ✅ |
| A-05 | Recuperação: `<video>` em erro → re-montagem com cache-buster (`&t=<n>`, teto 3) | `app/app.js` | ✅ |
| A-06 | `/api/hd/tocar` de arquivo **0 byte** → **409** `{estado: 'pedindo'}` | `ground/api.py` | ✅ |
| A-07 | Gravador de blocos: `-pix_fmt yuv420p` nos **dois** ramos | `ground/gravacao_continua.py` | ✅ |
| A-08 | Prova vermelha da jornada (6 falhas no código antigo) | `tests/e2e-trecho-que-chega-depois.py` | ✅ |
| A-09 | Prova da recuperação do `<video>` podre | `tests/e2e-player-se-recupera-do-erro.py` | ✅ |
| A-10 | Prova de que a rota nunca serve corpo vazio | `tests/test-tocar-sem-bytes.py` | ✅ |
| A-11 | Prova de que o gravador sai 4:2:0 (4:2:2 → 4:2:0 com os flags do comando) | `tests/test-bloco-em-4-2-0.py` | ✅ |
| A-12 | RODADA 0.40.0 na regressão | `tools/regressao-0130.py` | ✅ |
| A-13 | Suíte completa | `tools/regressao-0130.py` | ⏳ |
| A-14 | Bump 0.40.0 + deploy VPS + release + vault + sync | `tools/`, `Temp/` | ⏳ |
