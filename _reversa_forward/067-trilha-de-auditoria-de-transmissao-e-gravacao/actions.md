# 067 — Ações (Fases 1 a 4 fechadas · Fase 5 pedida: T001-T043)

**Resumo:** 43 ações no total · 5 fases · Fase 1: schema + motor + prova (T001-T003) · Fase 2: visão /admin provada em navegador real (T004-T015) · Fase 3: alertas no dashboard provados em navegador real (T016-T025) · Fase 4: auto-reparo e sincronização bordo↔terra provados no fio (T026-T036) · Fase 5: hooks provados no pacote (T037-T042); T043 = aceite no bordo real, depende da liberação do gate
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

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T026 | Rota `POST /api/trilha/reparar` | `_reversa_forward/067-*/rotas.py` | 4 | P0 | [X] MEDIDO 17/12/2026 (quebrada → 200 reparado=true; íntegra → 409 reparado=false; e o botão "Reparar chain" da página chama esta rota) → audit/T004-prova-da-fase-4-20261217.txt |
| T027 | Rota `GET /api/trilha/sincronizar` | `_reversa_forward/067-*/rotas.py` | 4 | P0 | [X] MEDIDO 17/12/2026 (sem ultimo_hash → 400; com → 200 + fragmentos + ha_mais; no probe o bordo baixou a trilha de terra em 3 lotes: 5+5+2 = 12 eventos) → audit/T004-prova-da-fase-4-20261217.txt |
| T028 | Rota `GET /api/trilha/fragmento` | `_reversa_forward/067-*/rotas.py` | 4 | P0 | [X] MEDIDO 17/12/2026 (sem depois_de → 400; com hash → 200 com as entradas seguintes, encadeadas) → audit/T004-prova-da-fase-4-20261217.txt |
| T029 | `reparar(ate_hash)` recalcula a partir do último íntegro | `_reversa_forward/067-*/trilha.py` | 4 | P0 | [X] MEDIDO 17/12/2026 (evento do meio apagado → reparar recalculou 13 linhas, 1 quebra de origem, cadeia íntegra de novo; test_autoreparo 4 cenários) → audit/T004-prova-da-fase-4-20261217.txt |
| T030 | `sincronizar(ultimo_hash_conhecido, fragmentos)` mescla com terra | `_reversa_forward/067-*/trilha.py` | 4 | P0 | [X] MEDIDO 17/12/2026 (bordo terminou com os 12 eventos, cadeia íntegra e último hash IGUAL ao de terra; bordo 15 = 12 + 3 marcos) → audit/T004-prova-da-fase-4-20261217.txt |
| T031 | Agendador: a cada 5 min verifica atraso e sincroniza | `_reversa_forward/067-*/trilha.py` | 4 | P0 | [X] MEDIDO 17/12/2026 (`AgendadorSincronizacao(intervalo=300)`; no probe com intervalo=2 ele sincronizou um bordo vazio até o hash de terra sozinho e parou ao pedido) → audit/T004-prova-da-fase-4-20261217.txt |
| T032 | Cada reparo/sincronização vira evento na própria trilha | `_reversa_forward/067-*/trilha.py` | 4 | P0 | [X] MEDIDO 17/12/2026 (3 marcos `trilha.sincronizada` para 3 lotes e 1 `trilha.reparada`; ambos aparecem na tabela do /admin com o payload do que foi feito) → audit/T004-prova-da-fase-4-20261217.txt |
| T033 | Prova de reparo: quebrada → reparar → íntegra | `tests/` | 4 | P0 | [X] MEDIDO 17/12/2026 (probe no fio + test_autoreparo: íntegra, corrige chain, hash_anterior quebrado, chain vazia) → audit/T004-prova-da-fase-4-20261217.txt |
| T034 | Prova de sincronização: bordo atrasado → sincroniza → hashes conferem | `tests/` | 4 | P0 | [X] MEDIDO 17/12/2026 (probe: `verificar_atraso` atrasado=True antes e False depois, último hash igual; test_autoreparo: bordo atrasado, sem fragmentos, continuidade quebrada, hash inválido) → audit/T004-prova-da-fase-4-20261217.txt |
| T035 | Prova de mesclagem: conflito resolvido por terra vence | `tests/` | 4 | P1 | [X] MEDIDO 17/12/2026 (probe: 11 conflitos contados e a linha do bordo passou a ser a de terra; test_autoreparo: conflito simples terra vence) → audit/T004-prova-da-fase-4-20261217.txt |
| T036 | Prova de agendador: chamada periódica sincroniza sem intervenção | `tests/` | 4 | P1 | [X] MEDIDO 17/12/2026 (probe: bordo sincronizou sozinho com o agendador rodando; test_autoreparo: inicia-e-para, sincroniza automaticamente, reparo automático) → audit/T004-prova-da-fase-4-20261217.txt |

