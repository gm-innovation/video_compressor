# Fluxo — envios (ingestão de teste)
```mermaid
flowchart TD
  A[POST /api/ingestao: arquivo ou link] --> B[sonda: ffprobe]
  B --> C{alvo automatico?}
  C --> D[ajuste_encode: libx264/hevc]
  D --> E[ffmpeg -> MPEG-TS -> SRT no mediamtx]
  E --> F[_bombear: le -progress 1x/s]
  F --> G[grava bitrate in/out, corte, fps em ingestoes]
  E --> H{_declarar_envio}
  H --> I[POST /api/envios/anuncio ao terra]
```
Fonte: `ground/ingestao.py:1,139,182,278,510,580`. 🟢
