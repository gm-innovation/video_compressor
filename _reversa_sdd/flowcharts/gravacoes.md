# Fluxo — gravações (lado terra)
```mermaid
flowchart TD
  A[cliente clica GRAVAR] --> B[iniciar: ffmpeg -c copy do fluxo que chegou]
  B --> C[gravando: corte por TEMPO nao acontece]
  C --> D[parar: arquivo + bytes + segundos]
  D --> E[pronta_em: tela avisa baixe agora]
  E --> F[cliente baixa -> baixada_em]
  F --> G[cliente sai da tela -> arquivo apagado, LINHA fica]
```
Fonte: `ground/gravacao.py:1`, `ground/api.py:2303,2312,2379,2447`, `db/schema-transmissao.sql:135`. 🟢
