# Requisitos — mediamtx (servidor de midia)

> Unit (feature) `mediamtx` — granularidade `feature` (`config.toml [specs]`). Idioma pt-br (RF-10).
> Legado: `tools/mediamtx/mediamtx.exe`, `tools/mediamtx/mediamtx.yml`, `ground/mediamtx.yml`; `ground/producao.py:23`; `README.md:13`

## Objetivo
Receber SRT e republicar em WebRTC/HLS/RTSP; expor estatisticas do link em :9997.

## Requisitos funcionais
- RF1 — SRT de entrada -> WebRTC/HLS/RTSP de saida (`README.md:9`). 🟢
- RF2 — API de estatisticas `:9997` (msRTT, mbpsLinkCapacity, perda) (`producao.py:23`). 🟢
- RF3 — Versao de bancada v1.21.3 windows_amd64 (`README.md:13`). 🟢

## Requisitos nao funcionais
- Seguranca: porta RTSP nunca publicada na internet; sockets escutam em 127.0.0.1 (`README.md:437-438`). 🟢

## Criterios de aceitacao (Dado/Quando/Entao)
- Dado um fluxo SRT publicado, Quando o cliente pede WebRTC, Entao recebe o video. 🟢

## MoSCoW
Must. 🟢
