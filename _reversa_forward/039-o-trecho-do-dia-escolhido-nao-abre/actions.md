# 039 — actions

- [X] **T001** — a sonda na VPS: os blocos de 08/12 (367) e o pedido `bloco-20261208-203900.mp4` (`enviado`, 3,7 MB).
- [X] **T002** — `app/app.js`: `fecharOTrechoDoDia()` no `change` do dia, no `<`/`>`, no **hoje** (P0).
- [X] **T003** — `app/app.js`: o `soltar()` da fita chama `tocarTrecho(...)` sem a guarda do `trechoTemBytes` (P0).
- [X] **T004** — `tests/test-o-trecho-do-dia-escolhido-nao-abre.py` (A/B/C/D/E).
- [X] **T005** — a prova é VERMELHA no código de ontem (5 falhas: o dia não fecha e o clique não troca) e verde com a 039.
- [X] **T006** — a prova entra na regressão (`tools/regressao-0130.py`).
- [X] **T007** — deploy da tela na VPS (`app/app.js`) e `/app/` 200.
- [X] **T008** — (sync) a nota do vault (`20-runbooks/2026-12-09-o-trecho-do-dia-escolhido-nao-abre-039.md` + bullet do `index.md`).

Legenda: `[//]` = bloqueado · `[X]` = feito · `[ ]` = a fazer.
Nota: **sem bump/release** — a regra do dono é não empacotar antes do teste dele.
