# 038 — ações (to-do)

- [X] **T001** — `blocoAnteriorDe(arquivo)` em `app/app.js` (o espelho do `proximoBlocoDe`; `null` sem bloco anterior).
- [X] **T002** — `pulo(-10)` com alvo < 0 abre o bloco ANTERIOR via `irParaBloco(antes, d + alvo)`.
- [X] **T003** — `irParaBloco` (dentro do `montarPlayer`) reusa o `tocarTrecho` + a busca no `loadedmetadata`.
- [X] **T004** — a prova `tests/test-o-dez-segundos-atravessa-o-bloco.py` (A: atravessa; B: o `+10 s` não regride; C: o primeiro bloco para na borda; D: sem erro de JS).
- [X] **T005** — a prova é VERMELHA no código de 0.66.0 (sem a 038) e verde com ela.
- [X] **T006** — a prova entra na regressão (`tools/regressao-0130.py`).
- [X] **T007** — deploy da tela na VPS (`app/app.js`) e `/app/` 200.
- [X] **T008** — (sync) a nota do vault (`20-runbooks/2026-12-09-o-dez-segundos-atravessa-o-bloco-038.md` + bullet do `index.md`).

Legenda: `[//]` = bloqueado · `[X]` = feito · `[ ]` = a fazer.
Nota: **sem bump/release** — a regra do dono é não empacotar antes do teste dele.
