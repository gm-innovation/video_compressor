# Requisitos — Envios / ingestao de video de teste

> Unit (feature) `envios` — granularidade `feature` (`config.toml [specs]`). Idioma pt-br (RF-10).
> Legado: `ground/ingestao.py:1,139,182,241,278,510,580,611,691,712`; `ground/etapas.py:1`; `ground/enviar_para_vps.py:1`; `ground/entrada.py:1,14`

## Objetivo
Receber arquivo ou link (ou camera local) e fazer o caminho do produto: codificar, publicar em SRT, medir entrada x saida e fps; ligar/desligar camera.

## Requisitos funcionais
- RF1 — Iniciar ingestao de arquivo/link: sonda com ffprobe, codifica (libx264/hevc), empacota em MPEG-TS, publica em SRT (`ingestao.py:1,139,195,278`). 🟢
- RF2 — Alvo automatico de bitrate (fator 0.5, piso 250, teto 8000) (`ingestao.py:241`). 🟢
- RF3 — Medir bitrate de entrada x saida, corte e fps 1x/s (`ingestao.py:510`, tabela `ingestoes`). 🟢
- RF4 — Declarar o envio ao terra (`POST /api/envios/anuncio`) (`ingestao.py:580`, `db/schema-ingestao.sql:24-29`). 🟢
- RF5 — Ligar/desligar camera respeitando a licenca (`licenca_bloqueia_captura`) (`ingestao.py:691,712`). 🟢
- RF6 — Identidade de processo pelo par (pid, pid_criado_em) (`db/schema-ingestao.sql:18`). 🟢

## Requisitos nao funcionais
- Performance: leitura de `-progress` 1x/s (`ingestao.py:1`). 🟢
- Seguranca: nenhuma credencial de camera entra; fonte e arquivo local ou link publico (`ingestao.py:1`). 🟢
- Resiliencia: webcam volta sozinha apos queda (`enviar_para_vps.py:1`). 🟢

## Criterios de aceitacao (Dado/Quando/Entao)
- Dado um arquivo de video, Quando inicio o envio, Entao o fluxo sobe em SRT e a taxa in/out fica medida. 🟢
- Dada camera bloqueada por licenca, Quando peco ligar, Entao a captura e recusada. 🟢
- Dado o link caiu, Quando o supervisor percebe, Entao reabre a webcam sem intervencao. 🟢

## MoSCoW
Must (envios) / Should (supervisor de bancada). 🟢
