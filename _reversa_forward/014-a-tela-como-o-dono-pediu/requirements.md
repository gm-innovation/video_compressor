# 014 — a tela de Gravações como o dono pediu (correção da 013/0.46.0)

**Rodada:** 0.47.0 · **Dono:** Alexandre · **Aberto:** 02/12/2026 ~11:3x · **Fonte:** o defeito reportado
depois da 0.46.0.

## 1. O pedido (palavras do dono, verbatim)

1. *"a tela de gravações continua da mesma forma e agora nem abrindo o player está mais"* (com o print
   `image_69f606.png`).
2. *"não, não está com o layout novo, onde estão esses componentes?"* — com **5 recortes** do mockup
   congelado da 013, numerando **6 componentes**: ① seletor de câmera no cabeçalho · ② pausa na BARRA ·
   ③ "baixar o trecho (N min)" no cabeçalho · ④ "tela cheia" · ⑤ as abas · ⑥ sair.
3. Respostas: *"C-05 1"* · *"C-01 você já está complicando, tem que ser simples, intuitivo, o usuário não
   deve precisar de um curso pra utilizar"* · *"C-02 some"* · *"C-03 só no que vem do hd"* ·
   *"C-04 o trecho marcado"*.
4. *"aprovado"* (autoriza a prova vermelha, as 5 fases e a publicação da 0.47.0).

## 2. O que foi MEDIDO antes de codar (não suposto)

| # | medida | onde |
|---|---|---|
| M-01 | o front servido pela VPS **É** o da 013 (`app.js` 148 616 B, `Cache-Control: no-store`) | sonda 015 |
| M-02 | o print do dono é o front novo | sonda 015 |
| M-03 | o player **abre (1188×535) e toca** um bloco em 6 s, **zero erro de JS** | sonda 015 |
| M-04 | enquanto o trecho não chega: *"o bordo está enviando este trecho"* e **sem progresso** | sonda 015 |
| M-05 | a tela só reconsulta **a cada 15 s** (`app.js` do relógio) | sonda 016 |
| M-06 | bloco anterior a 0.32.0 (sem SPS/PPS) **nunca abre** — o bordo diz o motivo; **16 pedidos em erro** na VPS | ssh + sqlite |
| M-07 | **a fita marca o acervo inteiro**: arrasto de ~3 min → `00:07 → 11:21` com rótulo `(120 min)` = o print do dono | sonda 017 |
| M-08 | os **6 componentes**: ① escondido (`#hd-camera-caixa` `hidden`) · ② pausa no cabeçalho · ③ "baixar o trecho" abriu vazio · ④ só o ⛶ · ⑤ 3 abas (decisão: ficam) · ⑥ ok | sonda 018 |
| M-09 | a lista mostra o **id cru** da câmera (`cam-device-xyz`) quando ele não está no cadastro da embarcação | sonda 018 |

### A causa da fita (sonda 019, medida em casa)

| zoom | o que o arrasto marca | o que a fita faz |
|---|---|---|
| 24h | `07:12 → 07:55` (43 min) ✔ | fica na janela do dia ✔ |
| 20m | `00:07 → 07:08` `(120 min)` ✗ | **salta para `00:00`** ✗ |

`ligarTrilha` ligava `S.arrastando` **antes** de congelar `S.janelaIni`, e `janelaDaFita()` lia
`S.janelaIni = null` como `0` (`Number(null) === 0` **passa** em `Number.isFinite`). Fora do zoom de 24h o
arrasto virava relativo a 00:00 → a fita saltava para o começo do dia e a marcação corria até o dedo.

## 3. Decisões (R-C01…R-C05)

- **R-C05 = 3 ABAS** (Linha do tempo · Gravado do HD · Gravado ao Vivo), como está no ar.
- **R-C01 = simples** — "assistir dali" toca **do ponto marcado**, um clique, sem passo extra.
- **R-C02 = o trecho que não abre SOME da fita.**
- **R-C03 = o seletor de câmera vale só para o que vem do HD.**
- **R-C04 = "baixar o trecho" baixa O TRECHO MARCADO na fita.**

## 4. Fora de escopo

- Re-encodar blocos antigos sem SPS/PPS (o acervo antigo não muda — decisão do dono).
- Miniatura na fita (B-03, fora desde a 010).
- O app de captura (congelado até a ida presencial).

## 5. Prova da rodada

`tests/e2e-a-tela-de-gravacoes-como-o-dono-pediu.py` — **vermelha** (13 falhas, em `00611f7`), depois
**22/22 verde** com a correção — mais a **regressão inteira** antes do push.
