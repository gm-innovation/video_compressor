---
schema_version: 1
id: BUG-20261216-IDLO
display_number: 6
title: "O agente repete camera nao encontrada em laco: IDs que o terra pede nao existem no cadastro do bordo"
status: active
phase: planning
severity: medium
priority: P1
created: 2026-12-16
updated: 2026-12-16
origin:
  type: peer-report
  external_ref: "Relatorio Muse 2026-12-16 (defeito 3), medido no PC de captura entre 11:24 e 12:11 -03"
area: bordo
module: agente-de-ordens
feature: ordem
labels: ["ids-divergentes", "terra-x-bordo", "ruido-de-log", "vem-do-muse"]
visibility: normal
security_suspected: false
reproduction:
  classification: deterministic
  rate: "1 mensagem a cada ~4 s por 36 min (11:28 a 12:04) no log do agente - medido pelo Muse, 16/12/2026"
  reproduced_in_lab: false
  suspected_triggers:
    - "o lado terra pede, no desejo, IDs de camera que o cadastro do bordo nao tem (cam-01, cam-02, cam-device-pnp-usb-vid-0408-pid-403d-mi-00-7-210)"
blocking: []
relationships:
  - bug: BUG-20261216-REEN
    type: related-to
    state: proposed
  - bug: BUG-20261216-SENS
    type: related-to
    state: proposed
traceability:
  specs:
    - "_reversa_sdd/envios/requirements.md"
    - "_reversa_sdd/domain.md#glossário"
  affected_code:
    - "ground/agente_de_ordens.py"
  root_cause: "confirmed: no `aplicar_flag` (ground/agente_de_ordens.py:492), o ramo `desejo == \"ligar\" and not fluxo_ligado` chama `_chamar_local(local, \"iniciar\", cam_id)` a CADA ciclo e, no erro, apenas registra `flag: NAO consegui ligar a camera <id> (camera nao encontrada)` (linha 502) e segue. Nao ha freio para essa falha (o freio `_deixo_reabrir`/`TETO_REABERTURAS` cobre so a REABERTURA de um fluxo que existia) nem declaracao de divergencia: o ID inexistente se repete a cada ~4 s, para sempre, e mascara falha real no meio do ruido. Medido pelo Muse: o log de 11:28 a 12:04 repete `cam-01`, `cam-02` e `cam-device-pnp-usb-vid-0408-pid-403d-mi-00-7-210`, nenhum deles no banco do bordo (que tem cam-device-...-37f, ...-253 e ...-f69)."
  reproduction_tests: ["tests/test-bug-idlo-divergencia-de-id-sem-laco.py (planejado)"]
  regression_tests: ["tests/test-bug-idlo-divergencia-de-id-sem-laco.py (planejado)"]
spec_verdict: null
change_set:
  - id: CHG-001
    kind: code
    artifact: "ground/agente_de_ordens.py"
    state: proposed
    diff: "fix/CHG-001.diff"
    note: "rev. 2 (16/12/2026) — incorpora a revisao do Muse: a declaracao ganha TTL (o alvo e'
      reconferido quando a versao do desejo muda ou quando o TTL vence) e a divergencia e' provada
      por CODIGO estruturado, nao por texto."
  - id: CHG-002
    kind: code
    artifact: "ground/ingestao.py"
    state: proposed
    diff: "fix/CHG-002.diff"
    note: "a API local passa a devolver `codigo: camera_nao_encontrada` junto do `erro` — a prova
      estruturada da divergencia de ID."
  - id: CHG-003
    kind: test
    artifact: "tests/test-bug-idlo-divergencia-de-id-sem-laco.py"
    state: planned
  - id: CHG-004
    kind: specification
    artifact: "_reversa_sdd/addenda/bug-BUG-20261216-IDLO-v001.md"
    state: planned
closure:
  policy: production-service
  satisfied: false
resolution_kind: null
---

# IDs que o terra pede nao existem no cadastro do bordo

## Summary

O lado terra pede, no desejo, IDs de camera que o bordo **nao tem**. O agente tenta ligar a cada ciclo
(~4 s) e enche o log com `NAO consegui ligar a camera <id> (camera nao encontrada)`, sem freio e sem
declarar a divergencia. Um ID inexistente vira ruido eterno **e** mascara falha real.

## Expected Behavior

