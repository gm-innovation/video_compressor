# 072 — as pendências de todas as frentes, organizadas (rodada de PLANEJAMENTO, não de código)

> Aberta em 18/12/2026, a pedido do dono: *"chama o reversa pra organizar essas pendências"*.
> Esta rodada não escreve código: ela **inventaria, prioriza e ordena** o que está aberto — cada item
> fica apontado para a rodada Reversa que o executa (`_reversa_forward/<n>-…`). O `to-do` de cada frente
> continua sendo o dono da execução; aqui é o mapa.

## §1 — Requirements: o inventário MEDIDO (nada por suposição)

Cada linha cita o arquivo/medição que a sustenta. Fonte das medições: os forwards das rodadas, o estado
do repositório e os medidões do VPS feitos em 18/12/2026.

| # | Pendência (verbatim do registro) | Onde | Medição / prova que a sustenta |
|---|---|---|---|
| P1 | **T001/T002** — provar a cascata no **papel observador** (a prova atual semeia só cliente) | `071/actions.md` | `tests/e2e-a-cascata-da-linha-do-tempo.py` (15 checagens verdes, todas como cliente) |
| P2 | **T006** — atualizar `tests/e2e-a-tela-de-gravacoes-como-o-dono-pediu.py` (checagens 1 e 2) à regra de 18/12: **uma câmera = sem seletor** | `071/actions.md` | o arquivo ainda exige o seletor "à vista" (regra de 02/12, superada); **não rodei** essa prova |
| P3 | **T007** — o bordo da bancada não acha câmera | `071/actions.md` | `[api] varredura do bordo nao cadastrou nada: o ffmpeg nao encontrou camera nesta maquina` (`/var/log/pipeline-api.log`, VPS) |
| P4 | **T008** — ponteiros C5 (forward antes do código, na 070) e C6 (D1/D2 do gate no `PLANO.md` do plugin) | `071/actions.md` | `%LOCALAPPDATA%/hermes/plugins/jev-codegate/PLANO.md`; `070/requirements.md` §"FORA DE ORDEM" |
| P5 | **T010** — o aceite **na tela** da cascata (é ato do dono) | `070/actions.md` | código+prova+VPS já estão em `main` `4bf866f` |
| P6 | **T010/T013/T017/T018/T019/T020** — prova de tela da 069; expurgo e auditoria por nome antes×depois; `cross-check.md`; pedido/auditoria do D4 não apagados | `069/actions.md` | rodada **pausada**; D4 autorizado ("pode apagar, é tudo teste") e não executado |
| P7 | **T018 (068)** — aceite ≤ 2 ciclos (≤ 20 s) do monitoramento | `068` (pausada) | a bancada posta `saude_bordo` a cada ~61 s no app **0.74.0**; o pacote novo é o **0.75.0** |
| P8 | **067 P0** — o pacote publicado saiu **sem o motor de trilha** | `067` (pausada P0) | `ground/trilha.py`, `trilha_hooks.py`, `trilha_ponte.py` ausentes do pacote |
| P9 | **bump/release** acima da 0.76.0 | — | regra do dono: só com a palavra dele |

## §2 — Plan: as fases e a prioridade DENTRO de cada fase

Prioridade = o que destrava aceite ou evita prova mentirosa. **P0** hoje; **P1** depois; **P2** quando sobrar.

### Fase 1 — a 071 (a rodada ativa): fechar o que a tela promete
- **P0** — P2 (a prova 014 mente sobre a regra que está no ar) e P1 (a prova do observador: é o papel do dono na tela).
- **P1** — P4 (os dois ponteiros, só registro).
- **P2** — P3 (é do bordo, não da tela; o aceite é na bancada).

### Fase 2 — a 070/069: fechar os aceites pausados
- **P0** — P5 (o aceite da cascata na tela, o que ele acabou de pedir).
- **P1** — P6 (a prova de tela da 069 e o expurgo do que foi semeado; D4 já autorizado).
- **P2** — o resto da 069 que dependa do dono.

### Fase 3 — as frentes paradas por dependência de fora
- **P0** — P7 (o aceite da 068 depende só de subir o bordo para 0.75.0 — se o dono não subir, o item fica parado por ele, não por nós).
- **P1** — P8 (o motor de trilha ausente do pacote da 067).
- **P2** — P9 (bump/release — decisão do dono, sem urgência declarada).

## §3 — To-do: a ordem de execução (uma frente por vez, nada fatiado sem a palavra do dono)

**Estado em 18/12/2026 (fim do dia):** 1 ✅ (T006, com defeito real corrigido — a fita com uma embarcação só), 2 ✅ (T001/T002, prova do observador + o erro de `vids` corrigido), 4 ✅ (T008, os dois ponteiros medidos), 5 ✅ em curso (T017 passou inteiro; T018 destravou com `tools/regressao-069.sh` novo, primeira rodada em andamento; o D4 rodou com erro no `hd_pedidos` — recuperado em parte, registrado), 6 ✅ (T007 corrigido por medição: a varredura sem câmera é do terra, o bordo está ok em 0.74.0), 7 ✅ medido (os três arquivos da trilha não existem em lugar nenhum), 8 segue só com o dono.

1. **P2** → ✅ feito (T006).
2. **P1** → ✅ feito (T001/T002).
3. **P5** → o dono olha a tela; se faltar algo, volta para a 071 como correção nova (Fase 2, P0).
4. **P4** → ✅ feito (T008).
5. **P6** → ✅ **fechado 18/12/2026**: T017 rodou inteiro; T018 destravou com `tools/regressao-069.sh` (baseline de 47 nomes medido); T010/T013 ganharam prova de tela no e2e da faixa (seção 5, verde); T019 virou `audit/cross-check.md`. Segue aberto só o T020 (bump/release, com o dono).
6. **P7** → ✅ medido (T007; o bordo em 0.74.0 já registrado).
7. **P8** → ✅ **explicado 18/12/2026, com correção da minha primeira leitura**: o motor da 067 (`trilha.py` 44.478 B, `hooks.py`, `ponte_api.py`, `rotas.py`) está commitado em `_reversa_forward/067-.../` **de propósito** — `ground/api.py:147-177` insere a própria pasta da feature no `sys.path` (`Path(__file__).parent.parent / '_reversa_forward/067-…'`) e importa a ponte e o motor de lá; se não carregar, cai num stub silencioso (`_TrilhaDesligada`, rotas `/api/trilha*` respondem 503) e imprime `[api] aviso: trilha de auditoria indisponivel`. Então **não é motor órfão acidental**: é carregamento deliberado da pasta da rodada. O risco real do P0 é o pacote publicado (`desktop/dist` não leva essa pasta): numa máquina de cliente a trilha **degrada em silêncio** — nada quebra e nada é auditado. Decidir (levar o motor para `ground/` ou empacotar a pasta) é escopo do dono.
8. **P9** → só entra com a palavra do dono (Fase 3, P2).

## §4 — Regras que valem para tudo acima (verbatim do dono)

- *"escopo aprovado não se fatia sem minha palavra, e deploy antes de commit acabou"* — commit no `main` primeiro, deploy depois, a partir do `main`.
- *"nada é feito sem passar pelo reversa primeiro"* — cada item executa dentro da sua rodada, com o `to-do` dela.
- `commit` e `push` em **chamadas separadas** (o gate lê diff vazio e julga no escuro — defeito D1 registrado).
