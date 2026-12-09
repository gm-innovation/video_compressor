# Plano 039 — o trecho do dia escolhido não abre

**Status: aguardando aprovação**
**Rodada:** 039 · **Sem bump/release** (a regra do dono: só empacota depois do teste dele).
**Reversa:** `_reversa_forward/039-o-trecho-do-dia-escolhido-nao-abre/requirements.md`

## O defeito (medido, não suposto)

O dono (09/12/2026): *"selecionei o dia 08/12 (ontem), selecionei o horário, mas não carrega"* (print:
dia 08/12, fita com 367 min, agulha em 20:38:47, player com o título **09/12/2026 09:59:01**).

**A sonda na VPS provou que o dado e o pedido existem** — o defeito é do cliente, em DOIS lugares:

1. **O clique na fita só troca o trecho quando o bloco apontado JÁ tem bytes em terra**
   (`app/app.js:1609`: `if (!S.tocando || trechoTemBytes(...)) tocarTrecho(...)`).
   O dono clicou em 20:38 → o pedido `bloco-20261208-203900.mp4` **nasceu e o bordo enviou**
   (`hd_pedidos`: `enviado`, 3,7 MB, `pronto_em 13:05:19Z`) — e a tela **nunca** trocou: ficou no trecho de
   hoje. Não há nada que reaponte o trecho quando os bytes chegam.
2. **Trocar o dia não fecha o trecho aberto** (`:3246` campo, `:3250/:3254` `<`/`>`, `:3258` hoje) — ao
   contrário do seletor de câmera (`:3269`, rodada 036) e das abas (`:3285`). O player fica com o quadro e
   o título de outro dia.

## As decisões (responder por D1/D2/D3)

- **D1 — Trocar o dia fecha o trecho aberto?** (a mesma regra da troca de câmera e da troca de aba: o
  trecho pertence ao dia) → **recomendo SIM**.
- **D2 — O clique na fita aponta o trecho para o bloco clicado mesmo sem bytes em terra?** (a regra do DVR
  que o próprio dono escreveu: *"clique = levar o cursor e assistir dali"*; sem bytes, o player mostra
  *"o bordo está enviando este trecho…"* e passa a tocar quando os primeiros bytes chegam) → **recomendo
  SIM**.
- **D3 — O "hoje" e o `<`/`>` seguem a mesma regra do dia?** → **recomendo SIM**.

## Fases

### Fase 1 — a troca de dia (P0)
- **T1.1** — `app/app.js`: o `change` do dia, o `<`/`>` e o **hoje** fecham o trecho (`S.tocando = null`),
  como o seletor de câmera. O `mostrarTrabalhando` continua.
- **T1.2** — a prova e2e: com um trecho aberto, trocar o dia fecha o player e o título sai de cena.

### Fase 2 — o clique aponta o trecho (P0)
- **T2.1** — `app/app.js`: o `soltar()` da fita chama `tocarTrecho(b.camera_id, b.arquivo)` **sem a guarda
  do `trechoTemBytes`** (o `pedirSeFalta` continua junto). `tocarTrecho` já cria o pedido quando não existe.
- **T2.2** — a prova e2e: clicar num bloco **sem bytes em terra** (o pedido nasce no clique) troca o título
  para o bloco clicado e o player mostra a frase de estado; quando os bytes chegam, o vídeo abre e toca.
- **T2.3** — a prova e2e: o clique **não** pode deixar a caixa de vídeo vazia (a caixa esconde; a frase de
  estado aparece) — o medo que criou a guarda na 0.48.

### Fase 3 — o pedido não muda (P1)
- **T3.1** — a prova conta os pedidos criados por `/api/hd/pedir` (o clique continua pedindo ao bordo).

### Fase 4 — a prova Vermelho→Verde (P0)
- **T4.1** — `tests/test-o-trecho-do-dia-escolhido-nao-abre.py` (tela real: Chromium + API local + SQLite)
  com: (A) trocar o dia fecha o trecho; (B) clicar num bloco sem bytes aponta o trecho e ele abre quando os
  bytes chegam; (C) o `+`/`−` e o hoje seguem a regra; (D) sem erro de JavaScript.
- **T4.2** — **Vermelho** no código de ontem (todas as provas acima falham: o trecho não troca, o dia não
  fecha, e o ponto B prova que o clique é ignorado sem bytes).
- **T4.3** — `tools/regressao-0130.py` ganha a prova.

### Fase 5 — fechar (P0)
- **T5.1** — `audit.md` com a matriz SPEC↔CODE↔TEST e a medição.
- **T5.2** — deploy da tela na VPS + `/app/` 200.
- **T5.3** — commit + push no `main` (**sem bump/release**).
- **T5.4** — (sync) a nota do vault + o bullet do `index.md`.

## O que NÃO muda

- O pedido ao bordo e o envio (o bordo segue o único que envia).
- O "−10 s"/"+10 s" (rodada 038) e o seletor de câmera (036).
- Nada de bundle: **sem bump/release** até o teste do dono.
