# Fluxo — mediamtx
```mermaid
flowchart LR
  A[bordo publica SRT] --> B[mediamtx terra: SRT -> WebRTC/HLS/RTSP]
  B --> C[API stats :9997: RTT/capacidade/perda]
  B --> D[portal/cliente WebRTC-WHEP]
```
Fonte: `README.md:9`, `ground/producao.py:23`, `tools/mediamtx/mediamtx.yml`. 🟢
