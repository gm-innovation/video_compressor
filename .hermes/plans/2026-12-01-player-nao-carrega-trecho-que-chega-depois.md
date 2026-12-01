# Plano — o player não carrega o trecho que chega DEPOIS (feature 007, versão 0.40.0)

Status: **aguardando aprovação** · autor: Hermes · data: 01/12/2026

## 1. O que o dono viu

`Gravações → Reprodução do trecho · 01/12/2026 00:57:00` com **▶ 0:00**, **sem imagem** e o texto
"trecho completo em terra · 10,7 MB — guardado no lado terra". Ou seja: o app diz que o trecho está
completo em terra e o vídeo não toca.

## 2. Causa-raiz (medida, não deduzida)

1. O cliente clica num bloco que **ainda não chegou em terra**. O app cria o pedido (`estado: pedindo`,
   `parcial_bytes: 0`) e monta o `<video>` na hora com `/api/hd/tocar?id=<pedido>&q=0`.
2. O arquivo em terra tem **0 bytes** (o bordo ainda vai mandar). O endpoint responde `206` com
   `Content-Length: 0` → o Chrome devolve **`MEDIA_ELEMENT_ERROR: Format error` (código 4)**. O erro do
   `<video>` é **pegajoso**: o elemento não volta sozinho, fica `readyState 0`, sem duração, em 0:00.
3. O bloco chega (pedido `enviado`, 11 235 870 B). O texto do app vai para "trecho completo em terra ·
   10,7 MB" (vem do pedido), **mas o `<video>` nunca é refeito**: `P.arq` já é aquele arquivo, então o
   `usarSlot()` é pulado (`desenharTrecho`, `app.js:1521`) e a URL não muda. O vídeo fica quebrado para
   sempre.

Reproduzido em bancada com o bloco real (`tests`/`repro`: pedido criado 10:46:37, pronto 10:46:43,
exatamente o instante do print do dono). O bloco **é** tocável: servido em produção, o Chrome abre com
duração 59,99 s e o frame renderiza — o defeito é **só** a montagem antecipada com 0 byte + a falta de
recuperação.

## 3. Prova vermelha (antes de mexer no código)

`tests/e2e-trecho-que-chega-depois.py`: abre o trecho **antes** de o bloco chegar em terra, marca o pedido
como `enviado` **depois** e exige que o vídeo toque (duração > 0, `readyState` ≥ 2, sem `error`).
Hoje: **FALHA** (`duration` NaN, `readyState 0`, `MEDIA_ELEMENT_ERROR: Format error`).

## 4. Fases

### Fase 1 — o app não monta vídeo de pedido sem bytes (P0)
- `jogavel` (app.js:1520) passa a exigir **bytes > 0** (`estado === 'enviado'` **ou** `parcial_bytes > 0`);
  com 0 byte o player mostra "chegando do bordo…" e **não** monta o `<video>`.
- Quando o pedido passa a ter bytes, o `usarSlot()` monta e o trecho toca — **o caso do dono**.
- Prova: `tests/e2e-trecho-que-chega-depois.py` (vermelha → verde).

### Fase 2 — recuperação de erro do `<video>` (P0)
- Listener `error` no `<video>` marca o slot como quebrado; no próximo `desenharTrecho` (ciclo ≤5 s) o app
  **refaz** o elemento com URL nova (cache-buster `&v=<n>`) se o pedido já tem bytes.
- Rede de segurança para qualquer falha de mídia (rede, bloco trocado, 409).
- Prova: `tests/e2e-player-se-recupera-do-erro.py`.

### Fase 3 — o endpoint não serve arquivo vazio (P1)
- `_enviar_video_parcial` (`ground/api.py`): arquivo com **0 bytes** devolve **409** (`{estado: 'pedindo'}`)
  em vez de `206` vazio — o `<video>` nunca recebe um corpo inválido.
- Prova: `tests/test-tocar-sem-bytes.py` (0 B → 409; com bytes → 206).

### Fase 4 — o gravador de blocos grava 4:2:0 (P1)
- **Achado novo (mesma jornada):** `comando_do_gravador` (`ground/gravacao_continua.py:973`) grava
  **H.264 High 4:2:2** (`pix_fmt=yuvj422p`) — o `dshow` entrega 4:2:2 e o `libx264` mantém. O Chrome
  tolera, **Firefox e Safari não tocam**. (No teste cru o próprio Chrome errou a duração: 2,2 s de 60 s.)
- Correção: `-pix_fmt yuv420p` nas duas variantes do comando (tee e direta). Blocos **novos** passam a ser
  4:2:0; os antigos continuam 4:2:2 (o player já toca).
- Prova: `tests/test-bloco-em-4-2-0.py` (grava 3 s e confere `pix_fmt`).

### Fase 5 — fechamento (P2)
- Regressão completa; Reversa 007 (audit + sync); bump 0.40.0; deploy VPS; release + instalador; vault.
- Prova de campo: instalar no PC de captura (`DESKTOP-78DSH57`) e abrir um trecho que ainda está chegando.

## 5. Fora de escopo

- Arquivo único no bordo (lacuna L-03 da 004). Miniaturas na fita. Nada de mexer no bordo além da Fase 4.

## 6. Riscos

- A Fase 1 tira o "toca enquanto chega": aceitável — o bloco chega inteiro em segundos e hoje ele **não
  toca nunca** nesse caso.
- A Fase 4 muda o codec dos blocos novos; a regressão e um bloco real conferem.
