# Plano — 065, "o bordo que não se ouve"

**Status:** aberto no Reversa em 15/12/2026 (estágio `requirements`).
**Artefato (a fonte):** `_reversa_forward/065-o-bordo-que-nao-se-ouve/requirements.md`
**Feature no estado:** `.reversa/active-requirements.json` → `065-o-bordo-que-nao-se-ouve` (a 064 foi para `paused-features`).

Este arquivo é o **apontador** do gate de aprovação do Hermes para o artefato do Reversa (regra do
framework: o plano do Hermes aponta para o artefato; quem escreve requisito é o `reversa-requirements`).

## O achado que abriu a rodada (medido)

O **A001** do `audit` da 064 (`_reversa_forward/064-a-queda-do-ao-vivo/audit/cross-check.md`): a API local do
bordo atende em **8765** e o agente do bordo fala com ela em **8085** — medido em 15/12/2026 no bordo
`DESKTOP-78DSH57` (`netstat`, `Get-CimInstance`, `curl`, o `ambiente.json` do pacote e o código).

## O que falta (a rodada)

`requirements` (escrito) → `clarify` (2 `[DÚVIDA]` abertas) → `plan` → `to-do` → `coding` → `audit` → `sync`.