ID inexistente nao pode virar ruido eterno nem mascarar falha real: o agente **declara a divergencia
uma vez** (com o motivo visivel para o operador, no estado contado ao terra) e **para de tentar** ate
o pedido do terra mudar. Ligar pelo terra tem de acender a camera certa no bordo.

## Actual Behavior

1. O terra manda `cam-01`, `cam-02`, `cam-device-...-0408-...` no desejo.
2. Nenhum deles existe no banco do bordo (que tem `...-37f` Cam1, `...-253` Cam2, `...-f69` Radar).
3. `aplicar_flag` chama `iniciar` a cada ciclo; a API local responde `camera nao encontrada`.
4. O agente registra a linha e segue; no ciclo seguinte, repete. Medido: a cada ~4 s de 11:28 a 12:04.

## Steps to Reproduce

1. Por no desejo do terra um `camera_id` que nao existe no cadastro do bordo.
2. Esperar dois ou mais ciclos do agente.
3. Ver a mesma linha `NAO consegui ligar a camera ... (camera nao encontrada)` repetida, sem freio e
   sem estado de divergencia.

Reproducao em bancada: **nao** (`reproduced_in_lab: false`). A medicao foi a do log do agente no PC de
captura, feita pelo Muse (relatorio de 16/12/2026).

## Evidence

- **Relato do Muse**: log do agente de 11:28 a 12:04 com a repeticao a cada ~4 s dos tres IDs.
- **Codigo** (`ground/agente_de_ordens.py`): o ramo de `ligar` (492) sem freio; `_deixo_reabrir` (394)
  e `TETO_REABERTURAS` (384) so valem para a **reabertura** de um fluxo que ja existia; a linha 502 e o
  unico destino do erro de `iniciar`.

## Root Cause (state: confirmed)

O freio existente protege a reabertura de um fluxo **que existe**; nao existe freio nem declaracao
para o **ID inexistente**, que e um erro diferente (divergencia de cadastro entre as pontas, nao falha
transitoria de um fluxo). Sem essa distincao, `nao encontrada` e tratado igual a qualquer falha de
abertura e repetido indefinidamente.

## Agent Notes

- Dedupe: nao ha duplicata. Toca o mesmo arquivo do `BUG-20261216-PCAP`, mas o assunto e outro (o
  PCAP e o sinal do preto; este e o pedido impossivel). Se os dois forem corrigidos na mesma rodada,
  **IDLO primeiro** (troca pequena, sem dependencia) e depois PCAP/SENS.
- Severidade/prioridade **assumidas**: `medium`/`P1` (nao derruba captura, mas polui o log e esconde
  falha real; o sintoma pior e o terra achar que a ordem esta sendo executada).
- **Decisao registrada:** a correcao **nao** inventa camera no bordo. O alinhamento dos IDs entre as
  pontas e do cadastro; o que o codigo garante e declarar a divergencia e parar de tentar.

## Revisao do Muse (2026-12-16, commit 2371d8b)

**Veredito: aprovado com ajustes** — o diff foi aceito no essencial; os ajustes entraram no
`CHG-001` rev. 2 e num `CHG-002` novo.

- **Cache sem expiracao prendia a correcao** — a declaracao agora tem TTL (`TTL_DIVERGENCIA_S =
  600` s): o alvo e' reconferido quando a versao do desejo muda **ou** quando o TTL vence, sem
  depender de reiniciar o bordo (cobre o caso da versao sempre 0 e o do cadastro corrigido em terra).
- **Casamento por texto era fragil** — a divergencia e' PROVADA pelo codigo estruturado devolvido
  pela API local (`codigo: "camera_nao_encontrada"`, novo `CHG-002` em `ground/ingestao.py`); o texto
  fica so' como rede para uma API local anterior ao codigo.
- **Quem consome `divergencia` no terra** — o campo sobe no estado contado ao terra
  (`divergencia: true` na acao), mas **nenhuma mudanca do lado terra** esta neste plano. O
  alinhamento dos IDs das duas pontas continua **sem dono** (tarefa de operacao): este fix para o
  ruido, nao faz o terra acender a camera certa. Pendencia registrada para o dono decidir.
- **`ok:false`/`erro` a cada ciclo** — o `reais` continua subindo a cada ciclo (e' o estado do
  bordo), mas a divergencia e' **declarada uma vez** por versao/TTL e o motivo fica no log; o
  `divergencia: true` diz ao terra que a acao e' divergencia, nao falha nova.

A revisao como veio esta em `fix/review-2026-12-16-muse.md`.
