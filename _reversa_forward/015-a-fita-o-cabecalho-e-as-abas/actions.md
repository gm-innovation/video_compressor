# 015 — actions (o que foi feito, quando)

| quando | o que | resultado |
|---|---|---|
| 02/12 ~12:2x | o dono devolve a 0.47.0 com o print | *"nao consigo selecionar o trecho… as abas nao funcionam… o player esta' diferente do print"* |
| 02/12 ~12:5x | sondas 020/021 na VPS como `cliente@lecsor.test` (browser real) | a fita usa a escala do dia; o arrasto não desenha nada; as abas não trocam com o player aberto; 6 divergências do cabeçalho |
| 02/12 ~13:0x | plano `.hermes/plans/2026-12-02-fita-abas-e-cabecalho-como-o-print.md` (comitado `d318a94`) | as medidas e o alvo (o print congelado da 013) |
| 02/12 ~13:1x | o dono cobra a execução | *"voce esta' me fazendo novamente perguntas que eu ja' respondi"* |
| 02/12 ~13:2x | prova de tela escrita (363 l.) e rodada na 0.47.0 | **14 falhas** (`scratch/015-vermelho.log`) |
| 02/12 ~13:3x | o diagnóstico da prova isola a causa da marcação que pula | `pointerdown` congelava a janela pelo **cursor** (789) com a régua em **785**; o `janelaDaFita()` só honrava o congelamento **durante** o gesto |
| 02/12 ~13:4x | o diagnóstico isola o `baixar o trecho` sem href | o bloco marcado não tinha pedido — e a prova pedia um nome de bloco que o servidor recusa |
| 02/12 ~14:0x | CODING: congelamento da janela, recorte da faixa, pedido do trecho marcado, abas fechando o trecho, "⏻ sair" à direita, campo de data, nota curta, legenda fora | prova **TUDO VERDE** (`scratch/015-verde2.log`) |
| 02/12 ~14:1x | a prova entra na regressão (90 → 91) e a regressão roda inteira | `scratch/regressao-015a.log` |
| 02/12 ~14:2x | bump 0.48.0, build, deploy na VPS, release, vault | (esta rodada) |
