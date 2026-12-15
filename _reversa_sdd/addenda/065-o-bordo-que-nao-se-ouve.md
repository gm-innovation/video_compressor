# Adendo 065 — O bordo que não se ouve

**Feature:** `065-o-bordo-que-nao-se-ouve` · **Data:** 2026-12-15 · **Cenário:** legado

## Vigência

Vigente desde 2026-12-15.

## Resumo da entrega

Os 2 achados medidos no bordo `DESKTOP-78DSH57` (15/12/2026): a API local do bordo atende em **8765** e o agente
falava com ela em **8085** (o default do lado terra) — por isso o `iniciar`/`desligar` nunca chegavam e o vivo
não subia. A entrega: o `base_local()` resolve a porta pela mesma fonte do servidor, e o log da rodada nomeia o
lado que falhou. **8 das 12 ações concluídas** (T001, T003–T008, T010); abertas de propósito: T002 (P1,
dispensável), T009 (P2, condicional), T011 (release + instalação) e T012 (o teste do dono).

## Impacto por artefato da extração

| Artefato | Seção | Tipo de impacto | Delta |
|---|---|---|---|
| `_reversa_sdd/architecture.md` | o agente de ordens do bordo (o elo com a API local) | `regra-alterada` | A porta da API local do agente passa a ser a do servidor (8765) — ver o `legacy-impact.md` da 065 |
| `_reversa_sdd/domain.md` | a regra "o bordo obedece à ordem do terra" | `regra-alterada` | A ordem só chega ao vivo se o agente falar com a API local na porta certa — ver o `legacy-impact.md` da 065 |

## Regras sob vigilância

- `W001`, `W002` — ver `_reversa_forward/065-o-bordo-que-nao-se-ouve/regression-watch.md`.

## Fontes

- `_reversa_forward/065-o-bordo-que-nao-se-ouve/` — `requirements.md`, `clarify.md`, `roadmap.md`, `actions.md`,
  `legacy-impact.md`, `regression-watch.md`, `progress.jsonl`, `audit/cross-check.md`.
