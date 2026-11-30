# Ações: DVR/NVR do radar de óleo e da FLIR

> Feature: `001-dvr-do-radar-e-flir` · Rodada: **0.34.0**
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
| A-10 | Bump, instalador, commit/push, deploy na VPS, release e vault (0.33.0) | `VERSION`, `desktop/package.json`, `tools/publicar-releases.py` | A-09 | FEITA |

## Rodada 0.34.0 — a tela vira UM caminho só e o bordo avisa do bloco que não abre

> Plano: `.hermes/plans/2026-11-30-tela-de-gravacoes-simples-e-o-player-que-nao-toca.md` (D1–D4 fechadas
> com o dono, 30/11/2026).

| ID | Ação | Arquivo alvo | Depende de | Estado |
|----|------|--------------|------------|--------|
| A-11 | Tirar o filtro `de…até` (hora/minuto) + os 4 atalhos e pôr o SELETOR DE DIA (passo + campo + hoje) | `app/index.html` | — | FEITA |
| A-12 | Saírem `encherSeletoresDoPeriodo`/`aplicarAtalho`/`lerPeriodo`/`montarBarraDoTempo`/`blocoDoHd`; `blocoDeTerra` vira "Suas gravações"; a tela empilha só ele; o passo de dia; a nota do SPS/PPS | `app/app.js` | A-11 | FEITA |
| A-13 | Saírem `.grupo-hd`/`.faixa-hd input`/`.faixa-hd select`; entrar o passo de dia | `fronts/vms.css` | A-11 | FEITA |
| A-14 | O bordo mede o `avcC` do bloco fechado e publica `bloco_ilegivel` no resumo (D4) | `ground/gravacao_continua.py` | — | FEITA |
| A-15 | Nomear as embarcações na linha do tempo (o observador vê várias) | `app/app.js` | A-12 | FEITA |
| A-16 | Reescrever as 4 provas de tela para a especificação nova | `tests/e2e-pagina-unica-de-gravacoes.py`, `tests/e2e-tela-do-radar-hd-do-cliente.py`, `tests/e2e-play-do-trecho-e-seletor-sem-digitar.py`, `tests/e2e-observador-do-radar.py` | A-12..A-15 | FEITA |
| A-17 | Entrar na regressão (bloco `RODADA 0.34.0`) | `tools/regressao-0130.py` | A-16 | FEITA — 64/64 |
| A-18 | Bump, instalador, commit/push, deploy na VPS, release e vault (0.34.0) | `VERSION`, `desktop/package.json`, `tools/publicar-releases.py` | A-17 | FEITA |

## Fora do escopo desta rodada (declarado)

| ID | Ação | Por quê |
|----|------|---------|
| B-01 | Túnel de leitura com `Range`/cache em terra (Fase 3) | hoje o clique usa `/api/hd/pedir` (bloco inteiro) |
| B-02 | Grade só radar+FLIR e "baixar o intervalo" (Fase 4 P1) | outra rodada |
| B-03 | Miniaturas na fita (Fase 4 P2) e "gravado em terra" no mesmo player (Fase 5 P2) | outra rodada |
| B-04 | Extração reversa para `_reversa_sdd/` (Scout + checkpoint humano) | o Discovery para no checkpoint do dono |
