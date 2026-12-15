---
schema_version: 1
id: BUG-20261215-EXPA
display_number: 1
title: "O envio ao vivo (cam-...) não publica no mediamtx do bordo"
status: active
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
    state: rejected
    evidence:
      - "o thread do vivo NAO morreu: api.log declara kbps a cada ~31 s as 13:22 (13/15/12/11h). O defeito e' de ALVO, nao de thread morto."
traceability:
  specs:
    - "_reversa_sdd/envios/requirements.md"
    - "_reversa_sdd/mediamtx/requirements.md"
    - "_reversa_sdd/domain.md#glossário"
  affected_code:
    - "ground/ingestao.py"
    - "ground/api.py"
    - "ground/mediamtx.yml"
  root_cause: "supported: o vivo e' montado pelo MESMO builder (ground/ingestao.py:279-284) e o alvo vem do argumento srt_host; ligar_camera usa o TERRA como padrao (ground/ingestao.py:894,904,930 -> 'or 187.127.60.250'), enquanto ao_vivo ja' tem o default certo (ground/ingestao.py:1291 -> '127.0.0.1'). Com o vivo publicado direto em 187.127.60.250:8890, o mediamtx local nunca cria a path cam-... e o repasse (runOnReady) nunca e' chamado."
  reproduction_tests: ["tests/test-bug-expa-o-vivo-publica-no-mediamtx.py (planejado)"]
  regression_tests: ["tests/test-bug-expa-o-vivo-publica-no-mediamtx.py (planejado)"]
spec_verdict: null
change_set:
  - id: CHG-001
    kind: code
    artifact: "ground/ingestao.py"
    state: proposed
    diff: "fix/CHG-001.diff"
  - id: CHG-002
    kind: test
    artifact: "tests/test-bug-expa-o-vivo-publica-no-mediamtx.py"
    state: planned
  - id: CHG-003
    kind: specification
    artifact: "_reversa_sdd/addenda/bug-BUG-20261215-EXPA-v001.md"
    state: planned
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

O caso que importa **não** é "último envio sem `srt_host`": é o **registro que já tem valor terra gravado**.

1. Mandar `LIGAR` numa câmera cujo último envio em `ingestoes` tem `srt_host = "187.127.60.250"` (o estado medido no bordo em 15/12).
2. Consultar `http://127.0.0.1:9997/v3/paths/list` no bordo.
3. Ver: só `gravador-...`; nenhuma `cam-...`.
4. Prova do alvo (medida no bordo 15/12 13:22): `[VIVO Radar pid=11124] ... srt://187.127.60.250:8890` (pula o mediamtx local) contra `[VIVO Cam1 pid=14020] ... srt://127.0.0.1:8890` (certo) — `evidence/ffmpeg-alvos-20261215-1322.txt`.

## Evidence

- `evidence/mediamtx-paths-list.txt` — a listagem (2 paths, ambas `gravador-`).
- `evidence/ffmpeg-em-execucao.txt` — só os 2 gravadores, nenhum vivo.
- `evidence/agente-ordens-log.txt` — o `LIGAR` do agente e o `ligados.json` vazio.
- `evidence/ffmpeg-alvos-20261215-1322.txt` — **MEDIDO no bordo 15/12 13:22** (app 0.70.0.0): os 5 ffmpeg
  com o ALVO de publicacao. O vivo da Cam1 -> `srt://127.0.0.1:8890` (mediamtx local, certo); o vivo do
  Radar -> `srt://187.127.60.250:8890` (terra, DEFEITO). `/v3/paths/list` as 13:18:11 = 3 paths, nenhuma
  `cam-...-253` nem `cam-...-345f`; `mediamtx.log` 13:14:44-13:15:02 = `no stream is available on path
  'cam-...-253'`; `agente-ordens.log` 13:16:54-13:18:10 = `NAO reabri ... teto de 5 reaberturas em 10 min
  foi atingido - cooldown`; lado terra `estado=ok, mudo_s=28`.

## Suspected Area

