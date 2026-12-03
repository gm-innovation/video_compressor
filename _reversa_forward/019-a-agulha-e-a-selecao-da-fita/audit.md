# 019 — Auditoria da rodada 0.52.0 (a agulha e a seleção da fita)

**Método:** a prova sobe o **lado terra publicado** (API local + banco + pasta do HD próprios, blocos semeados em
volta do **agora**) e mede no **navegador real** (Chromium dirigido) o desalinhamento entre o **ponto do ponteiro** e
o **ponto desenhado** (a agulha e cada borda da faixa), além da **posição da fita** antes e depois de o trecho abrir.
Nada é declarado pronto sem a medição — a causa raiz foi medida por três sondas (022/023/024) **antes** de qualquer
patch.

## O que a rodada PROVA (MEDIDO 🟢)

| # | O que | Como foi medido | Resultado |
|---|---|---|---|
| 1 | A **agulha cai onde o dedo clica** (zoom de 20 min) | clique em 6 frações do campo × o `x` desenhado da agulha, em 1366×768 e 1920×1080 | pior erro **0,8 px** (era ~22 px) 🟢 |
| 2 | A agulha cai onde o dedo clica (zoom de **5 min**, o mais apertado) | idem | pior erro **0,8 px** (era ~148 px) 🟢 |
| 3 | As **duas bordas da faixa** caem onde o dedo arrastou | 3 arrastes por tamanho × o `x` de cada borda da faixa marcada | pior erro **0,8 px** (era ~146 px; e o arrasto curto não marcava) 🟢 |
| 4 | A **fita não se mexe** quando o trecho abre | `top` da fita antes × depois do clique | **Δ 0,0 px** (era **+475 px**) 🟢 |
| 5 | Com o trecho aberto, o **arrasto seguinte marca** | arraste na fita com o player tocando → `S.selecao` | marca a seleção 🟢 |
| 6 | O **balão da agulha** mostra o segundo | leitura do balão | `hh:mm:ss` 🟢 |
| 7 | A **régua e o zoom** continuam na tela e a tela **não rola** | presença dos elementos + `scrollTop` | ok 🟢 |
| 8 | **Sem erro de JS** na jornada | captura de `console`/`pageerror` | nenhum 🟢 |
| 9 | Prova **VERMELHA** antes | a mesma prova com o `git stash` de `app/app.js` + `app/index.html` + `fronts/vms.css` | **19 falhas** (`scratch/019-vermelho.log`) 🟢 |
| 10 | A prova **verde** depois | `python tests/e2e-a-agulha-e-a-selecao-da-fita.py` | **TUDO VERDE** (`scratch/019-verde.log`) 🟢 |
| 11 | As provas **antigas** que tocam a fita **não regrediram** | `e2e-pagina-unica-de-gravacoes`, `e2e-play-do-trecho-e-seletor-sem-digitar`, `e2e-agulha-de-segundo-e-fita-abaixo-do-player` | todas **OK** 🟢 |
| 12 | A **regressão inteira** | `python tools/regressao-0130.py` | **TUDO VERDE (95 provas)** — 94 → 95 🟢 |

## Duas regressões encontradas pelo próprio método (e corrigidas ANTES de fechar)

O método Reversa **pegou duas quebras que eu mesmo introduzi** e que só apareceram porque a regressão antiga roda
inteira:

* **R-1 — o limiar fixo de 4 px quebrava o arrasto no zoom de 24 h.** `e2e-pagina-unica-de-gravacoes` arrasta
  **4 min** no zoom de 24 h — que são **3 px** (1 min = 0,75 px lá). Com o limiar fixo de 4 px, o arrasto **parou de
  marcar**. **FIX:** o limiar passa a ser o **menor entre 1 minuto e 4 px** — fino nos zooms apertados (o caso do
  dono) e preservando o arrasto curto que **já** funcionava no zoom de 24 h.
* **R-2 — o `Math.floor` do bloco escolhia o bloco ANTERIOR com 1 px de erro.** Trocar o `Math.round` do bloco por
  `Math.floor` (o "bloco que contém o cursor") fazia o clique no **início** do bloco (`e2e-play-do-trecho…`) cair no
  bloco anterior — o `x` é pixel inteiro e erra ~1 px para menos. **FIX:** o bloco volta ao **mais próximo**
  (`Math.round`); a precisão da 019 é da **agulha** e das **bordas**, não do bloco tocado.

* **R-3 — a borda fracionária carregava a sujeira sub-segundo do pixel.** O ponteiro do navegador anda no **pixel
  inteiro**, então a conversão px→minuto entregava `selecao.de = 762,0000002` onde o teste antigo mede
  `selecao.de − 1 <= minuto` (esperando `762,0` exato) e o `e2e-a-tela-de-gravacoes-como-o-dono-pediu` lê o tamanho
  do trecho pelo rótulo (`ceil(ate) − floor(de)` dava **10 min** para um trecho de **8 min**). **FIX:** o
  `minutoDoEvento` passa a devolver o valor **ao segundo** (`Math.round(m * 60) / 60`) — que devolve o **inteiro
  exato** quando o clique cai no minuto cheio e mantém a precisão que o dono pediu (o balão mostra `hh:mm:ss`).

Nenhuma das três foi "contornada" mexendo em prova antiga: as provas antigas ficaram **como estavam** e o código é
que foi corrigido.

## GAP (assumido, não é sucesso)

* **A janela do dono.** A bancada prova o comportamento na tela real (API + banco próprios + Chromium). A rodada só
  fecha com o dono abrindo a **fita dele** e clicando — Fase 5 do plano, **aberta**.
* **O bordo não foi tocado.** O app de captura está **congelado** até a ida presencial; a rodada mudou **só** o lado
  terra (`app/`, `fronts/`). O `ground/api.py` **não** mudou nesta rodada.
* **A API de `S.*` como prova.** A prova lê o estado do app (`S.cursor`, `S.selecao`, `S.janela`) e a geometria dos
  elementos — ela mede a tela de verdade, mas a "verdade" do cursor é a do próprio app. A conferência humana (o dono)
  continua sendo a palavra final.
* **Zooms medidos.** Foram provados o **padrão (20 min)** e o **mais apertado (5 min)**; os outros degraus de zoom não
  foram varridos um a um (o mesmo código governa todos).

## Riscos que NÃO se confirmaram

* **R1 — a seleção "sair do arredondamento" quebrar o pedido ao bordo:** não aconteceu. `minutosDaSelecao` continua
  devolvendo um **inteiro de blocos** (`ceil(ate) − floor(de)`), agora **cobrindo** a marcação — o bordo segue
  recebendo blocos de 60 s.
* **R2 — o palco vazio "comer" o espaço do player:** não aconteceu. O palco vazio ocupa **o mesmo lugar** que o cheio
  (é o que impede a fita de andar); a altura mínima é de 150 px e ele foi medido nos dois tamanhos de tela.
* **R3 — o bloco tocado mudar depois das bordas fracionárias:** não aconteceu — o bloco continua o **mais próximo**
  do cursor (R-2 acima explica por quê).
