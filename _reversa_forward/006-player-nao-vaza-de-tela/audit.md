# Audit — 006: o player não vaza da tela de Gravações + a agulha acompanha o vídeo

**Rodada:** 0.39.0 · **Ponto do dono:** `image_d20a38.png` (a tela Visualizar com o player misturado) e
`image_671c1f.png` (a agulha parada) · **Método:** Reversa · **Bordo:** não muda.

## 1. Matriz requisito → código → prova

| Req | O que pede | Onde | Prova | Nota |
|-----|------------|------|-------|------|
| RF-01 | Em Gravações, com trecho aberto, o player à vista | `desenharTrecho()` (inalterado) | `e2e-o-player-nao-vaza-de-tela.py` §1 | 🟢 |
| RF-02 | Sair da tela esconde o player **e pausa** o `<video>` | `desenharTela()` — `cxTrecho.classList.toggle('oculto', foraDaGravacao \|\| !S.tocando)` + `PLAYER.pausadoPelaTela` + `v.pause()` | §2 e §3 | 🟢 |
| RF-03 | Voltar **retoma** o trecho | `desenharTrecho()` — `else if (jogavel && P.pausadoPelaTela) { … v.play() }` | §4 | 🟢 |
| RF-04 | O resto (grade, fita, filtro) continua certo | `desenharTela()` (mesmo ramo do `#hd-filtro`) | §2 (grade de câmeras no lugar) | 🟢 |
| RF-05 | A **agulha** acompanha o vídeo | `agulhaDoVideo(slot)` no `timeupdate` do `<video>` ativo | §5 | 🟢 |
| RF-06 | Com **zoom**, agulha fora da janela → recentraliza | `agulhaDoVideo` → `desenharLinhaDoDia()` quando `p < -1 \|\| p > 101` | desenho (coberto por `e2e-dvr-linha-do-tempo`) | 🟡 |

**Escala:** 🟢 CONFIRMED (prova de tela verde) · 🟡 INFERRED (código + teste indireto) · 🔴 GAP.

## 2. Causa-raiz (medida, com a linha)

| # | Sintoma | Causa | Correção |
|---|---------|-------|----------|
| 1 | Indo p/ Visualizar, o player fica à vista e o vídeo segue tocando | `#hd-trecho` (`app/index.html:123`) é **irmão** de `#palco`, **fora** dos contêineres de tela. `desenharTela()` escondia `#hd-filtro` (`:1612`) e `#hd-linha-do-dia` (`:1615`) fora de `gravacoes`, mas **não** o `#hd-trecho` — quem o ligava era **só** o `desenharTrecho()`, que roda **apenas** no ramo `gravacoes` (`:1642`). | `desenharTela()` passa a esconder o `#hd-trecho` fora de `gravacoes` (o **mesmo** mecanismo) |
| 2 | (efeito do 1) o `<video>` do trecho continuava rodando escondido | nada pausava ao trocar de tela | ao sair, `PLAYER.vids.forEach(v => v.pause())` |
| 3 | Voltando, o trecho ficava pausado | a pausa não tinha "volta" | `PLAYER.pausadoPelaTela` (com `||`, p/ não zerar a cada ciclo) + `v.play()` no `desenharTrecho()` |
| 4 | A **agulha** não anda com o vídeo | ninguém ligava o `currentTime` ao `#ldd-cursor` | `timeupdate` do `<video>` ativo → `agulhaDoVideo` |

## 3. Prova vermelha → verde

- **Vermelha** (código anterior, `git checkout app/app.js`): **6 falhas** — o player não saía, o `<video>`
  não pausava, e a agulha ficava em `73.68% → 73.68%`.
- **Verde** (corrigido): **6/6 OK**, agulha `73.8205% → 73.8229%`; `respostas >=400` só o `/whep`+`/hls`
  da grade de câmeras (sem relay na bancada — é do ambiente, não do defeito).

## 4. Veredito

**Funcionou 100%** na bancada. O player só aparece em Gravações; sai (e pausa) nas outras telas; e a agulha
acompanha o vídeo. **Nada muda no bordo.** Suíte completa (RODADA 0.39.0) — **71/71 verde**.

## 5. Publicação

| Item | Valor |
|------|-------|
| commits | `ef2e27c` (código + provas + Reversa) → `5cb3a28` (bump + sync) — `origin/main` = `5cb3a28` |
| VPS | `VERSION = 0.39.0`, `pipeline-api.service` **active**, `saude/bordo/admin/app = 200/200/200/200`; `/app/app.js` serve `agulhaDoVideo` |
| release | `v0.39.0` (id **463956159**, *latest*) |
| instalador | `LECSOR-0.39.0-x64.exe` **171 924 148 B** sha256 **`8fd156e7ec30e41eb8dab3d78340de1f2c432d18494617537294c3a00a662a95`** (digest bate) |
| vault | nota + bullet em `20-runbooks/` (commit `04897d7`, **86 notas**) |

> Pendência honesta (fora desta feature): o *arquivo único* de gravação contínua **no bordo** segue como
> lacuna L-03 do audit da 004 — a contiguidade aqui é de **leitura** (a fita costura os blocos), não de
> armazenamento.
