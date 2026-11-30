# 004 — a linha do tempo vira um DVR/NVR: ROADMAP (o que fazer, em ordem, com o risco)

Rodada **0.37.0**. Método Reversa (ordem do dono: *"eu já pedí várias vezes para o reverso agora ser
padrão, nada é feito sem passar pelas equipes e agentes do reversa"*).

A pergunta que este roadmap responde: **em que ordem mexer sem quebrar o que já funciona** (as 68 provas
da 0.36.0 ficam de pé) e qual é o risco de cada passo.

## O que já existe e NÃO se toca

| Peça | Onde | Por que fica |
|------|------|--------------|
| os blocos de 60 s do bordo (`LECSOR_BLOCO_SEGUNDOS`) | `ground/` + o app de captura | a *armazenagem* continua em blocos: o dono disse "mesmo que seja gravado em blocos" |
| o catálogo do dia (`hd_catalogo.blocos` + `indice`) | `ground/api.py` | é a fonte da fita — nada inventado |
| a junção no terra (`POST /api/hd/intervalo`, `INTERVALO_MAX_MINUTOS=120`) | `ground/api.py` | o "baixar o trecho" da fita reusa o que já foi provado (0.36.0) |
| o canal de pedido ao bordo (`hd_pedidos`) | `ground/api.py` | é o único caminho terra→bordo (porta nenhuma nova em campo) |
| a regra J5 ("o gravado em terra sai quando o cliente sai") | `app/app.js` | não é do escopo desta feature |

## As fases (prioridade DENTRO de cada fase)

### Fase 1 — a barra contínua (P0) — a espinha
- **P0** `faixasDoDia()`: costurar os blocos vizinhos numa FAIXA (tolerância de 1 bloco perdido).
- **P0** o DOM da fita: régua + campo + faixa + cursor (a grade de 24 horas/60 minutos sai de vez).
- **P0** a prova presa ao código (`tests/test-fita-continua.py`).
- **P1** o "agora" na fita e a contagem do dia no cabeçalho.
- **P2** nenhuma.

### Fase 2 — marcar e baixar (P0/P1) — a razão de existir
- **P0** o arraste marcando o trecho (com o cursor congelado durante o arraste).
- **P0** "baixar o trecho" ligado ao `POST /api/hd/intervalo` (1 arquivo, não N).
- **P1** "assistir dali" e o clique que leva o cursor puxando o bloco.
- **P1** "limpar" a marcação.

### Fase 3 — a régua de verdade (P1) — o zoom
- **P0** os 4 níveis (24h/2h/1h/30m) mudando a janela e o passo da régua.
- **P1** a janela centrada no cursor; a janela CONGELA durante o arraste.
- **P2** o pan da régua (arrastar a janela) — **não** entrou nesta rodada.

### Fase 4 — só se o dono pedir (P2) — fora desta rodada
- **P2** faixas por TIPO (alarme/movimento): exige o bordo medir evento (não mede hoje).
- **P2** a lista de arquivos do SIM Play: o dono mandou tirar na 0.34.0.
- **P2** valer para toda câmera: o escopo é radar de óleo + FLIR.

## O risco de cada fase

| Fase | Risco | Como o risco fica preso |
|------|-------|-------------------------|
| 1 | a fita "inventar" trecho onde não há (pintar o vazio) | o desenho sai SÓ dos blocos do catálogo; a prova de tela compara com o catálogo do dia |
| 2 | o arraste virar clique (o cliente não conseguir marcar) | o limiar de 1 minuto no arraste, provado por mouse de verdade (Playwright) na §5 do e2e |
| 2 | o "baixar" pedir N blocos em vez de 1 pedido | o botão é UM e o pedido vai ao `hd_pedidos` (provado na §9 do `e2e-pagina-unica`) |
| 3 | a janela do zoom fugir durante o arraste | `janelaIni` congelada no `pointerdown` |
| todas | quebrar a leitura do catálogo que a 0.36.0 já provava | as 68 provas da regressão continuam rodando; a fita não toca em `intervalo_do_hd` |

## Fora de escopo (declarado)

- O **arquivo único no bordo**: o bordo segue gravando em blocos de 60 s; o "contínuo" desta rodada é a
  **leitura** (a fita) e o **download** (a junção no terra, da 0.36.0).
- **Miniaturas** na fita (não há pipeline de thumbnails no bordo).
- **Eventos** (alarme/movimento) na fita.
