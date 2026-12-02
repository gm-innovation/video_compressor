# 015 — a fita marca o arrastado, as abas com o player aberto e o cabeçalho do print

**Rodada:** 0.48.0 · **Dono:** Alexandre · **Aberto:** 02/12/2026 ~12:2x · **Fonte:** o defeito reportado
depois da 0.47.0, com o print do mockup congelado da 013 (`image_ca54ea.png`).

## 1. O pedido (palavras do dono, verbatim)

1. *"não consigo selecionar o trecho que quero gravar/baixar, as abas 'Gravado do HD' e 'Gravado ao Vivo'
   não funcionam, o player está ainda bem diferente da imagem do print"* (com o print da tela viva).
2. *"você está me fazendo novamente perguntas que eu já respondi e você não fez o que deveria"* — a ordem:
   parar de reperguntar e corrigir o que está medido.
3. Respostas que **já valiam** (C-01…C-05 da 014, não se repergunta): *"tem que ser simples, intuitivo, o
   usuário não deve precisar de um curso pra utilizar"* (C-01) · o trecho que não abre **some** (C-02) ·
   o seletor é **"só no que vem do hd"** (C-03) · **"o trecho marcado"** é o que se baixa (C-04) · as abas
   são **três** ("Linha do tempo" inicial, "Gravado do HD", "Gravado ao Vivo").

## 2. O que foi MEDIDO antes de codar (não suposto)

| # | medida | onde |
|---|---|---|
| M-01 | a faixa "gravado" **não** era desenhada na escala da janela: no zoom de 20 m ela tinha **42 631 px** começando em **x = −41 407** (trilha visível = 1 084 px) — o que a tela mostrava não era o que o cliente apontava | sonda 021 |
| M-02 | fora do zoom de 24h o arrasto **criava** a marcação no modelo (`de 776 → ate 782`) mas **nada aparecia**: rótulo vazio, nenhuma faixa desenhada | sonda 021 |
| M-03 | com um trecho aberto, clicar em qualquer aba **não mudava a tela** (estado `linha→hd→vivo`, tela igual, `player: visível`, listas ocultas) — é exatamente o estado do print do dono | sonda 020/021 |
| M-04 | **6 divergências** do cabeçalho/estado do player contra o print: ① "⏻ sair" sumiu do canto superior direito (o `#btn-sair` vivia dentro de `#controles`, fora de cena em Gravações) · ② o "«" ficava à esquerda · ③ o campo de data abria vazio (`dd/mm/aaaa`) · ④ a fita ganhou uma **linha de legenda** que o print não tem · ⑤ a **nota da fita** virou frase longa (*"… em 3 dia(s), de 30/11 15:31 até agora"*) · ⑥ o resto (título, "baixar o trecho (N min)", "⛶ tela cheia", "← voltar para a lista", a barra, a linha do trecho marcado) estava **igual** | sonda 020/021 |
| M-05 | a **causa** da marcação que "pula" foi isolada na bancada: `pointerdown` congelava a janela pelo **cursor** (que acompanha o ponteiro sem redesenhar) em vez da fita **desenhada**, e o `janelaDaFita()` só honrava o congelamento **durante** o arrasto — arrasto em x 574..899 saía com a faixa em x 791..1116 (janela congelada em 789 com a régua mostrando 785..805) | prova 015 (1ª rodada, diagnóstico) |
| M-06 | o `baixar o trecho` abria **sem destino nenhum** (`<a download>` sem `href`): a lista de pedidos não tinha o bloco marcado — quem marca na fita precisa que o trecho marcado seja **pedido** | prova 015 (1ª rodada, diagnóstico) |
| M-07 | a prova, na 1ª rodada, pedia um nome de bloco que **o produto não gera**: `bloco-AAAAMMDD-HHMMSS-<camera>.mp4` (o bordo grava `bloco-AAAAMMDD-HHMMSS.mp4`, `ground/gravacao_continua.py`) — o servidor recusa (`trecho invalido`) e a prova acusava o app por um pedido que ela mesma estragava | prova 015 (1ª rodada) |

## 3. O contrato desta rodada (o que a prova mede)

- **R-01** a faixa "gravado" é recortada na janela: em todo zoom (24h/2h/1h/30m/20m/5m) ela **cabe** na trilha.
- **R-02** o arrasto marca **o minuto que está debaixo do ponteiro** (±4 min, pelo rótulo das horas) e só isso.
- **R-03** a faixa marcada é **desenhada em cima do trecho arrastado** (dentro do retângulo do arrasto).
- **R-04** o rótulo da fita e o **"baixar o trecho"** valem a marcação viva: o botão aponta para o pedido
  **do trecho marcado** (nunca para outro, nunca vazio).
- **R-05** com o player aberto, clicar numa aba **troca a tela**: "hd" mostra a lista do HD, "vivo" a do ao
  vivo, "linha" a fita.
- **R-06** o **"sair"** está visível no **canto superior direito** (x > 1000 numa janela de 1366).
- **R-07** o **campo de data** mostra o dia em foco — nunca o vazio.
- **R-08** a fita é a do print: **sem** a linha de legenda ("sem gravação") e com a nota curta
  *"N minuto(s) gravado(s) neste dia · o HD do barco tem N bloco(s)"*.
- **R-09** a tela inteira roda **sem erro de JS**.

## 4. As mudanças (arquivos)

- `app/app.js` — o congelamento da janela (`pointerdown` pela fita desenhada, `soltar` mantendo o foco,
  `pointercancel` com a mesma regra do soltar, `janelaDaFita()` honrando a janela enquanto existir), o
  recorte da faixa, o pedido do trecho marcado no cabeçalho, a troca de aba fechando o trecho, o campo de
  data preenchido, a nota curta da fita.
- `app/index.html` — a legenda da fita sai; o "⏻ sair" e o "«" vão para um grupo próprio no fim do cabeçalho.
- `fronts/vms.css` — o grupo da direita do cabeçalho.

**Provas:** `tests/e2e-a-fita-o-cabecalho-e-as-abas-como-o-print.py` (novo, 9 seções) + a regressão inteira.
**Sondas:** `scratch/sonda-020-abas-e-selecao.py`, `scratch/sonda-021-selecao-na-fita-e-abas.py`.
