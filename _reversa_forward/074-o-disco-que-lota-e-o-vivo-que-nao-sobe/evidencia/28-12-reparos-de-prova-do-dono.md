# 074 — reparos de prova pedidos pelo dono (28/12/2026): migração de verdade e o admin

Dois reparos, sem bloquear a rodada. Ambos endereçados no código e na prova.

## 1. O item 4 do test-091 não provava migração (razão: "sem acervo antigo")
- **Antes**: `migrar_acervo_antigo()` só olhava `PASTA_ANTIGA_DO_ACERVO` = `RAIZ/ground/hd` (a pasta do
  produto). Na prova, a pasta estava sem blocos → o caminho declarado devolvia "sem acervo antigo" e
  **movia zero** — ou seja, o caminho existia em código, não provado em teste. **O relatório chamava de
  provado, e não estava.**
- **Agora**: `PASTA_ANTIGA_DO_ACERVO` aceita `LECSOR_HD_ANTIGO_DIR` (uma variável), e o item 4 cria **2 blocos
  de verdade** na pasta antiga e, com `LECSOR_MIGRAR_ACERVO_ANTIGO=1` declarado, mede:
  `moveram=2` · a pasta antiga ficou **vazia** · os blocos **chegaram** na pasta escolhida, com o nome ·
  e o boot **registra** no log (`acervo MIGRADO de … para …: 2 bloco(s)`).
- Sem a decisão declarada, segue **nada movido** (e o alerta medido) — a regra "alerta e espera o dono".

## 2. O `/api/bordo` publicava, mas o ADMIN não consumia
- **Antes**: só `bordo/index.html` lia `gravacao_total` — `admin/admin.js` **não lia** o acervo abandonado.
  O admin era **promessa**.
- **Agora**: o retrato que o bordo manda (`ground/saude_do_bordo.py`, função `_gravacao()`) leva
  `gravacao.acervo_abandonado` (medido, cacheado — leve, o retrato sobe de 10 em 10 s) e a tela
  **Saúde do bordo** do admin (`admin/admin.js`, `telaSaudeDoBordo`) desenha a linha com **tamanho e
  caminho**, dizendo que nada foi movido nem apagado. O terra já devolve o retrato inteiro em `atual.retrato`.

## Onde cada coisa está provada (depois destes reparos)
| item | estado |
|---|---|
| cota do TOTAL, anel global, alerta por faixas, painel do bordo | **provado em teste** (test-090, vermelho na base) |
| acervo abandonado medido/alertado, nada movido, cache | **provado em teste** (test-091) |
| migração com decisão declarada (blocos movidos, registrada) | **provado em teste** (test-091, item 4 — corrigido) |
| retrato do bordo leva a gravacao; tela do admin mostra | **provado em teste** (test-091, itens 8 e 9) |
| qualquer um deles **na máquina** | **não** — o aceite é na bancada, na próxima release validada instalada pelo GitHub |
| Servidor 2 fora do ar (`/api/saude` http 000, `:22` recusa) | **item aberto, separado, intacto** |
