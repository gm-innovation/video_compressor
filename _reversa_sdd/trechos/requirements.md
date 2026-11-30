# Requisitos — Trecho de 1 minuto (prova da compressao)

> Unit (feature) `trechos` — granularidade `feature` (`config.toml [specs]`). Idioma pt-br (RF-10).
> Legado: `ground/trecho.py:1,33,47,125,147,179,242,300,413`; `ground/api.py:3653,3755,4181`

## Objetivo
Baixar 1 minuto do video que chega em terra com `-c copy` e emitir o atestado calculado x declarado.

## Requisitos funcionais
- RF1 — Ler o trecho com `-c copy` (bits que chegaram), sem reencodar (`trecho.py:1`). 🟢
- RF2 — Calcular o numero (bytes×8/segundos reais) e comparar com o declarado, com veredito `bate: sim|nao` e tolerancia ±15 % (`trecho.py:1,33`). 🟢
- RF3 — TTL de 1 h do arquivo na VPS (`trecho.py:33`, `TTL_S=3600`). 🟢
- RF4 — Duracao limitada entre 10 e 60 s (`trecho.py:35`, `SEGUNDOS_MIN/MAX`). 🟢

## Requisitos nao funcionais
- Performance: sob demanda, nao toca o bordo (`trecho.py:1`). 🟢
- Integridade: sha256 do arquivo (`trecho.py:147`). 🟢

## Criterios de aceitacao (Dado/Quando/Entao)
- Dado o fluxo no ar, Quando peco o trecho, Entao recebo 60 s com atestado calculado. 🟢
- Dado o declarado difere do medido, Quando comparo, Entao `bate=nao`. 🟢

## MoSCoW
Should (prova de confianca do produto). 🟢
