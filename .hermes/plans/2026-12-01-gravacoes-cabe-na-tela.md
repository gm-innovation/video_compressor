# Plano — a tela GRAVAÇÕES cabe na janela (com o player tocando)

**Rodada alvo:** 0.42.0 · **Reversa:** feature forward `009-gravacoes-cabe-na-tela` · **Data:** 01/12/2026
**Pedido do dono (VERBATIM):** *"não estou entendendo, esse negócio às vezes funciona, às vezes não, não mudou
o que eu pedi e você disse que fez... precisa ajustar ao tamanho da tela, com o player tocando, não tenho
acesso ao controle, nem consigo ver a linha do tempo, o scroll não funciona, mas o ideal é que nem precisasse
rolar a página"* (com 2 prints: a tela com a fita e o player aberto).

## 1. O defeito, MEDIDO (produção, Chrome real, `probe0195-layout.py`, 01/12/2026)

Com o **player aberto** tocando um bloco real (`bloco-20261201-024900.mp4`):

| janela | documento | transbordo | `#hd-trecho` (player) | vídeo | topo de `#hd-linha-do-dia` | visível? |
|---|---|---|---|---|---|---|
| **1600x950** | 1110 px | **+160 px** | 801 px | 665 px (**70vh**) | 938 px | "sim", com **12 px** |
| **1366x768** | 1011 px | **+243 px** | 674 px | 538 px | **811 px** | **NÃO** (a janela acaba em 768) |

- O player pega **70vh** do vídeo (665 px em 950) e a caixa dele ainda tem **136 px** de folga (cabeçalho
  + área morta): sozinho ele ocupa **801 px** de uma janela de 950.
- Com ele aberto, `#hd-linha-do-dia` **desce para 938 px** (1600x950) e **811 px** (notebook) — a fita inteira
  fica **fora** da janela no notebook, que é onde o dono usa. É o *"nem consigo ver a linha do tempo"*.
- `body { overflow: hidden }` e `html { overflow: visible }`: a rolagem mora no `html`. Na bancada a página
  **rola** (`maxScroll` 160/243 px) — e é justamente isso que o dono não quer: *"o ideal é que nem precisasse
  rolar a página"*.
- **Por que "às vezes funciona, às vezes não" (o que a medição sustenta):** o que muda entre as sessões é
  **o tamanho da janela** — em 1600x950 a fita ainda aparece (12 px); em 1366x768 ela não aparece de jeito
  nenhum. A agulha, por sua vez, só anda quando o `<video>` **toca**; e o `<video>` só toca quando o bloco
  **já tem bytes em terra** (o comportamento da 007). Não é intermitência de código: são dois estados reais
  (janela pequena / bloco ainda não chegou) — a `D-01` abaixo pede a confirmação do dono.

## 2. O que a tela tem de virar (o objetivo)

**A tela de Gravações inteira cabe na janela, sem rolar a página, com o player tocando:** o cabeçalho
(título + data) em cima, o **player no espaço que sobra**, a **linha do tempo sempre visível logo abaixo
dele** e a tabela de gravações com **rolagem própria** (nunca empurrando a fita para fora).

## 3. Fases

### FASE 1 — P0 — a Gravacões vira uma coluna de altura fixa (a janela)
- `fronts/vms.css`: a coluna da direita (`main`/`.coluna`) vira `display: flex; flex-direction: column;
  height: 100dvh; overflow: hidden` no ramo de Gravações; `body`/`html` sem rolagem (`overflow: hidden`).
- A ordem visual passa a ser: **cabeçalho → player → linha do tempo → tabela** (a fita **abaixo** do player,
  como o dono pediu na 008, e agora **sempre visível**).
- A tabela de gravações ganha `overflow-y: auto` próprio (área flexível).

### FASE 2 — P0 — o player ocupa só o que sobra (e o vídeo não estoura)
- `.duplo-video` / `.video-trecho`: sai o `max-height: 70vh` fixo; o vídeo passa a `max-height: 100%`
  com `object-fit: contain`, dentro de uma caixa `flex: 1 1 auto; min-height: 0`.
- A caixa do player perde a área morta de 136 px: o cabeçalho "Reprodução do trecho" fica **compacto** e o
  botão **fechar** continua à mão.
- Resultado medido esperado: em **1366x768** com o player aberto, `top(#hd-linha-do-dia) + altura ≤ 768`
  e `document.scrollHeight ≤ clientHeight`.

### FASE 3 — P1 — a fita e os controles alcançáveis em qualquer janela
- A fita (`#ldd-linha-do-dia`, ~114-143 px) mantém os 6 degraus e a régua; em janelas baixas ela encolhe
  (não some): `flex: 0 0 auto; max-height: 22vh; min-height: 84px`.
- Os botões da fita (`24h/2h/1h/30m/20m/5m`), o rótulo do cursor e o "fechar" do player nunca saem da tela.

### FASE 4 — P1 — a prova (nova, e a que trava a regressão)
- `tests/e2e-gravacoes-cabe-na-tela.py`: com o player ABERTO, em **1366x768** e **1600x950**:
  (a) `document.documentElement.scrollHeight <= clientHeight + 1` (a página **não** rola);
  (b) o topo de `#hd-linha-do-dia` **< `innerHeight`** e o fundo dela **≤ `innerHeight`** (a fita inteira
  dentro da janela);
  (c) a altura do `<video>` **cai** quando a janela encolhe (o player se ajusta ao tamanho da tela);
  (d) os botões de zoom e o "fechar" estão clicáveis (dentro da janela).
- As provas que hoje medem a fita (008/005/006/007) voltam a rodar para garantir que nada regrediu.

### FASE 5 — P2 — fechamento
- Regressão completa, `audit.md`, bump **0.42.0**, deploy na VPS, build, release, vault e push (a rotina da
  casa: commit e push em comandos separados).

## 4. Dúvidas (o dono decide)

- **D-01** O *"às vezes funciona, às vezes não"*: **pode ser** (a) a janela pequena (medido: em 1366x768 a
  fita fica 43 px abaixo da janela) ou (b) o bloco que ele clicou **ainda não chegou em terra** (aí o vídeo
  não toca e a agulha não anda, por desenho). **Preciso de um exemplo concreto** ("dia/hora + o que
  apareceu na tela") para fechar a causa — sem isso eu não afirmo qual é.
- **D-02** Em janelas muito baixas (notebook 768 com o player aberto), a **tabela** "Suas gravações" pode
  ficar fora da vista enquanto o player toca. Preferência: **a tabela some enquanto o player estiver aberto**
  (volta ao fechar) ou ela fica com uma faixa pequena com rolagem própria?
- **D-03** O player deve ter um botão de **tela cheia** (o vídeo é 16:9 e a janela é mais alta)? Hoje não tem.

## 5. Fora de escopo

- Mudar o **conteúdo** do vídeo, o codec, o bordo, a captura (nada em `ground/`; a feature é **tela**).
- O "arquivo único no bordo" (lacuna **L-03**) e as miniaturas na fita.

## 6. Prova de que o defeito é o medido (a vermelha de hoje)

`probe0195-layout.py`, em produção, **antes** de qualquer mudança: com o player aberto, `top` da fita =
**938 px** (janela 950) e **811 px** (janela 768) com `doc.scrollHeight` 1110/1011 — a medida que a FASE 4
passa a travar em teste.
