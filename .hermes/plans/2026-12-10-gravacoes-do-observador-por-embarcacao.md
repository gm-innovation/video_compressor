# Plano — 054: a tela de Gravações por EMBARCAÇÃO (o observador escolhe de qual radar é a linha do tempo)

**Status:** APROVADO (dono, 10/12/2026) — com a EMENDA dele: a escolha é por **sublinks no sidebar**
(`Gravações > Empresa > Embarcação`), que substitui a Fase 1 e dispensa a Fase 2.
**Pedido (verbatim, 10/12/2026, com print da tela de Gravações):** *"a tela de gravações do observador está
igual ao do cliente normal, como o observador vai selecionar qual dos radares de qual embarcação ele quer
visualizar/gravar a linha do tempo?"*
**Dono:** Alexandre · **Alvo:** `app/app.js` + `ground/api.py` (1 rota) + `app/index.html` (nada de novo
componente, provavelmente) + testes.

## O defeito, medido (sonda `scratch/mede-053b-gravacoes.py`, servidor e navegador de verdade)

Cenário: 3 embarcações (2 de uma empresa + 1 de outra), o bordo publicou catálogo de **4 câmeras** (radar e FLIR)
com **3 blocos de 1 min cada** — 9 blocos ao todo, das 16:05 às 16:11.

| # | medido na tela do observador |
|---|---|
| M1 | `#controles` está **oculto** em Gravações → **o seletor de embarcações não aparece** (`seletor_emb_visivel: false`), embora o DOM tenha a lista inteira (5 embarcações) |
| M2 | o seletor de câmera oferece **só o TIPO**: `["Radar de óleo", "Câmera FLIR"]` — não diz de quem |
| M3 | a Linha do tempo desenha **UMA faixa só**: `16:05 → 16:11 · 9 bloco(s) de 1 min · 667 kbps · **costurados sem emenda**` — os 9 blocos são de **3 embarcações diferentes** |
| M4 | **nenhum nome de embarcação** aparece na linha do tempo (`embarcacao_na_linha: false`) — a tela afirma "sem emenda" onde houve troca de barco |
| M5 | a rota devolve certo: `GET /api/hd/catalogo` = **4 catálogos** com `embarcacao_nome` (`AHTS Terceiro:radar:3`, `PSV Exemplo I:flir:3`, `PSV Exemplo I:radar:3`, `PSV Exemplo II:radar:3`) — **o dado existe; a tela é que junta tudo** |

**As duas causas, no código:**
1. `desenharTela()` faz `$('controles').classList.toggle('oculto', S.tela !== 'visualizar')` — e o `#embarcacao`
   mora **dentro** de `#controles` (`app/index.html:61-68`). O seletor some exatamente na tela de Gravações.
2. `chaveDaCamera()` é `resumo.camera || resumo.rotulo` — a chave é o **TIPO**. Com 5 barcos, os 5 radares têm a
   mesma chave: `catalogosDaCamera()` devolve os catálogos de **todos** e a fita costura tudo numa faixa.

## A correção (fases)

**EMENDA APROVADA (dono, 10/12/2026):** *"e se houvessem sublinks no sidebar? Gravações> Empresa1>
Embarcação1 Embarcação2 Embarcação3 Empresa2> Embarcação1"* → **aprovado**. A escolha passa a ser por POSIÇÃO
(a árvore do menu), não por filtro no cabeçalho — e a Fase 2 (uma fita por embarcação) deixa de ser
necessária quando ele escolhe uma embarcação na árvore. **IMPLEMENTADO** (ver `_reversa_forward/054-…`).

**Fase 1 — P0 — o observador escolhe a EMBARCAÇÃO (é o pedido)**
- **IMPLEMENTADO (a emenda):** o `#embarcacao` saiu de dentro de `#controles` (era o que o escondia em
  Gravações) e o observador ganhou a **árvore** no menu; o seletor do cabeçalho em Gravações fica para o
  **cliente com 2+ embarcações** — no observador, a árvore é a fonte da escolha (uma regra só).
