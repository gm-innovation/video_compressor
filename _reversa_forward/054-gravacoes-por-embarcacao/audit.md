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

## A correção 3 — o freio, a varredura no ponto único e a embarcação de teste (11/12/2026)

Fecha as 3 pendências destravadas pelo "prossiga" do dono.

**1. A varredura do limite por tipo (a 🟡 acima, agora fechada).**
- 🟢 **CONFIRMED** — a regra de tipo do observador foi para **`pode_ver_camera`**, o ponto único por onde
  todo mundo que pergunta "esta câmera é visível para este usuário?" passa. Medido em 5 rotas que pegam a
  câmera PELO ID: `GET /api/cameras` (não lista a comum), `/api/hd/catalogo?camera_id=` (403 na comum),
  `/api/hd/intervalo` (403 na comum), o **PLAYER AO VIVO `/whep/<camera>`** (403 na comum) e
  `/api/transmissao/iniciar` (403 na comum). Cliente e admin **continuam vendo** a câmera comum (o controle
  é o mesmo `cam-comum` presente para eles e ausente para o observador).
- 🟢 **CONFIRMED** — prova vermelha (`git stash push -- ground/api.py`): o observador recebia 200 na comum.
- 🟡 **INFERRED** — a varredura cobre as rotas conhecidas; uma rota NOVA que pegue a câmera por id precisa
  passar por `pode_ver_camera` (é o lugar certo, e agora está documentado no docstring da função).

**2. O freio do "Ligar todas" (Fase 3 do plano da 053, P2).**
- 🟢 **CONFIRMED** — um clique pede no máximo **12** transmissões NOVAS; o botão diz quantas "ficaram de
  fora (limite de 12 por clique)"; repetir o clique cobre a frota inteira sem passar do teto (medido:
  cliques `[12, 5]`, união = 14/14). As que já estão abertas não contam contra o teto.
- 🟢 **CONFIRMED** — **defeito pego na prova:** `deFora` era `const` dentro do `try` e usado no `if (b)`
  fora dele → `ReferenceError` silencioso: o botão travava em "ligando 12 de 12…" e o aviso nunca saía.
  Promovido a `let` no topo da função.
- 🟡 **INFERRED / NÃO MEDIDO** — o número EXATO do 2º clique não se prova neste ambiente: dentro do
  navegador cada POST leva ~2,5 s (o `atualizar` de 5 s redesenha a grade de 14 câmeras e segura o JS) e o
  vigia do servidor já fechou as primeiras ao passar dos 30 s ("sem resposta do bordo", `SEGUNDOS_SEM_RESPOSTA`).
  Sonda que prova o ponto: `scratch/mede-tempo-iniciar.py` (12 POSTs = 0,6 s FORA do navegador). Por isso a
  prova mede o TETO por clique e a COBERTURA final, não um número fixo no 2º clique.

**3. A embarcação `teste-emb-lecsor`.**
- 🟢 **CONFIRMED** — apagada do banco de PRODUÇÃO (era a duplicata vazia: 0 câmeras, 1 transmissão, 5
  configs); backup em `/opt/pipeline/backup-teste-emb-lecsor-20261211-110113.json`. `embarcacoes` agora =
  `bancada, psv-exemplo, teste-psv-2, teste-psv-3`.

Publicado: commit **`a72a095`**; deploy de `app/app.js` + `ground/api.py` (sha256 idêntico, marcadores no ar,
`pode_o_observador_ver` nova na VPS, `pipeline-api` active). **Sem release** — a VERSION segue 0.66.0.
