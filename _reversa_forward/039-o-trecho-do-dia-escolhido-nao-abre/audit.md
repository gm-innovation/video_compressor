# 039 — audit (SPEC ↔ CODE ↔ TEST)

**Rodada:** 039 (no `main`, **SEM release** — a regra do dono: não empacotar antes do teste dele).
**Prova:** `tests/test-o-trecho-do-dia-escolhido-nao-abre.py` (tela real: Chromium + API local + SQLite).
**Ambiente da prova:** 1 câmera, **2 dias** — ONTEM com 60 blocos de 60 s (20:00..20:59, **nenhum com bytes
em terra**) e HOJE com 61 (os que já têm bytes). O alvo é o bloco de **ontem 20:39** — o mesmo minuto do
print do dono.

## 1. A medição que abriu a rodada (VPS 187.127.60.250, sonda 039)

| O que se mediu | Resultado |
|----------------|-----------|
| Blocos de 08/12 no catálogo da `bancada` | **367**, com `bytes` reais |
| O pedido do arquivo que o dono clicou (`bloco-20261208-203900.mp4`) | **existe**: `estado=enviado`, `pronto_em 2026-12-09T13:05:19Z`, **3,7 MB** |
| O título que a tela mostrava | `09/12/2026 09:59:01` (HOJE) com a fita em 08/12 |

Ou seja: **o dado e o pedido existiam; o cliente é que não os mostrava.** O defeito é do cliente, em dois
pontos.

## 2. Matriz SPEC ↔ CODE ↔ TEST

| Requisito | Onde (CODE) | Prova (TEST) | Escala |
|-----------|-------------|--------------|--------|
| RF-01 — trocar o dia fecha o trecho | `app/app.js` — `fecharOTrechoDoDia()` no `change` do dia, no `<`/`>` e no **hoje** | A: `o trecho aberto FECHOU`; D: `o hoje FECHOU o trecho` | 🟢 CONFIRMED |
| RF-02 — o clique na fita aponta o trecho (mesmo sem bytes) | `app/app.js` — o `soltar()` da trilha | B: `o clique APONTOU o trecho para o bloco de ontem 20:39` + `o titulo passou a ser o do bloco clicado` | 🟢 CONFIRMED |
| RF-03 — a tela nunca mostra o trecho de outro dia | o título sai do `S.tocando` | A (o título sai de cena) + B (o título vira o de ontem) | 🟢 CONFIRMED |
| RF-04 — o pedido ao bordo continua | `pedirSeFalta` (o `tocarTrecho` chama) | C: os bytes chegam e o `<video>` carrega — houve pedido | 🟢 CONFIRMED |
| RF-05 — sem tela de vídeo vazia | `pintaEstadoDoTrecho` (a caixa esconde; a frase fica) | B: o estado lido foi *"o bordo está enviando este trecho — o vídeo abre assim que os primeiros bytes chegarem"* | 🟢 CONFIRMED |
| RF-02 (o vídeo TOCA o bloco clicado) | `usarSlot`/`preBuscar` | C: `o <video> carregou o bloco de ontem` + `e esta' tocando (t=0,13)` | 🟢 CONFIRMED |

## 3. A prova VERMELHA (o código de ontem, sem a 039)

`git stash push -- app/app.js` → `rc=1`, **5 FALHAS** — o defeito do dono, na letra:

```
FALHA e o trecho aberto FECHOU (li: bloco-20261209-102500.mp4)
FALHA o clique APONTOU o trecho para o bloco de ontem 20:39 (li: bloco-20261209-102500.mp4)
FALHA e o titulo passou a ser o do bloco clicado (li: Reprodução do trecho · 09/12/2026 10:25:00)
FALHA o <video> carregou o bloco de ontem (li: bloco-20261209-102500.mp4)
FALHA o hoje FECHOU o trecho (li: bloco-20261209-102500.mp4)
```

É o print do dono: a fita em **ontem**, o título em **hoje**. Com o fix: `rc=0`, **10 OK / 0 FALHA**; e de
volta ao fix: `rc=0`. Saídas: `scratch/039-{verde,vermelho,verde2}.txt`.

## 4. O caminho do conserto

- `fecharOTrechoDoDia()` — o `change` do dia, o `<`/`>` e o **hoje** zeram `S.tocando` (a mesma regra do
  seletor de câmera na 036 e das abas).
- O `soltar()` da trilha chama `tocarTrecho(b.camera_id, b.arquivo)` **direto** — sem a guarda do
  `trechoTemBytes`. O `tocarTrecho` já cria o pedido quando ele não existe; sem bytes, a frase de estado do
  player aparece (a caixa do `<video>` esconde sozinha) e o vídeo abre quando os primeiros bytes chegam.

## 5. Deploy

VPS `187.127.60.250:8085` — `app/app.js` em `/opt/pipeline/app/app/` (md5 conferido, `/app/` 200).

## 6. Limites (honestos)

- A prova roda no harness local (Chromium + API + SQLite): prova o caminho do clique e da troca de dia, não
  a rede real do bordo. O pedido real do dono (3,7 MB, `enviado`) foi lido na VPS e fecha o caso.
- **Sem release:** a 039 fica no `main` e na VPS para o teste do dono; o pacote sai depois.
- A marcação do trecho por ARRASTE (a faixa) não mudou — só o clique.
