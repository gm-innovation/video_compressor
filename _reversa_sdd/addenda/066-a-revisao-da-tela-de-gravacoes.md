# Adendo 066 — A revisão da tela de Gravações (as provas medidas)

**Feature:** `066-a-revisao-da-tela-de-gravacoes` · **Data:** 2026-12-17 · **Cenário:** legado

## Vigência

Vigente desde 2026-12-17.

## Resumo da entrega

A revisão da tela de Gravações (`/app`) pela *revisão do Muse* (16/12): **9 provas novas** (T001–T009) e
**9 itens do Muse** (T009b–T009h) transformados em medição datada, com a suíte da tela saindo de
**32 verdes / 6 vermelhos** para **38 verdes / 0 vermelhos**. **Nenhuma linha de produto foi tocada**
(`app/app.js`, `ground/api.py` intactos): os **6 achados** que sustentavam risco (A001–A005, A007) caíram por
medição e viraram **prova podre** — cada um cobrava do produto o que o produto, por regra, não devia (regra
velha congelada, data fixa no fixture, glob na raiz do HD, cronômetro numa câmera sem teto e "não perder" o
trecho contra a regra do dono de 036/039). O trabalho ficou em `tests/` (as provas) e no `audit/` da feature.
Aberto por decisão do dono: **A008** (o bloco que cruza a meia-noite perde 4 min) e **A009**
(`/api/hd/baixar` ignora o `Range`) — os dois com o número medido na mão.

## Impacto por artefato da extração

| Artefato | Seção | Tipo de impacto | Delta |
|---|---|---|---|
| `_reversa_sdd/gravacoes/` | a tela de gravações (fita, agulha, trecho, download) | `prova-reforcada` | As regras que já estavam na extração passaram a ter **prova medida**: a agulha vai onde se clica e o vídeo não a puxa; o trecho fecha no `até`; o play só monta com bytes; o download só sai com o arquivo em terra; trocar câmera/dia **fecha** o trecho (036/039) |
| `_reversa_sdd/hd/` | o HD do bordo e a pasta por câmera | `nota` | `pasta_dos_blocos()` grava em `blocos/<camera>/` — a prova que lia a raiz do HD era a errada (`rglob`) |

Sem alteração de comportamento do produto nesta rodada — **não há `legacy-impact.md`** (nada do legado mudou).

## Regras sob vigilância

- Não há `regression-watch.md` nesta rodada: **nenhuma linha do legado foi alterada**, então não há regra
  nova vigiada por código. O que entra em vigilância é a própria suíte: as 38 provas da tela de Gravações
  ficam sendo o portão (a prova `e2e-gravacoes-por-embarcacao.py`, com 108 checagens, é a principal).

## Fontes

- `_reversa_forward/066-a-revisao-da-tela-de-gravacoes/` — `requirements.md`, `clarify.md`, `roadmap.md`,
  `actions.md` (T001–T020), `audit/cross-check.md` e `audit/T001…T015*` (as leituras) + `audit/brutos/`
  (as saídas cruas: a prova inteira, os mapas da suíte, as capturas).
- Provas: `tests/e2e-gravacoes-por-embarcacao.py` (108 checagens) e `tests/e2e-tela-cheia-e-pausa.py`.
- Publicação: `origin/main` = `244ab3f` (sem bump/release — nada de produto mudou).
