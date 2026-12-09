# 044 — actions (arquivo por arquivo)

## `app/index.html`

- **Sai** (linhas 69-75): `#btn-auto` ("Automático"), os três `[data-layout="2"|"3"|"4"]` (2×2/3×3/4×4),
  `#btn-ia` ("IA · Análises"), `#btn-destaque` ("Destacar") e `#btn-cheia` ("Tela cheia").
- **Entra**: `<button class="pil on" id="btn-grade" title="Grade de vídeo — clique para trocar (agora: …)">
  <span class="icone-grade"></span><span id="btn-grade-modo">Automático</span></button>` — o ícone + o rótulo
  do modo atual, com o comentário do dono.

## `app/app.js`

- **`abrirObservador()`** (121-124): a linha que escondia `#btn-ia`/`#btn-auto`/`[data-layout]`/`#btn-destaque`
  vira **uma**: `const bGrade = $('btn-grade'); if (bGrade) bGrade.classList.add('oculto');`.
- **Ciclo** (no lugar dos handlers de `[data-layout]`/`#btn-auto`): `MODOS_DA_GRADE`, `modoDaGrade()`,
  `pintarBotaoDaGrade()` e o `click` do `#btn-grade` — avança o modo, reinicia a seleção **só no manual**
  (como era), repinta o rótulo e chama `desenharVisualizar(); atualizarRodape();`.
- **Sai** o handler do `#btn-ia` (o `S.ia = !S.ia` + o repinte das caixas).
- **Sai** a chamada `atualizarSeloIA();` no ciclo do `visualizar` (linha 184).
- **Sai** a função `atualizarSeloIA()` (750-757) — ela **só** escrevia no `#btn-ia`.
- **Saem** os handlers de `#btn-destaque` e `#btn-cheia`. **Ficam** `abrirDestaque`, `alternarTelaCheia` (o
  `⤢` do quadro, o duplo clique e a barra do destaque os usam) e o `desenharCaixas`/`S.ia` (dormentes).

## `fronts/vms.css`

- **Entra** (depois do `.avatar-ia`): `#btn-grade{cursor:pointer}` e `.icone-grade{…}` — o ícone de grade
  desenhado em CSS (quatro quadradinhos 5×5 em `currentColor`, 13×13, via `linear-gradient` em 4 cantos).
- **Ficam** (dormentes, do caminho de analytics): `.pil.ia`, `.avatar-ia`, `.selo-ia`, `.camada-ia`.

## `tests/`

- **Nova** `tests/e2e-grade-no-icone-e-cabecalho-limpo.py` — a prova do dono (barra limpa + ciclo + destaque
  no quadro + sem erro de JS), com o `data-cols` da grade lido a cada clique.
- **`tests/test-grade-do-cliente-nao-corta-o-topo.py`** — o laço das grades 2/3/4 passa a clicar o `#btn-grade`
  (4 portas → 1) e confere que o rótulo do modo acompanha.
- **`tests/e2e-tela-cheia-e-pausa.py`** — o destaque passa a ser aberto por
  `button.botao-trecho[title*='destaque']` (o `⤢` do quadro).
- **`tests/e2e-fronts.py`** — a checagem "pílula de IA presente" vira "pílula de IA **ausente**", e o estado
  (`S.ia`) é ligado na mão, `evaluate`, no lugar do clique.
- **`tests/e2e-marcas.py`** — idem: o clique no `#btn-ia` vira `evaluate(() => { S.ia = true; … })`.
