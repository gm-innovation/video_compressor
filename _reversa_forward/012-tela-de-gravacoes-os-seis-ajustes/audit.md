# 012 — auditoria: a tela de GRAVAÇÕES e os seis ajustes

**Data:** 02/12/2026 · **Versão:** 0.45.0 · **Estado:** 🟢 CONFIRMED (com 🔴 de processo, §5)

## 1) O que foi entregue

Os seis ajustes que o dono pediu na tela de Gravações do CLIENTE (lado terra), depois de responder as seis
dúvidas de 02/12/2026 (D-01…D-06) e de aprovar o plano e o mockup. A rodada é **só do lado terra**: o app de
captura não é tocado (está congelado até a próxima ida presencial, com build novo + pendrive).

## 2) Requisito → código → prova

| requisito | onde ficou | prova |
|---|---|---|
| **Item 1** o seletor nomeia o catálogo (não o tipo cru) | `app/app.js` (`preencherSeletorDeCamera()`) | e2e 012 §1: "as opções trazem o nome do catálogo" e "NÃO mostram o tipo cru" |
| **Item 2** botão NOSSO de play/pausa | `app/app.js` (`data-papel="play"`) | e2e 012 §2/4: o botão existe e o `currentTime` PARA de verdade |
| **Item 3** marcar o trecho na fita | já existia (`app.js:1366-1416`); a fita passou para dentro da janela | e2e 009 (a fita viva) + `e2e-play-do-trecho-e-seletor-sem-digitar.py` |
| **Item 4** tela cheia da JANELA (vídeo + fita + controles) | `app/index.html` (`#hd-janela-player`), `app/app.js` (`data-papel="cheia"`), `fronts/vms.css` | e2e 012 §2/4: a tela cheia é a `.janela` e ela leva a fita |
| **Item 5** duas abas, cada uma com a sua lista | `app/index.html` (`#grav-abas`, `#grav-lista-hd`, `#grav-lista-vivo`), `app/app.js` | e2e 012 §5: cada lista vive DENTRO da aba e a troca esconde a outra |
| **Item 6** sair da tela para a TRANSMISSÃO do HD (sem apagar o trecho) | `ground/api.py` (`POST /api/hd/cancelar`), `app/app.js` | e2e 012 §6: o pedido em voo vira `cancelado` **e** o trecho em terra não é apagado |
| **RF-09** o "guarda até" (7 dias ou o download) na lista do HD | `app/app.js` | e2e 012 §5: a aba do HD abre com o trecho e o "guarda até" |
| **A prova vermelha antes da correção** | `tests/e2e-os-seis-ajustes-da-tela-de-gravacoes.py` (270 l.) | **14 de 17 falhavam**; publicado em `e3fb4e0` |

## 3) O vermelho medido e o verde depois

| momento | e2e da 012 | o que estava vermelho |
|---|---|---|
| antes (prova vermelha, `e3fb4e0`) | **14 falhas / 17** | abas, listas dentro das abas, controles próprios, tela cheia da janela, cancelamento |
| depois da implementação | 16 OK / 1 falha | a tela cheia: o teste lia `document.fullscreenElement` **de forma síncrona**, e `requestFullscreen()` é assíncrono |
| fecho | **17 OK / 17** — `OK — os seis ajustes da tela de Gravacoes estao no ar (0.45.0)` | — |

## 4) A regressão que a rodada mexeu

| teste | antes | depois |
|---|---|---|
| `tests/test-camera-na-fita.py` | verde | verde |
| `tests/test-catalogo-por-camera.py` | verde | verde |
| `tests/test-qualidade-na-fita.py` | verde | verde |
| `tests/e2e-play-do-trecho-e-seletor-sem-digitar.py` | verde | verde |
| `tests/e2e-gravacoes-cabe-na-tela.py` (009) | verde | **vermelho** (a fita e o controle do vídeo caiam FORA da janela, em 1366×768 e 1600×950) → corrigido em `fronts/vms.css` → **verde** |

