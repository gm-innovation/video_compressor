# 009 — a tela de GRAVAÇÕES cabe na janela (com o player tocando)

- **Feature:** 009
- **Capacidade:** Gravações → layout (o player, a linha do tempo e a tabela na MESMA janela)
- **Rodada alvo:** 0.42.0
- **Origem:** dono, 01/12/2026 — *"não estou entendendo, esse negócio às vezes funciona, às vezes não, não
  mudou o que eu pedi e você disse que fez… precisa ajustar ao tamanho da tela, com o player tocando, não
  tenho acesso ao controle, nem consigo ver a linha do tempo, o scroll não funciona, mas o ideal é que nem
  precisasse rolar a página"* (com 2 prints: a tela com a fita e o player aberto). **Aprovado** depois de
  ver a imagem de como a tela ficaria (`mockup-1366x768.png` / `mockup-1600x950.png`).

## Contexto medido (não deduzido)

Sonda em **produção** (`probe0195-layout.py`, Chrome real, sessão de cliente, VPS `187.127.60.250:8085`),
na tela Gravações **com o player aberto e o trecho tocando**:

| janela | documento | transbordo | `#hd-trecho` (player) | vídeo | topo de `#hd-linha-do-dia` | a fita aparece? |
|---|---|---|---|---|---|---|
| 1600×950 | 1110 px | **+160 px** | 801 px | 665 px (**70vh**) | 938 px | 12 px (quase nada) |
| 1366×768 | 1011 px | **+243 px** | 674 px | 538 px | **811 px** | **não** (a janela acaba em 768) |

- A causa **não era a ordem** (a fita já vinha abaixo do player, desde a 008): era **ninguém ceder
  altura**. O player tinha teto fixo de `70vh` (665 px de vídeo + 136 px de caixa), a fita vinha depois no
  fluxo e a tabela no fim → o documento passava da janela e o `html` rolava.
- `body{overflow:hidden}` e `html` visível: a rolagem mora no `html` e **de fato rolava** (160/243 px).
- **O "às vezes funciona, às vezes não"**: o que muda entre as sessões é o **tamanho da janela** —
  em 1366×768 a fita caía 43 px abaixo da janela (invisível); em 1600×950 apareciam 12 px. Não é
  intermitência de código. (A agulha só anda quando o `<video>` toca, e ele só toca quando o bloco já
  tem bytes em terra — comportamento da 007, por desenho.)

## Requisitos funcionais

- **RF-01** Com o player aberto, a **página não rola**: `scrollHeight <= clientHeight + 1` e `scrollY`
  fica 0 depois de tentar rolar, em 1366×768 e em 1600×950.
- **RF-02** A **linha do tempo fica inteira dentro da janela** com o player tocando (`topo >= 0` e
  `fundo <= innerHeight`) — não basta "existir no DOM".
- **RF-03** O **controle do `<video>`** (desenhado no rodapé do elemento) fica dentro da janela.
- **RF-04** O **player se ajusta ao tamanho da tela**: a altura do `<video>` acompanha a caixa (encolhe
  quando a janela encolhe) e o teto **não é mais um valor de `vh`**.
- **RF-05** O `<video>` **não estoura a caixa** (`.duplo-video`): a imagem é ajustada por
  `object-fit:contain` (guarda a proporção, não corta).
- **RF-06** A **tabela "Suas gravações"** fica com **rolagem própria** (`overflow:auto`), com teto de
  `30vh` — ela não empurra a fita para fora.
- **RF-07** A fita continua **viva** (o zoom responde) e continua inteira na janela **também em 24 h**.
- **RF-08** A 008 continua valendo (a fita **abaixo** do player, o zoom padrão de **20 m**, a agulha de
  segundo a segundo) e as provas da 005/006/007 seguem verdes.

## Decisões (D)

- **D-01** *O "às vezes funciona, às vezes não"*: a medição sustenta **tamanho de janela** (medido) e/ou
  **bloco ainda não chegado em terra** (desenho da 007). Sem um exemplo concreto do dono (dia/hora +
  o que apareceu na tela) **não se afirma** qual dos dois — fica registrado como pergunta aberta.
- **D-02** Com o player aberto, a tabela **fica** como faixa pequena com rolagem própria (é o que a
  imagem aprovada mostra). *Se o dono preferir que ela suma enquanto o player tocar, é 1 linha.*
- **D-03** Botão de **tela cheia** no player: **fora** desta rodada (não apareceu na imagem aprovada).

## Fora de escopo

- O **conteúdo** do vídeo, o codec, o bordo, a captura — nada em `ground/`; esta feature é **tela**.
- O "arquivo único no bordo" (lacuna **L-03**) e as miniaturas na fita.

## Prova

- `tests/e2e-gravacoes-cabe-na-tela.py` — mede a **não-rolagem**, a fita inteira na janela, o controle do
  vídeo dentro da janela, o vídeo dentro da caixa, o player ajustando-se a **duas** janelas (1366×768 e
  1600×950) e o zoom da fita vivo depois de tudo.
- **Vermelha (antes da correção):** `probe0195-layout.py` em produção — fita em **938 px** (janela 950) e
  **811 px** (janela 768), documento **1110/1011 px**.
