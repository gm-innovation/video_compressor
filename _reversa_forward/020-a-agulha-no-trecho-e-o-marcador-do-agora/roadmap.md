# 020 — a agulha no trecho e o marcador do "agora" (roadmap)

Pipeline: `requirements` → `clarify` → `plan` → `to-do` → `coding` → `audit` → `sync`.
Rodada **0.53.0**. Origem: devolutiva do dono sobre a **0.52.0 NO AR** (03/12/2026).

## Medidas ANTES → DEPOIS (a tela real, sonda 025 + prova 020)

| # | o que se mediu | ANTES (0.52.0) | DEPOIS (0.53.0) | prova |
|---|---|---|---|---|
| M-1 | o marcador do "agora" em 45 s | **0,00 min** andados (ficou em 814,01) | anda (>= 0,05 min em 10 s) | prova 020, bloco 1 |
| M-2 | defasagem do marcador contra o relógio | **0,42 → 1,17 min** (crescia) | **<= 0,8 s** | prova 020, bloco 1 |
| M-3 | o "agora" carrega os segundos? | não (`getHours()*60 + getMinutes()`) | sim (`minutosDoAgora()`) | deploy (marcador 1) |
| M-4 | o marcador só em `desenharLinhaDoDia()`? | sim (congelava até o redesenho) | não: tique de 1 s | deploy (marcador 3) |
| M-5 | o marcador fica no "agora" e não "1 min antes do fim"? | não (1 min atrás) | sim | prova 020, bloco 1 |
| M-6 | o `aoTerminarSlot` para o próximo bloco | o do **catálogo** (vazava) | o do **trecho** (teto) | deploy (marcador 5) |
| M-7 | o player no fim do trecho | seguia para o bloco seguinte | **volta ao primeiro** (D-1: repete) | prova 020, bloco 3 |
| M-8 | o arraste abre o trecho no player? | não (`S.tocando` ficava o anterior) | sim (o bloco que cobre o `de`) | prova 020, bloco 2 |
| M-9 | a agulha depois do arraste | o fim do arraste, e o player seguia | o **começo do trecho** (`S.selecao.de`) | prova 020, bloco 2 |
| M-10 | o "primeiro do trecho" × os blocos pedidos ao bordo | divergia (o `de` exato puxava o bloco anterior) | o mesmo critério (`floor/ceil`) | prova 020, bloco 3 |
| M-11 | a prova da rodada, contra a 0.52.0 | — | **3 falhas** (vermelha) → **TUDO VERDE** | `scratch/020-vermelho.log` |
| M-12 | a regressão | 95 provas | **96 provas** | `tools/regressao-0130.py` |

## As fases (o dono pediu fases com prioridade dentro de cada uma)

### Fase 1 — o marcador do "agora" anda no relógio · P0
- **P0** `S.agoraMin` passa a ter os **segundos** (`minutosDoAgora()`), no `desenharLinhaDoDia` e no novo `tiqueDoAgora`.
- **P0** `tiqueDoAgora()` (1 s) move **só** o `#ldd-agora` — sem redesenhar a fita, sem pedir nada ao bordo.
- **P0** Fora de hoje (ou fora da janela), o marcador some — como sempre.

### Fase 2 — a agulha vai para o trecho · P0
- **P0** O fim do arraste leva a agulha ao **começo do trecho** (`S.cursor = S.selecao.de`).
- **P0** O arraste abre o player no bloco que cobre o `de` (`tocarTrecho`), com o pedido ao bordo.

### Fase 3 — o player mostra SÓ o trecho · P0
- **P0** `limitesDoTrecho()` acha o **primeiro** e o **último** bloco do trecho (critério `floor(de)`…`ceil(ate)-1`).
- **P0** `proximoBlocoDe()` fica **preso ao trecho**; no último bloco, volta ao primeiro (**D-1: repete**).
- **P0** Sem marcação, o comportamento de sempre (o acervo em sequência) não muda.

### Fase 4 — a prova · P0
- **P0** `tests/e2e-a-agulha-no-trecho-e-o-marcador-do-agora.py` (tela real): marcador andando, agulha no `de`, ciclo do trecho pelo `ended` real do `<video>`.
- **P0** Vermelha contra a 0.52.0 (3 falhas), verde depois; entra em `regressao-0130.py` (95 → **96**).

### Fase 5 — a publicação · P0
- **P0** Bump **0.53.0**; deploy na VPS; build; `bash tools/publicar-releases.sh` (release `v0.53.0`, sha256 local == digest); audit + sync + nota no vault.

## Riscos (declarados antes de codar)

| # | risco | mitigação |
|---|---|---|
| R-1 | o tique de 1 s mexer no layout da fita | ele muda **só** o `left` do `#ldd-agora` (nenhum `desenharLinhaDoDia`) |
| R-2 | o teto do trecho quebrar o tocar em sequência sem marcação | `limitesDoTrecho` devolve `null` sem seleção → o caminho antigo |
| R-3 | o "primeiro do trecho" divergir dos blocos pedidos | o mesmo critério (`floor`/`ceil`) da 019 (a prova pegou a divergência de 1 bloco) |
| R-4 | o arraste abrir um quadro vazio | o palco do player nunca some (019) e o `pintaEstadoDoTrecho` diz "chegando do bordo" |
