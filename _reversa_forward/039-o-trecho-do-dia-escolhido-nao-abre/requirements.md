# 039 — a gravação do dia escolhido não abre (requirements)

**Dono (09/12/2026, verbatim):** *"selecionei o dia 08/12 (ontem), selecionei o horário, mas não carrega"*.

## O que o dono viu (print `image_67075e.png`)

- O campo do dia em **08/12/2026**; a fita diz **"367 minuto(s) gravado(s) neste dia"**.
- A régua em **20:30** e a agulha em **20:38:47** (o dono "selecionou o horário").
- O player aberto com o título **"Reprodução do trecho · 09/12/2026 09:59:01"** — ou seja, o player ficou
  mostrando o trecho de **HOJE**, não o do dia escolhido. Nada abre.

## O que a medição mostrou (VPS 187.127.60.250, sonda 039)

1. **O dado existe.** O catálogo da `bancada` (câmera `…534d…37f`) tem **367 blocos de 08/12** com `bytes`
   reais (ex.: `bloco-20261208-203900.mp4`, 3,7 MB) e **612 de 09/12**.
2. **O clique CHEGOU ao bordo.** Na tabela `hd_pedidos` existe um pedido do arquivo que o dono apontou:
   `bloco-20261208-203900.mp4`, `estado = enviado`, `pronto_em 2026-12-09T13:05:19Z`. **O trecho de ontem
   está em terra.**
3. **O pedestal do defeito é o cliente.** O clique na fita só troca o trecho assim
   (`app/app.js:1609`):
   `if (!S.tocando || trechoTemBytes(pedidoDoTrecho(b.camera_id, b.arquivo))) { tocarTrecho(...) }`.
   Com um trecho já aberto (o de hoje 09:59) e o bloco apontado ainda **sem bytes em terra**, o clique é
   **ignorado**: o pedido nasce, o bordo envia — e a tela continua no trecho velho para sempre. Não há
   nada que reaponte o trecho quando os bytes chegam: o título segue `09/12/2026 09:59:01`.
4. **A troca de dia não fecha o trecho.** O `change` do campo do dia (`:3246`), o `<`/`>` (`:3250`,`:3254`) e
   o **hoje** (`:3258`) zeram `cursor`/`selecao`, mas **não** `S.tocando` — ao contrário do seletor de câmera
   (`:3269`, rodada **036**) e das abas (`:3285`). O player fica com o quadro e o título de OUTRO dia.

## Requisitos (o que tem de ser verdade)

- **RF-01** — Escolher o dia (campo, `<`/`>` ou **hoje**) **fecha o trecho aberto** — a mesma regra que já
  vale para a troca de câmera e para a troca de aba. O trecho pertence ao dia.
- **RF-02** — O clique na fita **aponta o trecho para o bloco clicado**, mesmo quando os bytes ainda não
  estão em terra: o player mostra o estado do pedido ("o bordo está enviando este trecho…") e **passa a
  tocar** assim que os primeiros bytes chegam. É a regra do DVR que o próprio dono escreveu:
  *"clique = levar o cursor e assistir dali"*.
- **RF-03** — Nunca mais a tela mostrar um trecho de um dia diferente do dia em foco na fita.
- **RF-04** — O pedido ao bordo continua sendo feito (nada muda no pedido; o bordo segue sendo o único que
  envia).
- **RF-05** — Nada de tela de vídeo vazia: sem bytes, o que aparece é a frase de estado do pedido (o
  `pintaEstadoDoTrecho` já sabe dizê-la; a caixa do `<video>` esconde sozinha).

## Spec ↔ Code ↔ Test (a provar)

| Requisito | Onde (code) | Como se prova |
|-----------|-------------|---------------|
| RF-01 | `app/app.js` — `change` do dia / `andarDia` / `hd-hoje` | prova e2e: abre um trecho, troca o dia, o player fecha |
| RF-02 | `app/app.js` — o `soltar()` da fita (`:1594-1613`) | prova e2e: clica num bloco sem bytes em terra, o título/toca muda e o player abre quando os bytes chegam |
| RF-03/05 | `pintaEstadoDoTrecho` + o título | a prova lê o título e a frase de estado |
| RF-04 | `pedirSeFalta` / `/api/hd/pedir` | a prova conta os pedidos criados (não podem sumir) |

## Fora de escopo

- O desenho do pedido e o envio do bordo (é o que já funciona: o pedido de 20:39 chegou e veio).
- O "−10 s" (rodada 038, publicada no `main`).
