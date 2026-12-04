# Audit — 022-a-agulha-volta-no-ate (rodada 0.55.0)

Método: prova vermelha **antes** da correção; defeito preso a SPEC↔CODE↔TEST; escala 🟢 CONFIRMED /
🟡 INFERRED / 🔴 GAP. Tudo medido na tela real (API local + Chromium) e na VPS ao vivo.

## Achados

- **R-A (a agulha para no `ate`) — 🟢 CONFIRMED.** Causa raiz medida pela **sonda 031f** na VPS, sobre os
  blocos reais do dono (`04-114600..114800`): `ate` marcado = 11:48:49, a agulha ia até **11:48:59,85** =
  **10,6 s** além do fim do trecho (o `aoTerminarSlot` só avança no fim do BLOCO). Depois da correção
  (`pararNoAte`), a mesma sonda dá `ate`=708,82 → max=**708,7888** (**−1,9 s**, dentro da folha de 0,03 min).
- **R-B (volta ao início no `ate`) — 🟢 CONFIRMED.** A prova `tests/e2e-o-fim-do-trecho-no-ate.py` (trecho
  com o `ate` no MEIO do último bloco) mede o cursor voltando ao `de` do trecho. **Vermelha** contra a
  0.54.0 (sobra de **10,0 s** e sem retorno); **verde** com o `pararNoAte` (max 528,468 ≤ ate 528,5; volta a
  526,0).
- **R-C (não regride a agulha onde o dono clica) — 🟢 CONFIRMED.** O `pararNoAte` só age no **último** bloco
  do trecho (`lim.ultimo.arquivo !== S.tocando.arquivo` → sai); a bandeira `S.agulhaDoUsuario` (021) segue
  valendo nos demais blocos. As provas da 021 e 019 seguem na regressão.
- **R-D (sem trecho, nada muda) — 🟢 CONFIRMED.** O `pararNoAte` sai cedo sem `S.selecao` ou fora do último
  bloco; a regressão (98 provas) cobre as jornadas sem trecho.
- **R-E (sem erro de JS) — 🟢 CONFIRMED.** A prova 022 (item 3) confere `pageerror` vazio; a sonda 031f roda
  o arraste + o ciclo sem erro.

## Riscos varridos

- **Ciclo D-1 preservado:** no `ate` do último bloco o `pararNoAte` chama o **mesmo** `aoTerminarSlot` que o
  `ended` chama — o `proximoBlocoDe` devolve o **primeiro** bloco do trecho (feature 020). Nada de novo no
  caminho.
- **O `<video>` que continua tocando escondido:** depois da troca, o `timeupdate`/`ended` do vídeo antigo
  caem no `slot !== P.ativo` e saem — comportamento já existente (as duas fases da 020/021).
- **Bordo intocado:** a correção é só `app/app.js` (tela). O app de captura segue congelado; o bordo continua
  mandando blocos de 60 s.
- **`ground/api.py` intocado:** o `py_compile` no deploy provou o lado terra saudável.

## Veredito

🟢 **CONFIRMED.** Onde antes a agulha tocava **10,6 s além** do trecho marcado e só então voltava, agora
**para no `ate` e volta ao `de` na hora**. Regressão **97 → 98**.
