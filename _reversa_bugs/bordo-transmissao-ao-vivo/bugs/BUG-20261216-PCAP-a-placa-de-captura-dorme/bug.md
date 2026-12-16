---
schema_version: 1
id: BUG-20261216-PCAP
display_number: 3
title: "A placa de captura que dorme (quadro preto) nao e' reaberta no bordo: o vigia do preto nao roda no PC de captura"
status: active
phase: fixing
severity: high
priority: P0
created: 2026-12-16
updated: 2026-12-16
origin:
  type: manual-report
  external_ref: null
area: bordo
module: agente-de-ordens
feature: vivo
labels: ["regressao-da-023", "quadro-preto"]
visibility: normal
security_suspected: false
reproduction:
  classification: intermittent
  rate: "0/0"
  reproduced_in_lab: false
  suspected_triggers:
    - "a placa de captura USB (vid_534d / vid_345f) fica muito tempo ociosa e passa a entregar um quadro PRETO continuo — os BYTES continuam subindo, entao nem o vigia de bytes nem a medicao de publicacao no mediamtx percebem a diferenca"
blocking: []
relationships:
  - bug: BUG-20261215-EXPA
    type: related-to
    state: proposed
traceability:
  specs:
    - "_reversa_sdd/envios/requirements.md"
    - "_reversa_sdd/mediamtx/requirements.md"
    - "_reversa_sdd/domain.md#glossário"
  affected_code:
    - "ground/enviar_para_vps.py"
    - "ground/agente_de_ordens.py"
    - "desktop/servidor.js"
  root_cause: "confirmed: o leitor do quadro preto (ingestao.quadro_preto sobre o arquivo LATERAL que o blackdetect escreve) existe SO' no __main__ do ground/enviar_para_vps.py, e o app de captura NAO sobe esse arquivo; medido no bordo (16/12/2026) os processos vivos sao python api.py 8765, python -u agente_de_ordens.py, 2x python gravacao_continua.py, 3x python repasse.py e os ffmpeg — nenhum enviar_para_vps.py. O desktop/servidor.js sobe mediamtx/api/agente-ordens/gravacao-continua/agente-analise e nunca o enviar_para_vps. O comando do vivo do bordo TEM o blackdetect (medido) e escreve ...quadro-preto, mas ninguem le': o agente de ordens so' reabre quando a path DESAPARECE do mediamtx (_no_ar_medido/ausente_confirmado), e o preto mantem a path ready — entao a camera que dorme nunca e' reaberta."
  reproduction_tests: ["tests/test-bug-pcap-a-placa-de-captura-dorme.py (planejado)"]
  regression_tests: ["tests/test-bug-pcap-a-placa-de-captura-dorme.py (planejado)"]
spec_verdict: null
change_set:
  - id: CHG-001
    kind: code
    artifact: "ground/agente_de_ordens.py"
    state: applied
    diff: "fix/CHG-001.diff"
  - id: CHG-002
    kind: test
    artifact: "tests/test-bug-pcap-a-placa-de-captura-dorme.py"
    state: applied
  - id: CHG-003
    kind: specification
    artifact: "_reversa_sdd/addenda/bug-BUG-20261216-PCAP-v001.md"
    state: planned
closure:
  policy: production-service
  satisfied: false
resolution_kind: null
---

# A placa de captura que dorme (quadro preto) nao e' reaberta no bordo

## Summary

Depois de muito tempo ociosa a placa de captura (o dispositivo USB de captura do PC de bordo) passa a
entregar um **quadro preto continuo**. O PC de captura **nao reabre** a placa sozinho: a imagem fica preta
ate' alguem **desligar e ligar a energia** — o "reset" que o dono cobra. O dono afirma (e esta certo) que a
correcao **ja' existia** — a feature 023, "a camera que dorme". Ela existe no codigo, mas **nao roda no PC
de captura**.

## Expected Behavior

Pelo pedido do dono (04/12/2026), que virou o plano `023-a-camera-que-dorme`:

