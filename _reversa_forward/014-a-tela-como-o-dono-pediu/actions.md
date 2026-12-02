# 014 — actions (o que mudou, arquivo por arquivo)

## `app/app.js`

| onde | o que mudou | por quê |
|---|---|---|
| `rotuloDe` (+ `NOMES_DE_TIPO` no topo) | recuo para o catálogo do bordo (`resumo.camera_rotulo` → `NOMES_DE_TIPO[camera]` → o id) | a lista mostrava o id cru do dispositivo (M-09) |
| `blocosDoDia` (+ `trechoPerdido`) | o bloco cujo pedido está em `erro` por **SPS/PPS** sai da fita | R-C02 · M-06 |
| `preencherSeletorDeCamera` | `caixa.hidden = chaves.length === 0` (era `< 2`) e o mapa de nomes virou `NOMES_DE_TIPO` | M-08 ① — o cliente não sabia de qual câmera era a gravação |
| `janelaDaFita` | o `S.janelaIni` só vale se for número de verdade (`null` não é janela) | M-07 — a fita saltava para 00:00 |
| `ligarTrilha` (pointerdown) | congela `S.janelaIni = janelaDaFita()` **antes** de ligar `S.arrastando` | M-07 — o arrasto virava relativo a 00:00 |
| `montarPlayer` | a **pausa** sai do `chapeu-trecho` e vira o **primeiro** controle do `barra-trecho`; "tela cheia" ganha o rótulo (`'⛶ tela cheia'`) | M-08 ② e ④ |
| `desenharTrecho` | o "baixar o trecho (N min)" usa **o trecho marcado** (pedido da marcação) quando há marcação; senão o que está tocando | R-C04 · M-08 ③ |
| `pintaEstadoDoTrecho` | espera com tamanho: *"já recebi X **de Y** MB"* / *"enviando este trecho **(N MB)**"* | M-04 — parecia morto |
| relógio novo (`setInterval`, 3 s) | com o player aberto e pedido vivo, o catálogo se atualiza a cada 3 s | M-05 — o trecho que chegava só aparecia em até 15 s |

## `fronts/vms.css`

- O comentário do `#hd-camera-caixa[hidden]` deixou de mentir ("só aparece com 2+ câmeras"): agora fica à vista sempre que o HD tem câmera (R-C03).

## `tests/e2e-a-tela-de-gravacoes-como-o-dono-pediu.py` (novo, 10 seções / 22 checagens)

Cobre: o seletor visível · a marcação de 4 min em cima do bloco das 11:00 · "assistir dali" abre **esse**
bloco · a pausa na barra (e não no cabeçalho) · os rótulos de "baixar o trecho" e "tela cheia" · o href do
"baixar" apontando para o pedido **marcado** · o arrasto no zoom de 20m marcando só o arrastado (e a fita
**não** saltando para 00:00) · a fita com 3 faixas (a que não abre sumiu) · o trecho que chega abrindo
sozinho em até 6 s **sem ninguém tocar na tela** · a lista com o **rótulo** da câmera · zero erro de JS.

## Provas ajustadas

- Nenhuma prova antiga precisou mudar nesta rodada (a 012/013 não checam a pausa no cabeçalho nem a fita em zoom ≠ 24h).
