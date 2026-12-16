---
schema_version: 1
id: BUG-20261216-SENS
display_number: 5
title: "Gravador e vivo preto ou congelado nao sao detectados: a saude do fluxo mede publish e bytes, nao imagem"
status: active
phase: planning
severity: high
priority: P0
created: 2026-12-16
updated: 2026-12-16
origin:
  type: peer-report
  external_ref: "Relatorio Muse 2026-12-16 (defeito 2), medido no PC de captura entre 11:24 e 12:11 -03"
area: bordo
module: envio-ao-vivo
feature: monitoracao
labels: ["quadro-preto", "congelado", "saude-do-fluxo", "vem-do-muse"]
visibility: normal
security_suspected: false
reproduction:
  classification: intermittent
  rate: "2 de 3 caminhos no mesmo episodio (Cam1 preta e depois congelada; Radar normal) - medido pelo Muse, 16/12/2026"
  reproduced_in_lab: false
  suspected_triggers:
    - "a placa de captura entrega preto uniforme (`YAVG` 7,28 constante, `YDIF` proximo de zero) ou congelado, e o sistema ve apenas `ready` no mediamtx, bytes subindo e o repasse declarando ~870 kbps"
blocking: []
relationships:
  - bug: BUG-20261216-PCAP
    type: related-to
    state: proposed
  - bug: BUG-20261216-REEN
    type: related-to
    state: proposed
  - bug: BUG-20261215-EXPA
    type: related-to
    state: proposed
traceability:
  specs:
    - "_reversa_sdd/envios/requirements.md"
    - "_reversa_sdd/mediamtx/requirements.md"
    - "_reversa_sdd/domain.md#glossário"
  affected_code:
    - "ground/gravacao_continua.py"
    - "ground/agente_de_ordens.py"
    - "ground/ingestao.py"
  root_cause: "confirmed na estrutura, medido no efeito. O caminho do vivo que LE do gravador passa o fluxo COMPRIMIDO (`copiar=True`) e o blackdetect so entra no comando quando `not copiar` (ground/ingestao.py:341); nesse caminho o filtro NUNCA roda e o lateral fica com 0 bytes mesmo com o quadro preto na tela (medido pelo Muse). O gravador (`ground/gravacao_continua.py`, `comando_do_gravador`) nao tem medicao de imagem nenhuma, e o agente de ordens (`ground/agente_de_ordens.py`, `_no_ar_medido` e `_quadro_preto_do_fluxo`) so olha publish/faixa do mediamtx e o lateral do VIVO. Ou seja: preto ou congelado no gravador nao tem quem os veja, e o vivo que le do gravador tambem nao tem sinal proprio."
  reproduction_tests: ["tests/test-bug-sens-saude-do-fluxo-por-imagem.py (planejado)"]
  regression_tests: ["tests/test-bug-sens-saude-do-fluxo-por-imagem.py (planejado)"]
spec_verdict: null
change_set:
  - id: CHG-001
    kind: code
    artifact: "ground/gravacao_continua.py"
    state: proposed
    diff: "fix/CHG-001.diff"
  - id: CHG-002
    kind: code
    artifact: "ground/agente_de_ordens.py"
    state: planned
  - id: CHG-003
    kind: test
    artifact: "tests/test-bug-sens-saude-do-fluxo-por-imagem.py"
    state: planned
  - id: CHG-004
    kind: specification
    artifact: "_reversa_sdd/addenda/bug-BUG-20261216-SENS-v001.md"
    state: planned
closure:
  policy: production-service
  satisfied: false
resolution_kind: null
---

# Gravador e vivo preto ou congelado nao sao detectados

## Summary

O PC de captura **abre e publica** o caminho da Cam1 (`gravador-...` e `cam-...` `ready`, bytes
subindo, o repasse declarando ~870 kbps) com a imagem **preta** (`YAVG` 7,28 constante, `YDIF`
proximo de zero) e depois **congelada** (preto uniforme, `YMAX` 8). Nenhum mecanismo declarou falha
nem tentou recuperar o gravador. O diagnostico da saude do fluxo e **publish e bytes**, nunca a
**imagem**.

## Expected Behavior

