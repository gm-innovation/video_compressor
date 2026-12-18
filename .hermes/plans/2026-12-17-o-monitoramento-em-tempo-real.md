# Plano (apontador) — 068: o monitoramento da frota em tempo real

**Status:** `requirements`→`clarify`→`plan`→`to-do` fechados e **aprovados pelo dono** (17/12/2026);
o `coding` (T001–T012) **andou** e a MEDIÇÃO corrigiu o próprio plano. Falta T013–T018.
**O plano NÃO mora aqui:** este arquivo é o apontador para o artefato do Reversa (convenção do dono/gate).

- **Feature:** `_reversa_forward/068-o-monitoramento-em-tempo-real/`
- **Requirements (o estado MEDIDO, fato → `arquivo:linha`):**
  `_reversa_forward/068-o-monitoramento-em-tempo-real/requirements.md`
- **Estágio atual:** `todo` (execução) — próximos: `audit` → `sync`
- **Sem `bump`/release nesta rodada** (o pacote só depois do teste do dono no bordo — T018).
- **Prova:** `test-068-monitoramento.py` (9 casos: 3 vermelhos no `HEAD`, 9 verdes depois) ·
  `audit/T001-T003-medicoes-e-prova-vermelha.md`

## A medição corrigiu o plano (T001/T002) — registro completo no audit

| Item | O que a medição disse | Decisão |
|---|---|---|
| T009 (dwell de 30 s) | a anti-pisca **já existe**: janela de **300 s** com o pior-sinal (`api.py:2342`, `:2345-2391`, `:2414-2417`) | **cancelado**; entra `mudo_s` 180/600 → **60/180** (`api.py:2819-2825`) |
| T011 (criar idade por embarcação) | **já existia** (`admin.js:2926`, `:3817-3818`); o que congelava era a assinatura do `_bloco` sem o carimbo `e.em` (`:3393`) | **redefinido** para `_baldeDaIdade(e.em)` na assinatura |
| T012 (textos) | o relógio do painel por embarcação era **60 s** (`:109`) e o texto dizia "auto-refresh **5 s**" com o relógio em **15 s** | **P0**: `A.timer` **10 s**, `A.timerSaude` **10 s**, texto 10 s, diagnóstico 180/600 → 60/180 |

**Números vigentes:** cadência do retrato **10 s** · relógio da tela **10 s** · painel por embarcação **10 s** ·
limiar de silêncio **60/180 s** · anti-pisca **300 s** (existente) · aceite de campo **≤ 2 ciclos (≤ 20 s)**.

**Regra de ordem (Reversa):** `requirements` → `clarify` → `plan` → `to-do` fecham antes da primeira linha de
código; o gate de aprovação é humano.
