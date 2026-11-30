# Requisitos — Relatorio do cenario 2 (terra-bordo)

> Unit (feature) `relatorio-cenario2` — granularidade `feature` (`config.toml [specs]`). Idioma pt-br (RF-10).
> Legado: `ground/gerar-relatorio-cenario2.py`; `ground/EVIDENCIA-cenario2-terra-bordo.md`; `ground/relatorio-cenario2/`

## Objetivo
Gerar o relatorio do cenario 2 (prova terra-bordo) a partir das evidencias/medicoes.

## Requisitos funcionais
- RF1 — Gerar relatorio do cenario 2 a partir das evidencias (`gerar-relatorio-cenario2.py`, `EVIDENCIA-cenario2-terra-bordo.md`). 🟡
- RF2 — Referenciar as medicoes carimbadas (valor/fonte/data/hardware/comando) (`db/schema.sql:2`). 🟡

## Requisitos nao funcionais
- Rastreabilidade: toda medicao carimbada (`db/schema.sql:15`). 🟡

## Criterios de aceitacao (Dado/Quando/Entao)
- Dado o cenario 2 executado, Quando gero o relatorio, Entao ele cita as medicoes do cenario. 🟡

## MoSCoW
Could (artefato de evidencia, nao caminho critico). 🟡
