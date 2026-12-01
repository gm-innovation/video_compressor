# 011 — auditoria: os três ajustes de bordo antes de congelar o app de captura

**Data:** 01/12/2026 · **Versão:** 0.44.0 · **Estado:** 🟢 CONFIRMED

## 1) O que foi entregue

Os três itens que ficaram **medidos e não implementados** no fecho da 010, autorizados pelo dono com um
**"prossiga"** (ele perguntou *"o que eu preciso aprovar?"*, recebeu a lista e autorizou os três de uma vez;
cada um só chega à embarcação por **build novo + pendrive** — o pacote não tem auto-update).

## 2) Requisito → código → prova

| requisito | onde ficou | prova |
|---|---|---|
| **R1** PSI do bloco (`pat_period`; `sdt_period` onde a lista couber) | `ground/gravacao_continua.py`: `PSI_DO_TS`, `PSI_DO_TS_COMPLETA`, a `spec` do `tee` e o ramo `-f segment` | `test-acervo-continuo-no-bordo.py` §A (com e sem relé) + `f1-medicao.md` (a matriz A–E, o vermelho do `tee`) |
| **R1.3** o mp4 (acervo desligado) fica sem a opção | o ramo do mp4 não mudou | `test-acervo-continuo-no-bordo.py` §A ("nada de PSI no mp4") |
| **R2** os DOIS `spawn` escondem o console | `desktop/servidor.js` (`windowsHide: true`, linhas ~171 e ~191) | `test-app-sobe-o-servidor-local.py` (a contagem `spawn(` × `windowsHide: true` **e** o `subir()` de verdade) |
| **R3** o bloco fechado sai do disco | `ground/gravacao_continua.py`: `anexar_fechados(apagar: bool = True)` e `ac.anexar(..., apagar=apagar)` | `test-acervo-continuo-no-bordo.py` §B (o bloco fechado fora, o mais novo dentro) e §B2 (`apagar=False` mantém a sombra) |
| **R3.3** o trecho continua servido **byte a byte** | o acervo (`acervo_continuo.py`, já lido por `blocos()`/`pedaco_do_acervo()`) | `test-acervo-continuo-no-bordo.py` §E (`pedaco == orig`, com o bloco já fora do disco) |
| **P5** a regressão inteira, com o teste do app de captura na lista | `tools/regressao-0130.py` (86 → **87 provas**) | a rodada **87/87, `TUDO VERDE`, 0 falhas** |

## 3) O número medido (e o vermelho de cada item)

| item | antes (vermelho medido) | depois |
|---|---|---|
| PSI do bloco (o `tee`, o estado de fábrica) | **907,2 kbps** | **880,1 kbps** (−27,1) |
| PSI, muxer sem relé (a lista completa) | 907,6 | **879,6** (−27,6) |
| o mesmo, com as duas opções cruas no `tee` | — | **FALHA**: `Unknown option 'sdt_period'` (a restrição do `[f=segment:...]`) |
| o disco da gravação | **501 584 B** para 250 792 B de conteúdo (**2×**) | **250 792 B** (1×) |
| a janela do console | `grep windowsHide`: **0** | **2** |

## 4) Julgamento honesto

- 🟢 **CONFIRMED** — os três itens estão no código, cada um com prova que falha quando o código volta atrás
  (§A/§B/§B2 medem o comando e o disco de verdade, com o ffmpeg do produto; a janela tem prova estática **e**
  o `subir()` real).
- 🟡 **INFERRED** — o ganho de banda do **vivo** (o relé) não é medido aqui: o que a bancada mede é o
  **bloco**, que é o artefato que a tela mostra e o que o dono reclamou ("uns 100 kbps"). O relé entra só
  como *restrição de spec*.
- 🔴 **GAP** — a **prova de campo**: a 0.43.0 (agora a 0.44.0) ainda não foi instalada no PC de captura
  (`DESKTOP-78DSH57`, com `LECSOR_ACERVO=1`). O dono não a marcou. **Nenhum dos três itens está provado em
  embarcação** — a prova de bancada é o que existe.

## 5) O que fica registrado para a próxima rodada

- O `tee` aceita **um** par em `segment_format_options`: qualquer opção futura do muxer do bloco tem de
  caber nesse limite ou mudar de forma (medido, não suposto).
- O `apagar` deixou de ser o caminho de produção: quem precisar da sombra (bancada, diagnóstico) passa
  `apagar=False` de propósito.
- A lista da regressão é escrita à mão: **prova fora dela apodrece em silêncio** (foi o furo do teste do PC
  de captura autônomo, fechado na 010). Fica o hábito: todo teste novo entra na lista na mesma rodada.

## 6) Provas de publicação (o que ficou no ar)

- **Release `v0.44.0`** (id **465409008**, *latest*) — `LECSOR-0.44.0-x64.exe` **171 938 376 B**, sha256
  `d469a69da61a223526dbb56c4868d8951ec0a10766ae46339aa6790e3f33b8f9`; o próprio publicador confere
  **tamanho BATE**, **digest BATE** e **é o latest**.
- **VPS** `187.127.60.250` — `VERSION = 0.44.0`, `pipeline-api.service` **active**, `/api/saude`,
  `/api/bordo` e `/bordo` em **200**; `py_compile` OK; os símbolos conferidos no código publicado
  (`PSI_DO_TS` ×2, `pat_period` ×4, `apagar: bool = True`, `segment_format_options` ×5).
- **O pacote carrega as correções**: `servidor/ground/gravacao_continua.py` no `win-unpacked` com
  `pat_period` ×4 e o `apagar: bool = True`; o `app.asar` com `shell: false, windowsHide: true` ×2 (o mesmo
  número do arquivo do repositório).
- **Vault** — runbook `...-0.44.0.md` (3 924 B no remoto) + bullet no `index.md`, provado no remoto
  (`234867a`).
- **Repositório** — `dd3fe78` (o código + as provas + o plano/requisitos/medição) e `6f5a85f` (o release).
