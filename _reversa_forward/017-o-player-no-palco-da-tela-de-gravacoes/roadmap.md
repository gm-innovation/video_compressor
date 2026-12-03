# 017 — Roadmap em 5 fases (rodada 0.50.0)

Prioridade DENTRO de cada fase (P0 = segura a rodada · P1 = fecha o pedido · P2 = acabamento).
Regra da rodada: **nada é declarado pronto sem medida** (prova vermelha antes, verde depois, regressão inteira).

## Fase 1 — A caixa do vídeo pega o que sobra do cartão (P0)

* **P0** O cartão do player (`#hd-trecho`, uma coluna flex) faz a caixa do vídeo ser `flex:1 1 auto;min-height:0`:
  a imagem sai de **220 px** (28,6% da janela) para **392 px** (51,0%) em 1366×768 — **medido**.
* **P0** Saem do cartão as duas linhas que o dono recortou em 03/12/2026: a **barra de reprodução** (⏸, −10 s, a
  barra de progresso, +10 s, os tempos, o volume) e a **linha da nota** ("trecho marcado na fita … · N MB —
  guardado no lado terra · o streaming só se mantém enquanto você está acompanhando"), agora ~110 px em
  1366×768 somadas.
* **P0** O **chapéu** fica **só com o título** ("Reprodução do trecho · dd/mm/aaaa hh:mm:ss").
* **P0** Os `<div>`s vazios (`estado`/`acoes`) não gastam o `gap` do cartão (`:empty{display:none}`): cada pixel
  que sobra da vertical vai para a caixa da imagem.
* **P0** Piso: a caixa **nunca abaixo de 320 px** em 1366×768 (R-03) — medido 404 px.

## Fase 2 — O que sai é o que está na imagem (P0) — decidido pelo dono em 03/12/2026

* **P0** **SAI do rodapé**: a barra de reprodução do player e a linha da nota do trecho marcado. Nada mais.
* **P0** **FICA**: a **fita inteira** (o campo, a **régua minuto a minuto**, o trecho marcado e o
  `#ldd-intervalo` com "assistir dali / baixar o trecho / limpar"), o **chapéu** com o título e a lista de
  controles que o dono mandou preservar. *(A régua da fita NÃO sai — o que o dono mandou sumir foi a linha do
  tempo do PLAYER, e a imagem dele recorta a barra de reprodução.)*
* **P0** A frase "guardado no lado terra … o streaming só se mantém enquanto você está acompanhando" sai da
  tela no estado do trecho pronto; o aviso só aparece quando o trecho **ainda não está no ar**
  (chegando/enviando) — que é quando ele é informação.

## Fase 2-b — Os mesmos botões voltam nas laterais pretas (o letterbox) (P0)

* **P0** Os comandos que saíram do rodapé **não somem**: viram **duas colunas nas faixas pretas** ao lado da
  imagem, cuja largura o `app.js` mede e publica em `--barra-lateral` (a cada resize, `loadedmetadata` e
  entrada de trecho). **Medido: 182 px de cada lado em 1366×768.**
  * **ESQUERDA:** `⏸` (play/pausa) · `−10 s` · `+10 s` · `🔊` (volume/mudo).
  * **DIREITA:** `⛶ tela cheia` · `⤓ baixar o trecho` · `← voltar para a lista`.
* **P0** **SEM DUPLICIDADE** (o dono: *"está colocando duas vezes os mesmos botões"*): cada comando aparece
  **uma única vez** na tela — **medido** (`{'❚❚':1,'−10 s':1,'+10 s':1,'🔊':1,'⛶ tela cheia':1,
  'baixar o trecho (1 min)':1,'← voltar para a lista':1}`).
* **P0** Os botões vivem **só no preto**: nenhum retângulo de botão intersecta o retângulo da imagem —
  **medido** (`getBoundingClientRect` botão × imagem).
* **P0** Recuo declarado: com a faixa < 120 px (janela estreita/vertical) a caixa ganha `.estreito` e os botões
  descem para uma faixa translúcida **sobre a base** da imagem (a regra do "card sobre a imagem", 25/11/2026).

## Fase 3 — O topo curto (160 → ≤120 px) (P0)

* **P0** Título e subtítulo na **mesma linha** (o `#sub-tela` continua no DOM com o texto que o `app.js`
  escreve; ele não é informação nova — C-02): o cabeçalho vai de **67 → 38 px**.
* **P0** **Filtro** e **abas** mais juntos (48 → 41 px e 45 → 36 px): o topo inteiro vai de **160 → 115 px** —
  **medido**.

## Fase 4 — A prova da medida (P0) — vermelho antes, verde depois

* **P0** `tests/e2e-o-player-no-palco-da-tela-de-gravacoes.py` (nova), medindo em **1366×768 e 1920×1080**:
  a imagem ≥ **50%** da altura da janela (≥ **55%** em 1920×1080); o preto em cada lado ≤ **25%** da largura da
  caixa; a caixa ≥ **320 px**; o **topo ≤ 120 px**; a tela **sem rolagem** e a fita inteira dentro da janela; a
  barra de reprodução e a nota **fora** do cartão; os **5 comandos uma vez cada** e nenhum cobrindo a imagem; o
  trecho marcado ainda funcionando (o baixar responde 200).
* **P0** **Vermelho primeiro** contra o código de hoje: **14 falhas** (imagem 28,6%/49,3%, a barra e a nota no
  cartão, o topo em 160 px, sem as colunas) — `scratch/017-vermelho.log`.
* **P0** **Verde depois**: imagem **52,6%** (1366×768) e **66,3%** (1920×1080), preto **16,8%/11,1%**, topo
  **115 px**, caixa 404/716 px — `scratch/017-verde1.log` (**TUDO VERDE**).
* **P0** A prova entra na regressão (`tools/regressao-0130.py`, 92 → **93 provas**) e a rodada fecha com a
  **regressão inteira verde**.

## Fase 5 — A prova na janela do dono (P1)

* **P1** Publicada a 0.50.0, **o dono abre a tela no navegador dele e confere** — é a única medida que fecha a
  rodada (as fases 1–4 provam a geometria na bancada).
* **P1** A rodada entrega também a imagem da tela NOVA (medida) para o dono comparar com o print de 02/12.

## O que NÃO muda (declarado)

* O **bordo** (congelado até a ida presencial), o **admin**, o serviço, a fila de pedidos do HD e a regra "o
  streaming só se mantém enquanto você está acompanhando".
* A **fita** e o gesto de marcar o trecho (R-05/C-01): "afinar a fita" não pode virar "esconder a fita" (R2).
