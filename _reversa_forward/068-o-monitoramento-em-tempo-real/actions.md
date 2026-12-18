# 068 — Actions (o monitoramento da frota em tempo real)

**Feature:** `_reversa_forward/068-o-monitoramento-em-tempo-real/`
**Números fechados (do `roadmap.md` §6):** cadência **10 s** · dwell **30 s** (3 leituras) · aceite de campo
**≤ 2 ciclos (≤ 20 s)** · clique com dado igual = **resposta imediata**.
**Gate (MEDIDO):** `allowLegacyEdits=false`; alvos desta rodada (`ground/agente_de_ordens.py`, `ground/api.py`,
`admin/admin.js`, `admin/index.html`) estão em `allowedPaths`.
**Regra de versão:** **sem bump/release** neste fecho — o pacote só depois do teste do dono.

## Fase 1 — Preparação

| # | Ação | Alvo | Depende | Prova | Done |
|---|---|---|---|---|---|
| T001 | Medir o estado vivo: idade real do retrato no terra e o intervalo do bordo (log do processo) + o custo do retrato no link | `audit/` | — | `audit/T001-T003-*.md` §1 (11 medidas `arquivo:linha`) | [x] MEDIDO 17/12 |
| T002 | Fechar os números (§6) antes do código | este arquivo | — | `audit/T001-T003-*.md` §2 (3 correções + 4 números novos) | [x] MEDIDO 17/12 |
| T003 | Escrever a prova vermelha que falha no `HEAD` | `test-068-monitoramento.py` | T002 | **3 failed, 6 passed** no `HEAD` (saída verbatim no audit) | [x] MEDIDO 17/12 |

## Fase 2 — Testes (a prova antes do código)

| # | Ação | Alvo | Depende | Prova | Done |
|---|---|---|---|---|---|
| T004 | Cadência: `intervalo_da_saude()` devolve 10 s por padrão e respeita a env | `test-068-monitoramento.py` | T003 | 9/9 verdes depois (3/9 no HEAD) | [x] MEDIDO 17/12 |
| T005 | **REDEFINIDO (T001)**: régua de silêncio (`mudo_s` 60/180) + janela de 300 s de pé | `test-068-*.py` | T003 | 9/9 verdes (3 vermelhos no HEAD) | [x] MEDIDO 17/12 |
| T006 | Clique: payload idêntico → "sem novidade desde HH:MM:SS"; payload novo → redesenho | tela real (CDP) | T003 | prova CDP: clique idêntico + corpo redesenhado | [x] MEDIDO 17/12 |
| T007 | Idade por embarcação (redefinida no T011): não congela com número repetido | tela real (CDP) | T003 | prova CDP: "há 5 s" no cartão | [x] MEDIDO 17/12 |

## Fase 3 — Núcleo

| # | Ação | Alvo | Depende | Prova | Done |
|---|---|---|---|---|---|
| T008 | Default do retrato 60 s → **10 s** (env continua mandando) | `ground/agente_de_ordens.py:986-1001` | T004 | T004 verde + CDP "cadencia 10.0 s" | [x] MEDIDO 17/12 |
| T009 | **CANCELADO (T001)**: anti-pisca já existe = janela de 300 s (`api.py:2342`). Entra `mudo_s` 180/600 → **60/180** (`api.py:2819-2825`) | `ground/api.py` | T005 | T005 verde | [x] MEDIDO 17/12 |
| T010 | Clique: redesenho forçado + selo "sem novidade desde HH:MM:SS" | `admin/admin.js:3058-3066`, `3220-3250` | T006 | prova CDP (12 checagens, 0 falhas) | [x] MEDIDO 17/12 |
| T011 | **REDEFINIDO (T001)**: a idade já existia (`admin.js:2926`, `:3817-3818`) — o que congelava era a assinatura sem `e.em` (`:3393`). Entra `_baldeDaIdade(e.em)` | `admin/admin.js` | T007 | T007 verde | [x] MEDIDO 17/12 |
| T012 | Relógios/textos: `A.timer` 15→**10 s** (`:103`), `A.timerSaude` 60→**10 s** (`:109`), "auto-refresh 5 s"→10 s (`:3244`), diagnóstico 180/600→60/180 (`:3324`) | `admin/admin.js` | T010 | revisão de tela + CDP (T015) | [x] MEDIDO 17/12 |

## Fase 4 — Integração

| # | Ação | Alvo | Depende | Prova | Done |
|---|---|---|---|---|---|
| T013 | Os três níveis (frota/empresa/embarcação) com idade e clique novos | `admin/admin.js` | T010,T011 | CDP (frota→empresa) + `test-monitoramento-por-nivel-056.py` rc=0 | [x] MEDIDO 17/12 |
| T014 | Suíte da ÁREA antes/depois, vermelho classificado | 9 testes da área | T008,T009,T013 | 5 verdes iguais + 4 e2e idênticos; suíte COMPLETA do repo: 13 falhas no `main` e as MESMAS 13 aqui (zero regressão) — `audit/cross-check.md` §3/§3.1 | [x] MEDIDO 17/12 |
| T015 | Navegador real (CDP) contra o `Handler` real: clique idêntico → selo; dado novo → redesenho | `audit/prova-monitoramento-real-cdp.py` | T013 | **12 checagens, 0 falhas**; retrato novo na tela em 4,9 s; captura em `audit/capturas/` | [x] MEDIDO 17/12 |

## Fase 5 — Polimento

| # | Ação | Alvo | Depende | Prova | Done |
|---|---|---|---|---|---|
| T016 | `cross-check.md` + evidência da rodada | `audit/cross-check.md` | T014,T015 | artefato escrito; o que NÃO foi provado está declarado (§5) | [x] MEDIDO 17/12 |
| T017 | Publicar (branch/PR) **sem release** | git | T016 | branch `068-o-monitoramento-em-tempo-real` no origin (`9a8a0f4`) + **PR #2** https://github.com/gm-innovation/video_compressor/pull/2 (2 commits, 17 arquivos, `mergeable: clean`) | [x] MEDIDO 17/12 |
| T018 | Prova de campo com o dono no bordo: painel × máquina ≤ 2 ciclos | máquina do dono | T014 | comparação lado a lado registrada | [ ] `[//]` |

## Resumo

| Métrica | Valor |
|---|---|
| Total de ações | 18 |
| Ações `[//]` (não compartilham arquivo alvo) | 9 |
| Correções do plano impostas pela medição (T001/T002) | 3 (T005, T009 cancelado, T011 redefinido) + 4 números novos |
| Maior cadeia de dependência | 6 (T003 → T004 → T005 → T009 → T014 → T018) |
| Fase com o P0 mais crítico | Fase 3 (T008 cadência, T009 dwell) e Fase 5 (T018 campo) |

## Notas de execução

- A ordem do Reversa é levada a sério: **nada de código antes de T001–T003** (medir, fechar número, prova
  vermelha).
- O `coding` só começa depois do **aprovado** do dono no plano (`plan.html`/`roadmap.md`).
- Toda caixa marcada leva `MEDIDO <data>` + o caminho da evidência em `audit/`.
- A suíte completa do repositório tem UM comando (`python tools/rodar-suites.py`, criado nesta rodada): o runner
  real é `tests/suite.py`, e sem esse atalho o gate do Hermes não tinha como registrar que a suíte inteira rodou.
