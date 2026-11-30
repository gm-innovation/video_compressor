# Design — Envios / ingestao de video de teste

## Legado de referencia
`ground/ingestao.py:1,139,182,241,278,510,580,611,691,712`; `ground/etapas.py:1`; `ground/enviar_para_vps.py:1`; `ground/entrada.py:1,14`

## Estrutura
Estado em `ingestoes`; `_bombear` alimenta amostras; `_motivo_da_falha` traduz erro (`ingestao.py:510,446`); `entrada_teorica_kbps` calcula o bruto (`entrada.py:14`).

## Dados
Ver `../data-dictionary.md` e `../erd-complete.md` (tabelas citadas acima). 🟢

## Confianca
🟢 CONFIRMADO no codigo | 🟡 INFERIDO | 🔴 LACUNA — marcado item a item em `requirements.md`.
