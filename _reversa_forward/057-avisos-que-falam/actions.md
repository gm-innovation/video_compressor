# 057 — avisos que falam (e não piscam) — ações

- **A1** `ground/api.py` — `resumo_da_frota`: o `cameras[]` do nível 3 leva `estado` e `motivo` (do
  `estado_bordo`, que a árvore já carrega em `c["estado"]`).
- **A2** `ground/api.py` — `JANELA_ALERTA_S = 300.0` e `_sinais_com_janela(embarcacao_id, janela_s)`:
  funde os retratos da janela por sinal (`nome#índice`, para não colapsar os volumes do disco); só o
  retrato mais novo usa a idade real (os antigos entram com `idade=0`, senão inventariam `mudo_s`).
- **A3** `ground/api.py` — `_saude_resumida`: usa `_sinais_com_janela` e devolve o `estado` como o **pior**
  da janela (o cartão da embarcação, o KPI e o cartão de causa contam a mesma história).
- **A4** `ground/api.py` — `_sinal`: devolve `unidade` (o cartão escreve "CPU 79%").
- **A5** `admin/admin.js` — `tomDaCamera(c)`: a régua nova; `dashItemDaCamera` usa o tom e o selo do retorno.
- **A6** `admin/admin.js` — `SINAL_NOME` + `nomeDoSinal(a)`; `aplicarFrota` escreve
  `"N alerta · <sinais>"` (até 3).
- **A7** `fronts/dashboard.css` — `.dash-item.neutro` (câmera parada/desativada não é Crítico).
- **A8** `tests/test-avisos-que-falam-057.py` — a prova por HTTP (16 checagens).
- **A9** `scratch/prova-visual-057.py` — a prova visual (grade + cartão de causa) no Chrome real.
- **A10** Reversa 057 + deploy na VPS + runbook no vault.

## A prova (vermelho → verde)

- **VERMELHO no HEAD `62f2f9b`** (`git stash` de `ground/api.py admin/admin.js fronts/dashboard.css`):
  **14 falhas** nomeadas (a câmera sem `estado`, o alerta que não segura, a `unidade` ausente, o `estado`
  da embarcação fora da janela, a tela sem `tomDaCamera`/`SINAL_NOME`/`nomeDoSinal`, o CSS sem
  `.dash-item.neutro`).
- **VERDE com a mudança**: 16/16 na prova HTTP; `tests/test-monitoramento-por-nivel-056.py` e
  `tests/test-monitoramento-da-frota-055.py` seguem verdes (regressão); a prova visual mostra a grade
  (Parada/Desativada neutras; Erro/Sem entrada Críticas) e `1 alerta · CPU 80%`.
