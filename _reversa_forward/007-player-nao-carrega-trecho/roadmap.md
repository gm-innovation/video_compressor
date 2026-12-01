# Roadmap — 007: o player não carrega o trecho que chega DEPOIS

**Feature:** `007-player-nao-carrega-trecho` · **Rodada:** 0.40.0 · **Método:** Reversa (dono, 30/11/2026:
*"nada é feito sem passar pelas equipes e agentes do reversa"*).

Toca o **app/tela** (Fases 1–2), o **terra** (Fase 3) e o **gravador de bordo** (Fase 4 — só o codec).
A captura, a compressão e o envio **não mudam**.

## Fase 0 — P0 — A causa (medida com o bloco REAL)
- Bloco `bloco-20261201-005700.mp4` da VPS (pedido `e49825ba4b2d316d`): criado 10:46:37, pronto 10:46:43 —
  **o instante do print do dono**.
- Reproduzido em bancada com o bloco real, no Chrome: clique num bloco **sem bytes** → `<video>` montado com
  `q=0` → `MEDIA_ELEMENT_ERROR: Format error` (**pegajoso**) → quando o bloco chega, o **texto** vira
  "trecho completo em terra" e o `<video>` **nunca** é refeito (`P.arq` já é o arquivo → `usarSlot()`
  pulado). O bloco **é** tocável (59,99 s, frame renderiza).
- Medição negativa: o mesmo bloco, já em terra, **toca** — e a jornada Gravações → Visualizar → Gravações
  pausa/retoma certo (a 006 está de pé em produção).

## Fase 1 — P0 — O app não monta vídeo SEM BYTES (a correção central)
- `trechoTemBytes(p)` (`app/app.js`): só vale montar com `estado === 'enviado'` **ou** `parcial_bytes > 0`.
- `desenharTrecho()` e `pintaEstadoDoTrecho()` passam a usar `trechoTemBytes` — a caixa do `<video>` fica
  oculta enquanto não há bytes, e o texto diz "o bordo está enviando este trecho…".

## Fase 2 — P0 — O `<video>` quebrado se RECUPERA
- Erro de mídia é **pegajoso**: `usarSlot` marca a URL; quando o trecho tem bytes e o `<video>` está em erro,
  `desenharTrecho()` **re-monta** com cache-buster (`&t=<n>`, `MAX_TENTATIVAS = 3` — sem laço infinito).

## Fase 3 — P1 — O endpoint não serve arquivo vazio
- `/api/hd/tocar` (`ground/api.py`): arquivo de **0 byte** → **409** `{estado: 'pedindo'}` em vez de
  206/416 com corpo vazio.

## Fase 4 — P1 — O gravador grava 4:2:0 (achado novo da mesma jornada)
- `comando_do_gravador()` (`ground/gravacao_continua.py`): `-pix_fmt yuv420p` nos **dois** ramos (com e sem
  relé). O `dshow` entrega 4:2:2 e o `libx264` gravava `High 4:2:2` — Firefox/Safari **não** decodificam.
- Blocos **novos** passam a ser 4:2:0; os antigos continuam 4:2:2 (o player já toca).

## Fase 5 — P2 — Fechamento
- `tools/regressao-0130.py` (RODADA 0.40.0) + suíte completa; bump 0.40.0; deploy VPS; release + instalador;
  vault; Reversa 007 (audit + sync).

## Fora de escopo
- Arquivo único no bordo (lacuna **L-03** do audit da 004) — a contiguidade é de **leitura**.
- Miniaturas na fita (filmstrip/zoom) — material que o dono mandou, decisão à parte.
