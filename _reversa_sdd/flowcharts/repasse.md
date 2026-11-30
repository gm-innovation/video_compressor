# Fluxo — repasse
```mermaid
flowchart TD
  A[mediamtx local: runOnReady] --> B{tem destino?<br/>LECSOR_DESTINO_SRT}
  B -- nao --> Z[sai: sem destino nao ha repasse]
  B -- sim --> C{ja rodando? trava de PID}
  C -- sim --> Z
  C -- nao --> D[ffmpeg -c copy RTSP local -> SRT terra]
  D --> E[anunciar/publicar_cadastro/publicar_qualidade]
  D --> F{caiu?}
  F -- sim --> G[tenta de novo a cada 2s enquanto o fluxo existir]
```
Fonte: `ground/repasse.py:1,158,177,207,237,369`. 🟢
