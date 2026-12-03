# Auditoria — feature 021 (a agulha onde o dono clica)

## SPEC ↔ CODE ↔ TEST

| Requisito | Código | Prova | Escala |
|---|---|---|---|
| R-A o clique manda | `app.js` `pointerdown` → `S.agulhaDoUsuario = true`; `agulhaDoVideo` → `if (S.agulhaDoUsuario) return;` | `tests/e2e-a-agulha-onde-eu-clico.py` §1 | 🟢 CONFIRMED |
| R-B a agulha dentro do trecho | idem (a bandeira segura o cursor até o `<video>` trocar de bloco) | `…-onde-eu-clico.py` §2 | 🟢 CONFIRMED |
| R-C não regride "acompanha o vídeo" | `usarSlot` → `if (tocar) S.agulhaDoUsuario = false;` | prova 020 (marcador + ciclo) verde | 🟢 CONFIRMED |
| R-D sem erro de JS | — | `…-onde-eu-clico.py` §3 | 🟢 CONFIRMED |

## Prova vermelha (antes × depois)

- **Antes (0.53.0):** `tests/e2e-a-agulha-onde-eu-clico.py` → **2 FALHAS** (cursor `1032,04` num clique
  `1043,00`; agulha no bloco do vídeo). Sonda 030b na VPS: cliques 0,55/0,70/0,85 paravam a agulha em
  **1030** (erro até **−488 px**).
- **Depois (0.54.0):** `TUDO VERDE`. Sonda 030b na VPS (ao vivo, deployado): 0,55/0,70/0,85 → **1040/1043/1046**;
  a agulha fica dentro do trecho. Regressão **97/97**.

## Riscos varridos

- **Re-render do mesmo bloco** (`desenharTrecho` a cada ~2 s): a bandeira só baixa no ramo em que o `<video>`
  **troca** de bloco (`dataset.arquivo`/`dataset.url` diferentes) — o re-render não a arranca.
- **Ciclo D-1:** o `aoTerminarSlot` passa pelo `usarSlot` (bloco novo) → baixa a bandeira → a agulha volta a
  acompanhar dentro do trecho. A prova 020 continua verde.
- **Bordo:** nenhuma linha tocada; app de captura **congelado**.

## Veredito

**Funcionou 100%** o que o dono apontou (a agulha onde ele clica e a agulha dentro do trecho), provado em
vermelho→verde na máquina local e ao vivo na VPS.