> "quando as cameras ficam muito tempo sem transmitir e eu as ligo na tela de transmissao, as telas ficam
> pretas, eu desligo e ligo novamente a energia das cameras e as imagens retornam. haveria alguma forma de
> corrigirmos isso com software?"

O comportamento esperado: o **proprio PC de captura reabre a camera sozinho** quando ela passa a mandar um
quadro preto — o "desliga e liga a energia" feito em software. Spec efetiva: `_reversa_sdd/envios/requirements.md`
+ `_reversa_sdd/mediamtx/requirements.md`.

## Actual Behavior

No PC de captura **nada reabre a placa que dorme**:

1. O comando do vivo do bordo **tem** o `blackdetect` e escreve o arquivo lateral `…quadro-preto` (medido
   no ffmpeg em execucao, 16/12/2026). Ele detecta o preto — e apaga em seguida.
2. **Ninguem le'** esse arquivo no bordo. O unico leitor no repositorio e' `ground/enviar_para_vps.py`
   (o vigia do remetente), que **nao e' iniciado** pelo app de captura.
3. O agente que liga/desliga a camera (`ground/agente_de_ordens.py`) reabre **so'** quando a path do vivo
   **desaparece** do mediamtx (`_no_ar_medido` → `ausente_confirmado`). Com o quadro preto a path continua
   `ready:true` — entao para o agente "esta' no ar" e ele nao faz nada.

Resultado: a camera dorme, a tela fica preta e o sistema **nao reage**.

## Steps to Reproduce

1. Ligar a camera no painel (o app abre o vivo do bordo com `blackdetect`).
2. Deixar a placa de captura ociosa ate' ela passar a mandar um quadro preto continuo.
3. Ver o arquivo `ground/envios/log/<fluxo>-<ts>.quadro-preto` ser escrito com `lavfi.black_start` **sem**
   `black_end`, enquanto a path `cam-…` segue `ready:true` no mediamtx do bordo.
4. Observar que **nada** reabre a camera: a tela continua preta.

Reproducao em bancada: **nao** (`reproduced_in_lab: false`) — a "dormida" e' de longo ocio, em campo.
A medicao feita foi a do **caminho causal** no PC de captura (ver Evidence).

## Evidence

- **Processos vivos no bordo** (`Get-CimInstance Win32_Process`, 16/12/2026):
  `python …\ground\api.py 8765`, `python -u …\ground\agente_de_ordens.py`,
  2x `python …\ground\gravacao_continua.py`, 3x `python ground/repasse.py <cam>`, os `ffmpeg.exe` do vivo
  e do repasse. **Nao existe `enviar_para_vps.py`.** → `evidence/processos-do-bordo-20261216.txt`.
- **Comando do vivo no bordo** com o `blackdetect`:
  `… -vf blackdetect=d=2:pic_th=0.98,metadata=print:file=ground/envios/log/cam-…-1797421560.quadro-preto …`
  → o preto **e' detectado** e o lateral **e' escrito**.
- **`desktop/servidor.js`** (`subir()`): sobe `mediamtx`, `api`, `agente-analise`, `agente-ordens`,
  `gravacao-continua`. **Nunca** `enviar_para_vps.py` (grep + leitura das linhas 209-260).
