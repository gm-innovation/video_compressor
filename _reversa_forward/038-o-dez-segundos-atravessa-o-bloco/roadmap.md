# 038 — roadmap (o que muda, em ordem)

| # | SPEC | Mudança | Arquivo | Escala |
|---|------|---------|---------|--------|
| 1 | RF-01 | `blocoAnteriorDe(arquivo)` — o espelho do `proximoBlocoDe` para o RECUO; `null` no primeiro bloco (do trecho ou do dia) | `app/app.js` | 🟢 CONFIRMED |
| 2 | RF-01 | `pulo(-10)`: alvo < 0 → `irParaBloco(anterior, d + alvo)` (o excedente vira a posição no bloco de cima) | `app/app.js` | 🟢 CONFIRMED |
| 3 | RF-03 | `irParaBloco` reusa o `tocarTrecho` (o caminho do clique no bloco) e busca o ponto no `loadedmetadata` — sem inventar caminho novo | `app/app.js` | 🟢 CONFIRMED |
| 4 | RF-04/05 | o recuo não vaza do trecho (`limitesDoTrecho`) nem do dia (`i <= 0`) | `app/app.js` | 🟢 CONFIRMED |
| 5 | RF-02 | o `+10 s` **não** muda (já atravessa pelo `ended` → `aoTerminarSlot`); a prova garante que não regride | `app/app.js` | 🟢 CONFIRMED |

## Cadeia de dependência

- 1 → 2 → 3 fecham o recuo (L1).
- 4 é o recorte (o que NÃO muda: o `+10 s` que já funciona).

## O que NÃO muda

- O `+10 s` (o `ended` do bloco emenda no próximo) — o dono confirmou que ele **passa para o bloco seguinte**.
- O `pararNoAte` (o ciclo D-1 do fim do trecho, feature 022) e a volta ao início (025).
- O `−10 s` no **primeiro** bloco: para na borda (não há "antes").
