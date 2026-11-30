# ADR 0001 — O bordo não tem porta aberta; terra publica o desejo

- **Status:** aceito (dono, 19/11/2026). 🟢
- **Contexto:** o PC de captura fica em embarcação, atrás de rede instável; abrir porta é inviável.
- **Decisão:** terra **publica** o desejo/configuração (com versão); o bordo **olha** e age só na diferença,
  contando o real. A única certeza é que o bordo pode **enviar** (`README.md:176-178`,
  `db/schema-transmissao.sql:71-99`, `ground/agente_de_ordens.py:1`).
- **Alternativas consideradas:** terra alcançar o bordo (VPN/porta aberta). Rejeitada por segurança e
  por rede instável.
- **Consequências:** necessidade de versão por chave (`config_bordo.versao`) e confirmação
  (`config_aplicada_bordo`); ordem vira fila que o bordo consome.
