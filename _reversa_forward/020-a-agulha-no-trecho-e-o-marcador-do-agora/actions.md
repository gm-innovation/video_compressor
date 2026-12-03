# 020 — ações executadas (na ordem)

## Diagnóstico (antes de tocar no código)
1. `vision_analyze` dos 3 recortes do dono (a fita, o marcador amarelo, o cabeçalho + o relógio do Windows em 13:27).
2. `search_files` no `app.js`: achei o marcador (`#ldd-agora`) e o `agoraMin`.
3. `read_file` do `desenharLinhaDoDia` (o `agoraMin` = `getHours()*60 + getMinutes()`, lido uma vez) e do `proximoBlocoDe`/`aoTerminarSlot`/`blocoDoCursor`/`desenharTrecho`/`tocarTrecho`/`usarSlot`/`ligarTrilha` (o arraste).
4. **Sonda 025** (`scratch/sonda-025-o-marcador-do-agora.py`): mediu o marcador congelado (0,00 min em 45 s; a defasagem 0,42 → 1,17 min) e o "1 min antes do fim da gravação".

## Requirements + plano (portões do dono)
5. `_reversa_forward/020-.../requirements.md` (o pedido verbatim + as medidas).
6. `.hermes/plans/2026-12-03-a-agulha-no-trecho-e-o-marcador-do-agora.md` (5 fases P0; a decisão D-1 aberta).
7. O dono respondeu **D-1: repete o trecho**; o plano foi corrigido (as 3 passagens).
8. O dono aprovou o plano (**"aprovado"**).

## Coding (o `app/app.js`)
9. `minutosDoAgora()` + `tiqueDoAgora()` + o `setInterval(tiqueDoAgora, 1000)`.
10. O `agoraMin` do `desenharLinhaDoDia` passa a `minutosDoAgora()`.
11. `limitesDoTrecho()` (o critério `floor(de)`…`ceil(ate)-1`) + o `proximoBlocoDe` preso ao trecho (o D-1).
12. O fim do arraste (com `moveu`) leva a agulha ao `de` e abre o player (`tocarTrecho`).
13. `node --check app/app.js` → **SYNTAX_OK**.

## Prova (vermelha antes, verde depois)
14. `tests/e2e-a-agulha-no-trecho-e-o-marcador-do-agora.py` (a tela real: API + Chromium + 241 blocos em volta do agora).
15. 1ª rodada: **1 falha** (o "primeiro do trecho" divergia do bloco pedido — o `de` exato de 13:46 puxava o 13:45). **A prova pegou um defeito real** → corrigi o `limitesDoTrecho` (o critério do `minutosDaSelecao`).
16. 2ª rodada: **TUDO VERDE** (o marcador andou 0,17 min em 10 s; a defasagem <= 0,72 s; a agulha no `de`; o player no trecho e voltando ao primeiro).
17. Contra a **0.52.0** (`git stash push -- app/app.js`): **VERMELHA, 3 falhas** (`scratch/020-vermelho.log`); `git stash pop` OK.
18. A prova entra em `tools/regressao-0130.py` (95 → 96).

## Publicação
19. Bump **0.53.0** (`tools/_tmp_0530_bump.py`); deploy na VPS (`scratch/deploy-0.53.0.sh`); build; release `v0.53.0`.
20. Audit + sync (`.reversa/active-requirements.json`) + nota no vault.
