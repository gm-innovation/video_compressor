# Arquitetura — Compressor de Vídeo (bordo→terra)

## Visão geral
Dois planos: **bordo** (captura/compressão, autônomo, sem porta aberta) e **terra** (recepção,
distribuição e telas). A comunicação é sempre **de saída** do bordo para o terra (SRT de vídeo; HTTP de
cadastro, saúde, configuração e ordens) (`README.md:176`, `ground/agente_de_ordens.py:1`). 🟢

## Stack
- **Linguagem principal do servidor:** Python 3 (246 arquivos `.py`; `ground/api.py` 7.209 l.). 🟢
- **Aplicativo desktop:** Electron (`desktop/main.js`, `desktop/servidor.js`). 🟢
- **Mídia:** ffmpeg/ffprobe (embutidos) + mediamtx v1.21.3 (`README.md:13,359`). 🟢
- **Banco de operação:** SQLite (`db/pipeline.db`); **nuvem:** Supabase/Postgres (RLS + Edge Function). 🟢
- **Fronts:** HTML/CSS/JS estáticos (`app/`, `admin/`, `bordo/`, `licenca/`). `entrada/` e `portal/` são LEGADO. 🟢

## Containers e comunicação
- Bordo: API local (`ground/api.py`) + mediamtx local + agentes (`agente_de_ordens`, `gravacao_continua`,
  analytics) (`desktop/servidor.js:1`).
- Terra: API (`ground/api.py`) + mediamtx + banco + Supabase.
- Transporte de vídeo bordo→terra: **SRT** (`ground/repasse.py:1`); terra→cliente: **WebRTC/HLS/RTSP**
  (`README.md:9`). 🟢
- Estatísticas do link: API do mediamtx em `:9997` (`ground/producao.py:23`). 🟢

## Dívidas técnicas
- `ground/api.py` monolítico (7.209 l., 81 despachos `rota ==`) — difícil de navegar (`api.py:3539+`). 🟡
- Módulos de bancada e de produção convivem (`ground/etapas.py`, `ground/enviar_para_vps.py`). 🟡
- Muitos artefatos de evidência versionados no repo (`ground/EVIDENCIA-*.md`, `bench/saida/`). 🟡
- Binários grandes no repo/fora do git (`tools/ffmpeg`, `tools/mediamtx`, `tools/python`). 🟢
- Cobertura de testes alta em e2e (`tests/`, 81 arquivos) mas framework `unittest` (Scout). 🟢

Ver `c4-context.md`, `c4-containers.md`, `c4-components.md`, `erd-complete.md`,
`traceability/spec-impact-matrix.md`. 🟢
