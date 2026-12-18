# 068 — Roadmap (o monitoramento da frota em tempo real)

**Feature:** `_reversa_forward/068-o-monitoramento-em-tempo-real/` · **Estágio:** `plan` → `to-do`
**Gate (MEDIDO 17/12/2026):** `allowLegacyEdits=false`; os caminhos desta rodada —
`ground/agente_de_ordens.py`, `ground/api.py`, `admin/admin.js`, `admin/index.html` — **já estão em
`allowedPaths`**. Nada desta feature escreve em `desktop/` (por isso a cadência sai pelo default do produto,
não por variável no instalador).

## 1. Contexto

O dono conferiu o painel "Monitoramento da frota" (`/admin`) contra a máquina ao vivo, no PC de bordo, e
relatou: *"demora mais de 60 s para atualizar, cliquei várias vezes em Atualizar e nada mudava"*. A tela é
conferida por operação; hoje ela desenha o retrato periódico do bordo, sem dizer a idade de cada número.

## 2. Problema (medido)

| # | Fato | Prova |
|---|---|---|
| P1 | O bordo manda o retrato a cada **60 s** e nada no produto baixa isso | `ground/agente_de_ordens.py:986-993` |
| P2 | Os KPIs do corpo saem do retrato guardado (não da máquina) | `ground/api.py:2691`, `2753`, `2760`, `2804` |
| P3 | O clique re-lê de verdade (rota sem cache) mas **não redesenha** quando a assinatura do bloco é igual | `admin/index.html:194`, `admin/admin.js:4945` → `3221`; `_bloco` em `admin/admin.js:3060`; `no-store` em `ground/api.py:5795` |
| P4 | Existe **uma só** idade na tela (retrato mais novo da frota) | `admin/admin.js:3244` |
| P5 | A régua de estado usa 75%/90% e não tem dwell — a 60 s já piscava (058) | `admin/admin.js:3253`; `ground/api.py:2473` |

## 3. Objetivo

Fazer o painel acompanhar a máquina de perto **e** nunca deixar o operador na dúvida sobre o que ele está
vendo: cadência curta, idade visível por número e clique com resposta sempre.

## 4. Escopo

**Dentro:** a cadência do retrato no bordo; o dwell da classificação; o comportamento do clique manual; a idade
por bloco/embarcação; os textos que anunciam a cadência. **Fora:** push/streaming (o bordo não recebe conexão —
regra em `ground/agente_de_ordens.py:1115`); o vídeo ao vivo e os "FLUXOS NO MEDIAMTX" (já lidos ao vivo);
o laço de ordens (2 s) e a licença (300 s); `bump`/release — a rodada fecha com o **teste do dono**.

## 5. Fases (P0/P1/P2 dentro de cada uma)

**Fase 1 — Preparação**
- **P0** `T001` Medir o estado vivo: a idade real do retrato no terra e o intervalo do bordo (log do processo), evidência em `audit/`.
- **P0** `T002` Fechar os números (tabela da §6) no `actions.md` antes do código.
- **P0** `T003` Escrever a prova vermelha que falha no `HEAD` (o código velho tem de rodar a prova).

**Fase 2 — Testes (a prova antes do código)**
- **P0** `T004` Cadência: `intervalo_da_saude()` devolve 10 s por padrão e respeita a env.
- **P0** `T005` **REDEFINIDO EM T001/T002** (era "dwell de 2/3 leituras"): a régua de silêncio acompanha a
  cadência — `mudo_s` 60 s/180 s; e a anti-pisca de 300 s que já existe continua de pé (prova, não código).
- **P1** `T006` Clique: payload idêntico → "sem novidade desde HH:MM:SS"; payload novo → redesenho.
- **P1** `T007` Idade: a tela mostra a idade do retrato daquela embarcação (bloco do equipamento e "no ar").

**Fase 3 — Núcleo**
- **P0** `T008` `ground/agente_de_ordens.py`: default 10 s (env continua mandando).
- **P0** `T009` **CANCELADO (T001/T002)**: a anti-pisca já existe e é mais forte — janela de **300 s** com o
  pior-sinal (`ground/api.py:2342`, `_sinais_com_janela` `:2345-2391`, `_saude_resumida` `:2414-2417`). Um
  dwell de 30 s duplicaria e enfraqueceria. Entra no lugar: `mudo_s` **180/600 → 60/180** (`:2819-2825`) —
  cadência curta com limiar velho = verde falso com o bordo calado 3 min. **FEITO.**
- **P0** `T010` `admin/admin.js`: redesenho forçado no clique + selo "sem novidade desde HH:MM:SS".
- **P1** `T011` **REDEFINIDO (T001/T002)**: a idade por embarcação **já existia** (`admin/admin.js:2926`
  no cartão e `:3817-3818` no painel). O defeito medido é outro — a assinatura do `_bloco` não carregava o
  carimbo `e.em` (`:3393`), então a idade **congelava** com número repetido. Vira: `_baldeDaIdade(e.em)` na
  assinatura. **FEITO.**
