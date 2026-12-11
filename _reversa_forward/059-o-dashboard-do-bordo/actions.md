# 059 — ações (o que cada arquivo passou a fazer)

**Feature:** `059-o-dashboard-do-bordo`

## Ato 1 — `ground/consumo_de_rede.py` (NOVO)

O livro-diário do consumo. `registrar(retrato, agora=None)` lê os contadores acumulados de rede do
retrato (`rede.total.enviado_mb`/`recebido_mb`) + o `uptime_s`, calcula o **delta** desde a rodada
anterior e soma no dia; guarda o acumulado desde a instalação (`acumulado.desde`). Contador que **anda
para trás** (reset do driver) ou uptime menor que o registrado = **reinício declarado**: o dia começa do
valor novo (nunca número negativo). `resumo(mes=None, dias=31)` devolve mês, subido/recebido, média por
dia, a série de dias, hoje e o acumulado. Falha de gravação devolve `{"ok": False, "motivo"}` e **não**
derruba quem chamou. O arquivo é `saude/consumo-da-rede.json` (`LECSOR_CONSUMO_DA_REDE` troca — testes).

## Ato 2 — `ground/agente_de_ordens.py`

`enviar_saude()`: a MESMA rodada que guarda o ponto do histórico passa a chamar
`consumo_de_rede.registrar(retrato)`, em `try/except` (o aviso fica no log; o envio nunca é afetado).

## Ato 3 — `ground/api.py`

O retrato que a página do bordo lê (`/api/bordo`) ganha **`internet`** = `consumo_de_rede.resumo()`.

## Ato 4 — `bordo/index.html`

- A barra de cima vira **uma linha** (sai o parágrafo "Esta máquina é autônoma…").
- A primeira dobra passa a ser **quatro números**: gravado no total · gravando agora · transmitindo agora
  · internet no mês.
- Nasce a **tabela de câmeras** com "gravando" e "transmitindo" **separados** + bitrate, fps e o **gravado
  no total** (blocos · desde) por câmera.
- Nasce o cartão **"Internet desta máquina no mês"** (número, média por dia, hoje, acumulado, série dia a
  dia) e o cartão **"Acervo desta máquina"**.
- A grade de cartões é **dobrada** num `<details>` ("Ver o detalhe desta máquina") — licença, envio,
  agente, varredura, câmeras de IP, saúde fina e desempenho continuam existindo, dentro do detalhe.

## Ato 5 — testes

- `tests/test-consumo-de-rede-no-mes.py` — o livro-diário.
- `tests/test-dashboard-do-bordo-o-que-grava-e-o-que-transmite.py` — as marcas e as colunas na página
  (27 checagens; prova vermelha de 24 falhas com `git stash push -- bordo/index.html`).
- `tests/e2e-tamanho-fixo-dashboards-e-telemetria.py` — a especificação do primeiro plano foi atualizada
  para o pedido do dono (os quatro números antigos → os quatro novos); as 3 falhas do admin continuam
  idênticas ao HEAD (pré-existentes).

## Ato 6 — a prova da PÁGINA REAL (`scratch/prova-bordo/`)

- `servidor.py` serve o `bordo/index.html` de verdade com um `/api/bordo` de exemplo (formas reais) e um
  modo vazio (`BORDO_FIXTURE=vazio`); `render.py` abre no Chrome (`channel="chrome"`) e mede o `#painel`,
  a `#rail`, o `#internet` e o `#acervo`, sem erro de página. PNG: `bordo-059.png`.
