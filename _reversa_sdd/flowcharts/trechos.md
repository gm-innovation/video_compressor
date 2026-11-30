# Fluxo — trecho de 1 minuto
```mermaid
flowchart TD
  A[pedido de trecho] --> B[host com o fluxo no mediamtx]
  B --> C[ffmpeg -c copy -t 60: os BITS que chegaram]
  C --> D[ffprobe: duracao/bitrate reais]
  D --> E[atestado: calculado x declarado, bate sim/nao, tol +-15%]
  E --> F[TTL 1h: arquivo sai da VPS]
```
Fonte: `ground/trecho.py:1,33,125,179,300`. 🟢
