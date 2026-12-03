# Feature 021 — a agulha fica ONDE o dono clica

## Pedido (verbatim)

> *"além de a agulha não ficar dentro da área selecionada e clico em vários lugares da fita a agulha nunca
> fica no lugar onde eu clico"* — dono, 03/12/2026 (2 imagens: a fita no zoom de 20 m com a agulha parada
> num minuto).

## Requisitos

- **R-A (P0) — o clique manda.** Ao clicar num ponto da fita, a agulha (`S.cursor`) fica **naquele ponto** e
  **assim permanece** — mesmo que o `<video>` já esteja tocando outro bloco (o clique cai num bloco sem
  bytes e o player **não** troca, por desenho da 016). Tolerância: o bloco clicado (≤ 1,5 min).
- **R-B (P0) — a agulha dentro do trecho.** Depois de um arraste que marca um trecho, a agulha fica
  **dentro** de `[de, ate]`.
- **R-C (P1) — não regride o "a agulha acompanha o vídeo"** (dono, 30/11/2026). Enquanto ninguém toca a fita,
  o `S.cursor` segue o `<video>` (bloco + `currentTime`); o ciclo D-1 do trecho continua levando a agulha.
- **R-D (P1) — sem erro de JS** na jornada.

## Escala

- 🟢 **CONFIRMED (medido):** o `agulhaDoVideo()` reescreve `S.cursor` a cada quadro com o minuto do bloco do
  vídeo; o clique (bloco sem bytes) dura um quadro. Sonda **030b/030c** na VPS.
- 🟢 **CONFIRMED:** sem a correção, a prova nova reprova (**2 falhas**); com ela, **TUDO VERDE**.

## Fora de escopo

- Tornar o clique *preciso ao segundo dentro* do bloco (o 019 fixou o bloco pelo `Math.round`; a agulha
  segue o vídeo, que abre no `de` do trecho).
- Qualquer mudança no app de captura (congelado).
