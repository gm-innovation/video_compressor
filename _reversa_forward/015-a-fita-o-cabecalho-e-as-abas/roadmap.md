# 015 — roadmap (rodada 0.48.0)

Cinco fases, cada uma com a prioridade marcada. **P0 = o defeito que o dono nomeou; P1 = o resto do print
e a publicação.** O que fecha cada caixa é a medida da prova, não a leitura do código.

## Fase 1 — a fita marca o que o cliente arrasta · **P0**

| # | ação | fecha com |
|---|---|---|
| 1.1 | recortar a faixa "gravado" na janela (ela é desenhada com o minuto do **dia** dentro de uma escala de **janela**: 42 631 px em x = −41 407 no zoom de 20 m) | R-01: a faixa cabe na trilha em 24h/2h/1h/30m/20m/5m |
| 1.2 | congelar a janela do arrasto **pela fita desenhada** (`S.fitaIni`), não pelo cursor (que anda com o ponteiro sem redesenhar: congelava 789 com a régua em 785) | R-02: o arrasto marca o minuto debaixo do ponteiro (±4 min) |
| 1.3 | honrar o congelamento **enquanto ele existir** (antes só valia com `S.arrastando` ligado — acabado o gesto a janela se recalculava e a marcação pulava: arrasto x 574..899 → faixa x 791..1116); `pointercancel` com a regra do soltar; zoom/troca de dia devolvem o foco | R-03: a faixa marcada é desenhada em cima do arrasto |

## Fase 2 — o trecho marcado é o que se baixa · **P0**

| # | ação | fecha com |
|---|---|---|
| 2.1 | marcar na fita **pede** o trecho marcado (o pedido é o que faz existir arquivo em terra) | R-04: o "baixar o trecho" aponta para o pedido do trecho marcado |
| 2.2 | nunca mais o `<a download>` **sem href**: sem marcação, cai no que está tocando | R-04: o botão sempre tem destino |

## Fase 3 — as abas com o player aberto · **P0**

| # | ação | fecha com |
|---|---|---|
| 3.1 | tirar o `playerAberto` de cima das listas: cada aba manda na sua parte | R-05: com o trecho no ar, "hd" mostra a lista do HD |
| 3.2 | sair da "Linha do tempo" **fecha o trecho** (o trecho pertence à fita) e abrir um trecho da lista leva para a fita | R-05: "vivo" mostra a lista do ao vivo · "linha" mostra a fita |

## Fase 4 — o cabeçalho e a fita como o print · **P1**

| # | ação | fecha com |
|---|---|---|
| 4.1 | o "⏻ sair" e o "«" no grupo da direita do cabeçalho (o `#btn-sair` vivia dentro de `#controles`, fora de cena em Gravações) | R-06: visível no canto superior direito (x > 1000) |
| 4.2 | o campo de data mostra o dia em foco (abria em `dd/mm/aaaa`) | R-07: nunca vazio |
| 4.3 | a linha de legenda da fita sai; a nota vira a curta do print ("N minuto(s) gravado(s) neste dia · o HD do barco tem N bloco(s)") | R-08: sem "sem gravação" · nota sem "gravando agora"/"em N dia(s)" |

## Fase 5 — prova, regressão e publicação · **P1**

| # | ação | fecha com |
|---|---|---|
| 5.1 | a prova de tela nova é **vermelha antes da correção** (14 falhas na 0.47.0) e verde depois | `scratch/015-vermelho.log` · `scratch/015-verde2.log` |
| 5.2 | a prova entra na regressão (era 90 provas, vira 91) e a regressão inteira passa | `scratch/regressao-015a.log` |
| 5.3 | bump para 0.48.0, build do instalador, deploy na VPS, release no GitHub, nota no vault | asset + `/api/saude` + `release` |
