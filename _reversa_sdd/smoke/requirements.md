# Requisitos — Smoke de ponta a ponta (J1-J10)

> Unit (feature) `smoke` — granularidade `feature` (`config.toml [specs]`). Idioma pt-br (RF-10).
> Legado: `tools/smoke/ponta-a-ponta.py`, `tools/smoke/medidor.py`, `tools/smoke/jornadas/`, `tools/smoke/relatorio.py`; `docs/smoke.md:1-46`

## Objetivo
Provar, com medida, que o produto funciona: acao real de usuario, comando real de midia e numero medido por jornada.

## Requisitos funcionais
- RF1 — J1-J10 com acao em navegador real e comando real (ffmpeg/SRT/mediamtx) (`docs/smoke.md:3`). 🟢
- RF2 — Regra dura: sem medida o veredito NUNCA e 'OK' (`docs/smoke.md:40`). 🟢
- RF3 — Evidencia em `smoke/saida/<data>/` com RESUMO.md, resultado.json, qualidade.json (`docs/smoke.md:44`). 🟢
- RF4 — Medidor conta os bytes que CHEGAM no cano (`-c copy -f mpegts pipe:1`) (`docs/smoke.md:72`). 🟢

## Requisitos nao funcionais
- Reprodutibilidade: rodada carimba commit, maquina e ambiente (`docs/smoke.md:45`). 🟢

## Criterios de aceitacao (Dado/Quando/Entao)
- Dada uma jornada, Quando ela roda, Entao o veredito e OK/FALHA/NAO MEDIDA com numero. 🟢
- Dada ausencia de medicao, Quando a jornada termina, Entao o veredito nao e OK. 🟢

## MoSCoW
Must (portao de qualidade antes de commitar). 🟢
