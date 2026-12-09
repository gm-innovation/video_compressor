# 038 — audit (SPEC ↔ CODE ↔ TEST)

**Rodada:** 0.67.0 (sem release — a regra do dono é não empacotar antes do teste dele).
**Prova:** `tests/test-o-dez-segundos-atravessa-o-bloco.py` (tela real: Chromium + API local + SQLite, 1 câmera, 61 blocos de 60 s).

## 1. Matriz SPEC ↔ CODE ↔ TEST

| Requisito | Onde (CODE) | Prova (TEST) | Escala |
|-----------|-------------|--------------|--------|
| RF-01 — o `−10 s` que passa do início vai ao bloco ANTERIOR, descontando o excedente | `app/app.js` — `pulo()` + `blocoAnteriorDe()` + `irParaBloco()` | A: `o -10 s ABRIU o bloco ANTERIOR` + `e caiu a 7 s do fim do bloco de cima (t=53,19, esperado ~53,0)` | 🟢 CONFIRMED |
| RF-03 — reusa o caminho do clique no bloco (sem caminho novo) | `irParaBloco` → `tocarTrecho` | A: `o <video> carregou o bloco anterior` | 🟢 CONFIRMED |
| RF-02 — o `+10 s` não regride | (não muda: o `ended` → `aoTerminarSlot`) | B: `o +10 s no meio do bloco NAO troca de bloco` + `avancou ~10 s (5,00 → 15,00)` | 🟢 CONFIRMED |
| RF-05 — no limite do dia, para na borda | `blocoAnteriorDe` devolve `null` (`i <= 0`) | C: `nao inventou um bloco ANTERIOR ao primeiro do dia` + `o -10 s parou na BORDA (t=0)` | 🟢 CONFIRMED |
| RF-04 — não sai do trecho marcado | `blocoAnteriorDe` + `limitesDoTrecho` | (a prova não marca trecho; o recorte é o mesmo critério do `proximoBlocoDe`) | 🟡 INFERRED |

## 2. A prova VERMELHA (o código de 0.66.0, sem a 038)

`git stash push -- app/app.js` (só o `app.js` de antes da 038) → `rc=1`, **3 FALHAS**:

```
FALHA o -10 s ABRIU o bloco ANTERIOR (li: bloco-20261209-094900.mp4)
FALHA o <video> carregou o bloco anterior (li: bloco-20261209-094900.mp4)
FALHA e caiu a 7 s do fim do bloco de cima (t=-1.00, esperado ~53.0)
```

É exatamente o defeito do dono: o bloco **não troca** (fica no de baixo) e o `currentTime` volta a **0** — o
`Math.max(0, …)` do `pulo`. Com o fix: `rc=0`, **TUDO VERDE**, o `t` cai em **53,19 s** (o alvo era ~53). De
volta ao fix: `rc=0`. Saídas: `scratch/038-{verde,vermelho,verde2}.txt`.

## 3. O caminho do conserto

- `blocoAnteriorDe(arquivo)` — o espelho do `proximoBlocoDe` para o recuo; `null` no primeiro bloco (do
  trecho ou do dia).
- `pulo(-10)` — com `alvo < 0`, `irParaBloco(antes, d + alvo)`: o excedente (`d + alvo`) vira a posição no
  bloco de cima.
- `irParaBloco(bloco, off)` — reusa o `tocarTrecho` e **espera o `<video>` mostrar o bloco e o metadado
  chegar** antes de buscar o ponto. A primeira rodada da prova reprovou a versão que buscava direto
  (`t=0,10`): o seek caía num `<video>` que ainda não tinha o bloco.

## 4. Deploy

VPS `187.127.60.250:8085` — `app/app.js` em `/opt/pipeline/app/app/` (md5 conferido, `/app/` 200).

## 5. Limites

- Sem release: a regra do dono (*"proibido release/bump antes do teste dele"*) — a 038 fica no `main` e na
  VPS para o teste dele; o pacote sai depois.
- O `+10 s` na borda do FIM do bloco continua pelo caminho antigo (o `ended` → o próximo bloco): a prova
  garante que ele **não** regrediu, mas o caminho é o de sempre.
