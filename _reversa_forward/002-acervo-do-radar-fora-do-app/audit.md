# Auditoria: Acervo do radar fora do aplicativo e gravação contínua

> Feature: `002-acervo-do-radar-fora-do-app` · Rodada: **0.35.0** · Auditoria em `2026-11-30`
> Método: cada requisito preso a SPEC ↔ CODE ↔ TEST, com a evidência **medida** (não opinião).
> Escala: 🟢 CONFIRMADO · 🟡 INFERIDO · 🔴 LACUNA

## 1. Matriz requisito → código → prova

| Requisito | Código | Prova | Status |
|-----------|--------|-------|--------|
| O acervo mora fora da pasta do aplicativo | `gravacao_continua._pasta_do_acervo()` (`%LOCALAPPDATA%\LECSOR\hd`) | `test-escolha-do-disco-e-cota-do-hd.py` (afirma FORA do app) | 🟢 |
| A instalação que ATUALIZA não perde o acervo antigo | `migrar_acervo_antigo()` (move, nunca apaga, idempotente) | `test-acervo-fora-do-app.py` | 🟢 |
| "Onde estão as anteriores": o acervo por dia | `indice()`; `resumo()` publica `indice`, `acervo_fora_do_app`, `acervo_comeca_em` | `test-acervo-fora-do-app.py` | 🟢 |
| O catálogo não corta o JSON no meio | `_json_que_cabe()` (corte por ITEM) | `test-catalogo-do-hd-guarda-o-acervo.py` | 🟢 |
| O terra guarda/devole o `indice` | `guardar_catalogo_do_hd(..., indice)`; coluna `indice` por migração | `test-catalogo-do-hd-guarda-o-acervo.py` | 🟢 |
| O bordo manda 2000 blocos (não 500) | `agente_de_ordens.blocos()[-2000:]` + `indice()` | `test-acervo-fora-do-app.py` | 🟢 |
| A tela diz o acervo e o dia que só existe no índice | `acervoDoCatalogo()` / `notaDoAcervo()` / `ldd-conta` | `e2e-pagina-unica-de-gravacoes.py` | 🟢 |

## 2. Medição que originou a feature (banco real `saude_bordo`, bordo `DESKTOP-78DSH57`)

| Quando | Blocos | Subida | Evidência |
|--------|--------|--------|-----------|
| 27/11 16:25 → 30/11 10:46 | **3.998** | (acervo do fim de semana) | contagem no bordo |
| 30/11 10:46:51 | **3.998 → 3** | 0.30.0 → 0.31.0 | o instalador apagou `resources/servidor/ground/hd` |
| 30/11 13:13:07 | **148 → 2** | 0.31.0 → 0.34.0 | idem |

Disco com 206 GB livres. Acervo em `C:\Users\HAVOX\AppData\Local\Programs\LECSOR\resources\servidor\ground\hd`.

## 3. O que NÃO foi provado (lacunas declaradas)

| ID | Lacuna | Motivo |
|----|--------|--------|
| L-01 | A migração no PC de bordo REAL (só há prova de bancada) | o bordo é do cliente; a prova de bancada cobre o código |
| L-02 | Recuperar os 3.998 blocos apagados | os arquivos não existem mais (🟢 medido) |
| L-03 | O índice de um acervo com muitos meses no bordo real | só a projeção (90 dias ≈ 10 KB) |

## 4. Fechamento

- Regressão: **66/66** (2ª rodada `reg0350b.txt`, EXIT=0) — a 1ª rodada (`reg0350.txt`) acusou o
  `test-escolha-do-disco-e-cota-do-hd.py` afirmando o padrão ANTIGO, que é exatamente o defeito que a
  rodada muda; corrigido o teste, a 2ª fechou.
- Publicação: commits `f6e5f97` (produto) + `5e82889` (reversa-sync) + `24a1926` (publicador);
  release `v0.35.0` (id 463679363, instalador 171.916.579 B, sha256 `de21290a…b8d0`); VPS `0.35.0`
  com a coluna `indice` no banco vivo; `saude/bordo/admin/app = 200/200/200/200`; vault `2491ab9`.
- **Veredito: funcionou 100%** para o escopo declarado — o acervo sobrevive à atualização, o cliente vê
  o que o HD tem e o catálogo não quebra. A parte do pedido do dono **"não quero por blocos, preciso que
  seja contínuo"** foi cortada para a feature `003-intervalo-continuo` (declarada em B-03).
