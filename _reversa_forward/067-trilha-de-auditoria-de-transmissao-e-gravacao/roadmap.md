# 067 — Roadmap: Trilha de auditoria de transmissão e gravação

**Feature:** `067-trilha-de-auditoria-de-transmissao-e-gravacao`
**Dono:** Alexandre
**Origem:** pacote A2A de Muse (LECSOR), aprovado 2026-12-17
**Escopo total:** 43 ações (T001-T043), 5 fases
**Gate Reversa:** `allowLegacyEdits=false` — todo o código é novo em `_reversa_forward/067-*/`
**Estado:** Fase 1 (T001-T003) — planejamento e prova de conceito

## Visão geral

A trilha de auditoria cobre **todas as operações de transmissão e gravação**:

| O quê | Eventos na trilha |
|---|---|
| Transmissão (ao vivo) | pedida, no_ar, encerrada, expirada, sem_sinal, erro |
| Gravação | iniciada, pronta, avisada, baixada, apagada |
| Ordem do bordo | pedido, entregue, atendida, erro |
| Flag de estado (desejo) | ligar, parar, mudança de versão |
| Saúde do bordo | recebido, atencao, problema, corte |
| Admin | mudança de config, ativação/desativação de câmera, concessão de acesso |
| Hash chain | cada evento carrega o hash do anterior — a corrente prova a integridade |

## Por que 43 ações

A decomposição cobre cada evento, cada filtro da visão /admin, cada alerta e cada mecanismo de reparo. O número (T001-T043) é a granularidade que o dono aprovou no pacote A2A — cada ação é um card implementável e testável isoladamente.

## Fases

### Fase 1 — Fundação: schema + motor append-only + prova (T001-T003) — P0

| ID | Ação | Onde | Prio | Feito |
|---|---|---|---|---|
| T001 | Schema SQLite da trilha: tabela `trilha_auditoria` com `id UUID PK`, `tipo TEXT`, `payload TEXT`, `hash_entrada TEXT NOT NULL UNIQUE`, `hash_entrada_anterior TEXT NOT NULL`, `criado_em TEXT NOT NULL`, `origem TEXT NOT NULL CHECK (origem IN ('bordo','terra'))`. PK = `id` (UUID v4). `hash_entrada` = SHA-256 do JSON serializado de toda a linha (exceto ela mesma). `hash_entrada_anterior` = `hash_entrada` da linha anterior por `criado_em`. Primeira entrada: `hash_entrada_anterior = 'GENESIS'`. Gatilho `INSERT ONLY` que impede `UPDATE`/`DELETE`. | `_reversa_forward/067-*/schema.sql` | P0 | [ ] |
| T002 | Motor `trilha.py`: `registrar(tipo, payload, origem)` → busca `ultimo_hash()` → calcula SHA-256 → insere. `validar_integridade()` → percorre toda a corrente → devolve `(ok: bool, falhas: list[dict])`. `ultimo_hash()` → devolve `hash_entrada` da última linha ou `'GENESIS'` se vazia. `obter(tipo=None, desde=None, ate=None, origem=None, limite=100)` → consulta com filtros. Serialização via transação SQLite (`BEGIN IMMEDIATE`). | `_reversa_forward/067-*/trilha.py` | P0 | [ ] |
| T003 | Prova: (a) 3 inserts → corrente fecha; (b) adulterar `payload` de uma linha → `validar_integridade` detecta e devolve o par esperado/encontrado; (c) inserts paralelos (threads) → corrente íntegra; (d) `UPDATE`/`DELETE` na tabela → gatilho impede. Usa `:memory:` SQLite. | `_reversa_forward/067-*/test-trilha.py` | P0 | [ ] |

### Fase 2 — Visão /admin (T004-T015) — P0/P1

