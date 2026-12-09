# Plano — grade num ícone só, fora o "IA · Análises", e Destacar/Tela cheia no player (rodada 044)

**Status: APROVADO E EXECUTADO** (09/12/2026 — o dono disse *"aprovado, esquece o teto, está tudo certo"*;
a rodada 044 foi implementada, provada e fechada — ver
`_reversa_forward/044-a-grade-no-icone-o-ia-fora-e-o-destaque-no-player/audit.md`).

## O pedido (dono, verbatim, 09/12/2026)

> *"esses números de quantidade de players, podemos substituir po um ícone de grade, ao clicar nele altera
> a quantidade de players e a grade também muda"* · *"IA-Análises não vamos utilizar por enquanto, pode
> remover"* · *"Destacar e Tela Cheia deve ser apenas um botãozinho no player, como já tem o ver em tela
> cheia"* (com 3 recortes da barra: `Automático 2×2 3×3 4×4` · `IA · Análises` · `Destacar | Tela cheia`).

## O que foi medido (no código, hoje)

| # | O que | Medido | Onde |
|---|---|---|---|
| 1 | A barra da tela "Transmissões ao vivo" (`#controles`) tem, nesta ordem: `#embarcacao`, Ligar/Desligar todas (043), **`#btn-auto` (Automático) + `[data-layout="2"\|"3"\|"4"]`**, **`#btn-ia`**, **`#btn-destaque`**, **`#btn-cheia`** | — | `app/index.html:61-76` |
| 2 | O estado da grade é `S.auto` (**default `true`**) + `S.layout` (**default `3`**) + `S.pagina` | `layout: 3, auto: true` | `app/app.js:5` |
| 3 | `porPagina()` = **Automático** → 2 (até 4 câmeras), 3 (até 9), 4 (10+); **manual** → `S.layout`. A página é `n × n` players | `paginas()`, `camerasDaPagina()` | `app/app.js:219-229` |
| 4 | A grade monta `g1`/`g2`/`g3`/`g4` por `n` — **`n = 1` já existe e é inalcançável pela barra** (a barra só oferece 2/3/4) | `n === 1 ? 'g1' : …` | `app/app.js:366-372` |
| 5 | Os handlers: `[data-layout]` põe `S.auto=false; S.layout=<n>`; `#btn-auto` põe `S.auto=true`; `#btn-ia` alterna `S.ia`; `#btn-destaque` → `abrirDestaque(selecionadas)` (1 a 4); `#btn-cheia` → `alternarTelaCheia($('palco'))` | — | `app/app.js:3180-3210` |
| 6 | `S.ia` **já nasce `false`**, e o desenho das caixas volta cedo sem ele: `if (!S.ia) return;` | `ia: false` | `app/app.js:5,702` |
| 7 | O **player já tem o botãozinho** que o dono cita: `⤢` → `abrirDestaque([c.id])` (e o duplo-clique na janela faz o mesmo; o `ondblclick` do vídeo faz a tela cheia da janela) | `_icone(bD, '⤢', 'Ver esta câmera em destaque (tela cheia)')` | `app/app.js:462-468` |
| 8 | O **destaque** (1 a 4 câmeras) tem barra própria com "Tela cheia do destaque" e "Voltar à grade" | `abrirDestaque` / `fecharDestaque` | `app/app.js:536-598` |
| 9 | O **observador** (tipo 4) esconde o IA, os `[data-layout]` e o Destacar, e renomeia o `#btn-auto` para "Radar ao vivo" | `abrirObservador()` | `app/app.js:117-124` |
| 10 | Testes que **furam** com a mudança (todos apontam para ids/atributos de hoje) | `#btn-ia` (fronts, marcas), `#btn-destaque` (tela-cheia-e-pausa), `[data-layout="n"]` (grade-do-cliente) | `tests/e2e-fronts.py:147`, `tests/e2e-marcas.py:129`, `tests/e2e-tela-cheia-e-pausa.py:159`, `tests/test-grade-do-cliente-nao-corta-o-topo.py:152` |

## Fases

### Fase 1 — a grade num ícone só (P0)

- **T1.1** `app/index.html`: **saem** os 4 botões (`#btn-auto` + os três `[data-layout]`) e **entra UM**
  `#btn-grade` — ícone de grade + o modo atual ao lado (ex.: `▦ Automático` / `▦ 2×2`), título
  *"Grade de vídeo — clique para trocar (agora: Automático)"*.
- **T1.2** **Um clique = o próximo modo**, na ordem **Automático → 2×2 → 3×3 → 4×4 → volta a Automático**;
  a cada troca, `S.pagina = 1`, `S.selecionadas = todas` e `desenharVisualizar()` (a grade muda na hora,
  como hoje). O rótulo do botão diz o modo atual (o estado não fica escondido no ícone).
- **T1.3** O observador (tipo 4) **continua sem a grade**: o `#btn-grade` fica oculto para ele (hoje os
  `[data-layout]` são escondidos; o `#btn-auto` vira "Radar ao vivo" — com o botão único, ele passa a ser
  **oculto** no observador, e o "Radar ao vivo" já é o nome da tela).

### Fase 2 — fora o "IA · Análises" (P0)

- **T2.1** `app/index.html`: **sai** o `#btn-ia`.
- **T2.2** `app/app.js`: saem o handler do `#btn-ia` (`S.ia = !S.ia`) e a chamada de `atualizarSeloIA()` no
  ciclo; o resto do caminho de analytics (caixas, selo, `S.ia`) **fica no lugar, dormente** — `S.ia` é
  `false` por padrão e `desenharCaixas` volta cedo sem ele (medido: `app.js:702`). Volta a ligar é
  reintroduzir o botão (uma linha).
