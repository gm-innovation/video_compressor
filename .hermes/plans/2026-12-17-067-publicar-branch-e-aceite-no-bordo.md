# Plano — 067: publicar a branch (o código sai do local) e o aceite no bordo

**Data:** 2026-12-17 · **Repo:** `gm-innovation/video_compressor` (`~/lecsor-pipeline-video`)
**Base:** `origin/main` = `611bc53` · **Branch local a publicar:** `067-trilha-de-auditoria-de-transmissao-e-gravacao`

## Por que este passo existe

O único item aberto da 067 é o **T043 — aceite no bordo real**: a trilha precisa nascer da operação de
verdade, no PC de captura, com o dono olhando. Para isso o código tem de **sair do local** — hoje os
7 commits da 067 estão só nesta máquina (`origin/main` intacto em `611bc53`). `audit/T005-…txt` já
prova tudo o que dava para medir em bancada (118 testes do pacote, HTTP no `Handler` real, Chrome no
`/admin` real, sem regressão na área).

## Escopo do que sobe (revisado arquivo por arquivo)

- `_reversa_forward/067-trilha-de-auditoria-de-transmissao-e-gravacao/**` — o pacote inteiro:
  `trilha.py`, `hooks.py`, `rotas.py`, `ponte_api.py`, `schema.sql`, os testes, o `admin.html` de
  prova, `roadmap.md`, `actions.md`, `INTEGRACAO.md` e `audit/**` (evidências, probes, capturas,
  DBs de prova, o roteiro do T043 e o coletor).
- `admin/admin.js`, `admin/index.html` — o item de menu "Trilha de auditoria", a tela, o som, o
  contador no menu e o botão de reparo.
- `ground/api.py` — o import da ponte no boot, a tabela no `inicializar()`, os hooks nas operações e
  as rotas `GET /api/trilha`, `/alertas`, `/integridade` e `POST /api/trilha/reparar`.
- `.reversa/reversa-config.json` — `allowLegacyEdits: false` + `allowedPaths` por fase (os 3 acima +
  o pacote), como o dono decidiu.

**Fora do escopo (não é tocado):** `db/`, `tests/`, `ground/ingestao.py`, `desktop/`, `entrada/`,
`portal/`, nenhum bump de `VERSION`, nenhum instalador, nenhuma publicação de release.

Inclui também `0a73506` (fechamento do 066, já commitado antes desta rodada e que ainda não estava em
`origin/main`).

## O que este passo NÃO faz (e por que)

- **Não faz merge em `main`** — merge muda o que o instalador e o lado terra passam a entregar. Só com
  a sua palavra.
- **Não publica release nem instalador** — a build/bump tem o roteiro próprio do produto
  (`construir-e-publicar-release`), com o `.exe` medido por dentro; é outro passo, com outro aceite.

## Riscos e volta atrás

- Risco: zero em produção — é uma branch nova, nenhum artefato é gerado, nenhum serviço é tocado.
- Volta atrás: `git push origin --delete 067-trilha-de-auditoria-de-transmissao-e-gravacao` (o local
  continua intacto).

## Aceite deste passo

A branch aparece no remoto com os 7 commits da 067 e o diff contra `611bc53` sendo exatamente a lista
do escopo acima (79 arquivos, +10455/-4).
