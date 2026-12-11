# 055 — o monitoramento (frota) — audit

## Escala

- 🟢 **CONFIRMED** — o menu: `data-tela="frota"` vem ANTES de `data-tela="empresas"` e nasce `class="item on"`
  (medido no HTML servido: `frota=9245 < empresas=9345`); `A.tela: 'frota'` na tela inicial.
- 🟢 **CONFIRMED** — a CAUSA de cada alerta vem do servidor: cpu 93 → `equipamento`; bordo que parou de
  reportar → `mudo_s` → `internet` (a prova mede os dois).
- 🟢 **CONFIRMED** — a auto-correção é MEDIDA da telemetria: 5 eventos de reinício no seed → `caiu: 5`,
  `corrigidas: 5`, `hoje: 5`, `pct: 100`. Sem telemetria, `medido: False` (a tela escreve "não medido").
- 🟢 **CONFIRMED** — a tela NÃO remonta: depois de um ciclo do auto-refresh de 5 s, o MESMO nó `.dash-topo`
  (e o mesmo `<h2>`) continua no DOM, o `#tela` mantém os mesmos 8 blocos e o `scrollY` fica em 0.
- 🟢 **CONFIRMED** — o colapsar (216 px → 0) e a tela cheia (menu e cabeçalho em `display:none`; `Escape`
  devolve o cabeçalho).

## O que NÃO foi feito

- **Alerta externo** (e-mail/WhatsApp) — o dono pediu "por enquanto alerta na tela" (D2). Fica como melhoria
  NOMEADA.
- **Push (SSE/WebSocket)** para o tempo real: hoje o tempo real é o auto-refresh de 5 s. O dono não pediu
  push; o "tempo real" dele é "eu preciso saber antes do cliente", atendido pelo ciclo curto + a causa.
- **Bump de versão** (`VERSION` segue 0.66.0): o dono testa antes (regra dura).

## Medidas

- Ordem do menu: `frota=9245` · `empresas=9345` (posição no HTML servido).
- Auto-correção (seed de 4 reinícios + 1 quadro preto): `caiu=5 · corrigidas=5 · hoje=5 · pct=100`.
- Colapsar o menu: largura do `.lateral` `216 → 0` px.
- Tela cheia: `.lateral` e `.cabecalho` em `display:none`; `Escape` → `.cabecalho` de volta a `flex`.
- Estabilidade do topo: `mesmaTopo=true`, `mesmaH2=true`, `filhos=8`, `scroll=0` depois de 7 s.

## Prova

- HTTP: `tests/test-monitoramento-da-frota-055.py` — **28/28 verdes** (vermelho com `git stash`: 23 falhas).
- Visual: `scratch/prova-visual-055.py` — navegador real (Chrome headless via Playwright), 0 erro de console.
- Regressão: `tests/test-dashboard-frota.py` 100%; a falha do `ao-vivo-do-admin` é pré-existente no HEAD.
