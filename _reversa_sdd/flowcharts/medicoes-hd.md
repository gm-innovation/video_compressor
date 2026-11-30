# Fluxo — medições e saúde
```mermaid
flowchart TD
  A[ffmpeg -progress 1x/s] --> B[ingestoes.taxa_saida_kbps]
  B --> C[fechar_minutos: minuto fechado]
  D[mediamtx stats API :9997] --> E[msRTT, mbpsLinkCapacity, perda]
  F[saude_do_bordo.retrato] --> G[POST /api/saude-do-bordo]
  G --> H[classificar_saude: ok/atencao/problema]
  C --> I[cards: compressao, MB, horas, disponibilidade]
```
Fonte: `ground/producao.py:1`, `ground/saude_do_bordo.py:419`, `ground/api.py:2039,2076,1928`. 🟢
