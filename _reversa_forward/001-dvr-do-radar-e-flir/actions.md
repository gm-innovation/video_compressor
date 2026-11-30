# Ações: DVR/NVR do radar de óleo e da FLIR

> Feature: `001-dvr-do-radar-e-flir` · Rodada: **0.33.0**
> Base: `roadmap.md` · `[//]` = pode rodar em paralelo (arquivos diferentes, sem dependência)

| ID | Ação | Arquivo alvo | Depende de | Estado |
|----|------|--------------|------------|--------|
| A-01 | Desenhar a faixa do dia (24 barras de hora, preenchimento proporcional, "agora") | `app/app.js` | — | FEITA |
| A-02 | Desenhar os 60 minutos da hora escolhida; gravado clica, buraco não | `app/app.js` | A-01 | FEITA |
| A-03 | Ligar a faixa ao ciclo de desenho e escondê-la fora de Gravações | `app/app.js` | A-01 | FEITA |
| A-04 | [//] O bloco `#hd-linha-do-dia` na página | `app/index.html` | — | FEITA |
| A-05 | [//] O desenho da faixa (`.linha-do-dia`, `.ldd-*`) | `fronts/vms.css` | — | FEITA |
| A-06 | J5: apagar o gravado em terra no ramo `"encerrar"` e auditar | `ground/api.py` | — | FEITA |
| A-07 | Prova de tela da faixa (Chromium + API de verdade) | `tests/e2e-dvr-linha-do-tempo.py` | A-02, A-03, A-04, A-05 | FEITA — 16/16 |
| A-08 | Prova vermelha/verde da J5 | `tests/test-j5-saida-da-tela-apaga-o-gravado.py` | A-06 | FEITA — 5/5 (4/5 falham sem a correção) |
| A-09 | Entrar na regressão | `tools/regressao-0130.py` | A-07, A-08 | FEITA |
| A-10 | Bump, instalador, commit/push, deploy na VPS, release e vault | `VERSION`, `desktop/package.json`, `tools/publicar-releases.py` | A-09 | EM CURSO |

## Fora do escopo desta rodada (declarado)

| ID | Ação | Por quê |
|----|------|---------|
| B-01 | Túnel de leitura com `Range`/cache em terra (Fase 3) | hoje o clique usa `/api/hd/pedir` (bloco inteiro) |
| B-02 | Grade só radar+FLIR e "baixar o intervalo" (Fase 4 P1) | outra rodada |
| B-03 | Miniaturas na fita (Fase 4 P2) e "gravado em terra" no mesmo player (Fase 5 P2) | outra rodada |
| B-04 | Extração reversa para `_reversa_sdd/` (Scout + checkpoint humano) | o Discovery para no checkpoint do dono |
