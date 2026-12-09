# 037 — roadmap (o que muda, em ordem)

| # | SPEC | Mudança | Arquivo | Escala |
|---|------|---------|---------|--------|
| 1 | RF-01 | O seletor mostra o NOME do catálogo (`resumo.camera_rotulo`), depois o mapa de tipos, depois o tipo | `app/app.js` (`nomeDoCatalogo`) | 🟢 CONFIRMED |
| 2 | RF-01 | O `textContent` da opção passa a chamar `nomeDoCatalogo(k)`; o `value` continua o tipo | `app/app.js` (`preencherSeletorDeCamera`) | 🟢 CONFIRMED |
| 3 | RF-02 | O seletor usa a MESMA fonte da lista (`rotuloDe` → `camera_rotulo`) | `app/app.js` | 🟢 CONFIRMED |
| 4 | RF-03 | A agulha é medida: B1 (agulha do usuário não volta) e B2 (agulha do filme acompanha) | `tests/test-o-nome-da-camera-e-a-agulha.py` | 🟢 CONFIRMED |
| 5 | RN-03 | A medida da agulha é impressa e vai ao `audit.md` | prova + `audit.md` | 🟢 CONFIRMED |

## Cadeia de dependência

- 1 → 2 → 3 (o nome) fecham L1.
- 4 → 5 (a medida) fecham L2.
- A prova (4) cobre as duas: é a MESMA jornada (Gravações).

## O que NÃO muda

- O `value` da opção (a chave do filtro) — o cliente continua filtrando por tipo.
- A receita da agulha (a 021 a fechou); aqui só se MEDE.
