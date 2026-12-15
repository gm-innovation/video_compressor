# 064 — Ações (REVISADO — revisão do Muse, 15/12/2026)

**Resumo:** 15 ações · fases 1-5 · **nova ordem: T007 (terra) primeiro** · maior cadeia: **T001 → T002 → T004 → T006**.
**Dependência explícita:** **T001 (medição em 3 estados) e T002 (`_chamar_local`) precedem T004** (a reconciliação
usa a medição como gatilho e o `_chamar_local` como braço). Nada de código até o `CONTINUAR` do dono.

> **Estado do código:** T001/T002/T004/T007/T009 já existem no `main` LOCAL (versão ANTERIOR do requisito). A
> revisão **muda o requisito** — por isso as caixas desses itens voltam a `[ ]` até a **prova NOVA**.

## Fase 1 — Terra: o vigia e a janela (T007) — SÓ TERRA

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T007 | `_vigiar_uma_vez` (bloco `sem_resp`) isenta a sessão **dentro da janela máxima de recuperação**, com **prova de publicação** (`_fluxo_no_ar_neste_lado`, não o batimento); **fora da janela, encerra pela regra e registra o motivo** | `ground/api.py:3242-3250` (+ `:3143`) | 1 | P0 | [ ] |
| T007b | `_fluxo_no_ar_neste_lado` passa a 3 estados: o `except` deixa de devolver `False` ("não medi" ≠ "não está no ar") | `ground/api.py:3157` | 1 | P0 | [ ] |
| T008 | A prova: publicando → não encerra dentro da janela; publicando além dela → encerra com motivo; sem publicação → encerra pela regra (sem regressão da 062) | `tests/test-064…` | 1 | P0 | [ ] |

## Fase 2 — O bordo: medição em 3 estados + reconciliação com freio

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T001 | `_no_ar_medido` em 3 estados: **ausência só após N medições seguidas**; **orçamento total da medição** (1 medição por câmera por ciclo; teto ≪ 90 s). *Bloqueia T004* | `ground/agente_de_ordens.py:319` (+ `:378`/`:411`) | 2 | P0 | [ ] |
| T002 | `_chamar_local` mantém o retry; o orçamento entra no teto do T001. *Bloqueia T004* | `ground/agente_de_ordens.py:448` | 2 | P0 | [ ] |
| T003 | A prova da medição: a queda não gera mais `nao consegui medir o fluxo` e a câmera não cai por timeout | `tests/test-064…` | 2 | P0 | [ ] |
| T004 | Reconciliação com **freio**: espera progressiva entre reaberturas, **teto por janela**, **cooldown**, **log de cada reabertura com motivo**; reabre **só** se o desejo continua `ligar` **e** a sessão continua válida pelas regras. **Depende de T001/T002** | `ground/agente_de_ordens.py:467` (+ `:373-380`) | 2 | P0 | [ ] |
| T006 | A prova: derrubar o `ffmpeg` à mão → a path volta; e o freio **não** deixa reabrir em laço (teto respeitado) | `tests/test-064…` | 2 | P0 | [ ] |

## Fase 3 — Cada queda do `ffmpeg` deixa registro diagnosticável (T005)

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T005 | O `finally` do `_bombear` grava **quem** (fluxo), **quando** (carimbo) e **último erro** (cauda do log), e o registro **sobrevive** à morte do thread (BUG-20261215-S6IU) | `ground/ingestao.py:686` (+ `:575`, `:620`) | 3 | P0 | [ ] |
| T005b | A prova: matar o `ffmpeg` à mão e ler o registro (fluxo + hora + último erro) no banco/log | `tests/test-064…` | 3 | P0 | [ ] |

## Fase 4 — O dono enxerga a verdade e o Radar

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T009 | O painel do bordo mostra o estado **medido** (a path no `mediamtx`), não só o processo | `ground/api.py:8230` + `bordo/index.html` | 4 | P1 | [ ] |
| T010 | Refazer a medição da oscilação do Radar **depois** da Fase 1 instalada (a oscilação de 15/12 = 95 s ≈ os 90 s do vigia) | `ground/` + bordo | 4 | P1 | [ ] |
| T011 | Só abrir item próprio se o Radar voltar a cair com as fases acima no ar | Reversa | 4 | P2 | [ ] |

## Fase 5 — O fecho, com aceite NUMÉRICO

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T012 | Suítes 062 e 063 verdes **sem regressão** + a prova nova da 064 | `tests/` | 5 | P0 | [ ] |
| T013 | **Aceite numérico** (sessão com **Cam1 + Cam2 + Radar**) — ver o §Critério de pronto do `roadmap.md` | bordo | 5 | P0 | [ ] |
| T014 | A release (bump + nota + instalação no bordo) — só depois do teste do dono | `tools/publicar-releases.py` | 5 | P0 | [ ] |
| T015 | O teste do dono: Cam1, Cam2 e Radar de pé; quedas internas se recuperando sozinhas | bordo | 5 | P1 | [ ] |

## Critério de aceite numérico (T013) — o fecho exige NÚMERO

1. **Zero** encerramentos fora das regras legítimas (sem batimento / por tempo / sem resposta além da janela).
2. **Tempo máximo de recuperação** medido após derrubar o `ffmpeg` do vivo à mão (segundos, do tombo ao publish).
3. **Teto de reaberturas por câmera na janela** respeitado (o freio do T004).
4. **Todo encerramento registra no log qual regra disparou.**
