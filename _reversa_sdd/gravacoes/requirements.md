# Requisitos — Gravacoes (lado terra)

> Unit (feature) `gravacoes` — granularidade `feature` (`config.toml [specs]`). Idioma pt-br (RF-10).
> Legado: `ground/gravacao.py:1`; `ground/api.py:2294,2303,2312,2319,2346,2361,2379,2417,2447`; `db/schema-transmissao.sql:130-148`

## Objetivo
Gravar no terra o video que JA chegou pela rede, avisar o cliente e apagar o arquivo quando ele sai; preservar a trilha.

## Requisitos funcionais
- RF1 — Gravar com `-c copy` o que chegou (arquivo = os bits que chegaram) (`gravacao.py:1`). 🟢
- RF2 — Enquanto grava, o corte por TEMPO nao acontece (`gravacao.py:1`). 🟢
- RF3 — Ao parar, registrar bytes/segundos e marcar `pronta_em`; tela avisa 'baixe agora' (`api.py:2312,2319`). 🟢
- RF4 — Apagar o ARQUIVO quando o cliente sai da tela, mantendo a LINHA (`api.py:2379`, `sair_da_tela`). 🟢
- RF5 — Apagar gravacoes vencidas por tempo (`api.py:2447`). 🟢

## Requisitos nao funcionais
- Disponibilidade: gravacao sobrevive ao corte por tempo (`gravacao.py:1`). 🟢
- Auditoria: pedido/gravacao/aviso/download/apagamento com autor e data (`db/schema-transmissao.sql:130-134`). 🟢

## Criterios de aceitacao (Dado/Quando/Entao)
- Dado o cliente clica gravar, Quando para e sai da tela, Entao o arquivo e apagado e a linha e a trilha ficam. 🟢
- Dada gravacao em curso, Quando o tempo maximo estoura, Entao a gravacao continua. 🟢

## MoSCoW
Must. 🟢