Saude do fluxo tem de medir **imagem**, nao apenas publish e bytes: preto uniforme ou congelado
**persistente** (com janela e confirmacoes para nao confundir cena escura legitima) no gravador e no
vivo, com degraus de recuperacao freios, e a falha declarada com motivo e medicao antes/depois quando
a recuperacao nao resolve.

## Actual Behavior

- O **gravador** (`comando_do_gravador`) nao tem medidor de imagem nenhum. Se ele entrega preto ou
  congelado, o bloco gravado (e o caminho publicado) sai preto e nada percebe.
- O **vivo** que le do gravador passa o fluxo **comprimido** (`copiar=True`): o `blackdetect` so entra
  no comando quando `not copiar` (`ground/ingestao.py:341`), logo o filtro **nunca roda** nesse
  caminho. Medido pelo Muse: o lateral `quadro-preto` da Cam1 com **0 bytes** mesmo com a tela preta.
- O **agente** (`_no_ar_medido`, `_quadro_preto_do_fluxo`) so olha a publicacao (paths/faixas) do
  mediamtx e o lateral **do vivo**. Sem lateral escrito, nao ha sinal.

## Steps to Reproduce

1. Ligar o gravador de uma camera e conferir o `ready` + os bytes subindo.
2. Provar o preto (ou o congelado) na origem, com medicao de imagem: `YAVG`/`YMAX`/`YDIF` ou
   `blackdetect`/`freezedetect` equivalentes.
3. Ver que **nenhum** mecanismo declara falha nem tenta recuperar o gravador, e que o lateral do vivo
   que le do gravador fica com 0 bytes.

Reproducao em bancada: **nao** (`reproduced_in_lab: false`). A medicao foi a do PC de captura, feita
pelo Muse (relatorio de 16/12/2026).

## Evidence

- **Relato do Muse**: Cam1 `ready` no gravador e no cam-, bytes subindo, o repasse declarando
  ~870 kbps, e a imagem preta/congelada (`YAVG` 7,28 constante, `YDIF` proximo de zero, depois preto
  uniforme `YMAX` 8). Radar normal no mesmo episodio (`YAVG` 79 a 81, em movimento). Ver
  `evidence/reproduction.md`.
- **Codigo** (`ground/ingestao.py:341`): `if sidecar_preto and not copiar:` e a unica porta do
  `blackdetect` (`:352`, `blackdetect=d=2:pic_th=0.98,metadata=print:file=...`) - copiando, sem filtro.
- **Medicao do assistente no bordo (16/12/2026)**: o `blackdetect` **funciona** quando o vivo decodifica
  (lateral escrito, `lavfi.black_start`), o que isola a causa no caminho `copiar=True` e no gravador.

## Root Cause (state: confirmed)

A medicao de imagem existe **so num caminho**: o vivo que abre o `dshow` (fonte propria). O gravador,
que sempre **decodifica** a placa, nao mede nada; e o vivo que **le** do gravador passa o fluxo
comprimido, onde o filtro de imagem nao roda. Nos dois caminhos que a Cam1 usava, ninguem ve a imagem.

## Agent Notes

- Dedupe: nao ha duplicata. `BUG-20261216-PCAP` ataca o **sinal** (o lateral) para o **preto do vivo
  do dshow**; este bug ataca a **ausencia de sinal** no gravador e no vivo que copia. O PCAP e
  pre-requisito parcial do CHG-002 (reusa o leitor do lateral e o freio).
- Severidade/prioridade **assumidas**: `high`/`P0` (o cliente paga imagem preta achando que esta tudo
  no ar; foi o que o dono viu e cobrou).
- **Deixado de fora por decisao:** o **rele** fisico de power-cycle (VBUS) nao entra na correcao. O
  breviario do Muse esta no `intake/relato-2026-12-16-1528-muse.md` e depende de aprovacao de compra e
  de codigo. A resolucao prevista aqui para o degrau mais alto e **declarar a falha de dispositivo**.
- **Risco declarado do CHG-001**: um filtro de CPU antes do encoder `h264_qsv` pode forcar a volta das
  superficies para a memoria do sistema. O gate do fix mede o custo de CPU e o caminho `libx264`
  segue como reversao (`LECSOR_ENCODE=libx264`, regra de 14/12/2026).
