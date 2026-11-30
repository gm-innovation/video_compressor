# ADR 0003 — Gravação do ao vivo no terra; HD full-time no bordo

- **Status:** aceito (dono, 17-19/11/2026). 🟢
- **Contexto:** o link da embarcação custa banda.
- **Decisão:** a gravação da transmissão ao vivo mora no **terra**, do vídeo que já chegou (`-c copy`,
  `ground/gravacao.py:1`); o HD full-time do radar mora no **bordo**, em blocos de 60 s com anel de disco
  (`ground/gravacao_continua.py:1`).
- **Alternativas:** gravar no bordo e subir depois. Rejeitada (gastaria o link duas vezes).
- **Consequências:** terra guarda só o catálogo do HD e o bordo envia o trecho quando pedido
  (`db/schema-transmissao.sql:101-126`).
