---
schema_version: 1
id: BUG-20261216-REEN
display_number: 4
title: "O ligar_camera reusa a fonte do ultimo envio e ignora o cadastro: a reenumeracao da placa USB quebra o ligar"
status: active
phase: planning
severity: high
priority: P1
created: 2026-12-16
updated: 2026-12-16
origin:
  type: peer-report
  external_ref: "Relatorio Muse 2026-12-16 (defeito 1), medido no PC de captura entre 11:24 e 12:11 -03"
area: bordo
module: api-local
feature: config
labels: ["reenumeracao-usb", "ligar-camera", "vem-do-muse"]
visibility: normal
security_suspected: false
reproduction:
  classification: deterministic
  rate: "1/1 no bordo (medido pelo Muse, 16/12/2026)"
  reproduced_in_lab: false
  suspected_triggers:
    - "a placa de captura USB reenumera (o sufixo da instancia muda, `&0` vira `&1`, ou a placa troca de porta): o ULTIMO envio da camera guarda o seletor velho e o ligar reusa ele sem conferir se o dispositivo ainda existe"
blocking: []
relationships:
  - bug: BUG-20261216-SENS
    type: related-to
    state: proposed
  - bug: BUG-20261216-IDLO
    type: related-to
    state: proposed
  - bug: BUG-20261216-PCAP
    type: related-to
    state: proposed
traceability:
  specs:
    - "_reversa_sdd/envios/requirements.md"
    - "_reversa_sdd/domain.md#glossário"
  affected_code:
    - "ground/ingestao.py"
  root_cause: "confirmed: `ligar_camera` (ground/ingestao.py:930-947) reusa a fonte e o dispositivo do ULTIMO envio (`fonte = d.get(\"fonte\")`, `disp = d.get(\"dispositivo\")`); o cadastro desta maquina (`_dispositivo_cadastrado`, ground/ingestao.py:849) so e consultado quando NAO ha envio anterior (linha 937) nem fonte `dshow:`/`live:camera`. A fonte herdada nunca e validada contra os dispositivos PRESENTES (`listar_dispositivos`, ground/ingestao.py:1047) nem contra o cadastro atualizado. Medido pelo Muse no bordo (16/12/2026): a varredura atualizou o cadastro da Cam2 para a instancia nova as 12:03 e o ligar continuou abrindo o seletor morto `&0`, falhando com `I/O error`/`Error opening input files` a cada reabertura, ate o teto de 5 reaberturas em 10 min e o cooldown."
  reproduction_tests: ["tests/test-bug-reen-ligar-camera-apos-reenumeracao.py (planejado)"]
  regression_tests: ["tests/test-bug-reen-ligar-camera-apos-reenumeracao.py (planejado)"]
spec_verdict: null
change_set:
  - id: CHG-001
    kind: code
    artifact: "ground/ingestao.py"
    state: proposed
    diff: "fix/CHG-001.diff"
    note: "rev. 2 (16/12/2026) — incorpora os ajustes da revisao do Muse: o nome amigavel nao prova
      a existencia (so o seletor prova) e a lista de dispositivos ganha cache curto de 15 s para
      nao prender a API local por 60 s."
  - id: CHG-002
    kind: test
    artifact: "tests/test-bug-reen-ligar-camera-apos-reenumeracao.py"
    state: planned
  - id: CHG-003
    kind: specification
    artifact: "_reversa_sdd/addenda/bug-BUG-20261216-REEN-v001.md"
    state: planned
closure:
  policy: production-service
  satisfied: false
resolution_kind: null
---

# O ligar_camera reusa a fonte do ultimo envio e ignora o cadastro

## Summary

A placa de captura USB reenumera quando o Windows religa o dispositivo (o sufixo da instancia muda:
`&0` vira `&1`, ou a placa muda de porta). O **ultimo envio** da camera fica apontando para o seletor
VELHO, e o `ligar_camera` **reusa** essa fonte sem conferir se ela ainda existe na maquina. Resultado:
ligar a camera falha com `Error opening input files` **mesmo com o cadastro atualizado** e **mesmo com
a placa de volta** (o dono a religou fisicamente e a imagem voltou na medicao direta, mas o ligar
continuou abrindo o caminho morto).

## Expected Behavior

O pedido do dono (que virou a 0.8.0, "quem MANDA e o dispositivo gravado no CADASTRO desta maquina":
"o admin liga a transmissao em terra e o bordo abre a propria camera, sem ninguem encostar nele"). A
varredura ja mantem `config_local.dispositivo` com o **seletor da hora** (a instancia nova, apos a
reenumeracao). Ligar uma camera que reenumerou tem de abrir o dispositivo **presente**, nao o seletor
que morreu com a reenumeracao.

## Actual Behavior

