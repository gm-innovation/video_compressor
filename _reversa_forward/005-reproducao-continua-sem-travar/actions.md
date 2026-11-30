# Ações — 005: reprodução contínua sem travar (0.38.0)

> Cada ação é pequena, revisável e presa a um requisito (RF/RN) e a uma prova.

| # | Ação | Arquivo | Requisito | Prova | Pri |
|---|------|---------|-----------|-------|-----|
| A-01 | Prova vermelha antes da correção | `tests/e2e-reproducao-continua-sem-travar.py` | RN-03 | a própria prova | P0 |
| A-02 | Player de **dois `<video>`** (monta uma vez) | `app/app.js` `montarPlayer` | RF-03 | `e2e-reproducao-…` §1 | P0 |
| A-03 | `usarSlot` — troca = **visibilidade**, não recriação | `app/app.js` `usarSlot` | RF-03 | `e2e-reproducao-…` §3 | P0 |
| A-04 | **Pré-busca** do próximo bloco (blob) enquanto o atual toca | `app/app.js` `preBuscar` | RF-02 | `e2e-reproducao-…` §2 | P0 |
| A-05 | Pedido ao bordo do próximo sai **cedo** (abertura do atual) | `app/app.js` `desenharTrecho`/`pedirSeFalta` | RF-01 | `e2e-reproducao-…` §2 | P0 |
| A-06 | **Emenda** no fim do atual por troca de visibilidade | `app/app.js` `aoTerminarSlot` | RF-03/RF-04 | `e2e-reproducao-…` §3 | P0 |
| A-07 | Não estiver em terra: **esperar com recado** (D-02) | `app/app.js` `pintaEstadoDoTrecho` | RF-07 | `e2e-play-…` §7 | P1 |
| A-08 | Pedido do trecho **uma vez** por sessão (sem `alert` na pré-busca) | `app/app.js` `pedirSeFalta`/`pedirTrechoDoHd` | RF-05 | `e2e-play-…` §6 | P1 |
| A-09 | CSS dos **dois `<video>`** empilhados | `fronts/vms.css` `.duplo-video` | RF-03 | `e2e-reproducao-…` §1 | P0 |
| A-10 | Provas passam a olhar o `<video>` **ATIVO** | `tests/e2e-play-…`, `tests/e2e-tela-do-radar-…` | RF-03/RN-03 | ambas | P0 |
| A-11 | Prova nova entra na **suíte** | `tools/regressao-0130.py` | — | regressão | P0 |
| A-12 | Bump **0.38.0** + deploy + build + release + vault | `tools/_tmp_0380_bump.py` | — | release | P0 |

## Fora de escopo (não entra nesta rodada)

- **Contínuo de GRAVAÇÃO** (arquivo único no bordo) — herdado (L-03 da 004).
- **Miniaturas/filmstrip na fita** (B-03) — o material do dono cobre isso; é aparência, não o travar.
- **IA / timelapse** dos repositórios citados — o produto não detecta conteúdo.
