# Ações — 008: a linha do tempo abaixo do player e a agulha de segundo a segundo

| # | Ação | Onde | Estado |
|---|------|------|--------|
| A-01 | Medir a causa na produção (sonda `probe0192-agulha.py`, Chrome real) | `scratch/` | ✅ |
| A-02 | `#hd-linha-do-dia` passa a vir **depois** do `#hd-trecho` (a fita abaixo do player) | `app/index.html` | ✅ |
| A-03 | O rótulo reserva do cursor vira `--:--:--` (o relógio com segundo) | `app/index.html` | ✅ |
| A-04 | `JANELAS_DA_FITA` ganha `20m` e `5m` | `app/app.js` | ✅ |
| A-05 | `S.janela` = **20** (padrão de segundo a segundo) + `S.agoraMin` | `app/app.js` | ✅ |
| A-06 | `janelaDaFita()`: a janela fecha no "agora" (`agoraMin - 0,85·janela`) | `app/app.js` | ✅ |
| A-07 | `hhmmss()` (HH:MM:SS) no cursor, no rótulo da agulha e no desenho da fita | `app/app.js` | ✅ |
| A-08 | Régua com passo de **minuto** nos degraus de 20 m e 5 m | `app/app.js` | ✅ |
| A-09 | `animarAgulha()`/`ligarAgulha()` — `requestAnimationFrame` enquanto o `<video>` ativo toca | `app/app.js` | ✅ |
| A-10 | O teto do `<video>` sobe de 60 vh para **70 vh** | `fronts/vms.css` | ✅ |
| A-11 | As 8 provas que clicam na fita voltam o zoom para 24h antes do clique | `tests/e2e-*.py` | ✅ |
| A-12 | Prova da ordem/zoom/payer/agulha/relógio (nova) | `tests/e2e-agulha-de-segundo-e-fita-abaixo-do-player.py` | ✅ |
| A-13 | RODADA 0.41.0 na regressão | `tools/regressao-0130.py` | ✅ |
| A-14 | Suíte completa (a prova nova + as 75 anteriores) | `tools/regressao-0130.py` | ✅ |
| A-15 | Bump 0.41.0 + deploy VPS + release + vault + `sync` | `tools/`, `Temp/` | ✅ |

## Números medidos

| Medida | 0.40.0 | 0.41.0 |
|---|---|---|
| Pixels da fita por segundo de vídeo (janela padrão) | 0,015 px/s (24 h) | **0,96 px/s** (20 min) |
| Duração de 1 px de fita | 65,7 s | ≈ 0,9 s |
| Relógio da agulha | HH:MM | **HH:MM:SS** |
| Teto do `<video>` | 60 vh | **70 vh** |
| Posição da fita | acima do player | **abaixo do player** |
