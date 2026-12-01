# Audit — 008: a linha do tempo abaixo do player e a agulha de segundo a segundo

**Rodada 0.41.0** · **Data:** 01/12/2026 · **Método:** Reversa (requirements → clarify → plan → to-do →
coding → audit → sync). **Entrada:** print do dono (`image_237465.png`) + *"o vídeo está rodando e a agulha
da linha do tempo continua parada"* → *"na verdade está se movendo sim, mas minuto a minuto, deve ser segundo
a segundo"* → *"a linha do tempo deve ficar abaixo do player, o player deve ter um pouco mais de zoom para que
a agulha se mova por segundos, não por minutos"* (**aprovado**).

## 1. O defeito, medido (não inferido) — 🟢 CONFIRMED

Sonda em **produção** (`probe0192-agulha.py`, Chrome real, sessão de cliente, VPS `187.127.60.250:8085`), na
tela Gravações, lendo o `left` do `#ldd-cursor` a cada 250 ms com o vídeo tocando:

- a fita (`#ldd-trilha`) tem **1316 px** e a janela padrão era de **1440 min** (24 h) → **1 px = 65,7 s**;
- **1 s = 0,015 px**.

O navegador pinta o cursor em pixel inteiro: a agulha **só podia** mudar de lugar de **minuto em minuto** —
exatamente o que o dono viu. **Não** era o `timeupdate` nem o `currentTime` (a posição é contínua, e a 006 já
a levava à fita): era a **escala da fita**, e nenhum ajuste de código mudaria isso sem **encurtar a janela**.

Para 1 px ≈ 1 s a janela precisa ser ≈ 1316 s ≈ 22 min. Medição em bancada, com o código da 0.41.0: na janela
de 24 h a agulha anda **0,015 px/s**; com os 20 min do novo padrão, **0,96 px/s** (64× mais).

## 2. Cadeia — 🟢 CONFIRMED

