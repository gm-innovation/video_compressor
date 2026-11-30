# Design — Medicoes, producao e saude

## Legado de referencia
`ground/producao.py:1,23`; `ground/entrada.py:1`; `ground/saude_do_bordo.py:1,419,477`; `ground/api.py:1928,2039,2076,1739,1809`; `supabase/migrations/20261109140000_pipeline_telemetria.sql`

## Estrutura
`ingestoes_amostras` + `fechar_minutos`; `classificar_saude`; `receber_saude_do_bordo`; `_anel_do_hd` para o anel.

## Dados
Ver `../data-dictionary.md` e `../erd-complete.md` (tabelas citadas acima). 🟢

## Confianca
🟢 CONFIRMADO no codigo | 🟡 INFERIDO | 🔴 LACUNA — marcado item a item em `requirements.md`.
