# 038 — O "−10 s" atravessa o bloco

- **feature-dir:** `_reversa_forward/038-o-dez-segundos-atravessa-o-bloco`
- **rodada prevista:** 0.67.0 (só depois do teste do dono)
- **aberta em:** 2026-12-09
- **origem (dono, verbatim):** *"o botão '-10s' não está funcionando corretamente, o máximo que ele retorna é até o final do bloco atual"*

## 1. O que o dono vê

No player do trecho (tela de Gravações), o `−10 s` **não volta 10 segundos** quando o vídeo está nos
primeiros 10 segundos do bloco: ele para no **início do bloco atual** e não pega o bloco anterior. O `+10 s`
tem o mesmo defeito na borda oposta.

## 2. A causa (medida no código)

`app/app.js:1882` — `pulo(seg)` escreve **só** o `currentTime` do `<video>`:

```js
v.currentTime = Math.max(0, Math.min(d || 1e9, (v.currentTime || 0) + seg));
```

O `<video>` carrega **um bloco** (≈ 1 min de gravação): `v.currentTime` vive entre 0 e o fim **daquele
bloco**, e o `Math.max(0, …)`/`Math.min(duration, …)` **trava** na borda. A emenda entre blocos só existe no
`aoTerminarSlot` (`:1994`), que dispara quando o bloco **acaba** — nunca para trás.

## 3. Requisitos funcionais

- **RF-01** — o `−10 s` que passa do início do bloco vai para o **bloco anterior** (a mesma câmera do
  trecho), descontando o excedente (`−10 s` em `currentTime=3 s` → 7 s antes do fim do bloco anterior).
- **RF-02** — o `+10 s` espelhado: passa do fim do bloco → **bloco seguinte**, mantendo o excedente.
- **RF-03** — o pulo **não recarrega** o que já está pré-carregado (reusa o slot oculto / `preBuscar`), para
  não repetir a pausa de carregamento.
- **RF-04** — o pulo **não sai do trecho marcado** (`S.selecao.de`/`ate`), quando há trecho.
- **RF-05** — sem trecho, o pulo **não sai do dia**: no primeiro bloco não há "antes"; no último, não há
  "depois" — para na borda.

## 4. Regras de negócio

- **RN-01** — a agulha da fita acompanha o pulo (ela segue o vídeo; o pulo que troca de bloco troca o bloco
  do filme, e a agulha vai junto).
- **RN-02** — a pausa/volume continuam como estão: o pulo não muda o estado de tocar/parar.

## 5. Fora de escopo

- O `pararNoAte` / o ciclo D-1 do fim do trecho (feature 022) e a volta ao início (025): aqui é só o **pulo**.
- O `+10 s`/`−10 s` da TRANSMISSÃO ao vivo (não existe: o vivo não tem pulo).

## 6. [DÚVIDA]

- **D1** — atravessar a borda (voltar/avançar de bloco) é o comportamento esperado? *(o pedido diz que sim.)*
- **D2** — respeitar o trecho marcado (`de`/`ate`) ou o pulo pode sair dele?
- **D3** — no limite do dia, parar na borda é aceitável?
