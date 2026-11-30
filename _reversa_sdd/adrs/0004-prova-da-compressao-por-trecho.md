# ADR 0004 — A compressão é provada por um trecho do que chega

- **Status:** aceito. 🟢
- **Contexto:** a redução de banda informada poderia ser "palavra".
- **Decisão:** baixar 1 minuto do que chega em terra com `-c copy` e **calcular** o número
  (bytes×8/segundos), comparando com o **declarado** pelo bordo, com veredito e tolerância ±15 %
  (`ground/trecho.py:1,33,300`).
- **Alternativas:** repetir a porcentagem do bordo. Rejeitada (não provaria nada).
- **Consequências:** atestado com origem (medido/declarado) e TTL de 1 h do arquivo na VPS (`trecho.py:33`).
