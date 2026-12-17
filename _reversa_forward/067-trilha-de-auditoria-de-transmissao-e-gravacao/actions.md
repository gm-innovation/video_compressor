# 067 — Ações (Fase 1: T001-T003)

**Resumo:** 43 ações no total · 5 fases · Fase 1: schema + motor + prova (T001-T003)
**Dependências:** T001 → T002 (o motor precisa do schema) · T003 depende de T001+T002
**Gate Reversa:** `allowLegacyEdits=false` — tudo em `_reversa_forward/067-*/`
(no repositório o gate ainda está `allowLegacyEdits: true`; a correção e a liberação de `allowedPaths` por fase são ato do dono — Alexandre)

## Fase 1 — Fundação: schema + motor append-only + prova — P0

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T001 | Schema SQLite: tabela `eventos_auditoria` com UUID PK, hash chain, gatilho `INSERT ONLY` | `_reversa_forward/067-*/schema.sql` | 1 | P0 | [X] MEDIDO 17/12/2026 (17 colunas, 2 gatilhos, 8 índices, UPDATE/DELETE abortando — 8/8) → audit/T001-prova-da-fase-1-20261217.txt |
| T002 | Motor Python `trilha.py`: `registrar()`, `validar_integridade()`, `ultimo_hash()`, `obter()` | `_reversa_forward/067-*/trilha.py` | 1 | P0 | [X] MEDIDO 17/12/2026 (13 verdes em test-trilha.py) → audit/T001-prova-da-fase-1-20261217.txt |
| T003 | Prova: corrente fecha, adulteração detectada, paralelo seguro, UPDATE/DELETE bloqueado | `_reversa_forward/067-*/test-trilha.py` | 1 | P0 | [X] MEDIDO 17/12/2026 (13+4+29 = 46 verdes, 0 vermelhos) → audit/T001-prova-da-fase-1-20261217.txt |

## Fase 2 — Visão /admin (T004-T015)

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T004 | Rota `/api/trilha` GET: lista paginada com filtros | `_reversa_forward/067-*/rotas.py` | 2 | P0 | [ ] |
| T005 | Rota `/api/trilha/integridade` GET: estado da chain | `_reversa_forward/067-*/rotas.py` | 2 | P0 | [ ] |
| T006 | Página `/admin/trilha`: tabela com cores por tipo | `_reversa_forward/067-*/admin.html` | 2 | P0 | [ ] |
| T007 | Filtros na página: tipo, embarcação, câmera, data | `_reversa_forward/067-*/admin.html` | 2 | P0 | [ ] |
| T008 | Indicador de integridade no topo | `_reversa_forward/067-*/admin.html` | 2 | P0 | [ ] |
| T009 | Detalhe expansível do payload | `_reversa_forward/067-*/admin.html` | 2 | P0 | [ ] |
| T010 | Exportar CSV | `_reversa_forward/067-*/rotas.py` | 2 | P1 | [ ] |
| T011 | Badge de alerta no menu do admin | `_reversa_forward/067-*/admin.html` | 2 | P1 | [ ] |
| T012-T015 | Provas da visão e rotas | `tests/` | 2 | P0/P1 | [ ] |

## Fase 3 — Alertas dashboard (T016-T025)

Ver `roadmap.md` para a lista completa.

## Fase 4 — Auto-reparo (T026-T036)

Ver `roadmap.md` para a lista completa.

## Fase 5 — Integração + aceite (T037-T043)

Ver `roadmap.md` para a lista completa.

## Critério de aceite (Fase 1)

1. **T001**: `schema.sql` executado no SQLite → tabela `trilha_auditoria` criada com todas as colunas, PK, UNIQUE em `hash_entrada`, CHECK em `origem`, gatilhos `BEFORE UPDATE` e `BEFORE DELETE` que disparam `RAISE(ABORT)`.
2. **T002**: `trilha.py` carregado → `registrar()` insere com hash calculado, `validar_integridade()` percorre toda a corrente, `ultimo_hash()` devolve o último hash (ou `'GENESIS'`), `obter()` filtra corretamente.
3. **T003**: `test-trilha.py` roda com `pytest` → 4 cenários verdes: (a) corrente de 3 inserts fecha; (b) adulteração manual de `payload` → detecção com hash esperado vs. encontrado; (c) 5 threads inserindo em paralelo → corrente íntegra e sem duplicatas; (d) `UPDATE`/`DELETE` na tabela → `OperationalError` com a mensagem do gatilho.