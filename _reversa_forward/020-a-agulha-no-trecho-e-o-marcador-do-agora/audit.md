# 020 — auditoria (o que foi MEDIDO, não o que se supõe)

Escala: 🟢 CONFIRMED (medido na tela real / lido no código publicado) · 🟡 INFERRED (deduzido, com base
declarada) · 🔴 GAP (não medido).

## As medidas da rodada

| # | Item | Escala | Evidência |
|---|---|---|---|
| A-1 | O marcador do "agora" **congelava** na 0.52.0 | 🟢 | sonda 025: `#ldd-agora` em 814,01; o relógio andou 0,70 min em 45 s; o marcador **0,00 min** |
| A-2 | A defasagem do marcador **crescia** | 🟢 | sonda 025: 0,42 → 1,17 min em 45 s |
| A-3 | A causa: o "agora" sem segundos + só no `desenharLinhaDoDia()` | 🟢 | `app.js` (0.52.0) `agoraMin = getHours()*60 + getMinutes()`, lido uma vez por redesenho |
| A-4 | O "1 min antes do fim da gravação" | 🟢 | o acervo termina no bloco do minuto corrente; o marcador no minuto cheio → 1 min atrás |
| A-5 | O player **vazava** do trecho (o `aoTerminarSlot` sem o teto) | 🟢 | `app.js` (0.52.0) l. 1799: `proximoBlocoDe(S.tocando.arquivo)` sem consultar a `S.selecao` |
| A-6 | O arraste **não** abria o trecho no player | 🟢 | o ramo `a.moveu` só escrevia `S.janelaIni`/`S.selecao`/`S.cursor` |
| A-7 | **DEPOIS:** o marcador anda | 🟢 | prova 020: **0,17 min** em 10 s |
| A-8 | **DEPOIS:** a defasagem <= 1 s | 🟢 | prova 020: **0,70 s e 0,72 s** |
| A-9 | **DEPOIS:** a agulha no começo do trecho | 🟢 | prova 020: `cursor 827 @ de 827` |
| A-10 | **DEPOIS:** o player no trecho, do primeiro ao último | 🟢 | prova 020: 4 blocos, do 13:47 ao 13:50 |
| A-11 | **DEPOIS:** o `ended` do último **volta ao primeiro** (D-1) | 🟢 | prova 020: voltou ao `bloco-...-134700.mp4` |
| A-12 | A prova é **vermelha** contra a 0.52.0 | 🟢 | `scratch/020-vermelho.log`: **3 falhas** |
| A-13 | A regressão não quebrou | 🟢 | `tools/regressao-0130.py` 95 → **96** (`scratch/regressao-020.log`) |
| A-14 | Sem erro de JavaScript na jornada | 🟢 | prova 020, bloco 4 |
| A-15 | O app de captura **não** mudou | 🟢 | `git diff` só toca `app/app.js` (front) + os testes/artefatos |

## Defeitos que a própria prova pegou (e foram corrigidos no CÓDIGO)

| # | Defeito | Correção |
|---|---|---|
| R-1 | O "primeiro do trecho" elegia **um bloco a mais**: com o `de` exato de 13:46, a tolerância `-1.5` puxava o bloco das 13:45 — e o "primeiro" do player divergia do bloco que o pedido cobre | `limitesDoTrecho` passa ao **mesmo critério** do `minutosDaSelecao` (`floor(de)`…`ceil(ate)-1`) |
| R-2 | O `Number(...)` (JS) escapou para o Python na prova | trocado por `float(...)` |

## GAP declarado (o que NÃO foi medido)

- 🔴 **O tique de 1 s em navegador de fundo:** o `setInterval` de 1 s pode ser estrangulado (throttling) em
  aba de fundo — medido só com a aba ativa. O marcador sempre se **corrige** ao voltar (ele é recalculado do
  relógio, não acumulado), mas o "anda suave" em segundo plano não foi medido.
- 🔴 **A sincronia do relógio do PC × o relógio do bordo:** o marcador mede o agora do **navegador**; se o
  relógio do PC do cliente estiver errado, o marcador reflete o PC (não há correção pelo bordo).
- 🔴 **O "repete" do trecho com o bordo pedindo os blocos de novo:** a prova mede o ciclo do player (o
  `ended`); o consumo de banda do ciclo (o `preBuscar` pedindo o primeiro bloco de novo) é 🟡 INFERRED — o
  `proximoBlocoDe` devolve o primeiro, e o `desenharTrecho` pré-busca esse bloco a cada volta.

## Rede de caracterização (o que NÃO podia mudar e não mudou)

- A 019: o clique e o recorte da fita no segundo; o palco do player sempre na tela.
- A 007: a agulha acompanhando o vídeo (`agulhaDoVideo`).
- A 015: a janela congelada depois do arraste.
- A 018: a banda e o "ninguém acompanhando" no HD.
- O `S.selecao = { de: a.min, ate: a.max }` do arraste e o clique que não apaga o trecho.
