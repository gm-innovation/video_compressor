# Plano — a tela de GRAVAÇÕES: os 6 ajustes (feature 012, rodada 0.45.0)

**Data:** 02/12/2026 · **Dono:** Alexandre · **Estado:** respostas D-01…D-06 recebidas (02/12) — aguardando
**"aprovado"** para executar.
**Artefatos:** `_reversa_forward/012-tela-de-gravacoes-os-seis-ajustes/` (`requirements.md`, `mockup.html`,
`mockup-1366x768.png`, `mockup-1600x950.png`).

Os 6 pedidos do dono, em linguagem de leigo, **já com as respostas dele**:

1. **Escolher o que carregar** — quando o bordo grava mais de uma câmera, o cliente escolhe qual acervo
   abrir. → **as câmeras comuns entram só se o admin as puser no bordo**; a lista mostra o nome do catálogo.
2. **Botão de pausar** — **nosso** play/pausa na barra do player.
3. **Selecionar trecho para baixar** — marcação **na fita** (o desenho de NVR).
4. **Tela cheia** — **vídeo + fita + controles** (a janela do player).
5. **Duas abas** — **"Gravado do HD"** (os trechos que o cliente tirou do HD, guardados no terra **7 dias
   ou até o download**) e **"Gravado ao vivo"** (o que ele gravou na tela ao vivo).
6. **As mesmas regras de parar transmissão do ao vivo** — é a **transmissão/streaming**: ela só se mantém
   **enquanto o cliente está acompanhando**. **Não há apagamento de trecho nesta regra.**

O que **já existe** e o que **falta**, item por item, está na tabela do `requirements.md` (com
arquivo:linha). Em resumo: os itens **3** (marcar/baixar) e parte do **1** (o seletor de câmera) já têm
base no código; os itens **4** e **6** não existem no player/acervo (a tela cheia hoje é só da grade ao
vivo); o item **2** depende da Fase 1 medir se a barra nativa está visível; o item **5** é reorganização de
tela + a retenção nova de 7 dias.

---

## Fase 1 — medir o que existe (nenhuma linha de código muda)

Sonda em **produção** (VPS `187.127.60.250:8085`, Chrome real, sessão de cliente), com o player aberto e o
trecho tocando, em **1366×768** e **1600×950**:

- **P0** — a **barra de controles** do `<video>` do player: existe, está **dentro da janela** e dá pausa?
  (é a vermelha do item 2).
- **P0** — o botão de **tela cheia** no player: confirmar que **não existe** (é a vermelha do item 4).
- **P1** — a **marcação de trecho**: o arraste marca, o botão "baixar o trecho" aparece e o pedido vai ao
  terra **sem sair da tela**?
- **P1** — **sair da tela com um pedido de HD em voo**: o envio do bordo **continua**? (é a vermelha do
  item 6 — a regra é parar o envio, não apagar nada).
- **P1** — o lado terra tem **algum prazo** para os trechos guardados? (hoje: nada — a D-04 estatui 7 dias).
- **P2** — a tela com **2+ catálogos**: quando o seletor `#hd-camera` aparece e o que ele mostra.
- **P2** — o **observador** (Petrobras): a tela dele não tem a tabela do cliente (por desenho) — confirmar.

**Prova:** `probe0195`-style, saída em arquivo; a tabela de medidas entra no `f1-medicao.md`.

## Fase 2 — as abas (item 5) e a escolha do que carregar (item 1)

- **P0** — **duas abas** na coleção de gravações do cliente: **"Gravado do HD"** (os trechos tirados do
  HD, com data/duração/tamanho e o botão de baixar) e **"Gravado ao vivo"** (o que ele gravou na tela ao
  vivo). A aba ativa é lembrada enquanto a tela estiver aberta.
- **P0** — **retenção de 7 dias** dos trechos de "Gravado do HD" (RF-09): o lado terra remove o que passou
  de 7 dias **ou** já foi baixado; o aviso na tela diz o prazo.