- **P0** `T012` Relógios e textos alinhados (**achado T001/T002**): `A.timer` 15 s → **10 s**
  (`admin/admin.js:103`), o painel de saúde de CADA embarcação `A.timerSaude` 60 s → **10 s** (`:109`), o
  texto "auto-refresh **5 s**" (errado — era 15 s) → "auto-refresh 10 s" (`:3244`), faixas do diagnóstico
  180/600 → 60/180 (`:3323-3325`). **FEITO.**

**Fase 4 — Integração**
- **P0** `T013` Os três níveis (frota/empresa/embarcação) com a idade e o clique novos.
- **P0** `T014` Suíte da ÁREA antes/depois, todo vermelho classificado (mapa na §9).
- **P1** `T015` Navegador real (CDP) contra o `Handler` real: clique idêntico → selo; dado novo → redesenho.

**Fase 5 — Polimento**
- **P1** `T016` `audit/cross-check.md` + evidência da rodada em `audit/`.
- **P1** `T017` Publicar (branch/PR) **sem release**.
- **P0** `T018` Prova de campo com o dono no bordo: painel × máquina dentro de ≤ 2 ciclos do retrato.

## 6. Números fechados (antes da primeira linha de código)

| Alvo | Número | Onde | Origem |
|---|---|---|---|
| Cadência do retrato no bordo | **10 s** | `ground/agente_de_ordens.py:986-993` | decisão técnica (piso do produto) |
| Anti-pisca do estado | **300 s** (JÁ EXISTE: pior-sinal da janela) — T009 cancelado | `ground/api.py:2342` | medido no T001 |
| Limiar de silêncio (`mudo_s`) | **60 s** atenção / **180 s** problema (era 180/600) | `ground/api.py:2819-2825` | medido no T001 (cadência 10 s) |
| Relógio da tela / do painel por embarcação | **10 s** / **10 s** (eram 15 s / 60 s) | `admin/admin.js:103`, `:109` | medido no T001 |
| Assinatura do cartão com a idade | balde de **10 s** do carimbo `e.em` | `admin/admin.js:3393` | medido no T001 (M10) |
| Defasagem aceita no aceite de campo | **≤ 2 ciclos do retrato (≤ 20 s)** | prova com o dono | decisão técnica |
| Atraso aceito no clique com dado igual | **resposta imediata** (selo "sem novidade desde HH:MM:SS") | `admin/admin.js` | pedido do dono |

## 7. Arquitetura da mudança

- **Bordo → terra:** só o intervalo muda (default do produto). O caminho do envio não muda
  (`agente_de_ordens.py:1091`, `POST /api/saude-do-bordo`).
- **Terra:** a classificação ganha dwell; o resto do `resumo_da_frota` continua o mesmo (o `em` por embarcação
  já viaja — `ground/api.py:2691`).
- **Tela:** o clique passa a redesenhar sempre e a marcar a novidade; a idade por número entra nos blocos.
- **Nada em `desktop/`:** a cadência sai do default, então o instalador não precisa mudar.

## 8. Restrições e riscos (medidos)

- **Tráfego:** o retrato sobe 6× mais. Ele é pequeno; o custo tem de ser medido no bordo (T001) e anotado.
- **Pisca de alerta:** sem o dwell, a cadência curta multiplica a troca de estado — é o risco número um (§6).
- **Suíte da área:** `e2e-admin-unificado.py` já é vermelho no `HEAD` (medido em 17/12/2026, rc=1) — vermelho
  pré-existente, não da rodada; a comparação tem de ser linha a linha.
- **Prova contra a própria tela não vale:** a única prova aceita compara com a FONTE (retrato recebido/máquina).

## 9. Mapa de prova (a suíte da área)

`tests/test-dashboard-frota.py`, `tests/test-monitoramento-da-frota-055.py`,
`tests/e2e-saude-do-bordo-no-admin.py`, `tests/e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo.py`,
`tests/e2e-admin-unificado.py` (vermelho pré-existente), `tests/e2e-escopo-no-admin.py`, mais a prova nova
(`tests/test-068-*`) no harness da área. Roda SERIAL.
Aceite de campo: comparação lado a lado no PC de bordo.

## 10. Critério de pronto

1. Cadência do retrato: **10 s** por padrão, medido no bordo (não inferido do código).
2. Defasagem painel × máquina no aceite de campo: **≤ 2 ciclos (≤ 20 s)**.
3. Clique com payload idêntico: **100%** dos cliques produzem resposta visível (selo ou redesenho) — zero
   clique mudo.
4. Idade visível: **2 lugares** (bloco do equipamento e "no ar" por embarcação) com idade do retrato daquela
   embarcação.
5. Pisca: a janela de **300 s** continua de pé (o pior-sinal da janela), provada por teste — o dwell de 30 s
   do plano original foi cancelado no T001/T002 por duplicar algo mais forte que já existia.
6. Suíte da área: mesmos vermelhos do `HEAD` (linha a linha), nenhum teste que passa no `HEAD` e falha aqui.
7. **Sem `bump`/release** neste fecho: o pacote só depois do teste do dono.
