# Roadmap — 005: reprodução contínua (o próximo bloco já vem bufferizado)

> Feature: `005-reproducao-continua-sem-travar` · Rodada: **0.38.0** · Data: 30/11/2026
> Método: Reversa — requirements → clarify → plan → to-do → coding → audit → sync.
> Decisão do dono nas `[DÚVIDA]`: seguir a recomendação (D-01 = **dois `<video>`**; D-02 = **esperar**;
> D-03 = **1 bloco à frente**; D-04 = material só de **referência**; D-05 = **sim**; D-06 = **só o travar**
> nesta rodada). O "prossiga" do dono (30/11/2026) autoriza a implementação.

## Fase 1 — O defeito preso (FALHA antes da correção) · P0

- `tests/e2e-reproducao-continua-sem-travar.py` **nasce VERMELHO** contra o player antigo: ele exige
  DOIS `<video>` e a pré-busca do próximo no oculto — o player antigo só tinha um `<video>` recriado a
  cada troca. É a prova vermelha antes da correção (método Reversa).
- Nota de campo: o dono viu o travamento em produção (acervo real do fim de semana), então o defeito já
  está confirmado fora da bancada.

## Fase 2 — O player de dois `<video>` (double-buffer) · P0

- `app/app.js`:
  - `montarPlayer(cx)` monta **uma vez** o cabeçalho + os **dois `<video>`** (`.video-trecho` — um com a
    classe `na-tela`) + o estado + as ações. O `PLAYER` fica em `S`/global e **não é recriado** enquanto o
    trecho não muda.
  - `usarSlot(slot, bloco, tocar)` põe o bloco no slot; `tocar=true` só troca a **classe** `na-tela`
    (visibilidade) — **nunca** recria o `<video>`. Grava `data-arquivo`/`data-pedido` no elemento.
  - `preBuscar(bloco)` baixa o bloco **INTEIRO** para um **blob** (`URL.createObjectURL`) quando o bloco já
    está `enviado` em terra; blobs antigos são revogados (máx. 4).
  - `desenharTrecho()` pede o **próximo** ao bordo e dispara a **pré-busca** na **abertura** do atual.
  - `aoTerminarSlot(slot)` faz a **emenda**: se o próximo já está no oculto, é **troca de visibilidade**;
    senão cai no caminho normal (espera com recado — D-02).
- `fronts/vms.css`: `.duplo-video` empilha os dois `<video>` na mesma célula (`grid-area: 1/1`); o que não
  tem `na-tela` fica `visibility:hidden`.

## Fase 3 — Peças de apoio · P1

- `pedirTrechoDoHd(cameraId, arquivo, botao, silencioso)`: a pré-busca não pode disparar `alert`.
- `pedirSeFalta()`: o pedido ao bordo sai **uma vez por sessão** (o redesenho de 5 s não repete o pedido).
- `pintaEstadoDoTrecho()`: separa o **estado** (chegando/pronto/erro) do **desenho do vídeo**.

## Fase 4 — As provas de tela apontam para o `<video>` ATIVO · P0

- `tests/e2e-play-do-trecho-e-seletor-sem-digitar.py` e `tests/e2e-tela-do-radar-hd-do-cliente.py`:
  `.video-trecho` → **`.video-trecho.na-tela`** + `data-pedido` (o primeiro `<video>` deixou de ser,
  sozinho, o que toca).
- `tests/e2e-play-…` §6 passa a exigir **DOIS** `<video>` e que **nenhum** seja recriado.

## Fase 5 — Fechamento · P0

- `tools/regressao-0130.py` com o bloco **RODADA 0.38.0** (a prova nova entra na suíte).
- `tools/_tmp_0380_bump.py` (0.38.0 na nota + `VERSION` + `desktop/package.json`); deploy na VPS; build;
  release no GitHub; nota no vault — **só com autorização explícita de push**.
