# F11 — a versão no cabeçalho das DUAS telas (075, Reversa primeiro)

## O que o dono pediu (30/12/2026 09:12–09:14)
DOIS testes de aceite (dois pareamentos): (1) bancada = PC de bordo, terra na VPS; (2) notebook Engenharia01
= bordo, terra local no Servidor 2. Nenhuma troca de chave sem declaração aprovada. Defeito nomeado: a tela do
bordo não mostra versão nenhuma → não se sabe se roda 0.95.0 ou 0.100.0 depois de instalar por cima; o terra
mostra v0.100.0 e o bordo tem de mostrar igual, sempre.

## Medido antes de tocar (arquivo:linha)
- `ground/front_do_terra.py:410-414` — `<header class="topo">` do terra, com `#versao`; `:439`
  `S('versao').textContent = 'v' + sa.versao`.
- `bordo/index.html:211` — `div#dash-topo`; `:958-1000` `pintarDashboardDoBordo()` monta o topo SEM versão;
  `:659` a versão só sai no cartão de diagnóstico (`app.versao_app`, que é o do REGISTRO, não o do processo).
- `ground/saude_do_bordo.py:42-60` — `_versao_app()` = `LECSOR_VERSAO_APP` (Electron `app.getVersion()`) →
  VERSION/versao.txt → `desktop/package.json`. É a versão do app EM EXECUÇÃO.

## Mudança (cirúrgica)
`bordo/index.html`, dentro de `pintarDashboardDoBordo()`: bloco no topo do cabeçalho com
`<b>LECSOR · BORDO</b>` + `#versao_bordo` = `'v' + s.versao_app` (ou "versão não informada").

## Prova
`tests/test-094-o-cabecalho-do-bordo-estampa-a-versao.py` — vermelho no commit anterior, verde depois:
(A) o cabeçalho do bordo ganha `#versao_bordo` anexado ao `#dash-topo`, com o número vindo de
`saude.versao_app`; (B) `saude_do_bordo.retrato()['versao_app']` mede o app em execução; (C) paridade com o
terra. Suíte `test-093` e a suíte afetada seguem verdes; nenhuma outra tela muda.

## Critério de pronto (§3.8)
Sinal contínuo do bordo no terra do cliente por ≥ 5 min, último sinal fresco, entrega aceita sem recusa nova,
**foto das duas telas com a versão no cabeçalho** e caminho de entrega declarado. Laboratório não é veredito.
