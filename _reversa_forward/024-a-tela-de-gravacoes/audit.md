# Audit — feature 024 (rodada 0.57.0)

Escala: 🟢 CONFIRMED (medido) · 🟡 INFERRED · 🔴 GAP.

| Requisito | Estado | Evidência |
|---|---|---|
| **R-A** um botão só no download | 🟢 CONFIRMED | `app.js`: o bloco `it.pronto` chama `baixarIntervalo(it)` (guarda `S.intervaloBaixado`, zerado em `pedirIntervalo`) e `'baixar o arquivo'` **não existe mais** no arquivo. A prova mede as três. |
| **R-B** o GET do intervalo servido | 🟢 CONFIRMED | `curl` na VPS antes: página crua 404. A prova sobe o terra: sem sessão JSON **401**, com sessão + arquivo juntado **MP4 200** (4108 B), chave inválida **422**. Sem o fix: **404** nos três. |
| **R-C** a agulha acompanha o vídeo | 🟢 CONFIRMED | `app.js`: `v.addEventListener('seeked', soltar, {once:true})` (e `soltar()` quando não há busca), com `soltar = () => { S.agulhaDoUsuario = false; }`. |
| **R-D** o HD para com a tela fora | 🟢 CONFIRMED | `app.js`: `pararOEencerrarHd()` chamado no `visibilitychange` (escondida a aba) e no `trocarTela` (sair da tela). `ground/api.py`: `fechar_pedidos_do_hd_sem_batimento` com `COALESCE(NULLIF(batimento_em,''), criado_em) < ?` — a prova vê o pedido **nunca batido** virar `cancelado` com 70 s de vida (o motivo cita a janela de 60 s). |
| **R-E** o bordo não muda | 🟢 CONFIRMED | Nenhum arquivo de `ground/` do bordo (`ingestao.py`, `enviar_para_vps.py`, `repasse.py`) foi tocado nesta rodada; a mudança é `ground/api.py` (terra) + `app/app.js` (tela). |

## Prova

`tests/e2e-o-baixar-do-trecho-e-o-hd-que-nao-para.py` — sobe o **terra de verdade** (`ground/api.py` como
processo, banco e HD próprios) e o **cliente HTTP de verdade**.

- **VERMELHO** (com o fix guardado por `git stash`): **11 FALHAS** — o GET devolve 404 nos três casos, o
  pedido nunca batido fica preso em `pedido`, e o front não tem nenhuma das três fiações.
- **VERDE** (com o fix): **12 OK**, `RC=0`.

Regressão: `tools/regressao-0130.py` — **99 → 100 provas**.

## Ressalvas honestas

- A validação **na câmera física** e no **app de captura** não é desta rodada (o bordo está congelado; nada
  aqui o toca).
- O "baixar de novo" continua existindo como link discreto (repetir o download sem re-pedir) — não é um
  segundo passo obrigatório; o fluxo do dono tem um botão.
- A caixa "onde salvar" é a do **navegador** (o `download` + `Content-Disposition`): o app não controla o
  diálogo do sistema.
