# Ações: a troca de câmera avisa (036)

> Feature: `036-a-troca-de-camera-avisa` · Data: `2026-12-09`
> Legenda: `[ ]` pendente · `[X]` concluída · `[//]` bloqueada por outra ação (a cadeia está na coluna "depende de")
> Prioridade: **P0** = o pedido · **P1** = o pedido explícito barato · **P2** = guarda da regressão

## Ações

| # | Ação | Prio | Depende de | Estado |
|---|------|------|------------|--------|
| T001 | Escrever a prova `tests/test-a-troca-de-camera-avisa.py` (grafia, trecho fechado, aviso, rede, JS) | P0 | — | `[X]` |
| T002 | Rodar a prova contra o código de **0.64.0** (`git stash push -- app/app.js app/index.html`) e guardar a saída VERMELHA | P0 | T001 | `[X]` |
| T003 | `app/app.js` — `mostrarTrabalhando()`/`esconderTrabalhando()` (o aviso no palco, `role="status"`, sai sozinho) | P0 | T002 | `[X]` |
| T004 | `app/app.js` — o `change` do `#hd-camera` **fecha o trecho** (`S.tocando = null`) e avisa | P0 | T003 | `[X]` |
| T005 | `app/app.js` — os controles de DIA (`campoDia`, `hd-dia-antes`, `hd-dia-depois`, `hd-hoje`) também avisam | P0 | T003 | `[X]` |
| T006 | `app/app.js` — o `.estado-trecho` ganha `role="status"` + `aria-live="polite"` | P2 | T003 | `[X]` |
| T007 | `fronts/vms.css` — `.hd-trabalhando` (o aviso) + `prefers-reduced-motion` | P0 | T003 | `[X]` |
| T008 | `app/index.html:94` — a grafia: `camâra` → `câmera`; varrer o repo pela palavra | P1 | — | `[X]` |
| T009 | Rodar a prova VERDE e conferir que nada de JavaScript estoura | P0 | T004,T005,T007,T008 | `[X]` |
| T010 | Pôr a prova na régua (`tools/regressao-0130.py`) | P2 | T009 | `[X]` |
| T011 | Deploy da tela na VPS (`app/` + `fronts/`) e `/app/` 200 | P0 | T009 | `[X]` |
| T012 | Auditar (matriz SPEC↔CODE↔TEST + o vermelho) e escrever o `audit.md` | P0 | T009 | `[X]` |

## Grafo

```
T001 → T002 → T003 → T004 → T009 → T010
                └──→ T005 ──┘   └──→ T011
                └──→ T006 ──┘   └──→ T012
                └──→ T007 ──┘
T008 ───────────────────────→ T009
```

Maior cadeia: **T001 → T002 → T003 → T004 → T009 → T010** (6).

## Notas de execução

CODING (09/12/2026): T001–T012 concluídas.
- T002: o vermelho é de COMPORTAMENTO (a tela real, Chromium + API local) — a prova acusa o trecho aberto
  depois da troca e a ausência do aviso, o que é o defeito medido com print pelo dono.
- T004: a causa é UM `S.tocando = null` que faltava (`app.js:3174` na 0.64.0) — a troca de aba já fazia isso.
- T007: o aviso usa os tokens que já existem (`--texto`, `--fraco`), sem cor nova.
- T008: a única ocorrência de `camâra` no repo era `app/index.html:94`.
- Fora de escopo (declarado no roadmap): o NOME CRU no seletor (`cam-device-pnp-…`) e a agulha da fita (D5/035).
