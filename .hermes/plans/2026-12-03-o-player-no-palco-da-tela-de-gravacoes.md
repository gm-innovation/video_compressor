# PLANO — o player no palco da tela de Gravações (0.50.0)

> **Status: aguardando o "aprovado" do dono.** Nada é codado antes do "aprovado".
> Feature Reversa: `_reversa_forward/017-o-player-no-palco-da-tela-de-gravacoes/` (`requirements` ✅ · `clarify` ✅
> · **`plan` = este arquivo**) → falta `to-do` → `coding` → `audit` → `sync`.
> Sonda que mediu: `scratch/sonda-017-layout.py` · Rodada alvo: **0.50.0**.

## 1. O pedido (verbatim, com o print da 0.49.0)

> *"pra mim não mudou nada na tela de gravações, a tela está com pouco espaço para a imagem, parece que ela é o
> que menos importa na tela, quando é o contrário"*

## 2. O que foi MEDIDO (trecho no ar; sonda na tela real, 1366×768 e 1920×1080)

| | 1366×768 | 1920×1080 | o mockup aprovado (1600×950) |
|---|---|---|---|
| topo (cabeçalho + filtro + abas) | 160 px | 160 px | ~130 px |
| cartão do player | 378 px (49,2%) | 690 px (63,9%) | ~620 px (65%) |
| **caixa do vídeo** | **220 px (28,6%)** | 532 px (49,3%) | **564 px (59%)** |
| fita | **168 px (21,9%)** | 168 px (15,6%) | ~90 px |
| **imagem entregue** | **391×220 = 8,2% da área** | 946×532 = 24,3% | ~1000×564 = 37% |
| preto em cada lado da caixa | **346 px (52% da caixa)** | 346 px | ~300 px |

**A causa é uma só:** num vídeo 16:9 dentro de uma caixa larga, a imagem é limitada pela **ALTURA da caixa**.
A caixa tem 220 px porque **a fita (168) e o topo (160) e as linhas que não são imagem (158) consomem 486 dos
768 px**. Não há como a imagem crescer sem essas três cederem.

## 3. As cinco fases (P0 = sem isso a rodada não fecha)

### Fase 1 — A CAIXA DO VÍDEO PEGA O QUE SOBRA DO CARTÃO (P0)
- O cartão do player (`#hd-trecho`) passa a ser uma **coluna flex** cuja caixa do vídeo é `flex:1 1 auto;
  min-height:0` — hoje ela é limitada a 220 px em 1366×768.
