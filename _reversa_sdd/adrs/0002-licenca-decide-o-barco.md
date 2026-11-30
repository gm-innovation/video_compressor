# ADR 0002 — A licença decide o barco (fim do instalador por embarcação)

- **Status:** aceito (dono, 19/11/2026). 🟢
- **Contexto:** antes o PC era preso à embarcação no build (`ambiente.json`), exigindo um instalador por barco.
- **Decisão:** digitar a chave `XXXX-XXXX-XXXX-XXXX` liga a máquina à empresa/embarcação
  (`ground/licenca.py:16`, `README.md:115-122`).
- **Alternativas:** manter um instalador por barco. Rejeitada por operação.
- **Consequências:** chave recuperável e revogável por estado; máquinas contadas por `licenca_usos`
  (`db/schema-fase7.sql:17,38`).
