# Design — Repasse ao lado terra

## Legado de referencia
`ground/repasse.py` (principal: `repasse.py:1,79,97,158,177,187,207,237,282,317,369,388`); chamado pelo `runOnReady` do mediamtx; cadastro em `ground/api.py:1547,4327`

## Estrutura
Comando montado em `_comando(fluxo,destino,origem)` (`repasse.py:177`); estado por fluxo em `_estado` (`repasse.py:54`); API do terra descoberta por `_api_lado_terra` (`repasse.py:187`).

## Dados
Ver `../data-dictionary.md` e `../erd-complete.md` (tabelas citadas acima). 🟢

## Confianca
🟢 CONFIRMADO no codigo | 🟡 INFERIDO | 🔴 LACUNA — marcado item a item em `requirements.md`.
