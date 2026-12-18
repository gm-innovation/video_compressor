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

## Publicação 0.74.0 (a versão que leva a 067 ao bordo) — pedido do dono: "commit, merge e publicação"

1. **Bump (feito no working tree)**: `VERSION` e `desktop/package.json` em `0.74.0`, `"0.74.0"` na frente de
   `VERSOES_PUBLICADAS` (é o `latest`) e a nota da release em `NOTAS` — causa, o que mudou, o que a prova
   mede, o que não muda, o aceite no bordo. Script `tools/_tmp_0740_bump.py` (mesmo formato dos `_tmp_0XXX_bump.py`).
2. **Commit + push deste bump** em `main`.
3. **Build** dos três pacotes a partir de `desktop/` (`unico` → `.exe`, `terra-linux-amd64`, `terra-linux-arm64`, `terra-windows`).
4. **Publicar** com `bash tools/publicar-releases.sh` (token vindo do cofre do git, nunca impresso; envio dos ativos grande → em segundo plano).
5. **Conferir na fonte** que o padrão novo entrou no pacote: baixar os `.tar.gz` do `latest` e procurar o texto que só existe na 0.74.0; incluir o resultado em `ROADMAP.md`; ajustar o total com o que o instalador somou.
6. **Aceite de campo (T043)** no bordo, com o roteiro e o coletor do passo anterior.

Fora do escopo do bump: `desktop/`, `entrada/`, `portal/` (legado) e qualquer LLM.

## ACHADO P0 (17/12/2026, na conferência na fonte) — o pacote publicado NÃO leva o motor da trilha

Medido nos dois artefatos publicados da 0.74.0:

- `lecsor-terra-0.74.0-linux-amd64.tar.gz` (2204 entradas): `servidor/ground/api.py` presente, com as rotas
  (`api/trilha` ×5) e a procura por `_reversa_forward/067-…` (×1), e `servidor/admin/admin.js` com a tela
  ("Trilha de auditoria" ×1) — mas **0** ocorrências de `trilha.py`/`ponte_api.py` e **0** de `_reversa_forward`.
- `.exe`: `dist/unico/win-unpacked/resources/servidor/ground/` **não** tem `trilha.py`, e não há
  `resources/servidor/_reversa_forward`. O `package.json` só leva `../ground` (filter `*.py`) e os diretórios
  de tela — o pacote da 067 nunca entra no instalador (e o build do terra exclui "reversa" de propósito).

Consequência no campo: o menu aparece, as rotas existem e respondem **503**, e **nada é registrado** — a
feature viaja inerte. O `ground/api.py` carrega o motor de dentro do pacote da 067 (`sys.path`), e o pacote
não viaja. Sustentar isso é o desenho errado: o motor tem de ser um módulo do produto.

### Correção proposta (fases, P0/P1)

- **Fase A (P0) — o motor vira módulo do produto.** `ground/trilha.py`, `ground/trilha_hooks.py` e
  `ground/trilha_ponte.py` (os três do pacote, imports ajustados) e `ground/api.py` importando de `ground/`,
  sem mexer em `sys.path`. O `ground/` já viaja inteiro nos dois pacotes (exe: `../ground` `*.py`; terra: copia
  `ground/`), então o motor passa a ir junto por construção. **Pede liberação do gate para 3 caminhos novos**
  (`ground/trilha.py`, `ground/trilha_hooks.py`, `ground/trilha_ponte.py`).
- **Fase B (P0) — prova de empacotamento.** Rebuild dos três pacotes e a verificação de que
  `servidor/ground/trilha.py` (e os outros dois) estão **dentro** do `.exe` (win-unpacked) e do `.tar.gz`;
  a suíte do pacote roda contra o motor de `ground/` (não só contra a cópia da bancada).
- **Fase C (P0) — republicar e conferir na fonte.** Republicar a **0.74.0** (o script troca o ativo de mesmo
  nome quando o tamanho muda — caminho já previsto) e repetir a conferência baixando o `.tar.gz` do `latest`.
- **Fase D (P1) — T043 no bordo** com o roteiro e o coletor que já estão no pacote.

## Aceite deste passo

A branch aparece no remoto com os 7 commits da 067 e o diff contra `611bc53` sendo exatamente a lista
do escopo acima (79 arquivos, +10455/-4).
