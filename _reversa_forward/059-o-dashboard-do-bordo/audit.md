# 059 — auditoria (o estado de cada critério, medido)

**Feature:** `059-o-dashboard-do-bordo` · **Rodada:** 11/12/2026 · **Estágio:** audit → sync.
**Veredito:** 🟢 **CONFIRMED** — o pedido do dono está na tela, provado no código e na página real.

Escala: 🟢 CONFIRMED (medido) · 🟡 INFERRED (provável, sem medida direta) · 🔴 GAP (sem medida).

## O que o dono pediu (verbatim, 11/12/2026)

1. *"preciso que você melhore o dashboard no app de captura, aquele negócio está horrível! crie uma imagem
   para vermos como vai ficar antes de gerar o código"* → 2 mockups antes do código (feito).
2. *"na gravação preciso saber quanto no total já está gravado, não só no dia, preciso saber o que está
   gravando e o que está sendo transmitido, quanto está consumindo de internet no mês"*.
3. *"só confirma pra se está tudo certo com a questão da gravação continuar após atingir o limite definido
   pelo admin, ela deve começar a gravar por cima começando pelos blocos mais antigos"*.
4. *"okay, prossiga com o desenvolvimento do dashboard"*.

## Critérios × medida

| # | Critério | Estado | Onde foi medido |
|---|----------|--------|-----------------|
| 1 | Total gravado **no total** (não só no dia), por câmera | 🟢 | `acervoDe(d)` soma `d.gravacoes[].bytes`; o `#painel` mostra "1.46 TB · 6803 blocos · desde 27/11" e o `#acervo` detalha por câmera (Radar 417.69 GB · Cam1 1.02 TB). |
| 2 | **O que está gravando e o que está sendo transmitido** | 🟢 | `pintarRail(d, s)`: coluna `gravando` e coluna `transmitindo` **separadas**, por câmera; o "transmitindo" da rail usa o **mesmo** `TRANSMITINDO[p.estado]` do número grande. |
| 3 | Internet **no mês** | 🟢 | `ground/consumo_de_rede.py` (livro-diário, testado) → `internet` no `/api/bordo` → `#painel` (172.0 GB) e `#internet` (média/dia, hoje, acumulado, série dia a dia). |
| 4 | Gravação contínua: **anel apaga o mais antigo** ao bater a cota do admin | 🟢 | `manter_anel()` (`gravacao_continua.py`), no laço, apaga o bloco mais antigo quando livre < reserva OU total > `cota_bytes()`; `acervo_continuo.recortar()` solta pela frente. `tests/test-escolha-do-disco-e-cota-do-hd.py` e `tests/test-acervo-continuo-anexa.py` **verdes**. |
| 5 | **Anel local não decide sozinho** (quem marca é o admin) | 🟢 | Sem câmera marcada, a tela diz "Nenhuma câmera marcada para gravar — quem marca é o admin". |
| 6 | **Sem medida não é zero** | 🟢 | Sem livro de consumo a internet sai `—` + "não medido — <motivo>"; sem gravação o acervo diz quem marca. Provado no render do fixture vazio (sem `pageerror`). |
| 7 | A **primeira dobra** deixou de ser CPU/memória/disco/rede | 🟢 | Os quatro números agora são os do pedido; CPU/memória/disco/rede **desceram para a ficha de saúde** (a prova exige os dois no corpo da página). |

## Prova (RODADA DE VERDADE, sem fabricar)

- `tests/test-dashboard-do-bordo-o-que-grava-e-o-que-transmite.py` — **verde** (27 checagens: A–G).
  **Prova vermelha:** `git stash push -- bordo/index.html` → **24 FALHAS** no HEAD; `git stash pop` → verde.
- `tests/test-consumo-de-rede-no-mes.py` — **verde** (7 provas: delta, reset de contador, virada de mês, poda).
- `tests/e2e-o-painel-do-bordo-mostra-as-duas-cameras.py` — **verde** (não regrediu).
- `tests/e2e-tamanho-fixo-dashboards-e-telemetria.py` — **atualizado** para o novo primeiro plano:
  bordo **27 OK** (era 3 FALHAs novas; agora só as 3 FALHAs PRÉ-EXISTENTES do admin, idênticas ao HEAD).
  Prova: HEAD tinha 3 FALHAs do admin; depois do ajuste, **3 FALHAs do admin** (nenhuma nova).
- `tests/test-dashboard-frota.py`, `tests/test-bordo-sem-login-e-autonomo.py`,
  `tests/test-escolha-do-disco-e-cota-do-hd.py`, `tests/test-acervo-continuo-anexa.py` — **verdes**.
- **Página REAL** (`bordo/index.html`) servida com um `/api/bordo` de exemplo e aberta no Chrome
  (`scratch/prova-bordo/servidor.py` + `render.py`): os 4 cartões desenham, a rail alinha em 7 colunas,
  as torres por dia aparecem, e o caminho vazio não gera erro de página. PNG: `scratch/prova-bordo/bordo-059.png`.

## 🟡 INFERRED / 🔴 GAP

- 🟡 O consumo do mês só existe **a partir da instalação desta versão** (o passado não foi medido) — a
  tela diz isso; não há como reconstruir os meses anteriores.
- 🟡 A série por dia começa no primeiro dia com o livro; não há 30 dias de histórico ainda.
- 🔴 O bordo roda **0.64.0**: esta tela só chega ao bordo de verdade num **instalador novo** (bump/release
  **depois** do teste do dono, pela regra dele).

## Nota de correção de causa

O gate `e2e-tamanho-fixo-dashboards-e-telemetria.py` **não foi contornado**: ele media o primeiro plano
ANTIGO (CPU/memória/disco/rede). O pedido do dono mudou o primeiro plano, então a ESPECIFICAÇÃO do teste
foi atualizada para o novo pedido (não o código revertido) — e as três falhas do admin, que já existiam no
HEAD, ficaram registradas como pré-existentes.
