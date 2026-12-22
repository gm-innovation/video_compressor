# 073 — actions (to-do). IDs na ordem de execução. `[//]` = não compartilha arquivo alvo com a tarefa anterior.

## Notas de execução

- A codificação saiu **pela via do plano aprovado** (`.hermes/plans/2026-12-22_instalador-do-terra-na-079.md`),
  com o "prossiga" do dono fechando D0…D5 — inclusive a liberação do caminho legado `desktop/` para esta fatia.
- O gate do Reversa (`.reversa/reversa-config.json`) segue com `allowLegacyEdits: false` e **sem** `desktop/` em
  `allowedPaths`: a edição foi feita pelo plano aprovado, e este arquivo registra isso (não se edita o config).
- `.exe` do terra localizado antes do código: **nenhum** em `desktop/dist/terra/` além dos históricos 0.2.7/0.2.8.
  É a prova vermelha desta rodada (o artefato que o pedido exige não existia).

## Fase 1 — Preparação (P0)

- [X] **T001** — Medir o estado: o terra só sai em `.zip` + `instalar-terra.ps1` e `.tar.gz`; o `.exe` NSIS do
  terra parou na 0.2.8; a pendência está no vault (rodada 030). → `requirements.md` (tabela MEDIDO).
- [X] **T002** — Escrever o plano com as decisões D0…D5 e o aceite; receber o "prossigo" do dono.
  → `.hermes/plans/2026-12-22_instalador-do-terra-na-079.md`.

## Fase 2 — Núcleo (P0)

- [X] **T003** `[//]` — `desktop/construir-instaladores.sh`: voltar a construir o papel `terra`
  (`construir "LECSOR-Terra" terra terra terra 0`), sem o `ambiente.json` do bordo. Commit `9f30df7`.
- [X] **T004** `[//]` — `tools/publicar-releases.py`: `instaladores()` passa a apontar o
  `desktop/dist/terra/LECSOR-Terra-<versao>-x64.exe`; `VERSOES_PUBLICADAS` com `0.79.0` na frente; `NOTAS["0.79.0"]`.
  Commit `9f30df7`.
- [X] **T005** `[//]` — Bump `0.78.0 → 0.79.0` (`VERSION`, `desktop/package.json`). Commit `9f30df7`, no `main`
  (`origin/main` = `9f30df7`).

## Fase 3 — Integração (P0)

- [X] **T006** — Build dos 4 artefatos a partir do `main`: `.exe` do bordo (`LECSOR-0.79.0-x64.exe`), `.exe` do
  terra (`LECSOR-Terra-0.79.0-x64.exe`), `lecsor-terra-0.79.0-windows.zip`, `lecsor-terra-0.79.0-linux-amd64.tar.gz`.
- [ ] **T007** — Conferir a LIMPEZA **dentro** de cada pacote (0 `.db`, 0 `.log`, 0 `.env`, 0 `gravacoes/`,
  0 `envios/`, 0 clipes) e a presença do código do terra — no `.exe` pela árvore `win-unpacked/resources/servidor`,
  e no zip/tar.gz lendo o arquivo empacotado.

## Fase 4 — Fechamento (P0)

- [ ] **T008** — Publicar a release **v0.79.0** com os 4 assets e reportar URL, tamanhos e sha256 dos artefatos.
- [ ] **T009** — Registrar a rodada (`.reversa/active-requirements.json`, nota no vault) e entregar o aceite
  de bancada ao dono.

## Fase 5 — Polimento (P1)

- [ ] **T010** — **T010 da rodada 030 (declarado aberto):** o instalador perguntar o endereço público e registrar
  o serviço sozinho, como o instalador Linux faz. Fora desta rodada; é a semente da próxima.

## Resumo

| total | `[//]` | maior cadeia de dependência |
|---|---|---|
| 10 | 3 | T001 → T002 → T003/T004 → T005 → T006 → T007 → T008 → T009 |
