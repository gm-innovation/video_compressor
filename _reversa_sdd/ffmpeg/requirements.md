# Requisitos — ffmpeg (binario embutido)

> Unit (feature) `ffmpeg` — granularidade `feature` (`config.toml [specs]`). Idioma pt-br (RF-10).
> Legado: `ground/ferramentas.py:1,20,30,35,49,71`; `tools/ffmpeg/ffmpeg.exe`, `tools/ffmpeg/ffprobe.exe`

## Objetivo
Fornecer o ffmpeg/ffprobe a todos os processos: embutido no pacote, senao PATH, senao nome puro.

## Requisitos funcionais
- RF1 — Resolver caminho: `LECSOR_FFMPEG`/`LECSOR_FFPROBE` (embutido) > PATH > nome puro (`ferramentas.py:1,30,35`). 🟢
- RF2 — Nunca devolver caminho inexistente (`ferramentas.py:11`). 🟢
- RF3 — Relatar origem e versao para a tela (`ferramentas.py:49`). 🟢

## Requisitos nao funcionais
- Portabilidade: binario embutido no pacote (`README.md:347-352`). 🟢

## Criterios de aceitacao (Dado/Quando/Entao)
- Dada a variavel apontando para arquivo ausente, Quando resolvo, Entao caio para o PATH. 🟢

## MoSCoW
Must (toda captura depende). 🟢
