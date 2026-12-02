# 014 — roadmap (o que falta, em fases, com prioridade)

Plano que governa: `.hermes/plans/2026-12-02-defeito-da-tela-de-gravacoes-e-do-player.md` (5 fases).
Regra da rodada: **caixa só é marcada com medida**.

## Fase 1 — a tela igual ao mockup (P0)

- [x] **F1-P0** o seletor de câmera fica **visível** no cabeçalho (`caixa.hidden = chaves.length === 0`) — R-C03.
- [x] **F1-P0** a pausa volta para a **barra de reprodução** como primeiro controle (`barra.append(play, …)`) e sai do cabeçalho.
- [x] **F1-P0** "baixar o trecho (N min)" com rótulo desde o primeiro desenho (a pílula nunca sai vazia).
- [x] **F1-P1** "tela cheia" com o rótulo (`'⛶ tela cheia'`), não só o símbolo.
- [x] **F1-P0** as 3 abas ficam (R-C05).

## Fase 2 — a fita (P0)

- [x] **F2-P0** o arrasto marca **só o arrastado**: `janelaDaFita()` não aceita `null` como janela e o `pointerdown` congela a janela ANTES de ligar o arrasto (sonda 019).
- [x] **F2-P0** o rótulo não esconde o tamanho real (o teto de 120 min só limita o ENVIO — `minutosDaSelecao`).
- [x] **F2-P1** (virou P0 pelo R-C02) o trecho que **não abre** some da fita (`trechoPerdido()` em `blocosDoDia`).

## Fase 3 — o player enquanto espera (P0)

- [x] **F3-P0** progresso real: *"já recebi X de Y MB"* / *"o bordo está enviando este trecho (N MB)"*.
- [x] **F3-P0** com o player aberto e pedido vivo, a tela reconsulta a cada **3 s** (o relógio de 15 s continua para o resto).
- [x] **F3-P0** R-C01: "assistir dali" abre o bloco do ponto marcado num clique.
- [ ] **F3-P1** quando o bordo responde erro, oferecer **o próximo bloco** — não entrou nesta rodada (o motivo já aparece na hora).

## Fase 4 — os nomes (P1)

- [x] **F4-P1** a câmera na lista usa o rótulo do catálogo do bordo quando o id cru não está no cadastro (`rotuloDe` + `NOMES_DE_TIPO`).

## Fase 5 — prova (P0)

- [x] **F5-P0** prova nova, **vermelha primeiro** (`00611f7`, 13 falhas) e depois 22/22 verde.
- [x] **F5-P0** regressão inteira antes do push.
- [ ] **F5-P0** o dono abre na bancada dele e diz se **toca**, se a **fita marca o que ele arrastou** e se o **layout está igual ao mockup** — depende dele.

## Fora desta rodada

- Re-encodar blocos antigos sem SPS/PPS.
- Miniatura na fita (B-03).
- O app de captura (congelado até a ida presencial: build novo + pendrive).
