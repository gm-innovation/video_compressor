# 067 — Ações (Fases 1 e 2: T001-T015)

**Resumo:** 43 ações no total · 5 fases · Fase 1: schema + motor + prova (T001-T003) · Fase 2: visão /admin provada em navegador real (T004-T015)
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
| T004 | Rota `/api/trilha` GET: lista paginada com filtros | `_reversa_forward/067-*/rotas.py` | 2 | P0 | [X] MEDIDO 17/12/2026 (página lê a rota: 12 eventos, 13 tipos no select; test-rotas: rota_listar HTTP 200) → audit/T002-prova-da-fase-2-20261217.txt |
| T005 | Rota `/api/trilha/integridade` GET: estado da chain | `_reversa_forward/067-*/rotas.py` | 2 | P0 | [X] MEDIDO 17/12/2026 (íntegra → '✅ Chain íntegra' 12 entradas; quebrada → '❌ Chain QUEBRADA'; test-rotas: ok/vazio/erro) → audit/T002-prova-da-fase-2-20261217.txt |
| T006 | Página `/admin/trilha`: tabela com cores por tipo | `_reversa_forward/067-*/admin.html` | 2 | P0 | [X] MEDIDO 17/12/2026 (12 linhas na tabela, 6 cores distintas por categoria, tag por tipo) → audit/T002-prova-da-fase-2-20261217.txt |
| T007 | Filtros na página: tipo, embarcação, câmera, data | `_reversa_forward/067-*/admin.html` | 2 | P0 | [X] MEDIDO 17/12/2026 (tipo=transmissao.pedida + Filtrar → 1 evento/1 linha; campos de embarcação, câmera, desde e até presentes) → audit/T002-prova-da-fase-2-20261217.txt |
| T008 | Indicador de integridade no topo | `_reversa_forward/067-*/admin.html` | 2 | P0 | [X] MEDIDO 17/12/2026 (badge 'chain ok' off vs '⚠ 1 quebra(s)' on + '❌ Chain QUEBRADA' + lista de quebras; defeito do elo corrigido) → audit/T002-prova-da-fase-2-20261217.txt |
| T009 | Detalhe expansível do payload | `_reversa_forward/067-*/admin.html` | 2 | P0 | [X] MEDIDO 17/12/2026 (clique em .payload-toggle abre .payload-detalhe com o JSON formatado) → audit/T002-prova-da-fase-2-20261217.txt |
| T010 | Exportar CSV | `_reversa_forward/067-*/rotas.py` | 2 | P1 | [X] MEDIDO 17/12/2026 (fetch: BOM EF BB BF, 18 colunas, 13 linhas; botão baixou trilha-auditoria-todas.csv 4249 bytes) → audit/T002-prova-da-fase-2-20261217.txt |
| T011 | Badge de alerta no menu do admin | `_reversa_forward/067-*/admin.html` | 2 | P1 | [X] MEDIDO 17/12/2026 com ressalva: badge de alerta provado na página /admin/trilha (vira '⚠ N quebra(s)' vermelho e pulsante); a ligação dele ao menu do painel principal é integração da Fase 5 (ground/api.py) → audit/T002-prova-da-fase-2-20261217.txt |
| T012-T015 | Provas da visão e rotas | `tests/` | 2 | P0/P1 | [X] MEDIDO 17/12/2026 (test-rotas.py 30 verdes cobrindo T012 helpers/T013 rotas ok-vazio-erro/T014 íntegra-vazia-adulterada/T015 CSV confere; + bateria na página em navegador real nos 3 modos: íntegra, quebrada e vazia; + probe do elo da cadeia) → audit/T002-prova-da-fase-2-20261217.txt |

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