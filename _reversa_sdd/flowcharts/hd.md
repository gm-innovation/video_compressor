# Fluxo — HD do radar (gravação contínua no bordo)
```mermaid
flowchart TD
  A[admin publica gravacao_continua=1] --> B[bordo olha config e escreve ligada.txt]
  B --> C[gravador ffmpeg: dshow -> blocos 60s -segment_atclocktime]
  C --> D{volume cheio?}
  D -- sim --> E[apaga bloco MAIS ANTIGO e segue gravando]
  D -- nao --> C
  C --> F[publica catalogo ao terra]
  F --> G[cliente PEDIR trecho]
  G --> H[bordo le fila e ENVIA o bloco]
  H --> I[cliente BAIXA em terra]
```
Fonte: `ground/gravacao_continua.py:1`, `ground/api.py:852,956`, `db/schema-transmissao.sql:104,113`. 🟢
