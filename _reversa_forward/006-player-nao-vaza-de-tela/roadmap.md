# Roadmap — 006: o player não vaza da tela de Gravações + a agulha acompanha o vídeo

**Feature:** `006-player-nao-vaza-de-tela` · **Rodada:** 0.39.0 · **Método:** Reversa (dono, 30/11/2026:
*"nada é feito sem passar pelas equipes e agentes do reversa"*).

Nada toca o **bordo** (nem o app de captura, nem a API de captura): é tudo **terra/tela**.

## Fase 1 — P0 — Prova vermelha
- `tests/e2e-o-player-nao-vaza-de-tela.py` nasce **vermelho** no código atual:
  6 verificações reprovam (o player continua à vista em Visualizar/Câmeras; a agulha não anda).
- Mede: (1) player à vista em Gravações; (2) some em Visualizar + `<video>` pausa; (3) some em Câmeras;
  (4) volta e retoma; (5) a agulha anda com o `currentTime`; (6) sem erro de javascript.

## Fase 2 — P0 — A correção (uma causa, uma linha)
- `desenharTela()` (`app/app.js`): passou a esconder o `#hd-trecho` fora de `gravacoes` — **o mesmo
  mecanismo** que já escondia o `#hd-filtro` e o `#hd-linha-do-dia`. Quem ligava o player era **só** o
  `desenharTrecho()`, que roda **apenas** no ramo de `gravacoes`.
- Ao sair da tela, os dois `<video>` **pausam** (`PLAYER.pausadoPelaTela`, com `||` para não zerar a
  cada ciclo); ao voltar, o `desenharTrecho()` **retoma**.
- Não muda nada no bordo.

## Fase 3 — P0 — A agulha segue o vídeo (verbatim do dono)
- `timeupdate` no `<video>` **ativo** → `agulhaDoVideo(slot)`: o minuto da agulha = `minutosDoISO(inicio do
  bloco) + currentTime/60`. Move **só o cursor** (leve); guarda `S.fitaIni`/`S.fitaJanela` do desenho.
- Com zoom (2h/1h/30m), se a agulha **sai da janela**, redesenha a fita (recentraliza).

## Fase 4 — P1 — Fechamento
- `tools/regressao-0130.py` (RODADA 0.39.0) + suíte; bump 0.39.0; deploy VPS; release; vault.

## Fora de escopo
- O player **em si** (dois `<video>`, pré-busca) — fechado na 005/0.38.0.
- Gravação contínua de arquivo único no bordo — lacuna L-03 do audit da 004, segue aberta.
