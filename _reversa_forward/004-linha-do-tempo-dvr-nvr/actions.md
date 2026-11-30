# 004 — actions (o que foi feito, e onde)

Feito em `app/app.js`, `app/index.html`, `fronts/vms.css` + provas. Nada do bordo mudou.

| # | Ação | Onde | Estado |
|---|------|------|--------|
| A-01 | `minutosDoISO()` e `hhmm()` — o minuto do relógio do barco a partir do `inicio` do bloco (e o "24:00" do fim do dia) | `app/app.js` | FEITA |
| A-02 | `faixasDoDia()` — **a costura**: os blocos vizinhos viram UMA faixa; tolerância de 1,5 bloco (`FAIXA_TOLERANCIA_SEGUNDOS = 90`) | `app/app.js` | FEITA |
| A-03 | `janelaDaFita()` — o zoom (24h/2h/1h/30m) com a janela congelada durante o arraste | `app/app.js` | FEITA |
| A-04 | `blocoDoCursor()` / `blocoDaSelecao()` — que bloco o cursor/seleção apontam | `app/app.js` | FEITA |
| A-05 | `desenharLinhaDoDia()` — a régua, as faixas, o "agora", a seleção, o cursor e o zoom | `app/app.js` | FEITA |
| A-06 | `desenharIntervalo()` — "Trecho marcado: X → Y (N min)", assistir / baixar / limpar + o estado do intervalo em voo | `app/app.js` | FEITA |
| A-07 | `ligarTrilha()` + `minutoDoEvento()` — clique leva o cursor e assiste dali; **arrastar marca o trecho** | `app/app.js` | FEITA |
| A-08 | O estado da tela: `S.janela/cursor/selecao/arrastando/janelaIni/blocosDoDia/intervalo` | `app/app.js` | FEITA |
| A-09 | A GRADE DE BOTOES SAIU: `#ldd-horas`/`#ldd-minutos` (e `S.horaEscolhida`) fora | `app/app.js`, `app/index.html`, `fronts/vms.css` | FEITA |
| A-10 | O bloco novo da fita: `#ldd-trilha` (régua + campo + fita + seleção + agora + cursor) e `#ldd-zoom` | `app/index.html` | FEITA |
| A-11 | O CSS da fita (`.ldd-trilha/.ldd-regua/.ldd-campo/.ldd-faixa/.ldd-selecao/.ldd-cursor/.ldd-agora`) | `fronts/vms.css` | FEITA |
| A-12 | `tests/test-fita-continua.py` — recorta as funções REAIS de `app/app.js` e roda no Node (**8/8**) | `tests/` | FEITA |
| A-13 | `tests/e2e-dvr-linha-do-tempo.py` reescrito para a fita (**17/17**) | `tests/` | FEITA |
| A-14 | `tests/e2e-observador-do-radar.py` — a fita mostra os DOIS trechos (um de cada empresa) | `tests/` | FEITA |
| A-15 | `tests/e2e-pagina-unica-de-gravacoes.py` §2 (a fita) e §9 (arrastar e baixar) | `tests/` | FEITA |
| A-16 | `tools/regressao-0130.py` — bloco RODADA 0.37.0 + conserto do comentário da 0.33.0 | `tools/` | FEITA |
| A-17 | bump 0.37.0 + deploy + build + release + vault | — | EM CURSO |