| ID | Ação | Onde | Prio | Feito |
|---|---|---|---|---|
| T004 | Rota `/api/trilha` GET: lista paginada com filtros (tipo, embarcação, câmera, desde, até, origem) | `_reversa_forward/067-*/rotas.py` | P0 | [ ] |
| T005 | Rota `/api/trilha/integridade` GET: devolve `{ok, ultimo_hash, total, quebras: [{linha, hash_esperado, hash_encontrado}]}` | `_reversa_forward/067-*/rotas.py` | P0 | [ ] |
| T006 | Página `/admin/trilha`: tabela com linhas da trilha, cores por tipo, paginação | `_reversa_forward/067-*/admin.html` | P0 | [ ] |
| T007 | Filtros na página: tipo, embarcação, câmera, data, origem | `_reversa_forward/067-*/admin.html` | P0 | [ ] |
| T008 | Indicador de integridade no topo: verde "chain íntegra (N entradas)" ou vermelho "chain QUEBRADA em <data>" | `_reversa_forward/067-*/admin.html` | P0 | [ ] |
| T009 | Detalhe da linha: clique expande o payload JSON formatado | `_reversa_forward/067-*/admin.html` | P0 | [ ] |
| T010 | Exportar CSV da consulta atual | `_reversa_forward/067-*/rotas.py` | P1 | [ ] |
| T011 | Badge de alerta no menu do admin quando a chain está quebrada | `_reversa_forward/067-*/admin.html` | P1 | [ ] |
| T012 | Prova da visão: bateria de testes na página (abrir, filtrar, ver integridade, expandir) | `tests/` | P0 | [ ] |
| T013 | Prova das rotas: cada rota com 3 cenários (dados ok, vazio, erro) | `tests/` | P0 | [ ] |
| T014 | Prova do indicador: chain íntegra vs. adulterada vs. vazia | `tests/` | P0 | [ ] |
| T015 | Prova do CSV: conteúdo exportado confere com a consulta | `tests/` | P1 | [ ] |

### Fase 3 — Alertas dashboard (T016-T025) — P0/P1

| ID | Ação | Onde | Prio | Feito |
|---|---|---|---|---|
| T016 | Rota `/api/trilha/alertas` GET: devolve alertas ativos (chain quebrada, lacunas, eventos órfãos) | `_reversa_forward/067-*/rotas.py` | P0 | [ ] |
| T017 | Detector de lacuna: `validar_lacunas()` → procura gaps > N segundos entre entradas consecutivas | `_reversa_forward/067-*/trilha.py` | P0 | [ ] |
| T018 | Detector de evento órfão: evento de transmissão sem ordem correspondente (ou vice-versa) | `_reversa_forward/067-*/trilha.py` | P0 | [ ] |
| T019 | Dashboard `/admin`: widget de alertas com contagem por severidade | `_reversa_forward/067-*/admin.html` | P0 | [ ] |
| T020 | Notificação no canto: toast quando novo alerta surge | `_reversa_forward/067-*/admin.html` | P0 | [ ] |
| T021 | Reconciliação periódica: a cada 60 s, `verificar_alertas()` atualiza o estado | `_reversa_forward/067-*/trilha.py` | P0 | [ ] |
| T022 | Prova do detector de lacuna: gap artificial → alerta dispara | `tests/` | P0 | [ ] |
| T023 | Prova do detector de órfão: evento sem par → alerta dispara | `tests/` | P0 | [ ] |
| T024 | Prova do widget: alertas aparecem, somem e a contagem confere | `tests/` | P0 | [ ] |
| T025 | Prova da reconciliação periódica: alerta some após o reparo | `tests/` | P1 | [ ] |

### Fase 4 — Auto-reparo entre bordo e terra (T026-T036) — P0/P1

