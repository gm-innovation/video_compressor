# 016 — A tela fixa, o clique na fita e o "baixar o trecho" (rodada 0.49.0)

> Feature **`016-a-tela-fixa-o-clique-na-fita-e-o-baixar`** · aberta 02/12/2026 · rodada **0.49.0**
> Repo `gm-innovation/video_compressor` · origem: **devolutiva do dono sobre a 0.48.0 NO AR**, com o print da
> tela de Gravações anexado.

## 1. O pedido (verbatim)

> *"precisa ficar tudo fixo na tela, quando clico na faixa o player fecha, está cheio de bugs, o botão de baixar
> o trecho também não funciona, precisa fazer os testes corretamente!"*
> — dono, 02/12/2026, sobre a **0.48.0** no ar (`image_102897.png`)

O print medido (o que ele estava vendo):
* o cabeçalho do player diz **"Reprodução do trecho · 02/12/2026 13:42:00"** com o estado
  **"pedindo o trecho ao computador de captura…"** e a caixa do vídeo **vazia** (o player "fechado");
* o **"baixar o trecho (3 min)"** do cabeçalho é um **link azul sublinhado** (medido no print: `#0000ee`,
  `text-decoration: underline`) — não parece botão;
* a barra de baixo traz **"Trecho marcado: 13:37 → 13:40 (3 min) · assistir dali · baixar o trecho (3 min) ·
  limpar"** e a agulha em **13:42:05**: o clique na fita levou o cursor para 13:42 e o trecho que ele estava
  vendo (com imagem) virou um trecho sem bytes.

## 2. As causas MEDIDAS (prova 016 vermelha, banco semeado da bancada)

`python tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py` — **5 falhas** antes da correção
(`scratch/016-vermelho.log`):

1. **O clique na fita apagava o trecho marcado** — `S.selecao` ia de `{de: 432, ate: 864}` para `null`: o ramo
   "sem arrasto" do `soltar()` (app.js) zerava `S.selecao` e `S.intervalo`. A barra de ações fechava e a **fita
   pulava**: a caixa da fita ia de **164 px para 114 px** (o topo andava 50 px).
2. **O clique na fita trocava o trecho por um bloco sem bytes** — `tocarTrecho` do bloco debaixo do ponteiro.
   Sem bytes, `pintaEstadoDoTrecho` esconde a caixa do vídeo (`caixa.classList.toggle('oculto', !temBytes)`):
   a tela fica com o vazio do print e **parece o player fechando**.
3. **O "baixar o trecho" nascia com `href` antes do arquivo existir** — o app escrevia
   `/api/hd/baixar?id=…` junto com o PEDIDO (`estado='pedido'`), e a API responde 404 **"trecho não está pronto
   em terra"** (`ground/api.py`, `if p["estado"] != "enviado"`). Medido: `href='/api/hd/baixar?id=d96ad1af…'`
   com `css={'deco':'underline','cor':'rgb(0,0,238)'}` — o link morto e azul do print.
4. **O rótulo prometia mais do que o arquivo** — com o trecho marcado de 3 min, o rótulo mostrava
   `(3 min)` (os minutos da MARCAÇÃO) e o `href` era o pedido de **um** bloco (1 min): marcar 3 min e receber
   1 min é, para o dono, "não funciona".
5. **A tela não estava fixa** — a barra do trecho marcado aparecia/sumia (item 1) e movia a fita.

## 3. Os requisitos (o que passa a valer)

| # | Requisito | Verificação |
|---|---|---|
| R-01 | A página de Gravações **não rola** e a fita inteira fica dentro da janela (1366×768) | prova 016 §1 |
| R-02 | A **geometria não pula**: nem quando o player abre, nem quando um clique redesenha a tela (fita ±2 px) | prova 016 §1, §2 |
| R-03 | O **clique na fita** não troca o trecho que está tocando por um bloco **sem bytes** e não fecha o player | prova 016 §2 |
| R-04 | O **clique na fita não apaga** o trecho marcado (só o "limpar" apaga) e o cursor anda | prova 016 §2 |
| R-05 | O **"baixar o trecho" só ganha destino quando o trecho está em terra** (nada de link que a API recusa) | prova 016 §3 |
| R-06 | Sem o arquivo, o botão **diz o que falta** ("aguardando o barco") e o clique **pede o trecho ao bordo** | prova 016 §3 |
| R-07 | O "baixar o trecho" **parece botão** (sem o azul/sublinhado do link cru) | prova 016 §3 |
| R-08 | Com o trecho em terra, o link **baixa de verdade**: 200 + bytes + `Content-Disposition: attachment` | prova 016 §4 |
| R-09 | O rótulo diz o tamanho do arquivo que o botão entrega | prova 016 §3/§4 (texto medido) |

## 4. O que fica FORA (e por quê)

* **O arquivo único do trecho marcado (o terra junta os minutos)** continua sendo o botão da **barra do trecho
  marcado** ("baixar o trecho (3 min)" → `POST /api/hd/intervalo`), que é o caminho do intervalo contínuo.
  O botão do **cabeçalho do player** entrega o **bloco do trecho marcado** — e agora diz isso.
* **Nada do app de captura (bordo)**: ele segue **congelado** até a ida presencial (build novo + penúria).
  Este defeito é de interação do lado TERRA.
* O `SPS/PPS` dos blocos antigos e os 16 pedidos em `erro` da VPS continuam como estão (bloqueio conhecido).
