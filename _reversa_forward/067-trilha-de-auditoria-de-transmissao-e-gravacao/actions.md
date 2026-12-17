# 067 — Ações (Fases 1, 2 e 3: T001-T025)

**Resumo:** 43 ações no total · 5 fases · Fase 1: schema + motor + prova (T001-T003) · Fase 2: visão /admin provada em navegador real (T004-T015) · Fase 3: alertas no dashboard provados em navegador real (T016-T025)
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

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T016 | Rota `/api/trilha/alertas` GET | `_reversa_forward/067-*/rotas.py` | 3 | P0 | [X] MEDIDO 17/12/2026 (curl: íntegra 0 · quebrada 1 erro · vazia 0 · amostra de alertas 3 avisos; test-alertas: a rota devolve o mesmo que a função) → audit/T003-prova-da-fase-3-20261217.txt |
| T017 | Detector de lacuna `validar_lacunas()` | `_reversa_forward/067-*/trilha.py` | 3 | P0 | [X] MEDIDO 17/12/2026 (buraco de 40 min → 1 lacuna de 2395s; limite de 3600s zera; 4 eventos com 5s de diferença → nenhuma lacuna) → audit/T003-prova-da-fase-3-20261217.txt |
| T018 | Detector de evento órfão | `_reversa_forward/067-*/trilha.py` | 3 | P0 | [X] MEDIDO 17/12/2026 (S-2 → transmissao_sem_ordem; S-3 → ordem_sem_transmissao; sessão com o par e evento sem sessão não alarmam) → audit/T003-prova-da-fase-3-20261217.txt |
| T019 | Widget de alertas no dashboard com contagem por severidade | `_reversa_forward/067-*/admin.html` | 3 | P0 | [X] MEDIDO 17/12/2026 na página real (verde/amarelo/vermelho; amarelo com "3 alerta(s) ativo(s)" e contador "3 aviso" aceso; vermelho com "1 erro" e botão Reparar visível) → audit/T003-prova-da-fase-3-20261217.txt |
| T020 | Toast quando novo alerta surge | `_reversa_forward/067-*/admin.html` | 3 | P0 | [X] MEDIDO 17/12/2026 (na tela: "Chain reparada — 5 entrada(s) recalculada(s) · 1 quebra(s) de origem" e "✅ Resolvido — Chain quebrada"; captura fase3-alertas-erro.png) → audit/T003-prova-da-fase-3-20261217.txt |
| T021 | Reconciliação periódica: 60s atualiza o estado | `_reversa_forward/067-*/trilha.py` + `admin.html` | 3 | P0 | [X] MEDIDO 17/12/2026 (ReconciliacaoAlertas grava marco `trilha.alertas` quando o estado muda e não repete quando nada mudou; a página recarrega os alertas a cada 60s) → audit/T003-prova-da-fase-3-20261217.txt |
| T022 | Prova do detector de lacuna | `tests/` | 3 | P0 | [X] MEDIDO 17/12/2026 (test-alertas.py: lacuna de 2395s detectada, limite respeitado, sem falso alarme entre eventos próximos) → audit/T003-prova-da-fase-3-20261217.txt |
| T023 | Prova do detector de órfão | `tests/` | 3 | P0 | [X] MEDIDO 17/12/2026 (test-alertas.py: órfão nas duas direções; par completo e evento sem sessão não alarmam) → audit/T003-prova-da-fase-3-20261217.txt |
| T024 | Prova do widget: alertas aparecem, somem e a contagem confere | `tests/` | 3 | P0 | [X] MEDIDO 17/12/2026 (test-alertas.py: por_severidade confere com a contagem real; + os 4 modos na página real, 0 falhas em cada) → audit/T003-prova-da-fase-3-20261217.txt |
| T025 | Prova da reconciliação: alerta some após o reparo | `tests/` | 3 | P1 | [X] MEDIDO 17/12/2026 (test-alertas.py: alerta → reparar → alerta some, 2 marcos na trilha; passada sem mudança não polui; a reconciliação não gera alerta de si mesma) → audit/T003-prova-da-fase-3-20261217.txt |

## Fase 4 — Auto-reparo (T026-T036)

Ver `roadmap.md` para a lista completa. (As rotas T026-T028 já foram construídas e
provadas nesta rodada junto da Fase 3 — `test-alertas.py`; serão tickadas na rodada
da Fase 4, que cobre também T029-T036.)

## Fase 5 — Integração + aceite (T037-T043)

Ver `roadmap.md` para a lista completa.

## Critério de aceite (Fase 1)

1. **T001**: `schema.sql` executado no SQLite → tabela `trilha_auditoria` criada com todas as colunas, PK, UNIQUE em `hash_entrada`, CHECK em `origem`, gatilhos `BEFORE UPDATE` e `BEFORE DELETE` que disparam `RAISE(ABORT)`.
2. **T002**: `trilha.py` carregado → `registrar()` insere com hash calculado, `validar_integridade()` percorre toda a corrente, `ultimo_hash()` devolve o último hash (ou `'GENESIS'`), `obter()` filtra corretamente.
3. **T003**: `test-trilha.py` roda com `pytest` → 4 cenários verdes: (a) corrente de 3 inserts fecha; (b) adulteração manual de `payload` → detecção com hash esperado vs. encontrado; (c) 5 threads inserindo em paralelo → corrente íntegra e sem duplicatas; (d) `UPDATE`/`DELETE` na tabela → `OperationalError` com a mensagem do gatilho.