| ID | Ação | Onde | Prio | Feito |
|---|---|---|---|---|
| T026 | Rota `/api/trilha/reparar` POST: tenta reparar a chain local (recalcular hashes a partir do último íntegro) | `_reversa_forward/067-*/rotas.py` | P0 | [ ] |
| T027 | Rota `/api/trilha/sincronizar` GET: bordo baixa a trilha de terra desde o último hash que conhece | `_reversa_forward/067-*/rotas.py` | P0 | [ ] |
| T028 | Rota `/api/trilha/fragmento` GET: devolve entradas a partir de um hash (para o bordo sincronizar) | `_reversa_forward/067-*/rotas.py` | P0 | [ ] |
| T029 | Mecanismo de reparo: `reparar(ate_hash)` → recalcula hashes das linhas a partir do último íntegro | `_reversa_forward/067-*/trilha.py` | P0 | [ ] |
| T030 | Mecanismo de sincronização: `sincronizar(ultimo_hash_conhecido, fragmentos)` → mescla a trilha local com a de terra | `_reversa_forward/067-*/trilha.py` | P0 | [ ] |
| T031 | Agendador: a cada 5 min, bordo verifica se está atrasado e sincroniza | `_reversa_forward/067-*/trilha.py` | P0 | [ ] |
| T032 | Log de reparo: cada reparo/sincronização vira evento na própria trilha | `_reversa_forward/067-*/trilha.py` | P0 | [ ] |
| T033 | Prova de reparo: chain quebrada → reparar → chain íntegra de novo | `tests/` | P0 | [ ] |
| T034 | Prova de sincronização: bordo atrasado → sincroniza → hashes conferem | `tests/` | P0 | [ ] |
| T035 | Prova de mesclagem: conflito de hashes → resolvido pelo critério (terra vence) | `tests/` | P1 | [ ] |
| T036 | Prova de agendador: chamada periódica → sincroniza sem intervenção | `tests/` | P1 | [ ] |

### Fase 5 — Integração com eventos reais + aceite (T037-T043) — P0/P1

| ID | Ação | Onde | Prio | Feito |
|---|---|---|---|---|
| T037 | Hook em `transmissoes`: cada mudança de estado na tabela `transmissoes` gera evento na trilha | `_reversa_forward/067-*/hooks.py` | P0 | [ ] |
| T038 | Hook em `gravacoes`: cada mudança em `gravacoes` gera evento na trilha | `_reversa_forward/067-*/hooks.py` | P0 | [ ] |
| T039 | Hook em `ordens_do_bordo`: cada mudança de estado de ordem gera evento na trilha | `_reversa_forward/067-*/hooks.py` | P0 | [ ] |
| T040 | Hook em `desejo_camera`: cada mudança de desejo gera evento na trilha | `_reversa_forward/067-*/hooks.py` | P0 | [ ] |
| T041 | Hook em `config_bordo`: cada publicação de config gera evento na trilha | `_reversa_forward/067-*/hooks.py` | P1 | [ ] |
| T042 | Suíte completa: todos os hooks + trilha + visão + alertas — sem regressão nos testes existentes | `tests/` | P0 | [ ] |
| T043 | Aceite do dono: sessão de 30 min com bordo real → trilha íntegra, /admin mostra, alertas funcionam, reparo automático | bordo | P0 | [ ] |

## Números fechados (dono via pacote A2A, 2026-12-17)

| Parâmetro | Valor |
|---|---|
| Algoritmo de hash | SHA-256 |
| Hash da primeira entrada | `'GENESIS'` |
| Serialização para hash | JSON ordenado por chave de toda a linha (exceto `hash_entrada`) |
| Serialização para INSERT | transação `BEGIN IMMEDIATE` |
| Gatilho de proteção | `BEFORE UPDATE` e `BEFORE DELETE` — `RAISE(ABORT)` |
| Identificador único | UUID v4 |
| Ordenação | `criado_em ASC`, desempate por `id` |
| Fonte da origem | `'bordo'` ou `'terra'` |

## Critério de pronto (Fase 1)

- T001: schema.sql com CREATE TABLE + gatilhos + índices, testado via sqlite3 CLI
- T002: trilha.py com as 4 funções, testado via pytest
- T003: test-trilha.py com 4 cenários, todos verdes

## Regressão aberta (não é desta rodada)

- `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` — já falhava no HEAD (registrado na 062).