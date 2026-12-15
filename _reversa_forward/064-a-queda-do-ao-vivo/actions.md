# 064 — Ações (REVISADO — revisão do Muse, 15/12/2026)

**Resumo:** 15 ações · fases 1-5 · **nova ordem: T007 (terra) primeiro** · maior cadeia: **T001 → T002 → T004 → T006**.
**Números fechados pelo dono (15/12/2026):** 3 medições seguidas (1/ciclo) · janela do vigia 180 s · freio 5/15/30/60 s · teto 5 reaberturas por câmera em 10 min · recuperação ≤ 30 s · teste de 30 min.
**Dependência explícita:** **T001 (medição em 3 estados) e T002 (`_chamar_local`) precedem T004** (a reconciliação
usa a medição como gatilho e o `_chamar_local` como braço). Nada de código até o `CONTINUAR` do dono.

> **PROVAS (15/12/2026):** `tests/test-064-…py` **18/18 verde** (14 checagens antigas atualizadas ao contrato novo + 2b/8/8b/9/9b); `test-062` **7/7**, `test-063` **20/20**, `test-065` **7/7**, `test-o-bordo-conta-o-no-ar-medido` e `test-fila-de-ordens-e-reaper` verdes; `py_compile` OK em `api.py`, `agente_de_ordens.py` e `ingestao.py`. **Falta o T013/T014/T015** (dependem do bordo instalado e do dono).
>
> **Estado do código (histórico):** T001/T002/T004/T007/T009 já existem no `main` LOCAL (versão ANTERIOR do requisito). A
> revisão **muda o requisito** — por isso as caixas desses itens voltam a `[ ]` até a **prova NOVA**.

## Fase 1 — Terra: o vigia e a janela (T007) — SÓ TERRA

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T007 | `_vigiar_uma_vez` (bloco `sem_resp`) isenta a sessão **dentro de 180 s** (alinhado a `SEGUNDOS_SEM_BORDO = 180`, `api.py:685`), com **prova de publicação** (`_fluxo_no_ar_neste_lado`, não o batimento); **fora da janela, encerra pela regra e registra o motivo** | `ground/api.py:3242-3250` (+ `:3143`) | 1 | P0 | [X] |
| T007b | `_fluxo_no_ar_neste_lado` passa a 3 estados: o `except` deixa de devolver `False` ("não medi" ≠ "não está no ar") | `ground/api.py:3157` | 1 | P0 | [X] |
| T008 | A prova: publicando → não encerra dentro da janela; publicando além dela → encerra com motivo; sem publicação → encerra pela regra (sem regressão da 062) | `tests/test-064…` | 1 | P0 | [X] |

## Fase 2 — O bordo: medição em 3 estados + reconciliação com freio

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T001 | `_no_ar_medido` em 3 estados: **ausência só após 3 medições seguidas (1 por ciclo)**; **orçamento total da medição** (1 medição por câmera por ciclo, dentro das 3 medições). *Bloqueia T004* | `ground/agente_de_ordens.py:319` (+ `:378`/`:411`) | 2 | P0 | [X] |
| T002 | `_chamar_local` mantém o retry; o orçamento entra no teto do T001. *Bloqueia T004* | `ground/agente_de_ordens.py:448` | 2 | P0 | [X] |
| T003 | A prova da medição: a queda não gera mais `nao consegui medir o fluxo` e a câmera não cai por timeout | `tests/test-064…` | 2 | P0 | [X] |
| T004 | Reconciliação com **freio**: espera **5 → 15 → 30 → 60 s**, **teto de 5 reaberturas por câmera em 10 min**, depois **cooldown + log de cada reabertura com motivo**; reabre **só** se o desejo continua `ligar` **e** a sessão continua válida pelas regras. **Depende de T001/T002** | `ground/agente_de_ordens.py:467` (+ `:373-380`) | 2 | P0 | [X] |
| T006 | A prova: derrubar o `ffmpeg` à mão → a path volta; e o freio **não** deixa reabrir em laço (teto respeitado) | `tests/test-064…` | 2 | P0 | [X] |

## Fase 3 — Cada queda do `ffmpeg` deixa registro diagnosticável (T005)

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T005 | O `finally` do `_bombear` grava **quem** (fluxo), **quando** (carimbo) e **último erro** (cauda do log), e o registro **sobrevive** à morte do thread (BUG-20261215-S6IU) | `ground/ingestao.py:686` (+ `:575`, `:620`) | 3 | P0 | [X] |
| T005b | A prova: matar o `ffmpeg` à mão e ler o registro (fluxo + hora + último erro) no banco/log | `tests/test-064…` | 3 | P0 | [X] |

## Fase 4 — O dono enxerga a verdade e o Radar

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T009 | O painel do bordo mostra o estado **medido** (a path no `mediamtx`), não só o processo | `ground/api.py:8230` + `bordo/index.html` | 4 | P1 | [X] |
| T010 | Refazer a medição da oscilação do Radar **depois** da Fase 1 instalada (a oscilação de 15/12 = 95 s ≈ os 90 s do vigia) | `ground/` + bordo | 4 | P1 | [ ] |
| T011 | Só abrir item próprio se o Radar voltar a cair com as fases acima no ar | Reversa | 4 | P2 | [ ] |

## Fase 5 — O fecho, com aceite NUMÉRICO

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T012 | Suítes 062 e 063 verdes **sem regressão** + a prova nova da 064 | `tests/` | 5 | P0 | [X] |
| T013 | **Aceite numérico** — **30 min** com **Cam1 + Cam2 + Radar**; ver o §Critério de pronto do `roadmap.md` | bordo | 5 | P0 | [ ] |
| T014 | A release (bump + nota + instalação no bordo) — só depois do teste do dono | `tools/publicar-releases.py` | 5 | P0 | [ ] |
| T015 | O teste do dono: Cam1, Cam2 e Radar de pé; quedas internas se recuperando sozinhas | bordo | 5 | P1 | [ ] |

## Critério de aceite numérico (T013) — o fecho exige NÚMERO

1. **Sessão de 30 min** com **Cam1, Cam2 e Radar**, e **zero** encerramentos fora das regras legítimas
   (sem batimento / por tempo / sem resposta além dos **180 s** da janela).
2. **Recuperação ≤ 30 s**: derrubado o `ffmpeg` do vivo à mão, a path volta em **até 30 s**.
3. **Teto do freio**: **≤ 5 reaberturas por câmera em 10 min** (espera 5/15/30/60 s).
4. **Todo encerramento registra no log qual regra disparou.**