- **P1** — o **seletor de câmera** (item 1) com o **nome** do catálogo (não o tipo cru) e a caixa aparecendo
  quando o bordo publica **mais de uma** câmera gravada.
- **P2** — as **câmeras comuns** entram na lista **só se** o admin as puser no `LECSOR_HD_CAMERAS` do bordo
  (D-01) — o que exigir do bordo entra **só no próximo build presencial**.
- **P2** — o observador: a aba "ao vivo" não existe para ele (palco vazio por desenho); o seletor de câmera
  cobre o caso de ele ver muitas embarcações do mesmo tipo.

## Fase 3 — o player: pausa (2), trecho (3) e tela cheia (4)

- **P0** — **controles próprios** no player: play/pausa e ±10 s, sempre visíveis (D-02), movendo o `<video>`
  de verdade — o `currentTime` para na pausa.
- **P0** — o botão de **tela cheia** no player (item 4) — **vídeo + fita + controles** na janela (D-06),
  respeitando a regra de 25/11 (`app.js:509-512`).
- **P1** — o **"baixar o trecho"** acessível **sem rolar**: a marcação é na fita (D-03) e a faixa de ações
  fica à vista.
- **P2** — o rótulo do botão de baixar diz o que sai (o **trecho marcado** × o **bloco atual**).
- **P2** — a barra de controles **cabe na janela** também nos dois tamanhos da Fase 1 (a lição da 009).

## Fase 4 — as regras de parada (item 6)

- **P0** — a tela de Gravações ganha **batimento** (como a tela ao vivo) enquanto há **pedido de HD em
  voo**; parar de bater (aba escondida, tela fechada, sem rede) **para o envio** do bordo.
- **P0** — **sair da tela** para o pedido em voo — a mesma regra do botão "sair" do ao vivo
  (`pararTransmissao`, `app.js:2222-2227`), agora para os pedidos de trecho.
- **P1** — a **janela de 60 s sem batimento** do ao vivo (`app.js:2229-2235`) vale também para o pedido de
  trecho: some o acompanhamento, some a transmissão. **Nada é apagado** (D-05).
- **P2** — o `beforeunload`/`pagehide` (hoje só para a gravação do cliente) cobre o pedido de trecho.
- **P2** — o observador segue só-leitura (não há pedido dele a parar além do próprio trecho que pediu).

## Fase 5 — provas e publicação

- **P0** — os e2e da tela (abas + carga + retenção, controles do player, trecho marcado, saída) verdes nas
  **duas** janelas; a **regressão inteira** (hoje 87 provas) verde.
- **P1** — a prova do **prazo de 7 dias** (o trecho vivo e o vencido) medida no lado terra.
- **P1** — o `audit.md` da 012 com o 🟢 CONFIRMED e a matriz requisito→prova.
- **P2** — **publicação**: deploy do lado terra (a tela é do terra — **o app de captura não é tocado**, ele
  está congelado), bump da rodada, release no GitHub, nota no vault. Se a D-01 mexer no `LECSOR_HD_CAMERAS`,
  a mudança do bordo entra **só no próximo build presencial**.
- **P2** — limpar as sondas e os arquivos temporários da rodada.

---

## Respostas do dono (02/12/2026) — fecham as dúvidas

**D-01** item 1 — **"se o admin puser no bordo"**: as câmeras comuns entram só por decisão do admin no
bordo; a lista mostra o nome do catálogo.
**D-02** item 2 — **botão nosso** de play/pausa.
**D-03** item 3 — marcar **na fita**.
**D-04** item 5 — a aba é **"Gravado do HD"** = os trechos tirados do HD; ficam no terra **7 dias ou até o
download**.
**D-05** item 6 — **não é apagar**: é a **transmissão** — só se mantém o streaming enquanto o cliente está
acompanhando.
**D-06** item 4 — tela cheia **vídeo + fita + controles**.

**Ao aprovar, eu executo as 5 fases em ordem** (o item aprovado = implementar + provar + publicar), com
commit e push separados e o pipeline do Reversa em cada mudança.