- **T2.3** YAGNI explicito: **não** apagar o módulo de analytics nem a tabela — a remoção é da **tela**, não
  do produto.

### Fase 3 — Destacar e Tela cheia só no player (P0)

- **T3.1** `app/index.html`: **saem** o `#btn-destaque` e o `#btn-cheia` da barra.
- **T3.2** Fica **o botão do próprio player** (o `⤢` de `app/app.js:462-468`), que já faz "ver esta câmera
  em destaque" → **tela cheia de 1 câmera**, e o duplo-clique na janela (tela cheia da janela). Nada de
  botão novo no quadro: o que existe já é o que o dono pediu.
- **T3.3** O **destaque** (1 a 4) **não some**: ele continua sendo aberto pelo `⤢`/duplo-clique; o que sai é
  a porta da barra. A barra do destaque (com o "Tela cheia do destaque") fica como está.

### Fase 4 — a prova (P0)

- **T4.1** Novo `tests/e2e-grade-no-icone-e-cabecalho-limpo.py` (Playwright, navegador de verdade):
  (a) a barra **não** tem mais `Automático/2×2/3×3/4×4`, nem `IA · Análises`, nem `Destacar`, nem
  `Tela cheia`; (b) o `#btn-grade` **existe e cicla** — 4 cliques passam por Automático → 2×2 → 3×3 → 4×4 e
  o `data-cols` da grade muda junto (a prova lê `grade.dataset.escolhidas`); (c) o `⤢` do player **abre o
  destaque** de 1 câmera; (d) sem erro de JavaScript.
- **T4.2** **Rever os 4 testes** que apontam para os controles que saem:
  `e2e-fronts.py` (tira o "pílula de IA presente"), `e2e-marcas.py` (troca o clique no `#btn-ia` pelo que
  ele habilitava — **confirmar o que a prova queria medir**), `e2e-tela-cheia-e-pausa.py` (o destaque passa
  a ser aberto pelo `⤢` do quadro) e `test-grade-do-cliente-nao-corta-o-topo.py` (o clique passa a ser no
  `#btn-grade`, lendo o modo pelo rótulo/data-attribute).
- **T4.3** **Reversa** da rodada (requirements → clarify → plan → to-do → coding → audit → sync) e
  **prova vermelho→verde** antes de qualquer commit; deploy na VPS (`app/index.html` + `app/app.js`) com
  backup `*.antes-044` e hash conferido.

## Decisões que precisam do "aprovado" (com a minha recomendação)

- **A) O que o ícone percorre?** — **Recomendado:** os **quatro modos de hoje**, na ordem **Automático →
  2×2 → 3×3 → 4×4 → Automático** (nada de comportamento novo; o "Automático" é o padrão e continua
  existindo). *Alternativa, se o dono quiser "quantidade de players" ao pé da letra:* incluir o **1×1 (1
  player)** como primeiro passo depois do Automático — o código já sabe montar `g1`, é 1 linha.
- **B) O modo atual fica visível no botão?** — **Recomendado:** **sim** — o ícone vem acompanhado do modo
  atual (`▦ Automático`, `▦ 3×3`). Só o ícone esconderia em que modo o cliente está.
- **C) O "IA · Análises" some só da tela, ou vai embora do código?** — **Recomendado:** **some da tela**
  (botão + handler); o caminho de analytics fica **dormente** e volta fácil. Apagar o módulo/tabela é outra
  conversa (e o dono disse "por enquanto").
- **D) O "Destacar 1 a 4 câmeras" da barra some de vez?** — **Recomendado:** **sim, mas a função fica** —
  o `⤢` do quadro (e o duplo-clique) já abre o destaque de 1 câmera, que é o caso de uso real. Se o dono
  quiser continuar destacando 2 a 4 de uma vez, isso é uma decisão dele (hoje só a barra fazia isso).

## Riscos e o que NÃO muda

- **Não muda:** o servidor, o teto (por câmera, vazio = sem limite), o batimento de 60 s, o "Ligar/Desligar
  todas" (043), a paginação, a montagem da grade (proporção/imagem inteira) e a tela do destaque.
- **Risco 1:** o modo da grade deixa de ser "um clique por opção" e passa a ser "N cliques" — mitigado pelo
  rótulo que diz o modo atual.
- **Risco 2:** 4 provas de tela existentes quebram por desenho — elas **entram no escopo** (Fase 4), não é
  regressão nova.

## Pendências abertas (NÃO fazem parte deste plano)

1. **O teto por câmera (o print do dono, 09/12/2026).** A tela do admin recusa o `teto_s` com *"fora da
   faixa do produto (0 = sem limite, ou 60 a 7200 s)"* e o banco da VPS **não tem nenhum `teto_s` por
   câmera** — só o `'900'` legado com `camera_id=''`. Medido até agora: a tela do admin manda
   `Math.round(minutos × 60)` (o E2E `e2e-qualidade-e-teto-em-empresas.py` prova que 50 min → 3000 s grava);
   falta o **valor exato** que o dono digitou para fechar a causa. Vira a rodada seguinte, com o Reversa.
2. **Teste do dono** na 041 e na 042/043 (telas do admin e do cliente).
3. **Republicar o teto por câmera na `bancada`** (o `'900'` legado não vale mais).
