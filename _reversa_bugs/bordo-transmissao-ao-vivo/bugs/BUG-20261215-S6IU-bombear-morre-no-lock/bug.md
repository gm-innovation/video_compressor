---
schema_version: 1
id: BUG-20261215-S6IU
display_number: 2
title: "O thread _bombear do envio morre em sqlite3.OperationalError: database is locked"
status: open
phase: planning
severity: high
priority: P0
created: 2026-12-15
updated: 2026-12-15
origin:
  type: manual-report
  external_ref: null
area: bordo
module: envio-ao-vivo
feature: monitoracao
labels: []
visibility: normal
security_suspected: false
reproduction:
  classification: deterministic
  rate: "1/1"
  suspected_triggers:
    - "concorrência no SQLite (api/gravadores) enquanto o vivo escreve a cada 1 s"
blocking: []
relationships:
  - bug: BUG-20261215-EXPA
    type: related-to
    state: proposed
    evidence: []
traceability:
  specs:
    - "_reversa_sdd/envios/requirements.md"
  affected_code:
    - "ground/ingestao.py:639-704"
  root_cause:
    state: hypothesized
    hypothesis: "O UPDATE de `ingestao.py:665` roda dentro de um `with conexao()` que nao trata `OperationalError`; sob concorrencia o SQLite devolve 'database is locked' e o thread do vivo morre."
    causal_path:
      - "concorrencia no SQLite (api/gravadores) -> 'database is locked' no UPDATE -> excecao sobe -> finally roda proc.wait() -> thread _bombear morre"
    evidence:
      - ref: "evidence/api-erro.log"
        observation: "traceback completo, 14/12 17:30:12"
    code_refs:
      - file: "ground/ingestao.py"
        symbol: "_bombear"
        commit: null
  reproduction_tests: []
  regression_tests: []
spec_verdict: null
change_set: []
closure:
  policy: production-service
  satisfied: false
resolution_kind: null
---

# O thread _bombear do envio morre em sqlite3.OperationalError: database is locked

## Summary

O thread `_bombear` (que mantém a tabela `ingestoes` e o estado do vivo) morre quando o SQLite devolve
`database is locked` no `UPDATE` de `ground/ingestao.py:665`. Sem esse thread o envio ao vivo perde o
acompanhamento e não se reergue sozinho.

## Expected Behavior

O envio ao vivo deve continuar no ar (e o seu estado, atualizado) mesmo sob concorrência no banco; um lock
transitório do SQLite não pode derrubar o acompanhamento do fluxo. Spec efetiva: `_reversa_sdd/envios/requirements.md`.

## Actual Behavior

`Exception in thread Thread-2543 (_bombear)` → `sqlite3.OperationalError: database is locked`
(`api-erro.log`, 14/12 17:30:12). O `with conexao()` (661) não trata o erro; ele sobe, o `finally` roda
`proc.wait()` e o thread morre.

## Steps to Reproduce

1. Subir um envio ao vivo e manter escrita no banco (api/gravadores) em paralelo.
2. Aguardar a colisão de lock no `UPDATE` de `ingestao.py:665`.
3. Ver o thread `_bombear` morrer no `api-erro.log`.

## Evidence

- `evidence/api-erro.log` — o traceback integral.
- `evidence/ingestao-bombear.txt` — o trecho do `_bombear` no `main` (`ingestao.py:639-704`).

## Suspected Area

`ground/ingestao.py:661-668` (o `with conexao()` do `_bombear`).

## Acceptance Criteria

- Um lock transitório não mata o thread: `OperationalError` tratado (retry + `busy_timeout`).
- O `finally` não trava em `proc.wait()` sem antes registrar o estado.

## Traceability

- Spec: `_reversa_sdd/envios/requirements.md`.
- Código afetado: `ground/ingestao.py:639-704`.
- Causa raiz: `hypothesized` (ver o front matter).

## Resolution

(a preencher pelo `/reversa-debugger-fix`)

## Agent Notes

- Bug da mesma área do `BUG-20261215-EXPA` (relação `related-to`, `proposed`).
- O `_bombear` já grava no banco no máximo 1x/s (`:650-651`, "senao o ffmpeg trava o SQLite") — o lock
  acontece mesmo assim.
