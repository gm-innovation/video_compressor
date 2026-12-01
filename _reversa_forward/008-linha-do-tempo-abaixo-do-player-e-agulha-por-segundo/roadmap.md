# Roadmap — 008: a linha do tempo abaixo do player e a agulha de segundo a segundo

Rodada 0.41.0 · feature Reversa 008 · dono aprovou em 01/12/2026
(`.hermes/plans/2026-12-01-linha-do-tempo-abaixo-do-player-e-agulha-por-segundo.md`).

## Fases

- **F1 (P0) — a linha do tempo ABAIXO do player.** No `app/index.html` o `#hd-linha-do-dia` passa a vir
  **depois** do `#hd-trecho` (que continua fora dos contêineres de tela). O CSS ganha a margem de
  separação. Sem tocar na lógica da fita.
- **F2 (P0) — a fita com zoom de SEGUNDO.** `JANELAS_DA_FITA` ganha `20m` e `5m`; o padrão do estado
  (`S.janela`) passa de 1440 para **20**; a régua afina para marca de **minuto** abaixo de 30 m; a janela
  fecha no **agora** (`S.agoraMin`) para não abrir metade vazia.
- **F3 (P1) — a agulha por segundo.** `hhmmss()` (HH:MM:SS) no cursor e no seu rótulo; `requestAnimationFrame`
  (`animarAgulha`/`ligarAgulha`) enquanto o `<video>` ativo toca, ligado nos eventos `play`/`playing`.
- **F4 (P1) — a prova.** `tests/e2e-agulha-de-segundo-e-fita-abaixo-do-player.py`: a ordem no DOM, a fita
  abaixo do player na mesma largura, o zoom padrão de 20 m, os 6 degraus, o teto de 70 vh, a agulha em
  **px/s** (≥ 0,5 px/s) e o relógio HH:MM:SS andando sozinho. Prova vermelha medida com a janela de 24 h
  (**0,015 px/s**).
- **F5 (P2) — fechamento.** As 8 provas que clicam na fita voltam o zoom para 24h antes do clique (a
  fração do dia inteiro); a suíte inteira verde; bump 0.41.0; deploy VPS; instalador; release; vault;
  `sync` do Reversa.

## Riscos e rede de caracterização

- A F1 mexe no empilhamento de uma tela que já deu defeito de "vazar" (006): a rede
  (`e2e-o-player-nao-vaza-de-tela.py`) protege, e o `desenharTela()` continua sendo o dono de esconder.
- A F2 muda o que o cliente vê ao abrir a tela: por isso é a D-01 e o padrão de 20 m — o que o dono
  aprovou.
- As 8 provas que clicam na fita assumiam a janela de 24 h; ficam explícitas (voltam para 24h antes do
  clique) em vez de dependerem do padrão.
