# Fluxo — agente de ordens (bordo)
```mermaid
flowchart TD
  A[bordo pergunta /api/ordens] --> B{ordem?}
  B -- iniciar --> C[/api/cameras/ligar local/]
  B -- parar --> D[/api/cameras/desligar local/]
  A --> E[le /api/config-desejada]
  E --> F[aplica SO a diferenca -> /api/config/aplicar]
  F --> G[POST /api/config-aplicada: aplicadas e recusadas]
  A --> H{teto estourou?}
  H -- sim --> I[corta o que ELE mesmo ligou]
```
Fonte: `ground/agente_de_ordens.py:1,162,202,230,311,453`. 🟢
