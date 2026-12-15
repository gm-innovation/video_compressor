---
schema_version: 1
id: BUG-20261215-EXPA
display_number: 1
title: "O envio ao vivo (cam-...) não publica no mediamtx do bordo"
status: open
phase: triaging
severity: high
priority: P0
created: 2026-12-15
updated: 2026-12-15
origin:
  type: manual-report
  external_ref: null
area: bordo
module: envio-ao-vivo
feature: vivo
labels: []
visibility: normal
security_suspected: false
reproduction:
  classification: intermittent
  rate: "0/0"
  suspected_triggers:
    - "o dono manda LIGAR no painel e a path cam-... não aparece no mediamtx do bordo"
blocking: []
relationships:
  - bug: BUG-20261215-S6IU
    type: caused-by
    state: proposed
    evidence: []
traceability:
  specs:
    - "_reversa_sdd/envios/requirements.md"
    - "_reversa_sdd/mediamtx/requirements.md"
    - "_reversa_sdd/domain.md#glossário"
  affected_code:
    - "ground/ingestao.py"
    - "ground/api.py"
    - "ground/mediamtx.yml"
  root_cause: null
  reproduction_tests: []
  regression_tests: []
spec_verdict: null
change_set: []
closure:
  policy: production-service
  satisfied: false
resolution_kind: null
---

# O envio ao vivo (cam-...) não publica no mediamtx do bordo

## Summary

Quando o vivo é pedido, o `cam-...` não nasce no `mediamtx` do bordo: o `mediamtx` fica só com as 2 paths
`gravador-...`. O painel do bordo mostra "Transmitindo: parada" e o lado terra não recebe o ao vivo.

## Expected Behavior

Pelo `_reversa_sdd/domain.md` ("Desejo × estado real": o terra publica o **desejo** e o bordo conta o **estado
real") e pela arquitetura (`README.md:176`), com o desejo `LIGAR` o bordo deve publicar a path do vivo no
`mediamtx` local e repassá-la ao terra (`ground/repasse.py`). Spec efetiva: `_reversa_sdd/envios/requirements.md`
+ `_reversa_sdd/mediamtx/requirements.md`.

## Actual Behavior

O `mediamtx` local tem apenas as 2 paths `gravador-...`; o `cam-...` nunca aparece. O agente registra
`LIGAR` (abriu a câmera), mas o envio ao vivo não fica no ar.

## Steps to Reproduce

1. No painel do bordo, mandar `LIGAR` numa câmera.
2. Consultar `http://127.0.0.1:9997/v3/paths/list` no bordo.
3. Ver: só `gravador-...`; nenhuma `cam-...`.

## Evidence

- `evidence/mediamtx-paths-list.txt` — a listagem (2 paths, ambas `gravador-`).
- `evidence/ffmpeg-em-execucao.txt` — só os 2 gravadores, nenhum vivo.
- `evidence/agente-ordens-log.txt` — o `LIGAR` do agente e o `ligados.json` vazio.

## Suspected Area

`ground/ingestao.py` (o envio ao vivo / `_bombear`), `ground/api.py` (o `ligar`), `ground/mediamtx.yml`
(o `all_others` → `repasse.py`).

## Acceptance Criteria

- Com o desejo `LIGAR`, a path `cam-...` aparece no `mediamtx` do bordo e sobrevive a uma queda interna.
- O painel do bordo mostra "Transmitindo" medido, não a ordem.

## Traceability

- Spec: `_reversa_sdd/envios/requirements.md`, `_reversa_sdd/mediamtx/requirements.md`,
  `_reversa_sdd/domain.md#glossário`.
- Código afetado: `ground/ingestao.py`, `ground/api.py`, `ground/mediamtx.yml`.
- Causa raiz: a hipótese é o thread `_bombear` morrendo (`BUG-20261215-S6IU`) — estado `proposed`.

## Resolution

(a preencher pelo `/reversa-debugger-fix`)

## Agent Notes

- Reprodução exige o dono mandar `LIGAR` (hoje `ligados.json` = `{}`).
- Não baixar resolução/fps para "resolver" (decisão do dono).