- **Saem do cartão as duas linhas que o dono marcou na imagem de 03/12/2026:** a **barra de reprodução**
  (⏸, −10 s, a barra de progresso, +10 s, os tempos `00:00:12 / 00:00:59`, o volume) e a **nota** ("trecho
  marcado na fita … · N MB — guardado no lado terra · o streaming só se mantém enquanto você está
  acompanhando") — juntas, ~60 px em 1366×768.
- Fica no cartão o **chapéu**, **só com o título** ("Reprodução do trecho · dd/mm/aaaa hh:mm:ss", 32 px): os
  botões **saem dele** e passam a viver só nas colunas laterais (o dono, 03/12/2026: *"está colocando duas
  vezes os mesmos botões"* — **cada comando aparece UMA única vez na tela**).
- Piso: a caixa **nunca abaixo de 320 px** em 1366×768 (R-03).
- **Prova (P0):** a caixa do vídeo ≥ 50% da janela em 1366×768 (hoje 28,6%).

### Fase 2 — O QUE SAI É O QUE ESTÁ NA IMAGEM (P0) — decidido pelo dono em 03/12/2026
- **Palavras do dono:** *"na verdade, tem uma fita e uma linha do tempo, essa do player que passa de 1 em 1
  minuto pode sumir pra dar mais espaço, senão você ainda vai acabar removendo os outros elementos de controle
  que precisam estar na tela"* … *"pra não restar dúvida, o que sai é essa parte que está na imagem"* (a imagem
  recorta a **barra de reprodução do player + a linha da nota**).
- **SAI do rodapé** (o que a imagem de 03/12/2026 recorta, e só isso): a **barra de reprodução** (⏸, −10 s, a
  barra de progresso, +10 s, os tempos, o volume) e a **linha da nota do trecho marcado**. ~60 px em 1366×768.

### Fase 2-b — OS MESMOS BOTÕES VOLTAM NAS LATERAIS PRETAS (o letterbox) (P0) — dono, 03/12/2026
- **Palavras do dono:** *"como acaba sobrando bastante espaço nas laterais, podemos utilizar esse espaço para
  botões de comando como +10s e -10s, dentre outros"*.
- Os comandos que saíram do rodapé **não somem**: viram **duas colunas de botões nas faixas pretas ao lado da
  imagem** (é exatamente o preto que hoje sobra — 346 px de cada lado em 1366×768, ~245 px depois da fase 1).
  - **Coluna da ESQUERDA:** `⏸` (play/pausa) · `−10 s` · `+10 s` · `🔊` (volume/mudo).
  - **Coluna da DIREITA:** `⛶ tela cheia` · `⤓ baixar o trecho` · `← voltar para a lista`.
- **SEM DUPLICIDADE (o dono, 03/12/2026: *"está colocando duas vezes os mesmos botões"*):** o chapéu fica **só
  com o título**; cada botão existe **uma única vez na tela** (nas colunas laterais). A prova mede isso: nenhum
  rótulo de comando aparece duas vezes.
- Os botões vivem **só no preto**: a imagem **não é coberta** e o vídeo **não é empurrado**.
- **Recuo declarado (fallback):** se a faixa preta ficar estreita (janela estreita ou vertical, faixa < ~120 px
  de cada lado), os botões voltam para uma **faixa translúcida SOBRE a base da imagem** (a regra do "card sobre
  a imagem", de 25/11/2026) — nunca por cima da parte útil.
- **FICA na tela** (a lista que o dono mandou preservar): o **título do trecho**, **"baixar o trecho"**,
  **"tela cheia"**, **"← voltar para a lista"**, **⏸ / −10 s / +10 s / volume**, a **fita da marcação**
  (`#hd-linha-do-dia` com o campo, a régua e o `#ldd-intervalo` com "assistir dali / baixar o trecho / limpar")
  e a **régua minuto a minuto**.
- **Prova (P0):** a barra de reprodução e a linha da nota **não existem mais no rodapé**; os botões existem,
  estão **dentro das faixas pretas** (nenhuma sobreposição sobre a imagem — medido pelo `getBoundingClientRect`
  do botão vs. o da imagem), e todos os controles da lista "FICA" continuam visíveis e clicáveis.

### Fase 3 — O TOPO CURTO (160 → ~110 px) (P0)
- Título e subtítulo numa linha (o subtítulo vira `title`; ele não é informação nova — C-02).
- O **filtro** (data + câmera + hoje) e as **abas** dividem a mesma faixa: hoje são duas faixas de 48 e 45 px.
- **Prova (P0):** o topo ≤ 120 px em 1366×768 (hoje 160).

### Fase 4 — A PROVA DA MEDIDA (P0) — antes de codar
- `tests/e2e-o-player-no-palco-da-tela-de-gravacoes.py` (nova), medindo em **1366×768 e 1920×1080**:
  - a imagem entregue ≥ **50%** da altura da janela (1366×768) e ≥ **55%** (1920×1080);
  - o preto em cada lado da caixa ≤ **25%** da largura da caixa;
  - a caixa ≥ **320 px** de altura; a tela **sem rolagem** e a fita inteira dentro da janela;
  - o trecho marcado continua funcionando (assistir dali / baixar o trecho não mentem).
- **Vermelho primeiro** contra o código de hoje (a imagem em 8,2%/28,6% → a prova falha), verde depois.
- A prova entra no `tools/regressao-0130.py` e a rodada fecha com a **regressão inteira verde**.

### Fase 5 — A PROVA NA SUA JANELA (P1)
- Publicada a 0.50.0, **o dono abre a tela no navegador dele e confere** — é a única medida que fecha a rodada
  (as fases 1–4 provam a geometria na bancada).

## 4. O que NÃO muda
- O bordo (**congelado** até a ida presencial), o admin, o serviço, a fila de pedidos do HD e a regra "o
  streaming só se mantém enquanto você está acompanhando".

## 5. Riscos
- **R1** — as provas da 012/013/015/016 medem a geometria da fita e do player: mexer nas alturas mexe nelas (a
  regressão inteira é a rede; a fase 4 só entra depois da rede verde).
- **R2** — "afinar a fita" pode virar "esconder a fita": **não pode** (R-05/C-01).
- **R3** — 16:9 numa janela larga **sempre** deixa preto nas laterais; o alvo é ≤ 25% de cada lado, não zero.

## 6. Ordem do Reversa
`requirements` ✅ → `clarify` ✅ → `plan` (**este**, aguardando "aprovado") → `to-do` → **só então** `coding` →
`audit` (depois de medir) → `sync`. Estado em `.reversa/active-requirements.json`.
