# Ações — 009: a tela de Gravações cabe na janela

Rodada 0.42.0 · as mudanças, arquivo por arquivo (o código do front roda no `app/` + `fronts/`; **nada**
em `ground/`).

## Código

- **`app/app.js:1717`** — `desenharTela()` grava `document.body.dataset.tela = S.tela;` (com o comentário
  de por que existe). É o único ponto de JS desta feature: o CSS precisa saber em que tela está, porque o
  `#palco` é compartilhado com a grade do "Visualizar".
- **`fronts/vms.css:292-297`** — a caixa do player: `.duplo-video{display:grid;grid-template-rows:
  minmax(0,1fr);...}` (a linha do grid limitada a `1fr`) e `.duplo-video .video-trecho{grid-area:1 / 1;
  width:100%;height:100%;max-height:none;object-fit:contain;...}`. **Sai** o `max-height:70vh` da 008.
- **`fronts/vms.css:363-400`** — o bloco novo **"A TELA DE GRAVAÇÕES CABE NA JANELA"** (com a medição do
  `probe0195` no cabeçalho do bloco):
  - `body[data-tela="gravacoes"] .principal{overflow:hidden}` e `flex:0 0 auto` no `.cabecalho`,
    `#hd-filtro` e `.rodape`;
  - `#hd-trecho:not(.oculto){flex:1 1 auto;min-height:150px;margin:10px 18px 0}` e os filhos
    (`.chapeu-trecho`, `.estado-trecho`, `.acoes-trecho`) `flex:0 0 auto`;
  - `#hd-trecho .duplo-video{flex:1 1 auto;min-height:0;height:auto}`;
  - `.duplo-video .video-trecho{max-height:none;height:100%;object-fit:contain}`;
  - `#hd-linha-do-dia{flex:0 0 auto;margin-bottom:0}`;
  - `#palco{flex:0 1 auto;min-height:0;max-height:30vh;overflow:auto}` (a tabela com rolagem própria);
  - `@media (max-height:760px)`: cabeçalho, fita e campo da fita mais apertados (notebook 768).

## Provas

- **`tests/e2e-gravacoes-cabe-na-tela.py`** (novo) — a prova da feature: com o player **tocando**, em
  **1366×768** e **1600×950**: o `<body>` carrega `data-tela=gravacoes`; a página **não rola**
  (`scrollHeight <= clientHeight + 1` e `scrollY` 0 após tentar rolar); a **fita inteira** dentro da
  janela; o **controle do `<video>`** dentro da janela; o **vídeo não estoura a caixa**
  (`.duplo-video`); o player **se ajusta** (o vídeo encolhe com a janela); o teto do vídeo **não é mais
  `vh`**; a fita **não foi espremida** (< 60 px seria o sinal); a tabela continua no lugar; o **zoom da
  fita responde** e a fita **continua inteira em 24 h**; e a jornada **não deixa erro de JS**.
- **`tests/e2e-agulha-de-segundo-e-fita-abaixo-do-player.py`** (ajustada) — a 008 deixa de cobrar o teto
  fixo de `70vh` (que **não existe mais**) e passa a cobrar o que a 009 exige: o vídeo **sem teto em
  `vh`**, o vídeo **enchendo a caixa** e com **altura útil** (≥ 35 vh em 1440×900), a **fita inteira na
  janela** e **a página sem rolagem**. Os 3 primeiros blocos da 008 (a ordem, o zoom de 20 m, a agulha
  de segundo a segundo) seguem intactos.

## Fechamento

- Regressão completa da suíte (`tools/regressao-0130.py`), `audit.md`, bump **0.42.0** (nota legível,
  `desktop/package.json`, `VERSION`), deploy terra na VPS, build do instalador, release no GitHub, runbook
  + bullet no vault e `sync` do Reversa — nos moldes das rodadas anteriores (commit e push em comandos
  **separados**: o gate julga o push antes do commit quando vão juntos).
