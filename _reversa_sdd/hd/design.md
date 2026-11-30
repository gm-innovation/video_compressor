# Design — HD do radar (gravacao continua no bordo)

## Legado de referencia
`ground/gravacao_continua.py:1,87,164,201,286,307,333,346,353`; `ground/api.py:847,852,863,912,927,947,956,991,1014,1251,1339,1367`; `db/schema-transmissao.sql:101-126`

## Estrutura
`relay_ligado`, `gravador_pid`, `ligar`/`desligar`; no terra `guardar_catalogo_do_hd`, `catalogo_do_hd`, `pedir_trecho_do_hd`.

## Dados
Ver `../data-dictionary.md` e `../erd-complete.md` (tabelas citadas acima). 🟢

## Confianca
🟢 CONFIRMADO no codigo | 🟡 INFERIDO | 🔴 LACUNA — marcado item a item em `requirements.md`.
