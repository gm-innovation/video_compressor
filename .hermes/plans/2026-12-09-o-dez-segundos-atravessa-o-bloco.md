# Plano — 038: o "−10 s" atravessa o bloco

- **Status:** aprovado ("prossiga" do dono, 09/12/2026) — decisões D1/D2/D3 = sim/sim/sim (atravessa, respeita o trecho, para na borda do dia)
- **Rodada (prevista):** 0.67.0
- **Origem (dono, 09/12/2026, verbatim):** *"o botão '-10s' não está funcionando corretamente, o máximo que ele retorna é até o final do bloco atual"*.
- **Onde dói:** cliente em `/app/`, tela **Gravações**, o player do trecho.

## O defeito (medido no código)

`app/app.js:1882` — o pulo muda **só** o `currentTime` do `<video>`:

```js
const pulo = (seg) => comVideo((v) => {
  const d = isFinite(v.duration) && v.duration > 0 ? v.duration : 0;
  v.currentTime = Math.max(0, Math.min(d || 1e9, (v.currentTime || 0) + seg)); pintarBarra();
});
```

O `<video>` carrega **um bloco** (≈ 1 min de gravação), então `v.currentTime` vai de 0 ao fim **desse bloco**.
Com `currentTime < 10 s`, o `−10 s` cai no `Math.max(0, …)` e para em **0** — o início do bloco, nunca o
bloco anterior. O `+10 s` tem o mesmo defeito no fim (o `aoTerminarSlot`, `:1994`, só emenda quando o bloco
**acaba**). Ou seja: os botões não atravessam a borda do bloco — que é justamente o que o dono espera.

## Fase 1 (P0) — o pulo atravessa a borda do bloco

| # | Ação | P | Onde |
|---|------|---|------|
| 1.1 | `−10 s` que passa do início do bloco vai para o bloco **anterior** (a mesma câmera do trecho), descontando o que sobrou | **P0** | `app/app.js` — `pulo()` |
| 1.2 | `+10 s` espelhado: passa do fim → bloco **seguinte**, mantendo o excedente | **P0** | `app/app.js` — `pulo()` |
| 1.3 | Reusar o caminho que já existe (`proximoBlocoDe`, `preBuscar`, `usarSlot`, o slot oculto) para não recarregar o que já está pré-carregado | **P0** | `app/app.js` — `aoTerminarSlot` (o espelho para trás) |

## Fase 2 (P0) — o recorte (não sair do trecho, nem do dia)

| # | Ação | P | Onde |
|---|------|---|------|
| 2.1 | Com trecho marcado (`S.selecao.de`/`ate`), o pulo **para** no limite do trecho (não vaza para fora dele) | **P0** | `pulo()` + `limitesDoTrecho()` |
| 2.2 | Sem trecho, o pulo **não** sai do dia (o primeiro bloco não tem "antes"; o último, não tem "depois") | **P0** | `pulo()` + `S.blocosDoDia` |

## Fase 3 (P1) — a prova

| # | Ação | P | Onde |
|---|------|---|------|
| 3.1 | Prova e2e na tela real: com 2 blocos vizinhos publicados, o `−10 s` no bloco de cima volta ao de baixo e o `+10 s` volta ao de cima; o console não estoura | **P1** | `tests/test-o-dez-segundos-atravessa-o-bloco.py` |
| 3.2 | **Vermelha** no código de hoje (o pulo para na borda) → verde com o fix; entra na regressão | **P1** | `tools/regressao-0130.py` |

## Fase 4 (P2) — a tela e o pacote

| # | Ação | P | Onde |
|---|------|---|------|
| 4.1 | Deploy da tela na VPS (`app/app.js`) e `/app/` 200 | **P2** | VPS `187.127.60.250:8085` |
| 4.2 | Bump + release **só depois do teste do dono** (regra dele: *"proibido release/bump antes do teste"*) | **P2** | `tools/_tmp_038_bump.py` + `publicar-releases.sh` |

## Decisões (responder)

- **D1** — o `−10 s` deve **atravessar** a borda (voltar ao bloco anterior, continuando o recuo) em vez de parar no início do bloco? *(o que se entende do pedido: sim)*
- **D2** — o pulo deve **respeitar o trecho marcado** (parar no `de`/`ate`) ou pode sair dele?
- **D3** — no **limite do dia** (primeiro/último bloco), parar na borda é aceitável?