`ground/ingestao.py` — o destino do vivo em `_comando` (`:279-284`, usa o `srt_host` recebido) e os 3
chamadores de `ligar_camera` (`:894`, `:904`, `:930`, com `or "187.127.60.250"`); `ground/mediamtx.yml`
(o `all_others` → `repasse.py`, que só dispara com a path local no ar).

## Acceptance Criteria

Aceite de campo **numérico** (o dono, 15/12) — no bordo, com `LIGAR` para Cam1 + Cam2 + Radar, medido:

- **A1** as 3 paths `cam-...` (Cam1, Cam2, Radar) presentes **ao mesmo tempo** no `/v3/paths/list`.
- **A2** **3** repasses vivos (leitura local -> terra), 1 por fluxo.
- **A3** painel do cliente estável por **30 minutos** sem piscar (e `mediamtx.log` sem `no stream is available`).
- **A4** **zero** `NAO reabri ... teto de 5 reaberturas` em `agente-ordens.log` nesses 30 min.
- **A5** **zero** `srt://187.127.60.250` nos ffmpeg de **vivo** (o terra continua só no repasse).

Sem os 5 números medidos, "corrigido" é opinião. Também vale: o painel do bordo conta o "Transmitindo" medido, não a ordem.

## Traceability

- Spec: `_reversa_sdd/envios/requirements.md`, `_reversa_sdd/mediamtx/requirements.md`,
  `_reversa_sdd/domain.md#glossário`.
- Código afetado: `ground/ingestao.py`, `ground/api.py`, `ground/mediamtx.yml`.
- Causa raiz: a hipótese é o thread `_bombear` morrendo (`BUG-20261215-S6IU`) — estado `proposed`.

## Resolution

**Plano em `fix/plan.html`** (abrir no preview). Espera o `aprovado` do dono.

- **Causa raiz (supported, medida no bordo):** o vivo publica DIRETO no terra quando o alvo resolvido e'
  `187.127.60.250` (`ligar_camera`, `ground/ingestao.py:894/904/930`); o mediamtx local nunca ganha a path
  `cam-...`, entao o repasse (`runOnReady`) nunca roda e a reconciliacao reabre ate' o freio.
- **Estrategia [1] correcao direta:** o vivo tem de publicar SEMPRE no mediamtx local (`127.0.0.1:8890`);
  a entrega ao terra continua sendo o trabalho do `repasse.py` (ja' correto na Cam1).
- **Change set:** CHG-001 `ground/ingestao.py` (diff em `fix/CHG-001.diff`); CHG-002
  `tests/test-bug-expa-o-vivo-publica-no-mediamtx.py`; CHG-003 adendo de spec.
- **Spec:** `_reversa_sdd/envios/requirements.md` + `_reversa_sdd/mediamtx/requirements.md`
  (veredito a declarar depois do dono aprovar).
- **Closure policy `production-service`:** so' fecha com entrega + janela de observacao.
- **GATE DE LEGADO (recusado pela politica):** `.reversa/reversa-config.json` esta'
  `allowLegacyEdits: false` / `allowedPaths: []` — o CHG-001/CHG-002 tocam `ground/` e `tests/`, ou seja
  FORA das pastas do Reversa. Por politica o change set NAO foi aplicado; fica em `fix/` aguardando a
  liberacao do dono (o config e' ato exclusivo dele).

## Agent Notes

- Reprodução exige o dono mandar `LIGAR` (hoje `ligados.json` = `{}`).
- Não baixar resolução/fps para "resolver" (decisão do dono).
- **Emenda do dono (15/12, rev. 2 do plano):** (1) o alvo local é **invariante**, não default — o `_comando`
  ignora o `srt_host` recebido; (2) o teste cobre o **valor terra gravado** nos 3 tipos e prova **path nascendo
  no mediamtx**, não string de comando; (3) aceite de campo numérico (A1-A5); (4) a medição direta é do Radar
  e a Cam2 entra por inferência do mesmo caminho — o aceite cobre as duas.
- `ground/enviar_para_vps.py` (bancada) passa a publicar no mediamtx local com o invariante — consequência
  a decidir junto com o dono.
