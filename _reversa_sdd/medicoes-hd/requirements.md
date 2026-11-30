# Requisitos — Medicoes, producao e saude

> Unit (feature) `medicoes-hd` — granularidade `feature` (`config.toml [specs]`). Idioma pt-br (RF-10).
> Legado: `ground/producao.py:1,23`; `ground/entrada.py:1`; `ground/saude_do_bordo.py:1,419,477`; `ground/api.py:1928,2039,2076,1739,1809`; `supabase/migrations/20261109140000_pipeline_telemetria.sql`

## Objetivo
Medir banda/compressao/fps/latencia e o link SRT; fechar o minuto para os cards de producao/disponibilidade; coletar a saude do bordo.

## Requisitos funcionais
- RF1 — Tempo real por fluxo: taxa, compressao, banda consumida/economizada, link SRT (RTT, capacidade, perda, buffer) e latencia por ping (`producao.py:1,23`). 🟢
- RF2 — Historico minuto-a-minuto para media de 30 dias, horas de streaming e disponibilidade (`producao.py:1`). 🟢
- RF3 — Banda bruta equivalente `W×H×fps×bpp/8` rotulada por origem (`entrada.py:1,14`). 🟢
- RF4 — Retrato de saude do bordo (CPU/memoria/disco/rede/dispositivos), sem segredo (`saude_do_bordo.py:1,419`). 🟢
- RF5 — Classificar saude em ok/atencao/problema; bordo mudo = problema (`api.py:1928`, `docs/smoke.md:30`). 🟢
- RF6 — Cards no Supabase (views v_producao_30d/v_disponibilidade_30d) com retencao 30 dias (`...pipeline_telemetria.sql:88,106,117`). 🟢

## Requisitos nao funcionais
- Performance: leitura de stats do mediamtx `:9997` e ping (`producao.py:23`). 🟢
- Retencao: 30 dias, aplicada a cada gravacao (`db/schema-transmissao.sql:158-161`). 🟢

## Criterios de aceitacao (Dado/Quando/Entao)
- Dado um fluxo no ar, Quando leio o tempo real, Entao vejo taxa e compressao medidas. 🟢
- Dado o bordo para de enviar, Quando o admin olha, Entao vira 'problema' no limiar do produto. 🟢

## MoSCoW
Must (producao) / Should (saude historica). 🟢
