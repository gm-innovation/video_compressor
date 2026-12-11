# 059 — O dashboard do bordo diz o que grava, o que transmite, o total gravado e a internet do mês

**Feature:** `059-o-dashboard-do-bordo`
**Dono (verbatim, 11/12/2026):** *"na gravação preciso saber quanto no total já está gravado, não só no
dia, preciso saber o que está gravando e o que está sendo transmitido, quanto está consumindo de internet
no mês"*.
**Estado:** requirements (antes da primeira linha de código — ordem do Reversa).
**Antecessor:** 058 (o radar do gravador lê o relé) · **próximo:** to-do → coding → audit.

## O que o dono pediu, em três perguntas de tela

| # | A pergunta | O que a tela de hoje responde | O que falta |
|---|---|---|---|
| 1 | Quanto **já está gravado no TOTAL** (não só hoje)? | só "288 blocos" e a hora do último — o `resumo()` já traz `bytes`, `blocos`, `primeiro`, `ultimo` por câmera | dizer o **tamanho do acervo e desde quando**, por câmera e somado |
| 2 | **O que está gravando e o que está sendo transmitido**? | um estado só (`"transmitindo e gravando"`) na lista de processos e uma tabela de câmeras sem a coluna de gravação | **duas colunas separadas**, câmera por câmera (o desejo `ligada` nunca vale por medida) |
| 3 | Quanto de **internet no mês**? | nada: só a taxa de agora e o **acumulado desde a instalação** | **medir dia a dia** e somar o mês |

## Fontes (medidas, não inventadas)

- **Gravado no total:** `gravacao_continua.resumo(nome)` → `blocos`, `bytes`, `primeiro`, `ultimo`,
  `cota_bytes`, `cota_usada_pct` (chega na página em `d.gravacoes`, `ground/api.py:_gravacoes_do_bordo`).
- **Gravando / transmitindo:** `resumo().gravando` por câmera (medida do laço) e `d.processos` (estado por
  fluxo: `transmitindo`, `gravando`, `transmitindo e gravando`, `parado`).
- **Internet no mês:** **não existe hoje.** `ground/saude_do_bordo.py:_rede()` entrega
  `rede.total.enviado_mb`/`recebido_mb` = contadores **acumulados desde a instalação** (psutil lê do
  driver) + a taxa da janela. Medir o mês exige um **livro-diário** novo (`ground/consumo_de_rede.py`).

## Critérios de aceite

1. A página `/bordo` mostra, na primeira dobra, **quatro** números: gravado no total · gravando agora ·
   transmitindo agora · internet no mês.
2. A tabela de câmeras tem **colunas separadas** de "gravando" e "transmitindo", com bitrate/fps e o
   **gravado no total** de cada câmera (blocos + desde quando).
3. O consumo de internet no mês tem **um número, a média por dia e a série dia a dia** — e o que ainda
   não foi medido aparece como **"não medido"**, nunca como zero com cara de saúde.
4. O livro-diário sobrevive a **reset de contador** (reinício da máquina/driver) sem número negativo, e
   falhar nele **nunca** derruba a captura.
5. A parede de cartões vira **um detalhe dobrado** (o operador lê a primeira dobra).

## Fora de escopo

- Não muda o que o lado terra já recebe (o retrato continua o mesmo; o consumo vai na página do bordo).
- Não mexe em cota, anel ou disco (a 042/0.28.0 já os provou).
