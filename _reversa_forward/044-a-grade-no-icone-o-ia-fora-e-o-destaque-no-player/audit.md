# 044 — audit (a prova, vermelho→verde, e a regressão)

## 1. A prova do dono — `tests/e2e-grade-no-icone-e-cabecalho-limpo.py` (nova)

Navegador de verdade (Playwright/Chromium), API de prova num banco temporário, cliente de demonstração.
**22 checagens, 0 falhas.**

- **A** a barra não tem mais `#btn-auto`, `#btn-ia`, `#btn-destaque`, `#btn-cheia` nem `[data-layout]`
  (0 de cada) e não diz "Análises"/"Destacar"/"Tela cheia"; e o `#btn-grade` está lá (1).
- **B** o botão abre em **Automático** e cada clique avança: `2×2` → `3×3` → `4×4` → `Automático`, com o
  **rótulo** e o **`data-cols` da grade** acompanhando (3 → 2 → 3 → 4 → 3, a automática do seed tem 3).
- **C** há 1 botão de destaque por quadro (**8**) e o `⤢` abre o destaque com **1** janela.
- **D** o estado dormente da IA ainda **liga por dentro** (`S.ia = true` + `desenharCaixas`) — é exatamente o
  que as provas de IA passaram a fazer (o botão saiu).
- **E** nenhum `pageerror` em toda a prova.

### Vermelho → verde (a regra do Reversa)

| | comando | resultado |
|---|---|---|
| **VERMELHO** | `git stash push -- app/app.js app/index.html fronts/vms.css` + a prova | **9 FALHAS** (os 5 controles ainda existem, a barra ainda diz "Análises"/"Destacar"/"Tela cheia", não há `#btn-grade`) + **quebra** ao procurar `#btn-grade-modo` |
| **VERDE** | `python tests/e2e-grade-no-icone-e-cabecalho-limpo.py` | **22 ok, 0 falhas** |

## 2. As 4 provas da porta antiga (adaptadas)

| prova | o que mudou | resultado |
|---|---|---|
| `tests/test-grade-do-cliente-nao-corta-o-topo.py` | o laço das grades 2/3/4 clica o `#btn-grade` (4 portas → 1) e confere o rótulo | **9/9 ok** (3 tamanhos × 3 grades) |
| `tests/e2e-tela-cheia-e-pausa.py` | o destaque abre pelo `⤢` do quadro | **20 ok · 2 FALHA — PRÉ-EXISTENTES** (ver §3) |
| `tests/e2e-fronts.py` | "pílula de IA presente" → **ausente**; o estado liga na mão | **bloqueada pelo ambiente** (ver §4) |
| `tests/e2e-marcas.py` | o clique no `#btn-ia` → `evaluate(S.ia = true)` | **bloqueada pelo ambiente** (ver §4) |

## 3. Regressão (`scratch/reg044/roda.sh`) — todo vermelho conferido contra o HEAD

Verde: `test-a-troca-de-camera-avisa`, `test-camera-na-fita`, `test-fita-continua`, `test-qualidade-na-fita`,
`test-o-botao-ligar-todas-a-carteira` (a 043 segue de pé), `test-instalador-plug-and-play`,
`e2e-observador-do-radar` (o observador — que eu mexi), `e2e-grade-usa-todo-o-palco-e-menu`,
`e2e-imagem-da-grade-nao-corta`, `e2e-ligam-todas-as-cameras`, `e2e-o-player-nao-vaza-de-tela`.

Vermelho **pré-existente** (o mesmo no HEAD, com o código E o teste originais — `diff` idêntico):

| prova | falhas | no HEAD |
|---|---|---|
| `test-ponte-do-lado-terra` | 1 — "quem sou eu vem do lado terra (a sessão é de lá)" | **idêntico** |
| `e2e-imagem-sem-faixa-preta` | 3 — a renovação da transmissão ("as duas câmeras entraram no ar"; a contagem vem `[]`) | **idêntico** (a geometria da grade passa toda) |
| `e2e-tela-cheia-e-pausa` | 2 — a contagem no destaque (mostra "· sem limite", da rodada 042) | **idêntico** |

## 4. Lacuna declarada (🔴 GAP, honesta)

`e2e-fronts` e `e2e-marcas` **não chegam** às linhas que eu mudei neste desktop: os dois quebram antes, no
menu do admin/cliente (o seed de demonstração não tem `data-tela="marcas"` nem "Relatórios") — é limitação
de ambiente, a mesma que já existia antes desta rodada. O `evaluate` que eu coloquei nos dois é **exatamente**
o que a prova nova exercita em (D): `S.ia = true; S.cameras.forEach((c) => desenharCaixas(c.id))` roda sem
erro. Ainda assim: **quando o ambiente tiver o seed cheio, os dois precisam ser rodados de novo.**

## 5. Escala do veredito

- 🟢 **CONFIRMED** — a barra limpa, o ciclo do botão (rótulo + grade), o destaque no quadro e o estado
  dormente da IA (a prova nova, 22/22) e a regressão verde acima.
- 🟢 **CONFIRMED** — o observador: o `e2e-observador-do-radar` passa com o `#btn-grade` oculto no tipo 4.
- 🟡 **INFERRED** — `e2e-fronts`/`e2e-marcas` (a parte de IA): validados pela prova nova (D), não rodados
  até o fim aqui.
- 🔴 **GAP** — nenhum defeito novo conhecido. Fica a dívida pré-existente das 3 provas do §3.
