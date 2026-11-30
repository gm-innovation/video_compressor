# Design — Gravacoes (lado terra)

## Legado de referencia
`ground/gravacao.py:1`; `ground/api.py:2294,2303,2312,2319,2346,2361,2379,2417,2447`; `db/schema-transmissao.sql:130-148`

## Estrutura
Tabela `gravacoes` (PK `transmissao_id`); funcoes `registrar_gravacao_comecou/pronta`, `gravacoes_prontas_do_cliente`, `apagar_gravacoes_do_cliente`.

## Dados
Ver `../data-dictionary.md` e `../erd-complete.md` (tabelas citadas acima). 🟢

## Confianca
🟢 CONFIRMADO no codigo | 🟡 INFERIDO | 🔴 LACUNA — marcado item a item em `requirements.md`.
