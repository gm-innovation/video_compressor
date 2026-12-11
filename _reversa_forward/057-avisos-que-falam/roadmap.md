# 057 — avisos que falam (e não piscam) — roadmap

Pipeline: `requirements → clarify → plan → to-do → coding → audit → sync`. (Sem `[DÚVIDA]` — o pedido do
dono e os prints fecharam o escopo.)

## Fases

- **Fase 1 (P0) — a grade de câmeras usa o ESTADO do bordo.** `resumo_da_frota` leva `estado`/`motivo` no
  `cameras[]`; `tomDaCamera` na tela aplica a régua (no_ar ⇒ Operacional; desativada/parado ⇒ neutro;
  erro/sem_entrada ⇒ Crítico; sem retorno ⇒ Atenção).
- **Fase 2 (P0) — o cartão de causa diz QUAL.** `SINAL_NOME`/`nomeDoSinal` + `aplicarFrota` (até 3 sinais);
  `_sinal` passa a devolver `unidade`.
- **Fase 3 (P0) — o alerta não pisca.** `_sinais_com_janela` + `JANELA_ALERTA_S=300`; `_saude_resumida`
  devolve o `estado` como o pior da janela.
- **Fase 4 (P0) — a prova.** `tests/test-avisos-que-falam-057.py` (vermelho→verde) + `prova-visual-057.py`
  + regressão 055/056.

## Decisões (com recomendação)

- **D1 — Janela do alerta:** **5 min** (`JANELA_ALERTA_S = 300`) — recomendado; menos pisca sem esconder
  nada. Muda-se a constante se o dono preferir outro tempo.

## Estado

Implementado e provado em 11/12/2026 (16/16 na prova HTTP; 14 vermelhas no HEAD `62f2f9b`). Deploy na VPS +
runbook no vault.
