# Plano — a agulha fica ONDE o dono clica (feature 021)

**Pedido (dono, 03/12/2026, verbatim):** *"além de a agulha não ficar dentro da área selecionada e clico em
vários lugares da fita a agulha nunca fica no lugar onde eu clico"* (2 imagens: a fita no zoom de 20 m, a
agulha parada num minuto).

## Diagnóstico — MEDIDO, não suposto

Sonda **030b/030c** (Chromium real contra a VPS, `scratch/`), zoom de 20 m, clicando em 6 pontos da fita:

| clique | minuto esperado | `S.cursor` 60 ms depois | tocando |
|--------|-----------------|--------------------------|---------|
| 0,10   | 1024            | 1024 ✔ | bloco-170400 |
| 0,40   | 1030            | 1030 ✔ | bloco-171000 |
| 0,55   | 1033            | **1030 ✘** | bloco-171000 |
| 0,80   | 1039            | **1030 ✘** | bloco-171000 |

A sonda 030c (envolvendo `agulhaDoVideo`/`minutoDoEvento`) provou o mecanismo: o `minutoDoEvento` devolve
**1039** (o clique), mas o `agulhaDoVideo` — chamado **a cada quadro** pelo `animarAgulha` enquanto o
`<video>` não está pausado — reescreve `S.cursor` com o minuto do **bloco que o vídeo segura** (1031), então
a agulha volta para lá no quadro seguinte.

**Causa raiz:** um clique na fita cai, quase sempre, num bloco **sem bytes**; o `soltar()` (app.js) está
certo em **não** trocar o player para esse bloco, mas o `agulhaDoVideo()` do bloco que **está** tocando
puxa o cursor de volta. O clique dura **um quadro**.

## Correção — cirúrgica, três pontos

1. `pointerdown` da `#ldd-trilha` (app.js): marca `S.agulhaDoUsuario = true` — a agulha é do usuário.
2. `agulhaDoVideo()`: se `S.agulhaDoUsuario`, **não** mexe no cursor.
3. `usarSlot()` (ramo em que o `<video>` **troca** de bloco, com `tocar`): baixa a bandeira — a agulha volta
   a acompanhar o filme (o `aoTerminarSlot` do ciclo D-1 também passa por aqui).

Reset em troca de dia/tela (`S.agulhaDoUsuario = false`).

## Fases

- **F1 (P0) — o clique manda.** Bandear o cursor (os 3 pontos acima). *Prova:* RED sem a bandeira
  (`cursor 1032,04` num clique de `1043,00`), GREEN com ela (`cursor 1042,00`).
- **F2 (P0) — a agulha dentro do trecho.** Depois do arraste, o cursor fica em `[de, ate]` mesmo com o vídeo
  em outro bloco. *Prova:* `cursor 1032,03` dentro de `1032..1038`.
- **F3 (P1) — a agulha ainda acompanha o vídeo (não regride).** Enquanto ninguém toca a fita, o cursor segue
  o `<video>`; a prova 020 (marcador, ciclo no trecho) continua verde.
- **F4 (P1) — sem erro de JS** na jornada toda.

## Não muda

A sonda 019 (a fita), o marcador do "agora" (020), a janela congelada do arraste (015), a banda do HD (018),
o app de captura (congelado). O bordo continua mandando blocos de 60 s.

## Veredito de aceite

A prova `tests/e2e-a-agulha-onde-eu-clico.py` **VERDE**; regressão **97/97**; e a sonda 030 na **VPS** com o
deploy provando o clique no lugar.
