# Fluxo — smoke de ponta a ponta
```mermaid
flowchart TD
  A[ponta-a-ponta.py --jornadas N] --> B[acao de usuario em navegador real]
  B --> C[comando real de midia ffmpeg/SRT/mediamtx]
  C --> D[medidor.py: bytes que CHEGAM]
  D --> E{sem medida?}
  E -- sim --> F[veredito NAO MEDIDA]
  E -- nao --> G[OK / FALHA + evidencia smoke/saida/]
```
Fonte: `docs/smoke.md:1-46`, `tools/smoke/ponta-a-ponta.py`, `tools/smoke/medidor.py`. 🟢