| SPEC | CODE | TEST |
|------|------|------|
| RF-01 — a fita desenha ABAIXO do player | `app/index.html` (`#hd-linha-do-dia` movido para **depois** de `#hd-trecho`); `fronts/vms.css` (`.linha-do-dia`) | `tests/e2e-agulha-de-segundo-e-fita-abaixo-do-player.py` (ordem no DOM) |
| RF-02 — abre em 20 min, degraus 24h/2h/1h/30m/**20m/5m** | `app/app.js` (`S.janela: 20`, `JANELAS_DA_FITA`) | idem (zoom padrão + 6 degraus) + `tests/e2e-dvr-linha-do-tempo.py` |
| RF-03 — régua com marca de minuto nos degraus finos | `app/app.js` (`passo` com o ramo `janela >= 30 ? 5 : 1`) | idem |
| RF-04 — relógio em HH:MM:SS | `app/app.js` (`hhmmss()`, rótulo do cursor e da fita) | idem (len 8) |
| RF-05 — passo próprio da agulha (rAF no vídeo ativo) | `app/app.js` (`animarAgulha`/`ligarAgulha`, listeners `play`/`playing`) | idem (px/s medido) |
| RF-06 — a fita fecha no `agoraMin` (dia de hoje) | `app/app.js` (`S.agoraMin`, `janelaDaFita()`) | idem |
| RF-07 — o player sobe para 70 vh | `fronts/vms.css` (`.duplo-video .video-trecho` `max-height: 70vh`) | idem (≥70 vh) |

**Rede de caracterização:** 9 provas existentes tocavam a fita e **dependiam do zoom de 24 h** (a fração do dia
inteiro). Cada uma passou a **voltar o zoom para 24 h** antes de usar a fração
(`e2e-o-player-nao-vaza-de-tela`, `e2e-play-do-trecho-e-seletor-sem-digitar`, `e2e-reproducao-continua-sem-travar`,
`e2e-tela-do-radar-hd-do-cliente`, `e2e-trecho-que-chega-depois`, `e2e-player-se-recupera-do-erro`,
`e2e-dvr-linha-do-tempo`, `e2e-pagina-unica-de-gravacoes`, `e2e-observador-do-radar`). O
`e2e-observador-do-radar.py` também: com 20 min na tela, os 2 trechos (08:00 e 09:30) ficavam fora da fita —
é a **mesma** armadilha do zoom, não um defeito do observador.

## 3. Prova vermelha → verde

- **Vermelha:** `tests/e2e-agulha-de-segundo-e-fita-abaixo-do-player.py` (286 l., nova) acusou a agulha em
  **0,015 px/s** — o defeito do dono reproduzido. (A 1ª execução reprovou pelo **próprio helper**: ele forçava
  o zoom de 24 h antes de clicar; corrigido para usar a janela vigente, `S.fitaIni`/`S.janela`.)
- **Verde:** a prova nova fecha **12/12**, com a agulha medida em **0,96 px/s** (0,41.0) contra **0,015 px/s**
  (0.40.0).
- **Verde em PRODUÇÃO (a mesma sonda da §1, depois do deploy da 0.41.0):** com a fita em **20 min** e um bloco
  real tocando, a agulha anda **1,1542 px/s** (fita 1316 px → **1 px = 0,9 s**) e o relógio conta
  `02:48:02 → 02:48:03 → 02:48:04…` de **segundo em segundo** — o pedido do dono, medido no ar.

## 4. Achado desta rodada — o portão da emenda media a coisa errada (corrigido) — 🟢 CONFIRMED

`tests/e2e-reproducao-continua-sem-travar.py` (a prova da 005: a emenda não pode recriar o `<video>`) passou a
reprovar com o novo zoom. **Medido com sonda** injetada na página (monkeypatch em `desenharTrecho`,
`new Error().stack`):

```
[t=1458] desenharTrecho ← desenharTela (app.js:1764) ← atualizar (app.js:176)
         S.tocando = bloco-…095542.mp4   PLAYER.ativo = 1
```

Ou seja: **depois da emenda**, o ciclo do app (`atualizar` → `desenharTela` → `desenharTrecho`, `app.js:1764`)
re-arma a **pré-busca** e carrega o **bloco seguinte** no `<video>` **ocioso** — que é o comportamento PEDIDO
pelo dono (*"o buffer tem que acontecer enquanto o bloco anterior está sendo transmitido"*, FOCO da 0.38.0).
O app está **certo**; a prova é que media o **proxy errado**: comparava o `data-arquivo` do par (que muda de
propósito) em vez dos **elementos**. Corrigida para marcar cada `<video>` (`v.__marca`) antes da emenda e exigir
os **mesmos elementos** — que é o que o título da prova sempre disse.

## 5. Fechamento

- **Bump:** 0.41.0 · **regressão:** **TUDO VERDE (76 provas)** · **deploy/build/release/vault:** abaixo.
- **Deploy terra:** VPS `187.127.60.250:8085` em **0.41.0** (endpoints 200; `VERSION`, `janela: 20,`,
  `animarAgulha`, `70vh` e a fita **depois** do player conferidos no que a VPS serve).
- **Release:** `v0.41.0` id **464794888** (`make_latest`) — `LECSOR-0.41.0-x64.exe` **171 926 071 B**
  sha256 `008edb2058423453f5bc94ee75253c7714608e9f37b7b4e2b6a012e2507a9fd7` (tamanho e digest conferidos).
- **Vault:** `20-runbooks/2026-12-01-linha-do-tempo-abaixo-do-player-e-agulha-por-segundo-0.41.0.md` +
  bullet no `index.md` (commit `d1513af`, `origin/master`).
- **Limite honesto:** o zoom padrão de 20 min é uma **escolha de produto** (22 min é o teto físico para 1 px ≈
  1 s). Em 5 min a agulha anda 4× mais rápido, mas a fita cobre só 5 min; o degrau está no botão.
- **Fora de escopo (inalterado):** miniaturas na fita; o arquivo único no bordo (lacuna **L-03**); nada no
  `ground/` — esta feature é **tela**.
