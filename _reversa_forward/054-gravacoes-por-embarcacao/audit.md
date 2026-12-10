# 054 — audit

## Escala

- 🟢 **CONFIRMED** — a árvore, o escopo por embarcação, a faixa dizendo de quem é, o cliente com o seletor em
  Gravações: tudo medido com servidor e navegador de verdade (`tests/e2e-gravacoes-por-embarcacao.py`,
  18 checagens ok; vermelho 12 falhas nomeadas no código anterior).
- 🟢 **CONFIRMED** — o limite de TIPO do observador não mudou (a prova E vê só radar/FLIR no seletor).
- 🟡 **INFERRED** — a árvore com muitas empresas (dezenas) não foi medida: hoje o teste tem 3 empresas. O
  layout é uma lista simples, sem virtualização.

## O que NÃO foi feito

- A Fase 3 (uma fita por embarcação) — registrada, não pedida depois do sublink.
- Nada de bump de versão (`VERSION` segue 0.66.0): o dono testa antes.

## Medidas

- Observador em "todas" + radar: 1 faixa, **9 blocos**, título `· 3 embarcações (PSV Exemplo I, PSV Exemplo
  II, AHTS Terceiro) · trechos de embarcações diferentes` (antes: `· costurados sem emenda`).
- Observador com o AHTS Terceiro escolhido: catálogo `['AHTS Terceiro']`, faixa `· AHTS Terceiro`, subtítulo
  `… · AHTS Terceiro`, seletor do cabeçalho **oculto**.
- Cliente (Armador, 3 embarcações): seletor visível em Gravações; HD só da empresa dele; desmarcar a PSV
  Exemplo II deixa `['PSV Exemplo I']`.

## A correção do dono (o colapso) — 10/12/2026

- 🟢 **CONFIRMED** — a árvore abre **FECHADA** em Gravações (só os links das empresas, com seta ▸ e o
  contador): medido (`A. e a arvore abre FECHADA: nenhuma embarcacao a' vista antes do clique`).
- 🟢 **CONFIRMED** — clicar na empresa abre **as embarcações dela e só as dela** (as outras seguem fechadas),
  e o segundo clique fecha: medido (A2/A3).
- 🟢 **CONFIRMED** — no **Radar ao vivo** a árvore **não** aparece: medido.
- 🟢 **CONFIRMED** — a prova vermelha no código da 1ª versão (`60a14bc`) dá **7 falhas nomeadas** (a árvore já
  nascia aberta com as 6 embarcações e "clicar na empresa" não abria só as dela) — é exatamente a queixa do
  dono, agora presa a SPEC↔CODE↔TEST.
- 🟡 **INFERRED** — com dezenas de empresas a lista aberta de uma empresa grande empurra o resto para baixo
  (rolagem do menu); não medido, o teste tem 3 empresas.

## A correção 2 — as abas e a câmera comum (10/12/2026)

- 🟢 **CONFIRMED** — a câmera comum **não chega** ao observador: medido no navegador, `S.hd.catalogos` não
  tem `cam-a-cam1` (antes: `['cam-a-cam1','cam-a-flir','cam-a-radar','cam-b-radar','cam-c-radar']`).
- 🟢 **CONFIRMED** — o seletor de câmera do observador na embarcação com câmera comum oferece **exatamente**
  radar de óleo e FLIR (antes vinha "Câmera 1").
- 🟢 **CONFIRMED** — o **cliente VÊ** a gravação da câmera comum (é dele): `cam-a-cam1` presente no catálogo
  do cliente e ausente no do observador — os dois lados medidos no mesmo teste.
- 🟢 **CONFIRMED** — as abas não aparecem no **Radar ao vivo** depois de visitar Gravações (o caso do print
  do dono), e a grade continua na tela (a tela não ficou vazia).
- 🟢 **CONFIRMED** — prova vermelha no código anterior: **3 falhas nomeadas** (câmera comum no catálogo do
  observador, "Câmera 1" no seletor, abas no Radar ao vivo).
- 🟡 **INFERRED** — o mesmo vazamento em outros papéis/rotas não foi varrido por completo; esta correção
  fecha `/api/hd/catalogo` (observador) e a tela. A varredura completa do "limite por tipo" fica registrada
  como melhoria (um teste que percorra TODAS as rotas que devolvem câmera).