A causa do vermelho do 009: a janela nova (`#hd-janela-player`) não era uma coluna flexível, então as regras
de `flex` que valiam no layout antigo deixaram de se aplicar e a fita descia para fora da tela. O e2e do 009
pegou exatamente o que ele existe para pegar.

## 5) Julgamento honesto

- 🟢 **CONFIRMED** — os seis itens estão no código e cada um tem verificação que fica vermelha se o código
  voltar atrás (o e2e mede o DOM, o `currentTime`, o `document.fullscreenElement` e o estado do pedido no
  banco).
- 🔴 **GAP DE PROCESSO (o que este audit registra)** — o estágio `coding` **não** foi executado pelo agente
  `reversa-coding`. Por ordem do dono (*"contorne essa situação, preciso do claude code codando"*), a
  codificação saiu de um **despacho direto do Claude Code**. Os artefatos `requirements.md` → `roadmap.md` →
  `actions.md` → este `audit.md` foram escritos **depois** do código, para registrar a rodada no Reversa (a
  ordem do dono em 02/12/2026: *"tudo precisa passar por ele"*). A prova vermelha **é** anterior à correção —
  isso não foi invertido.
- 🔴 **→ 🟢 — A REGRESSÃO INTEIRA FICOU VERMELHA E FOI FECHADA — 7 testes** que passavam antes da rodada (`e2e-o-player-nao-vaza-de-tela`,
  `e2e-pagina-unica-de-gravacoes`, `e2e-tela-cheia-e-pausa`, `e2e-janela-ao-sair-da-tela`,
  `e2e-dashboard-de-verdade-e-card-compacto`, `e2e-tamanho-fixo-dashboards-e-telemetria`,
  `e2e-imagem-da-grade-nao-corta`), medidos um a um. Causa-raiz: o wrapper do player nasceu com `class="janela"`,
  que **já era** a classe da célula da grade. Mais grave que o defeito: o `roadmap.md` §10 marcava
  `- [X] Regressão inteira verde` **antes** de a regressão rodar (caixa corrigida em 02/12/2026). **Enquanto a
  regressão não fechar verde, o estado honesto desta rodada é 🔴 GAP, não 🟢 CONFIRMED** — a marcação do §2 é
  sobre os seis ajustes (que a prova da 012 mede), não sobre a rodada.
  **FECHADO em 02/12/2026:** a regressão voltou em **TUDO VERDE, 88 provas** (a prova da 012 entrou na lista do
  `tools/regressao-0130.py`) e os 7 voltaram um a um — o vermelho acima fica registrado como **o que foi medido**,
  não como estado atual. O conserto está em `2eb41ed` e a rodada foi publicada (release `v0.45.0`, id 466349722).
- 🔴 **A ORDEM FOI INVERTIDA — decisão do dono, 02/12/2026:** *"precisa passar tudo pelo reversa antes de comecar
  a codar"*. Daqui em diante, `requirements` → `clarify` → `plan` → `to-do` fecham **antes** da primeira linha de
  código; `coding` só depois disso (ainda que por despacho externo, tipo Claude Code) e `audit` só **depois de
  medir** — caixa não medida não é marcada.
- 🟡 **INFERRED** — o "guarda 7 dias" (RF-09) é verificado na TELA (o rótulo "guarda até"); a expiração de
  fato, que é do lado terra, não é medida nesta rodada.
- 🔴 **GAP** — nada foi provado em embarcação: a rodada é do terra e a 0.45.0 ainda não foi publicada.

## 6) O que fica registrado para a próxima rodada

- Toda rodada nova entra pelo Reversa **antes** do código (`requirements` → `clarify` → `plan` → `to-do` →
  `coding` → `audit` → `sync`), com o `.reversa/active-requirements.json` avançado no fecho — ele estava
  parado na **009** quando esta auditoria começou.
