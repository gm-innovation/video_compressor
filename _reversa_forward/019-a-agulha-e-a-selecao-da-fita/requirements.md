# Requisitos — a agulha e a seleção da fita (feature 019 / rodada 0.52.0)

**Dono (03/12/2026, verbatim, com o print da fita da 0.51.0):**

> *"a seleção de localização da agulha não está precisa, eu clico em uma posição e a agulha fica ao lado, não
> onde eu cliquei, da mesma forma que a seleção do recorte do vídeo, tentei várias vezes, o tamanho da tela
> fica variando quando tento fazer a seleção, o que atrapalha"*

Três queixas no mesmo gesto (a fita da tela de Gravações): (a) a agulha não cai onde ele clica; (b) a seleção
do recorte do vídeo (o arrasto) tem o mesmo defeito; (c) a tela muda de tamanho durante a seleção.

---

## Onde dói (medido no código publicado da 0.51.0)

`app/app.js`:

- **`minutoDoEvento(ev)` (l. 1415)** devolve o minuto **fracionário** debaixo do ponteiro — correto.
- **O CLIQUE (l. 1481)** faz `S.cursor = Math.round(a.base);` → **arredonda ao MINUTO INTEIRO.**
- **O ARRASTO (l. 1452-1453)** faz `S.selecao = { de: Math.round(a.min), ate: Math.round(a.max) }` e
  `S.cursor = Math.round(m);` → **as duas bordas do recorte caem no minuto inteiro.**
- **A AGULHA DO VÍDEO (l. 1798, `agulhaDoVideo`)** faz `S.cursor = minuto;` — **fracionário, com segundos** — e
  desenha `left: p%` sem arredondar. É por isso que a leitura da agulha mostra `11:47:07` (o print do dono).
- **O balão já sabe mostrar o segundo** (`hhmmss(min)`, l. 1042, aceita fração).

Ou seja: **o mesmo `S.cursor` é fracionário quando o vídeo anda e inteiro quando o cliente clica.** Com o zoom
padrão de 20 min num campo de 1084 px, **1 minuto = 54,2 px** — o arredondamento joga a agulha **até ~27 px ao
lado** do dedo (no zoom de 5 min, até 108 px). O próprio dono já pediu o segundo em 01/12/2026 (*"a agulha se
mova por segundos, não por minutos"*, comentário l. 18-21) — o clique é que ficou no minuto.

## A causa raiz (MEDIDA — sondas 022/023/024, não é suposição)

**CR-1 — a agulha arredonda ao minuto (a "agulha fica ao lado").**
Sonda 023, zoom de 5 min, campo de 1084 px (216 px por minuto): clique no meio (x=791, minuto 730,5) →
`S.cursor` = **731** → a agulha desenhou em **x=899**. **108 px ao lado do dedo.**

**CR-2 — o recorte arredonda as bordas ao minuto.**
Mesmas linhas 1452/1453/1468: `de`/`ate` são inteiros. A faixa marcada não começa nem termina onde o dedo
passou; com a janela de 20 min, cada borda erra até ~27 px.

**CR-3 — a fita se desloca 475 px quando o trecho abre (o "tamanho da tela fica variando").**
Sonda 024, zoom de 20 min, `#ldd-trilha`: **top 154 → 629 (+475 px)** logo depois de um clique na fita; a
largura (1084) e a altura (54) **não** mudam — é o **player/trecho que abre ACIMA e empurra a fita para
baixo**. Consequência medida na sonda 023: o arrasto seguinte (feito no y de antes) caiu em
`alvo: "estado-trecho"`, `naTrilha: false` → **não marcou nada** (`S.selecao: null`). É exatamente o que o
dono descreve: *"tentei várias vezes… o que atrapalha"*.

---

## Requisitos

- **R1 (P0)** Clicar na fita leva a agulha ao **ponto clicado, no segundo** — `S.cursor` fracionário (sem
  `Math.round`), desenhado no mesmo `%`. Critério de aceite: **|x da agulha − x do clique| ≤ 4 px** em 1366×768
  e em 1920×1080, com o zoom de 20 min (padrão) e com o de 1 min.
- **R2 (P0)** Arrastar para marcar o recorte faz a faixa `#ldd-selecao` **começar e terminar onde o dedo
  passou**, no segundo (`de`/`ate` fracionários). Critério: as bordas da faixa a ≤ 4 px de x1 e x2.
- **R3 (P0)** A fita **não muda de posição** quando o trecho abre/fecha: o gesto de seleção nunca cai fora da
  trilha. Critério: o `top` da `#ldd-trilha` é o **mesmo** antes e depois de um clique que abre o trecho
  (delta = 0 px) e o arrasto seguinte marca a seleção.
- **R4 (P0)** O balão da agulha mostra `hh:mm:ss` do ponto escolhido (o `hhmmss` já aceita a fração).
- **R5 (P0)** Nada do que já está provado regride: a agulha continua **acompanhando o vídeo** (feature 007), a
  fita não fecha o player (016), o "ninguém acompanhando"/banda do HD (018) seguem valendo, e a **regressão
  94/94** fecha verde.
- **R6 (P1)** Nenhuma chamada nova ao bordo por causa da precisão: o clique continua apenas levando o cursor e
  pedindo o bloco apontado (a regra do DVR), como hoje.

## O que NÃO muda

- O app de captura **continua congelado**; só o lado terra (app + `ground/api.py` se preciso) muda.
- A janela congelada no `pointerdown` (`S.janelaIni`, prova 015) continua — ela é o que segura a fita firme
  durante o arrasto.
- O `Math.round` **continua** onde ele é a medida certa: o índice do **bloco** (`S.blocosDoDia`), o rótulo da
  régua, o `alvo`/limites do pedido ao bordo. Ele sai **só** do cursor e das bordas da seleção.

## GAP declarado

- Se o **bordo** interrompe um envio em curso (Fase 4 da 018) segue GAP da ida presencial — não é tocado aqui.
