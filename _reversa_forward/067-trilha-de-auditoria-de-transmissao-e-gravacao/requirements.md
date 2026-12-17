# 067 — Trilha de auditoria de transmissão e gravação

**Feature:** `067-trilha-de-auditoria-de-transmissao-e-gravacao`
**Origem:** pacote recebido de Muse via A2A (LECSOR), aprovado por Alexandre em 2026-12-17.
**Escopo completo:** 43 ações (T001-T043). Fase 1 em andamento (T001-T003).
**Gate Reversa:** `allowLegacyEdits=false` — todo o código vai para `_reversa_forward/067-*/` e `_reversa_sdd/`.
**Estado:** requirements (antes da primeira linha de código — regra do Reversa).

## O que a feature entrega

| Componente | Descrição |
|---|---|
| **Trilha append-only + hash chain** | Cada evento de transmissão/gravação vira um registro imutável. Cada entrada carrega o hash SHA-256 da entrada anterior — qualquer adulteração quebra a corrente. |
| **Visão consolidada /admin** | Página no admin que mostra a trilha em ordem cronológica, com filtros (embarcação, câmera, tipo de evento) e indicador de integridade (hash chain ok/quebrada). |
| **Alertas dashboard** | Alertas no painel do admin quando a hash chain quebra, quando há lacunas na trilha ou quando eventos críticos (câmera muda de estado sem ordem) são detectados. |
| **Auto-reparo** | Mecanismo que repara a trilha local (bordo) quando detecta divergência após reconexão com terra, e reconcilia a hash chain entre bordo e terra. |

## Por que append-only + hash chain

1. **Regulatório / LGPD:** o dono exige que "o histórico nunca é apagado" (domain.md:19) — a trilha precisa ser imutável por construção, não por convenção.
2. **Auditável:** qualquer adulteração é detectável — o admin vê "hash chain quebrada em <data>" e pode agir.
3. **Rastreável:** cada transmissão, gravação, ordem e mudança de estado deixa rastro que liga o evento anterior ao posterior — o bordo e o terra compartilham a mesma corrente.

## O que foi MEDIDO (a prova de cada item — nada estimado)

| # | Item | Prova (`arquivo:linha` / medição) |
|---|---|---|
| 1 | O banco de operação já tem `auditoria_acesso` (schema-fase4.sql:93) — mas só cobre login/acesso a câmera, não transmissão/gravação | `db/schema-fase4.sql:93-101` |
| 2 | `transmissoes` (schema-transmissao.sql:16) e `gravacoes` (:136) já têm `motivo` e timestamps — mas sem encadeamento criptográfico | `db/schema-transmissao.sql:16-32, 136-148` |
| 3 | `ordens_do_bordo` (:38) já registra ciclo completo (pedido→entregue→atendida→erro) — mas sem hash chain | `db/schema-transmissao.sql:38-53` |
| 4 | O admin (`admin/admin.js`) já mostra histórico de transmissões — sem indicador de integridade | `admin/admin.js` (rotas `/api/transmissoes/*`) |
| 5 | O dono já decidiu "histórico/auditoria nunca é apagado" e "a chave nunca entra em log/auditoria, só a pegada sha256" (domain.md:21-22) — a hash chain estende a mesma política para toda a trilha de operação | `_reversa_sdd/domain.md:21-22` |

## Critérios de aceite da Fase 1 (T001-T003)

1. **T001** — Schema da trilha: tabela(s) SQLite com `id`, `tipo`, `payload`, `hash_entrada`, `hash_entrada_anterior`, `criado_em`, `origem` (bordo/terra). PK é o `id` (UUID v4). `hash_entrada_anterior` = hash da linha anterior (ordenada por `criado_em`). A primeira entrada tem `hash_entrada_anterior = 'GENESIS'`. Nenhum `UPDATE` ou `DELETE` é permitido — só `INSERT`.
2. **T002** — Motor de escrita: módulo Python (`_reversa_forward/067-*/trilha.py`) com `registrar(tipo, payload, origem)` que calcula o hash, busca o hash da última entrada e insere. `validar_integridade()` que percorre a corrente e devolve `(ok: bool, falhas: list)`. `ultimo_hash()` que devolve o hash da última entrada. O módulo não depende de nada fora de `db/pipeline.db` (o banco de operação).
3. **T003** — Prova: (a) `registrar` 3 eventos → a corrente fecha (hash_entrada_anterior de cada um aponta para o hash do anterior); (b) adulterar um registro no banco → `validar_integridade` detecta e devolve a falha com a linha e o hash esperado vs. encontrado; (c) `registrar` em paralelo (threads) não corrompe a corrente (serialização via transação SQLite). A prova roda sem banco real (usa `:memory:` SQLite).

## Fora de escopo da Fase 1

- A visão `/admin` (Fase 2 — T004 em diante).
- Os alertas no dashboard (Fase 3).
- O auto-reparo entre bordo e terra (Fase 4).
- `bump`/release: a rodada fecha com o **teste do dono** (regra de versão do Reversa).

## Dúvidas

- [DÚVIDA] **Payload máximo**: o `payload` da trilha é um blob JSON ou TEXT com limite? Sugiro TEXT (sem limite de tamanho) — o SQLite lida bem com TEXT até 1B, e eventos de transmissão raramente passam de alguns KB.
- [DÚVIDA] **Retenção**: a trilha tem retenção (apagar entradas com mais de N dias) ou é permanente? O dono diz "histórico nunca é apagado" — sugiro permanente. Se houver limite de espaço, o auto-reparo (Fase 4) pode arquivar.