- **O catálogo passa a ser filtrado pela seleção.** `GET /api/hd/catalogo` do observador passa a honrar
  `?embarcacao=` (a mesma regra de `embarcacoes_do_parametro`, que a tela já usa no Radar ao vivo) — **uma
  fonte só**, o servidor; a tela manda o que está marcado.
- **A linha do tempo deixa de mentir:** com mais de uma embarcação marcada, a faixa diz de quem é —
  ou a tela mostra **uma fita por embarcação** (ver Fase 2).

**Fase 2 — P1 — a fita por embarcação**
- Com 2+ embarcações marcadas, a "Linha do tempo" ganha **uma linha por embarcação** (cada uma com o nome à
  esquerda), em vez de costurar barcos diferentes numa faixa só. É o que o dono descreve como "a linha do tempo
  de qual embarcação".
- O seletor de **câmera** passa a dizer o nome de verdade do catálogo (já faz desde a 037) e, quando houver
  mais de uma embarcação, o título do player diz **de qual barco** é o trecho.

**Fase 3 — P2 — o mesmo para o CLIENTE com 2+ embarcações**
- O cliente com mais de uma embarcação tem **o mesmo defeito** (o `#controles` também some na Gravações dele e o
  catálogo dele também junta as embarcações). Recomendo tratar junto — é a mesma regra, um código só. Fica em
  P2 só porque o pedido foi sobre o observador.

## O que NÃO muda

Nada de permissão: o observador continua vendo **só radar de óleo e FLIR** (053), agora **escolhendo de qual
embarcação**. Nada muda no que o bordo publica, no pedido de trecho (`/api/hd/pedir` já é por `camera_id`, que é
único por barco) nem no download. Sem bump de versão (a `VERSION` segue 0.66.0 até o dono testar).

## Risco assumido

1. A faixa deixa de "parecer contínua": com o filtro, o observador **não vê mais o dia inteiro num olhar** — ele
   vê a embarcação escolhida. É o que ele pediu, mas é uma perda de visão geral; a Fase 2 (uma linha por
   embarcação) devolve a visão geral **sem mentir**.
2. Mexer no `#controles` toca o cabeçalho das duas telas — precisa de prova de tela nas duas (o `e2e` da 053 e o
   `e2e-a-tela-de-gravacoes-como-o-dono-pediu` cobrem).


## Emenda do dono (10/12/2026) — a árvore COLAPSA

> *"não é assim, são sublinks normais de sidebar, tem que colapsar, clica em Gravações, mostra os links de
> empresas, clica nos links das empresas, abre os links das embarcações daquela empresa"*

A 1ª versão (publicada em `60a14bc`) desenhava a árvore inteira aberta — rejeitada. O comportamento passou a
ser o de sublink de verdade, em dois tempos: **Gravações → links das empresas** (fechadas, com seta ▸ e o
número de embarcações) e **clique na empresa → as embarcações dela** (▾); clicar de novo fecha. A árvore só
existe na tela de Gravações (no Radar ao vivo o menu não a mostra). Estado em `S.empresasAbertas`; a empresa da
embarcação escolhida abre junto. Prova: `tests/e2e-gravacoes-por-embarcacao.py` **24 checagens** (era 18) e
prova vermelha de **7 falhas** no código da 1ª versão.

## Correção 2 (10/12/2026) — as abas e a câmera comum

> *"na transmissão ao vivo tem aba 'Linha do tempo' e 'Gravado do HD' que não funcionam, elas são apenas da
> tela 'Gravações'. o observador só pode ver radar de óleo e câmera flir, mas está dando a opção de câmera
> normal também, só porque a cam1 está gravando também, mas essa gravação só quem tem acesso é o cliente"*

1. `#grav-abas` passa a ser escondida fora da tela de Gravações (`desenharTela`).
2. O limite por TIPO do observador passa a valer no **catálogo do HD** também: o servidor não manda a
   câmera comum (`catalogo_do_observador`), e a tela tem a segunda barreira no seletor de câmera.
   A gravação da câmera comum continua inteira para o **cliente**.

Prova: `tests/e2e-gravacoes-por-embarcacao.py` **30 checagens** (blocos I e J novos) e prova vermelha de
**3 falhas** no código anterior.
