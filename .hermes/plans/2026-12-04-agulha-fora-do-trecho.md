# Plano — 0.58.0 (feature 025): a agulha volta FORA do trecho quando ele finaliza

Dono, 04/12/2026: *"a agulha continua retornando fora do trecho selecionado quando o finaliza"* (1 imagem:
a agulha em **15:13:08**, com a fita mostrando a régua 15:13 / 15:14).

## O que está medido (inspeção do código, `app/app.js`)

O ciclo D-1 (022) é: ao alcançar o `ate`, `pararNoAte()` (l.1983) chama `aoTerminarSlot()` (l.1957), que
aponta `S.tocando` para o PRIMEIRO bloco do trecho e chama `usarSlot(..., tocar=true)`.

O defeito está no **seek de volta** dentro do `usarSlot` (l.1933-1944):

```js
if (off > 0.25) {
  const buscar = () => { try { if (v.currentTime < off - 0.5) v.currentTime = off; } catch (e) {} };
  v.addEventListener('seeked', soltar, { once: true });
  if (v.readyState >= 1) buscar(); else v.addEventListener('loadedmetadata', buscar, { once: true });
}
```

Esse guarda `v.currentTime < off - 0.5` existe para a **PRIMEIRA entrada** (o `<video>` abre em 0 e precisa
pular para o `de`). Na **volta do ciclo**, o `<video>` do primeiro bloco **já está DEPOIS do `off`** (ele é o
mesmo elemento que tocou aquele bloco, ou o bloco carregado no slot oculto) — então a condição é falsa, **o
seek não acontece** e o vídeo segue de onde estava.

Consequência: o ciclo TROCA o bloco para o primeiro do trecho (a fita desenha certo), mas o `<video>` abre na
posição **residual** daquele bloco (tipicamente o FIM dele), e a agulha — que segue o vídeo (`agulhaDoVideo`,
l.2002) — aparece **fora do `de` marcado**. É exatamente "retornando fora do trecho selecionado".

O caso mais visível é o trecho **dentro de UM bloco só** (`lim.primeiro === lim.ultimo`): o `<video>` está no
`ate` (ex.: 15:13:40) e é reusado sem seek → a agulha "volta" para 15:13:4x, fora do recorte marcado.

## Fase 1 — MEDIR (P0, antes de qualquer linha de código)

- Sonda na VPS com o Chrome (Playwright, `channel="chrome"`): abrir `/app/`, marcar um trecho que (a) caiba
  num bloco e (b) cruze 2 blocos, deixar o ciclo acontecer, e **logar** `S.selecao.de`, `S.tocando.arquivo`,
  `v.currentTime` e `S.cursor` no instante do ciclo.
- Prova de VERMELHO em cima de `tests/e2e-o-fim-do-trecho-no-ate.py` (022): a agulha no ciclo tem de ficar em
  `[de, ate]`, não perto do fim do bloco. Roda hoje → vermelha (é o defeito).

## Fase 2 — CORRIGIR (P0)

No `usarSlot`, o seek de volta tem de **valer nas duas pontas**:

- quando o alvo é o **primeiro bloco do trecho e o vídeo JÁ PASSOU do `off`**, reposicionar em `off`
  (`v.currentTime = off`) — em vez de deixar a posição residual;
- manter a proteção que impede o `aoTerminarSlot`/troca de aba de arrastar o vídeo de volta ao `de`
  **no meio** do trecho (o comentário da 020) — a correção é reconhecer que o reposicionamento só é
  devido quando a TROCA DE BLOCO acontece de fato (ciclo/entrada), e não num re-render do mesmo bloco.

## Fase 3 — PROVAR + REGRESSÃO + PUBLICAR (P0)

- Prova NOVA `tests/e2e-a-agulha-no-inicio-do-trecho-ao-ciclar.py` (vermelha antes, verde depois), medindo a
  agulha em `[de, ate]` no ciclo, nos dois casos (1 bloco e 2 blocos).
- Regressão alvo **101/101**; as provas 022 (`e2e-o-fim-do-trecho-no-ate.py`), 024
  (`e2e-o-baixar-do-trecho-e-o-hd-que-nao-para.py`), 016 (`e2e-o-player-nao-vaza-de-tela.py`) e 021 não
  podem regredir.
- Publicar: bump 0.58.0, deploy na VPS, commit + push (chamadas separadas), build, release, vault.

## Pendências já abertas (não entram aqui)

- F5 da 024: a varredura dos bugs intermitentes da tela de Gravações.
- Confirmação do dono na tela (0.57.0).

## Aprovação

Aguardando **"aprovado"** do dono para começar pela Fase 1 (a medição).