1. A varredura atualiza `config_local.dispositivo` (Cam2 para `...MI_00\6&253C6A30&1&0000`, 12:03).
2. `iniciar` (o ligar) chama `ingestao.ligar_camera`, que le a linha mais recente de `ingestoes`
   daquela camera e **reusa** a `fonte`/`dispositivo` dela.
3. Como a fonte herdada comeca com `dshow:`, o cadastro **nem e consultado** (a consulta so acontece
   sem envio anterior).
4. O `ffmpeg` abre o seletor morto e falha: `I/O error` / `Error opening input files`. O agente de
   ordens tenta de novo a cada ciclo, ate o teto de 5 reaberturas em 10 min e o cooldown.

## Steps to Reproduce

1. Ligar uma camera (ela grava a fonte `dshow:<seletor>` na linha de `ingestoes`).
2. Reenumerar o dispositivo: `pnputil /remove-device` no pai composto e `/scan-devices` (medido pelo
   Muse no bordo: os filhos voltaram com o sufixo `&1`).
3. Atualizar o cadastro (a varredura faz isso) e chamar `iniciar`.
4. Ver o ligar abrir o seletor ANTIGO e falhar, com o cadastro ja apontando o novo.

Reproducao em bancada: **nao** (`reproduced_in_lab: false`). A medicao foi a do **caminho causal** no
PC de captura, feita pelo Muse (relatorio de 16/12/2026).

## Evidence

- **Relato do Muse** (PC de captura, 16/12/2026, 11:24 a 12:11 -03): a varredura atualizou
  `config_local.dispositivo` da Cam2 para a instancia nova as 12:03; o ligar continuou abrindo `&0` e
  falhando com `I/O error`, ate o teto de 5/10 min. Ver `evidence/reproduction.md`.
- **Codigo instalado** (`ground/ingestao.py`): `ligar_camera` (901) le `ult` (914), monta `d` (927),
  pega `fonte` (930) e so consulta o cadastro no ramo de "sem envio anterior" (937 a 946);
  `disp` sai de `d.get("dispositivo")` ou da propria `fonte` (947). `_dispositivo_cadastrado` (849).
- **IDs de dispositivo**: `listar_dispositivos` (1047) devolve `dispositivos[].seletor` (o
  `@device_pnp_...`) e `video` (o nome amigavel). `_normalizar_dispositivo` (1033).

## Root Cause (state: confirmed)

A fonte herdada e o cadastro **nunca se encontram**. O cadastro e a unica fonte que a reenumeracao
atualiza, e o codigo so o consulta quando **nao existe** envio anterior. O caminho do "tem envio
anterior" ignora o cadastro por completo.

## Agent Notes

- Dedupe: nao ha duplicata. `BUG-20261216-PCAP` (a placa que dorme) e o irmao vizinho: o PCAP reabre o
  que ja estava aberto; o REEN e o ligar que **nao abre** por causa do seletor morto.
- Severidade/prioridade **assumidas**: `high`/`P1` (derruba o ligar depois de qualquer reenumeracao,
  mas nao ha corrupcao nem perda de dado).
- **Custo escondido declarado:** a correcao chama `listar_dispositivos()` (um `ffmpeg -list_devices`,
  com timeout de 60 s) dentro do `ligar_camera`. Por isso ela e **condicionada**: so roda quando o
  cadastro **difere** do seletor herdado (o caso normal nao paga nada).
- **Fora da correcao:** consertar a reenumeracao em si (a causa do dispositivo mudar de instancia); o
  escopo aqui e o ligar sobreviver a ela. O rele fisico tambem fica fora (ver o breviario do rele no
  `intake/relato-2026-12-16-1528-muse.md`).

## Revisao do Muse (2026-12-16, commit 2371d8b)

**Veredito: aprovado com ajustes** — causa raiz e diff aceitos; os ajustes entraram no `CHG-001`
rev. 2.

- **Nome amigavel nao prova existencia** — `_seletor_ainda_existe` agora prova pelo SELETOR
  (`@device_pnp_...`, unico por dispositivo); o nome amigavel so' vale quando o proprio herdado e' um
  nome (com duas placas iguais, o nome da outra faria o seletor morto parecer vivo).
- **Timeout de 60 s dentro do ligar** — `_dispositivos_agora()` cacheia a lista por 15 s
  (`CACHE_DISP_S`), entao a rajada do mesmo pedido paga uma listagem so'; encurtar o timeout do
  `listar_dispositivos` e' a alternativa se o cache nao bastar.
- **Testes exigidos (CHG-002)** — `&0 -> &1` depois da reenumeracao; cadastro igual ao herdado (nao
  paga a listagem); cadastro ausente; `ffmpeg` fora do PATH (nao troca no escuro).
- **Aceite de campo** — ligar depois da reenumeracao e provar o `ready` com `YAVG` normal, sem
  editar o banco na mao. E' o `closure: production-service` (fecha com prova no bordo, nao com
  deploy).

A revisao como veio esta em `fix/review-2026-12-16-muse.md`.
