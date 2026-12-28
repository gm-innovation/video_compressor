# Aceite da 0.88.0 na bancada (Muse, 28/12/2026 12:41) — o que passou e os dois P0 que reprovam

## Passou (medido na bancada, release do GitHub id 501035701 instalada)
- versao 0.88.0; `/api/bordo` em **972 ms** (era timeout de 90 s) — F4 fechada em campo.
- QuickSync: **1 sonda de 3** estourou e o **teto 6** seguiu vigente e declarado — F7 fechada em campo.
- gravadores `ready`; anuncio de pe; **cota total 50 GB**; **acervo abandonado: nenhum** (F1/F2 em campo).

## P0-1 — A INSTALACAO APAGOU AS GRAVACOES
- A pasta escolhida fica DENTRO da pasta do aplicativo (`resources/servidor/ground/hd`) e o instalador substituiu a
  pasta inteira: os ~19 GB de blocos de **26 a 28/12** sumiram, o acervo recomecou do zero as 12:41 e o painel
  mostra **"75,2 MB desde 28/12 12:41:46"**.
- Em cliente real isso e' perda de gravacao em TODA atualizacao.

## P0-2 — O TEXTO DO ENCODER ESTA NO LUGAR ERRADO
- No painel do bordo, *"encoder vigente: QuickSync (hardware) — teto de 6 envio(s) ao vivo ao mesmo tempo"* aparece
  **solto em verde entre os cards**, quebrando a grade (foto do dono em 28/12 12:48).

## Registro que fica (nao e' P0)
- O painel diz **"Maquina em atencao" com ponto verde e nada transmitindo**: se esta' em atencao, o motivo tem de
  estar nomeado na mesma linha; se nao ha' motivo, nao e' atencao.

## Ordem do dono (verbatim)
*"Ordem: correcao, provas vermelhas/verdes, commit sozinho, push sozinho, release nova pelo GitHub so' validada, e o
aceite refeito na bancada instalando por cima da 0.88.0 com blocos presentes. Nao mistura com a D15 nem com a
D-074-1."*
