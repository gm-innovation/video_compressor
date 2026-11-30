# Ações: Acervo do radar fora do aplicativo e gravação contínua no cliente

> Feature: `002-acervo-do-radar-fora-do-app` · Rodada: **0.35.0**
> Base: `roadmap.md` · `[//]` = pode rodar em paralelo (arquivos diferentes, sem dependência)

| ID | Ação | Arquivo alvo | Depende de | Estado |
|----|------|--------------|------------|--------|
| A-01 | O padrão do acervo sai da pasta do aplicativo para a pasta do usuário (`_pasta_do_acervo()`) | `ground/gravacao_continua.py` | — | FEITA |
| A-02 | [//] `acervo_fora_do_aplicativo()` — a medida que prova que a atualização não apaga | `ground/gravacao_continua.py` | A-01 | FEITA |
| A-03 | `migrar_acervo_antigo()` — MOVE o acervo da pasta do pacote, idempotente, nunca apaga | `ground/gravacao_continua.py` | A-01 | FEITA |
| A-04 | `rodar()` migra ANTES de subir o gravador | `ground/gravacao_continua.py` | A-03 | FEITA |
| A-05 | `indice()` — o acervo por dia (a resposta a "onde estão as anteriores") | `ground/gravacao_continua.py` | — | FEITA |
| A-06 | O `resumo()` publica `acervo_fora_do_app`, `acervo_comeca_em` e `indice` | `ground/gravacao_continua.py` | A-02, A-05 | FEITA |
| A-07 | [//] O bordo publica o `indice` e manda 2000 blocos (não 500) | `ground/agente_de_ordens.py` | A-05 | FEITA |
| A-08 | [//] `_json_que_cabe()` — o corte por ITEM (o corte por caractere quebrava o JSON) | `ground/api.py` | — | FEITA |
| A-09 | `guardar_catalogo_do_hd(..., indice)` grava os blocos e o índice | `ground/api.py` | A-08 | FEITA |
| A-10 | `catalogo_do_hd()` devolve o `indice` para a tela | `ground/api.py` | A-09 | FEITA |
| A-11 | A migração cria a coluna `indice` na instalação que ATUALIZA | `ground/api.py` | A-09 | FEITA |
| A-12 | [//] A coluna `indice` no schema da instalação limpa | `db/schema-transmissao.sql` | — | FEITA |
| A-13 | A rota publica do bordo repassa o `indice` ao serviço | `ground/api.py` | A-09 | FEITA |
| A-14 | A tela: `acervoDoCatalogo()` / `notaDoAcervo()` / `dataLegivel()`; o dia que só existe no índice é dito, não fica mudo | `app/app.js` | A-10 | FEITA |
| A-15 | Prova do bordo: o padrão fora do app, a migração que move e o índice por dia | `tests/test-acervo-fora-do-app.py` | A-03, A-05 | FEITA — 11/11 |
| A-16 | Prova do terra: o `indice` guardado/devoldido, o corte por item e a migração da coluna | `tests/test-catalogo-do-hd-guarda-o-acervo.py` | A-09, A-11 | FEITA — 11/11 |
| A-17 | Entrar na regressão (bloco `RODADA 0.35.0`) | `tools/regressao-0130.py` | A-15, A-16 | FEITA |
| A-18 | Bump 0.35.0, instalador, commit/push, deploy na VPS, release e vault | `VERSION`, `desktop/package.json`, `tools/publicar-releases.py` | A-17 | FEITA — commits `f6e5f97`+`5e82889`+`24a1926`, release `v0.35.0` (id 463679363, 171.916.579 B), VPS 0.35.0, vault `2491ab9` |

## Fora do escopo desta rodada (declarado)

| ID | Ação | Por quê |
|----|------|---------|
| B-01 | Lista de blocos de um dia ANTIGO sob demanda (tipo novo na fila de pedidos) | o índice diz o dia e a contagem; os minutos daquele dia voltariam por um pedido novo ao bordo |
| B-02 | Prazo de retenção por cima do anel | D3 fechado com o dono: o anel continua sendo a regra |
| B-03 | Miniaturas na fita e "baixar o intervalo" num arquivo contínuo | **o "baixar o intervalo" virou a feature `003-intervalo-continuo` (rodada 0.36.0)**; a miniatura fica para depois |
| B-04 | Recuperar os 3.998 blocos apagados em 30/11/2026 | os arquivos não existem mais (medido no bordo e no terra) |
