# 017 — O PLAYER NO PALCO DA TELA DE GRAVAÇÕES

> Rodada alvo: **0.50.0** · aberta em 03/12/2026 · dono: Alexandre (LECSOR)
> Estágio: `requirements` ✅ → `clarify` ✅ → **`plan` (aguardando "aprovado")** → `to-do` → `coding` → `audit` → `sync`
> Nada é codado antes do "aprovado" (regra do dono, 02/12/2026).

## 1. O pedido (verbatim)

> 03/12/2026, com o print da tela de Gravações da 0.49.0 (o player tocando um trecho do radar):
>
> *"pra mim não mudou nada na tela de gravações, a tela está com pouco espaço para a imagem, parece que ela é o
> que menos importa na tela, quando é o contrário"*

O que o dono quer dito de outra forma: na tela de Gravações **a imagem é o elemento principal** e ela está
espremida. Tudo o mais (cabeçalho, filtro, abas, fita) tem de ceder espaço para ela.

## 2. A MEDIDA (sonda `scratch/sonda-017-layout.py` — API local + Chromium, trecho tocando)

Semeado o radar com 241 blocos em volta do horário atual; o trecho mandado pelo bordo; medido com o
`.duplo-video` no ar:

| faixa | 1366×768 | 1920×1080 |
|---|---|---|
| cabeçalho (título + subtítulo) | 67 px | 67 px |
| filtro (data + câmera + hoje) | 48 px | 48 px |
| abas | 45 px | 45 px |
| **cartão do player (o que sobra)** | **378 px (49,2%)** | **690 px (63,9%)** |
| — `.chapeu-trecho` (título + ações) | 32 px | 32 px |
| — **`.duplo-video` (a CAIXA do vídeo)** | **220 px (28,6%)** | **532 px (49,3%)** |
| — `.barra-trecho` (play/progresso) | 44 px | 44 px |
| — `.estado-trecho` (a nota) | 16 px | 16 px |
| fita (`.linha-do-dia`) | 168 px (21,9%) | 168 px (15,6%) |
| **IMAGEM de fato entregue** | **391×220 px = 8,2% da ÁREA** | 946×532 px = 24,3% |
| preto dentro da caixa (cada lado) | **346 px (52% da largura da caixa)** | 346 px |

Leitura: em 1366×768 a imagem do radar ocupa **8,2% da tela** e **mais da metade da caixa do vídeo é preta**.
A imagem é limitada pela ALTURA da caixa (`object-fit:contain` num vídeo 16:9 dentro de uma caixa larga): só há
um jeito de aumentar a imagem — **aumentar a altura da caixa**.

A meta já aprovada pelo dono é o mockup da 012/013 (*"tem que ser esse front!"*): no
`mockup-hd-player-1600x950.png` a área do vídeo ocupa **564 de 950 px = 59% da tela**. Hoje o app entrega 28,6%
em 1366×768 — o dono está vendo a mesma tela com **metade do palco** que o mockup prometeu.

## 3. Onde o espaço está indo (as três torneiras, medidas)

1. **A fita come 168 px (21,9%)**: rótulo do dia + zoom + contagem + régua + campo (34) + barra do trecho
   marcado (45) + a dica "arraste na fita…". O mockup reserva ~90 px para ela.
2. **O topo come 160 px**: título e subtítulo em duas linhas (67) + a faixa do filtro (48) + as abas (45).
3. **O cartão perde 158 px** em linhas que não são imagem: o chapéu (32) + a barra (44) + a nota (16) + os
   vãos/recuos (~66).

## 4. Requisitos (o que a rodada tem de entregar)

- **R-01** — com o trecho no ar, **a imagem do vídeo ocupa ≥ 50% da altura da janela** em 1366×768 e
  ≥ 55% em 1920×1080 (hoje: 28,6% e 49,3%).
- **R-02** — o preto dentro da caixa, **em cada lado, ≤ 25% da largura da caixa** (hoje: 52%).
- **R-03** — a caixa do vídeo **nunca abaixo de 320 px de altura** em janela de 1366×768 (piso da imagem).
- **R-04** — a tela **não rola** e a fita inteira continua dentro da janela (a regra de 01/12/2026 e o que a
  prova da 016 mede).
- **R-05** — a **fita continua aberta** (o dono marca o trecho à mão): a fase da fita não pode virar um botão
  que esconde a linha do tempo.
- **R-06** — nada muda no bordo, no admin, no serviço, na fila de pedidos do HD nem na regra do streaming.
- **R-07** — nenhum erro de JS; a regressão inteira verde.

## 5. Perguntas de esclarecimento (respondidas pelo dono na própria mensagem / nas decisões vigentes)

- **C-01 — a fita pode encolher?** Sim: ela continua aberta e funcional, só mais fina (o dono nunca pediu fita
  alta; o mockup é fino).
- **C-02 — o subtítulo do topo pode sair?** O pedido é "a imagem é o que importa"; o subtítulo vira uma linha
  ou `title` (não é informação nova).
- **C-03 — a caixa pode ficar mais estreita que a tela (para a imagem crescer)?** Não muda a imagem (o limite é
  a altura) e o mockup é de largura inteira → **não**.
- **C-04 — o que NÃO se pode perder na tela?** O nome do trecho, "baixar o trecho", "tela cheia", "← voltar
  para a lista", a barra de reprodução, o trecho marcado e a fita.

## 6. Escopo (o que fica fora, declarado)

- Miniaturas na fita (B-03), re-encode de blocos antigos, listas das outras abas (elas já estão feitas), o
  admin, o bordo (**congelado** até a ida presencial).
