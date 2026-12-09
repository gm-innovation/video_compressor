# 044 — a grade num ícone só, o "IA · Análises" fora e o Destacar/Tela cheia no player (requirements)

**Dono (09/12/2026, verbatim):** *"esses números de quantidade de players, podemos substituir po um ícone
de grade, ao clicar nele altera a quantidade de players e a grade também muda"* · *"IA-Análises não vamos
utilizar por enquanto, pode remover"* · *"Destacar e Tela Cheia deve ser apenas um botãozinho no player,
como já tem o ver em tela cheia"* (com 3 recortes da barra: `Automático 2×2 3×3 4×4` · `IA · Análises` ·
`Destacar | Tela cheia`) · *"aprovado"*.

**Escala:** 🟢 CONFIRMED (medida no código de verdade, 09/12/2026) · 🟡 INFERRED · 🔴 GAP.

## O que a medição mostrou (working tree, 09/12/2026)

| # | O que | Medido | Onde | Escala |
|---|---|---|---|---|
| 1 | A barra da tela `visualizar` é o `#controles`, e nela estavam: `#embarcacao`, Ligar/Desligar todas (043), `#btn-auto` + `[data-layout="2"\|"3"\|"4"]`, `#btn-ia`, `#btn-destaque`, `#btn-cheia` | — | `app/index.html:61-76` | 🟢 |
| 2 | O estado da grade é `S.auto` (**default `true`**) + `S.layout` (**default `3`**) + `S.pagina` | `layout: 3, auto: true` | `app/app.js:5` | 🟢 |
| 3 | `porPagina()` = **Automático** → 2 (≤4 câmeras), 3 (≤9), 4 (10+); **manual** → `S.layout`. A página é `n×n` players | `paginas()`, `camerasDaPagina()` | `app/app.js:219-229` | 🟢 |
| 4 | A grade monta `g1`/`g2`/`g3`/`g4` por `n` — **`n = 1` já existe e é inalcançável pela barra** | `n === 1 ? 'g1' : …`; `grade.dataset.cols` | `app/app.js:365-367` | 🟢 |
| 5 | Os handlers: `[data-layout]` → `S.auto=false; S.layout=<n>`; `#btn-auto` → `S.auto=true`; `#btn-ia` alterna `S.ia`; `#btn-destaque` → `abrirDestaque(...)` (1 a 4); `#btn-cheia` → `alternarTelaCheia($('palco'))` | — | `app/app.js:3180-3210` | 🟢 |
| 6 | `S.ia` **já nasce `false`**, e o desenho das caixas volta cedo sem ele | `ia: false`; `if (!S.ia) return;` | `app/app.js:5,700` | 🟢 |
| 7 | O **player já tem o botãozinho** que o dono cita: o `⤢` de cada quadro abre o destaque de 1 câmera | `_icone(bD, '⤢', 'Ver esta câmera em destaque (tela cheia)')`; `bD.onclick = () => abrirDestaque([c.id])` | `app/app.js:462-468` | 🟢 |
| 8 | O duplo clique na janela faz o mesmo (e o `ondblclick` do `<video>` põe a janela em tela cheia) | `jan.ondblclick`; `alternarTelaCheia(jan)` | `app/app.js:403,469` | 🟢 |
| 9 | O **destaque** (1 a 4) tem barra própria ("Tela cheia do destaque" / "Voltar à grade") e é alcançado pelo `⤢`, pelo duplo clique **e** pela barra | `abrirDestaque` / `fecharDestaque` | `app/app.js:536-598` | 🟢 |
| 10 | O **observador** (tipo 4) escondia o `#btn-ia`, os `[data-layout]` e o `#btn-destaque`, e renomeava o `#btn-auto` para "Radar ao vivo" | `abrirObservador()` | `app/app.js:120-123` | 🟢 |
| 11 | `atualizarSeloIA()` **só pintava o rótulo do `#btn-ia`** (`IA · Análises (N câmeras)`) — o selo da tela vem do `desenharCaixas` | `const b = $('btn-ia'); if (!b) return;` | `app/app.js:750-757` | 🟢 |
| 12 | Quatro provas apontavam para os controles que saem | `#btn-ia` (fronts, marcas); `#btn-destaque` (tela-cheia-e-pausa); `[data-layout]` (grade-do-cliente) | `tests/e2e-fronts.py:147`, `tests/e2e-marcas.py:129`, `tests/e2e-tela-cheia-e-pausa.py:159`, `tests/test-grade-do-cliente-nao-corta-o-topo.py:152` | 🟢 |

## O pedido, decomposto

1. **Um botão de grade no lugar dos quatro números** (Decisão A). Um clique = o **próximo** modo, na ordem
   de hoje: **Automático → 2×2 → 3×3 → 4×4 → volta**. Cada modo mantém o comportamento de antes (o manual
   reinicia a seleção; o Automático não).
2. **O modo atual fica visível** (Decisão B): o ícone vem com o rótulo do modo ao lado (`▦ Automático`).
3. **O "IA · Análises" sai da tela** (Decisão C): sai o botão e o handler; o caminho de analytics fica
   **dormente** — `S.ia` continua `false` e `desenharCaixas` continua guardado por ele.
4. **"Destacar" e "Tela cheia" saem da barra** (Decisão D): o destaque/tela cheia de **uma** câmera já vive
   no `⤢` do próprio quadro (e no duplo clique). O `abrirDestaque`/`alternarTelaCheia` **não** saem — o
   destaque continua existindo e o "Destacar 1 a 4 da barra" é a única porta que fecha.

## Critérios de aceite (o que a prova tem de mostrar)

- **A** a barra **não** tem mais `#btn-auto`, `[data-layout]`, `#btn-ia`, `#btn-destaque` nem `#btn-cheia`
  (e não diz "Análises", "Destacar" nem "Tela cheia").
- **B** há **um** `#btn-grade`; cada clique avança o modo e o **rótulo** + o **`data-cols` da grade**
  acompanham: Automático → 2×2 → 3×3 → 4×4 → Automático.
- **C** o `⤢` do quadro abre o destaque de **1** câmera (a tela cheia da câmera vive no player).
- **D** a tela abre **sem erro de JavaScript**.
- **E** as provas de geometria das grades 2/3/4 (que antes clicavam nos quatro botões) continuam passando
  pela porta única, e as provas de IA continuam medindo o que o botão fazia (ligando o estado na mão).

## Fora de escopo (não muda)

O servidor, o teto (por câmera, vazio = sem limite), o batimento de 60 s, o "Ligar/Desligar todas" (043), a
paginação, a montagem da grade (proporção/imagem inteira), a tela do destaque, o módulo de analytics (fica,
dormente) e a tabela de analytics.