- **`grep -rn "quadro_preto"` no codigo vivo** → apenas `ground/ingestao.py` (define) e
  `ground/enviar_para_vps.py` (le').
- **Mediamtx do bordo** (`…/v3/paths/list`): 3 paths `cam-device-…` `ready:true`/`online:true`, bytes
  subindo → o preto **nao derruba** a publicacao; o vigia atual nao tem por onde ver.

## Root Cause (state: confirmed)

O codigo que **le'** o quadro preto e manda reabrir esta' **somente** no `__main__` do
`ground/enviar_para_vps.py` (o script de bancada — `_quadro_preto_da_linha` + `quadro_preto`), e o app de
captura (`desktop/servidor.js`) **nao sobe esse processo**. O agente que roda de verdade no bordo
(`ground/agente_de_ordens.py`) nunca olha o arquivo lateral: ele so' reabre quando a path **some** do
mediamtx.

A correcao da 023 foi **ligada no vigia errado** (o remetente de bancada) em vez do vigia que roda no PC de
captura (o agente de ordens). E' a mesma classe de erro da 0.53.0: o comportamento existe no codigo, mas
nao no caminho que roda em campo.

Consequencia secundaria: o contador `auto_correcoes` do admin conta os reinicios que o `enviar_para_vps.py`
registraria (`ground/api.py:2441-2442`) — como ele nao roda no bordo, o contador fica **sempre em zero** e a
tela do admin nunca mostra "quantas vezes o sistema corrigiu a tela preta".

## Steps to Reproduce (medido)

Ver Evidence.

## Agent Notes

- Dedupe: nao ha duplicata. `BUG-20261215-EXPA` (o vivo nao publica) e' **outro** defeito — alias vizinho,
  nao a mesma causa. Relacao `related-to` proposta.
- Os dois defeitos se encontram no MESMO caminho (o vivo do bordo): o EXPA e' o **alvo** errado do vivo; o
  PCAP e' o **reabrir** que nao roda. Ordem sugerida de correcao: EXPA (fechado, `cd5fb6a`) → PCAP.
- Severidade/prioridade **assumidas na rota expressa**: `high`/`P0` (o dono chamou de critico e cobrou).
- A correcao entra pela mesma **ida presencial** do bordo (o app de captura e' congelado) — o caso de
  `production-service` exige **janela de observacao sem recorrencia** para fechar.

## Quem sobe o processo no bordo (medido — ajuste 1 da revisao)

Cadeia de pais medida no bordo (16/12/2026, `Get-CimInstance Win32_Process`):

| processo | pai | o que e' |
|---|---|---|
| `LECSOR.exe` (pid 4564) | — | processo PRINCIPAL do Electron, carrega `resources/app.asar` |
| `python …\servidor\ground\api.py 8765` (10756) | 4564 | a API local |
| `python -u …\servidor\ground\agente_de_ordens.py` (9116) | **4564** | **quem sobe o agente e' o `LECSOR.exe`** |
| `python …\gravacao_continua.py` (11960, 11212) | 10756 | a gravacao (quem sobe e' o `api.py`) |

**Conflito declarado (nao resolvido por conta propria):** o `app.asar` e' montado a partir de `desktop/`
(`desktop/package.json` → `"main": "main.js"`, `build.files` inclui `servidor.js`). A pasta `desktop/`,
declarada **legado descontinuado** na regra permanente, **continua no caminho de producao** como a casca
do app. A regra e a realidade estao em conflito. Nada foi tocado em `desktop/`.

## Decisao do limiar e aceite numerico (ajustes 2 e 4)

- **Preto continuo:** `PRETO_CONTINUO_S = 30 s` (o 023 usava 2 s). **Quadro:** `pic_th=0.98`
  (>=98% preto) no `blackdetect` — cena escura com qualquer detalhe nao dispara.
- **Cena legitimamente escura:** so' o **INICIO** do preto reabre (`PRETO_JANELA_S = 120 s`); a
  reabertura e' **software** (religa a sessao de captura) — nunca corta energia nem reseta hardware. Teto:
  o freio (`5/15/30/60 s`, 5 por camera em 10 min) — no teto o agente **para** e loga.
- **Lateral velho nao dispara:** `mtime >= desde` (desta sessao) + `agora - mtime <= 120 s`.
- **Aceite de campo:** instalado no bordo, o **tempo ate a imagem voltar** tem de ser **≤ 60 s** do inicio
  do preto; **janela de observacao de 7 dias** sem tela preta **presa** e sem reabertura fora do freio.
- **Prova:** `tests/test-bug-pcap-a-placa-de-captura-dorme.py` — **VERMELHO** antes (comportamento: o
  `aplicar_flag` real nao reabria) e **TUDO VERDE** depois (5/5, incluindo o caso do lateral velho);
  regressao `test-062/063/064/065` VERDE.