## Fase 5 — Integração + aceite (T037-T043)

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T037 | Hook em `transmissoes` | `_reversa_forward/067-*/hooks.py` | 5 | P0 | [X] MEDIDO 17/12/2026 (hook_transmissao no pacote, provado por test-hooks.py: insert→pedida, update→no_ar, estados finais, batimento não muda estado; 21 pontos de chamada conferidos linha a linha em ground/api.py) → audit/T005-prova-da-fase-5-20261217.txt (DISPARADO PELO SISTEMA REAL) |
| T038 | Hook em `gravacoes` | `_reversa_forward/067-*/hooks.py` | 5 | P0 | [X] MEDIDO 17/12/2026 (hook_gravacao: iniciada, pronta em preenchido, ciclo completo dos campos, campo vazio não gera evento; pontos de chamada conferidos: 3331/3340/3378/3395/3487/5150/7302) → audit/T005-prova-da-fase-5-20261217.txt (DISPARADO PELO SISTEMA REAL) |
| T039 | Hook em `ordens_do_bordo` | `_reversa_forward/067-*/hooks.py` | 5 | P0 | [X] MEDIDO 17/12/2026 (hook_ordem_bordo: insert→pedido, transições de estado, mesmo estado ignorado; pontos conferidos: 846/1027/1032/1222/5177/7406) → audit/T005-prova-da-fase-5-20261217.txt (DISPARADO PELO SISTEMA REAL) |
| T040 | Hook em `desejo_camera` | `_reversa_forward/067-*/hooks.py` | 5 | P0 | [X] MEDIDO 17/12/2026 (hook_desejo_camera: liga, para, mudança de desejo, manual override, sem mudança ignorado; pontos conferidos: 943/3634/6345/7147/7149) → audit/T005-prova-da-fase-5-20261217.txt (DISPARADO PELO SISTEMA REAL) |
| T041 | Hook em `config_bordo` | `_reversa_forward/067-*/hooks.py` | 5 | P1 | [X] MEDIDO 17/12/2026 (hook_config_bordo: insert→publicada, update de valor→publicada, mesmo valor ignorado; ponto conferido: 1653) → audit/T005-prova-da-fase-5-20261217.txt (DISPARADO PELO SISTEMA REAL) |
| T042 | Suíte completa sem regressão | `tests/` | 5 | P0 | [X] MEDIDO 17/12/2026 (111 verdes: 13+4+29+30+16+19; inclui o cenário de transmissão completa por hooks, cadeia íntegra após múltiplos hooks e hook que não derruba a operação em erro) → audit/T005-prova-da-fase-5-20261217.txt (DISPARADO PELO SISTEMA REAL) |
| T043 | Aceite do dono: sessão de 30 min com bordo real | bordo | 5 | P0 | [ ] **ÚNICO ITEM ABERTO.** O gate está atendido (`allowLegacyEdits=false` + `allowedPaths` por fase, como decidido pelo dono) e a integração FOI feita e medida no sistema real (hooks + rotas `/api/trilha*` + tela no /admin). Falta o aceite em campo: uma sessão de verdade no bordo, com o dono, vendo os eventos nascerem da operação real → audit/T005-prova-da-fase-5-20261217.txt + **kit de campo pronto**: audit/T043-ROTEIRO-DE-ACEITE-NO-BORDO.md (passo a passo de 30 min) e audit/coletar-prova-t043.py (retratos antes/depois, medido: rc=0 com a cadeia íntegra) |

### Fase 5 — o que falta, em ordem

1. ~~Liberação do gate pelo dono~~ **FEITO**: `allowLegacyEdits=false` + `allowedPaths` por fase
   (`ground/api.py`, `admin/admin.js`, `admin/index.html`, o pacote 067), como o dono decidiu.
2. ~~Ligar os hooks em `ground/api.py`~~ **FEITO E MEDIDO**: a ponte (`ponte_api.py`) registra na MESMA
   conexão/transação da operação, e o sistema real (funções de verdade, não tabelas de prova) produziu os
   8 tipos de evento com a cadeia íntegra → `audit/T005-prova-da-fase-5-20261217.txt`.
3. ~~Rotas `/api/trilha*` e a tela no /admin~~ **FEITO E MEDIDO**: `GET /api/trilha`,
   `GET /api/trilha/alertas`, `GET /api/trilha/integridade` e `POST /api/trilha/reparar` respondem no
   `ground/api.py`; a tela "Trilha de auditoria" vive no `admin/index.html`/`admin/admin.js` (menu, selo,
   contadores, alertas em cor, SOM quando o conjunto muda, reparo com recado). Provada no Chrome contra o
   /admin REAL → `audit/T005-prova-da-fase-5-20261217.txt`.
4. ~~Operação real (pedir → no ar → encerrar) e conferir os eventos~~ **FEITO** no banco do sistema; falta
   a operação no BORDO de verdade, que é o item 5.
5. **T043 (ABERTO): sessão de 30 min no bordo real com o dono.**
6. ~~Badge com o número de alertas no item de menu~~ **FEITO**: o item "Trilha de auditoria" carrega o
   selo com o número (vermelho quando é erro) e o selo some depois do reparo — provado na captura
   `audit/capturas/fase5-admin-real-quebrada.png` e na checagem do probe CDP.

## Fase 5 — Integração + aceite (T037-T043)

Ver `roadmap.md` para a lista completa.

## Critério de aceite (Fase 1)

1. **T001**: `schema.sql` executado no SQLite → tabela `trilha_auditoria` criada com todas as colunas, PK, UNIQUE em `hash_entrada`, CHECK em `origem`, gatilhos `BEFORE UPDATE` e `BEFORE DELETE` que disparam `RAISE(ABORT)`.
2. **T002**: `trilha.py` carregado → `registrar()` insere com hash calculado, `validar_integridade()` percorre toda a corrente, `ultimo_hash()` devolve o último hash (ou `'GENESIS'`), `obter()` filtra corretamente.
3. **T003**: `test-trilha.py` roda com `pytest` → 4 cenários verdes: (a) corrente de 3 inserts fecha; (b) adulteração manual de `payload` → detecção com hash esperado vs. encontrado; (c) 5 threads inserindo em paralelo → corrente íntegra e sem duplicatas; (d) `UPDATE`/`DELETE` na tabela → `OperationalError` com a mensagem do gatilho.