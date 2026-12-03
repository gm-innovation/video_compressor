# Ações — a agulha e a seleção da fita (019 / 0.52.0)

Ordem executada (o método Reversa: medir → requisitos → plano → to-do → código → prova → audit → sync).

1. **Medir (não supor).** Três sondas na tela real (API local + Chromium, blocos semeados em volta do agora):
   `scratch/sonda-022-a-agulha-fora-do-clique.py` (o clique não cai onde a agulha fica),
   `scratch/sonda-023-o-clique-na-fita.py` (quem ouve o `pointerdown`; o `S.cursor` preso no `fitaIni`),
   `scratch/sonda-024-a-fita-se-mexe.py` (a fita **desce 475 px** — `top` 154 → 629 — quando o trecho abre).
2. **Requisitos** em `_reversa_forward/019-a-agulha-e-a-selecao-da-fita/requirements.md` (R1–R6) e o **plano**
   `.hermes/plans/2026-12-03-a-agulha-e-a-selecao-da-fita.md` (5 fases, P0/P1). Dono: *"prossiga"*.
3. **Código** (`app/app.js`): o `Math.round` sai do cursor (clique e arrasto) e das bordas da seleção; o limiar
   do arrasto passa de 1 minuto para 4 px; `blocoDoCursor` passa a usar `Math.floor(c)` (o bloco que **contém** o
   instante); `minutosDaSelecao` passa a **cobrir** a marcação (`ceil(ate) − floor(de)`); o rótulo do trecho sai
   no segundo (`hhmmss`); o palco vazio entra (`montarVazio`) e o `desenharTela` deixa de esconder o `#hd-trecho`.
4. **Código** (`app/index.html`, `fronts/vms.css`): o `#hd-trecho` perde o `oculto`; a regra do "cabe na janela"
   vale sempre (não só com `:not(.oculto)`); a caixa vazia `.duplo-video.vazio` e o `.vazio-trecho` entram.
5. **Prova** `tests/e2e-a-agulha-e-a-selecao-da-fita.py`: **18 falhas** contra a 0.51.0 (`scratch/019-vermelho.log`,
   com o `git stash` de `app/` + `fronts/`) → **TUDO VERDE** depois (`scratch/019-verde.log`). Listada em
   `tools/regressao-0130.py` (94 → **95 provas**).
6. **Regressão** inteira (`scratch/regressao-019.log`): **TUDO VERDE (95/95)**.
7. **Bump** `tools/_tmp_0520_bump.py` (0.51.0 → 0.52.0; nota no `publicar-releases.py` + `desktop/package.json`).
8. **Publicação**: `scratch/deploy-0.52.0.sh` na VPS; `desktop/construir-instaladores.sh`; `bash
   tools/publicar-releases.sh` (release `v0.52.0`).
9. **Audit** (`audit.md`) e **sync** (`scratch/sync-019.py`) + nota no vault.
