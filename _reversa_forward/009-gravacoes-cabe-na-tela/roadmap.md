# Roadmap — 009: a tela de Gravações cabe na janela

Rodada 0.42.0 · feature Reversa 009 · dono aprovou em 01/12/2026 depois de ver a imagem da tela
(`.hermes/plans/2026-12-01-gravacoes-cabe-na-tela.md` + `mockup-1366x768.png` / `mockup-1600x950.png`).

## Fases

- **F1 (P0) — a coluna da tela não rola.** O `<body>` ganha `data-tela` (escrito no `desenharTela()`,
  espelho de `S.tela`) e o CSS `body[data-tela="gravacoes"]` marca `overflow:hidden` na `.principal` e
  `flex:0 0 auto` no cabeçalho, no filtro e no rodapé. Só a tela de Gravações muda — a grade do
  "Visualizar" usa o mesmo `#palco`.
- **F2 (P0) — o player cede a altura.** `#hd-trecho:not(.oculto){flex:1 1 auto;min-height:150px}`, a
  `.duplo-video{flex:1 1 auto;min-height:0}` e o `<video>` esticado na caixa (`height:100%` +
  `object-fit:contain`) — **sai o teto fixo de `70vh`**. A LINHA do grid vira `minmax(0,1fr)`: sem isso a
  linha é `auto` e cresce até a altura intrínseca do vídeo (medido: 813 px de vídeo numa caixa de 417).
- **F3 (P1) — a fita sempre inteira + a tabela com rolagem própria.**
  `#hd-linha-do-dia{flex:0 0 auto}` (não encolhe, não some) e `#palco{flex:0 1 auto;min-height:0;
  max-height:30vh;overflow:auto}`. Em janela baixa (`@media (max-height:760px)`) o cabeçalho e a fita
  apertam as folgas para devolver altura ao player.
- **F4 (P1) — a prova.** `tests/e2e-gravacoes-cabe-na-tela.py`: mede **duas** janelas (1366×768, a do
  notebook do dono, e 1600×950) com o player **tocando**: a página não rola, a fita fica inteira, o
  controle do vídeo fica dentro da janela, o vídeo não estoura a caixa, o player se ajusta (o vídeo
  encolhe com a janela) e o zoom da fita continua respondendo. Prova vermelha: `probe0195-layout.py` em
  produção (fita em 938 px / 811 px; documento 1110 / 1011 px).
- **F5 (P2) — fechamento.** A prova da 008 é ajustada (o teto de `70vh` deixou de existir: passa a se
  cobrar o vídeo enchendo a caixa com altura útil); regressão completa; `audit.md`; bump 0.42.0; deploy
  VPS; instalador; release; vault; `sync` do Reversa.

## Riscos e rede de caracterização

- O `#palco` é **compartilhado** com a tela "Visualizar" (a grade de câmeras). Por isso o todo o CSS novo
  é ancorado em `body[data-tela="gravacoes"]` — nada muda nas outras telas.
- O teto de `70vh` era o requisito da 008 ("o player deveria ter mais zoom"). Esta rodada o **substitui**
  pelo ajuste à janela — a prova da 008 foi reescrita para cobrar o novo critério, e a `e2e-gravacoes-
  cabe-na-tela.py` trava o critério novo. As duas ficam juntas na suíte.
- `object-fit:contain` **não corta** a imagem (o que o dono já cobrou em 24/11/2026): a tarja preta é
  esperada quando a proporção do vídeo não bate com a da caixa.
- As provas de player que existem (005/006/007) rodam na suíte: qualquer regressão de emenda, de vazamento
  de tela ou de bloco sem bytes aparece nelas.
