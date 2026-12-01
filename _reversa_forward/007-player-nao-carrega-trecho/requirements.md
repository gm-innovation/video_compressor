# 007 — o player não carrega o trecho que chega DEPOIS

- **Feature:** 007
- **Capacidade:** Gravações → player do trecho (DVR/NVR)
- **Rodada alvo:** 0.40.0
- **Origem:** dono, 01/12/2026 — *"o player não está funcionando"* + print
  (`Reprodução do trecho · 01/12/2026 00:57:00`, `▶ 0:00`, sem imagem, "trecho completo em terra · 10,7 MB")

## Contexto medido

O bloco `bloco-20261201-005700.mp4` (pedido `e49825ba4b2d316d`) foi **criado** 10:46:37 e ficou
**pronto** 10:46:43 — o print do dono é desse instante. O cliente clicou no bloco **antes** de ele chegar
em terra. O `<video>` foi montado com `/api/hd/tocar?id=…&q=0` (0 byte) → `MEDIA_ELEMENT_ERROR: Format
error` (código 4, `readyState 0`, `duration` NaN). Quando o bloco chegou, o texto do app virou
"trecho completo em terra · 10,7 MB", mas `P.arq` já era aquele arquivo → o `usarSlot()` foi pulado
(`app.js:1521`) e o `<video>` **nunca** foi refeito. Reproduzido em bancada com o bloco real; o bloco **é**
tocável (duração 59,99 s, frame renderiza).

## Requisitos funcionais

- **RF-01** O player só monta o `<video>` de um trecho quando o pedido tem **bytes em terra**
  (`estado = 'enviado'` **ou** `parcial_bytes > 0`). Com 0 byte, mostra "chegando do bordo…" e não monta.
- **RF-02** Quando o pedido passa a ter bytes (o bloco chegou), o trecho **toca** sem sair e voltar da
  tela — é o caso do dono.
- **RF-03** Se o `<video>` do trecho entrar em erro de mídia, o app **recupera**: no próximo ciclo o
  elemento é refeito com URL nova (cache-buster) se o pedido já tem bytes.
- **RF-04** `/api/hd/tocar` com arquivo de **0 byte** devolve `409` (`{estado: 'pedindo'}`), nunca um
  `206` de corpo vazio.
- **RF-05** O gravador de blocos grava **H.264 4:2:0** (`-pix_fmt yuv420p`) — hoje sai **High 4:2:2**
  (`pix_fmt=yuvj422p`), que Firefox e Safari não tocam.
- **RF-06** A 006 continua valendo: o player não vaza para fora de Gravações e a agulha segue o vídeo.
- **RF-07** Nada muda no bordo além do codec (RF-05); a captura, a compressão e o envio seguem iguais.

## Decisões (D) — abertas

- **D-01** O bloco que ainda está chegando deve tocar enquanto chega (como hoje tenta) ou só quando
  completo em terra? *Recomendação: tocar assim que tiver bytes > 0; o prefixo do mp4 fragmentado é
  decodificável.*
- **D-02** Com o erro de mídia, o app deve pedir o trecho **de novo** ao bordo (novo pedido) ou só
  re-montar o `<video>` com a mesma URL? *Recomendação: só re-montar — o pedido está certo, quem quebrou
  foi o elemento.*

## Fora de escopo

Arquivo único no bordo (L-03 da 004); miniaturas na fita.

## Prova

- `tests/e2e-trecho-que-chega-depois.py` (vermelha hoje; verde na Fase 1)
- `tests/e2e-player-se-recupera-do-erro.py` (Fase 2)
- `tests/test-tocar-sem-bytes.py` (Fase 3)
- `tests/test-bloco-em-4-2-0.py` (Fase 4)
