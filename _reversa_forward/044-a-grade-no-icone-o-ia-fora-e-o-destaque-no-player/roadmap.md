# 044 — roadmap (as fases e o que cada uma fecha)

Pipeline do Reversa: **requirements → clarify → plan → to-do → coding → audit → sync**.
O plano aprovado é `.hermes/plans/2026-12-09-grade-em-icone-e-limpeza-do-cabecalho.md`.

## Fase 1 — a grade num ícone só (P0)

- **T1.1** `app/index.html`: saem os 4 botões (`#btn-auto` + 3 `[data-layout]`) e entra **um** `#btn-grade`
  (ícone de grade desenhado em CSS + o rótulo do modo atual, `#btn-grade-modo`).
- **T1.2** `app/app.js`: `MODOS_DA_GRADE` (Automático/2×2/3×3/4×4), `modoDaGrade()`, `pintarBotaoDaGrade()` e
  o handler que avança `(modo+1) % 4`, mantendo o comportamento de cada modo.
- **T1.3** O observador (tipo 4) passa a **esconder o `#btn-grade`** (antes escondia os 4 botões e renomeava
  o "Automático").
- **T1.4** `fronts/vms.css`: a regra do ícone (`.icone-grade`, 4 quadradinhos em `currentColor`) e
  `#btn-grade{cursor:pointer}`.

## Fase 2 — fora o "IA · Análises" (P0)

- **T2.1** `app/index.html`: sai o `#btn-ia`.
- **T2.2** `app/app.js`: saem o handler do `#btn-ia`, a chamada de `atualizarSeloIA()` no ciclo e a própria
  `atualizarSeloIA()` (que **só** pintava o rótulo do botão). O `desenharCaixas` + a busca de `/api/analises`
  ficam, **dormentes** (`S.ia` nasce `false`).

## Fase 3 — Destacar e Tela cheia só no player (P0)

- **T3.1** `app/index.html`: saem o `#btn-destaque` e o `#btn-cheia` da barra.
- **T3.2** `app/app.js`: saem os handlers dos dois. O `abrirDestaque`/`alternarTelaCheia` **ficam** — o `⤢` do
  quadro, o duplo clique na janela e a barra do destaque continuam usando os dois.

## Fase 4 — a prova (P0)

- **T4.1** `tests/e2e-grade-no-icone-e-cabecalho-limpo.py` (nova): A/B/C/D — a barra limpa, o ciclo do botão
  com o rótulo **e** o `data-cols` acompanhando, o `⤢` abrindo o destaque de 1 câmera e nenhum `pageerror`.
- **T4.2** Adaptar as 4 provas da porta antiga: `tests/test-grade-do-cliente-nao-corta-o-topo.py` (clica o
  `#btn-grade` e confere o rótulo), `tests/e2e-tela-cheia-e-pausa.py` (o destaque abre pelo `⤢`),
  `tests/e2e-fronts.py` (a pílula de IA **ausente** + o estado na mão) e `tests/e2e-marcas.py` (idem).

## Fase 5 — fechar (P0)

- **T5.1** `scratch/reg044/roda.sh` + regressão (os testes que tocam a tela do cliente).
- **T5.2** Commit + push (`git commit` e `git push` em chamadas separadas — o gate Jev).
- **T5.3** Deploy na VPS (`app/index.html`, `app/app.js`, `fronts/vms.css`) com backup `*.antes-044` e hash.
- **T5.4** Nota no vault + `index.md`.
