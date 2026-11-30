# Ações — 006: o player não vaza da tela de Gravações + a agulha acompanha o vídeo

| # | Ação | Onde | Estado |
|---|------|------|--------|
| A-01 | Prova de tela vermelha (6 verificações) | `tests/e2e-o-player-nao-vaza-de-tela.py` | ✅ nasceu vermelha |
| A-02 | `desenharTela()` esconde `#hd-trecho` fora de `gravacoes` | `app/app.js` | ✅ |
| A-03 | Sair da tela PAUSA os dois `<video>` (`PLAYER.pausadoPelaTela`, com `||`) | `app/app.js` | ✅ |
| A-04 | Voltar para a tela RETOMA o trecho (`desenharTrecho()`) | `app/app.js` | ✅ |
| A-05 | `agulhaDoVideo(slot)` no `timeupdate` do `<video>` ativo | `app/app.js` | ✅ |
| A-06 | Guardar `S.fitaIni`/`S.fitaJanela` do desenho vigente | `app/app.js` | ✅ |
| A-07 | Zoom: agulha fora da janela → redesenha (recentraliza) | `app/app.js` | ✅ |
| A-08 | RODADA 0.39.0 na regressão | `tools/regressao-0130.py` | ✅ |
| A-09 | Suíte completa | `tools/regressao-0130.py` | ⏳ |
| A-10 | Bump 0.39.0 + deploy VPS + release + vault | `tools/`, `Temp/` | ⏳ |
