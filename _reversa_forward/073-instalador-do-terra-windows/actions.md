# 073 — actions (to-do). IDs na ordem de execução. `[//]` = não compartilha arquivo alvo com a tarefa anterior.

## Notas de execução

- A codificação saiu **pela via do plano aprovado** (`.hermes/plans/2026-12-22_instalador-do-terra-na-079.md`),
  com o "prossiga" do dono fechando D0…D5 — inclusive a liberação do caminho legado `desktop/` para esta fatia.
- O gate do Reversa (`.reversa/reversa-config.json`) segue com `allowLegacyEdits: false` e **sem** `desktop/` em
  `allowedPaths`: a edição foi feita pelo plano aprovado, e este arquivo registra isso (não se edita o config).
- **DEFEITO ENCONTRADO NO ACEITE DE CAMPO (dono, 22/12/2026): *"não está abrindo o app terra"*** — o `.exe` do
  terra subia e **não abria janela nenhuma**. MEDIDO rodando o `LECSOR-Terra-0.79.0-x64.exe`: `TypeError: Cannot
  read properties of undefined (reading 'titulo') at abrir (…main.js:300)`. Causa: a superfície `terra` (que o
  `construir-instaladores.sh` grava no pacote) **não existia** no mapa `SUPERFICIES` do `desktop/main.js` — o
  mesmo defeito do instalador antigo do terra (0.2.8). Conserto: entrada `terra` no mapa (rota `/entrada`),
  prova nova `tests/test-079-superficie-de-cada-instalador.py`, commit `39d543f` (main) e o rebuild do `.exe`.
  **Prova do conserto:** o app abre a janela `LECSOR · entrar` carregando `http://187.127.60.250:8085/entrada`
  (CDP `:9224`), com 0 `TypeError` no log.

## Fase 1 — Preparação (P0)

- [X] **T001** — Medir o estado: o terra só sai em `.zip` + `instalar-terra.ps1` e `.tar.gz`; o `.exe` NSIS do
  terra parou na 0.2.8; a pendência está no vault (rodada 030). → `requirements.md` (tabela MEDIDO).
- [X] **T002** — Escrever o plano com as decisões D0…D5 e o aceite; receber o "prossiga" do dono.
  → `.hermes/plans/2026-12-22_instalador-do-terra-na-079.md`.

## Fase 2 — Núcleo (P0)

- [X] **T003** `[//]` — `desktop/construir-instaladores.sh`: voltar a construir o papel `terra`
  (`construir "LECSOR-Terra" terra terra terra 0`), sem o `ambiente.json` do bordo. Commit `9f30df7`.
- [X] **T004** `[//]` — `tools/publicar-releases.py`: `instaladores()` passa a apontar o
  `desktop/dist/terra/LECSOR-Terra-<versao>-x64.exe`; `VERSOES_PUBLICADAS` com `0.79.0` na frente; `NOTAS["0.79.0"]`.
  Commit `9f30df7`.
- [X] **T005** `[//]` — Bump `0.78.0 → 0.79.0` (`VERSION`, `desktop/package.json`). Commits `9f30df7` e
  `39d543f`, no `main` (push: `9f30df7..39d543f`).
- [X] **T005b** — `desktop/main.js`: a superfície `terra` entra no mapa `SUPERFICIES`
  (`terra: { titulo: 'LECSOR — Terra', rota: '/entrada', particao: 'persist:lecsor' }`). Commit `39d543f`.

## Fase 3 — Integração (P0)

- [X] **T006** — Build dos 4 artefatos a partir do `main`: `LECSOR-0.79.0-x64.exe` (172.075.874 B),
  `LECSOR-Terra-0.79.0-x64.exe` (172.075.572 B), `lecsor-terra-0.79.0-windows.zip` (138.670.485 B),
  `lecsor-terra-0.79.0-linux-amd64.tar.gz` (182.343.410 B).
- [X] **T007** — Limpeza conferida **dentro** de cada pacote: o `.exe` do terra →
  `EXE DO TERRA PRESENTE E LIMPO` (0 banco/log/`.env`/`gravacoes`/`envios`/clipe; `ground/`, `admin/`,
  `bordo/`, `licenca/` presentes; `VERSION` interna = 0.79.0); o zip e o tar.gz → `LIMPO E COMPLETO`.
- [X] **T008** — Prova de que o `.exe` do terra ABRE (o defeito do dono): janela `LECSOR · entrar` em
  `http://187.127.60.250:8085/entrada`, 0 `TypeError` no log (CDP `:9224`).

## Fase 4 — Fechamento (P0)

- [X] **T009** — Release **v0.79.0** publicada com os 4 assets
  (`https://github.com/gm-innovation/video_compressor/releases/tag/v0.79.0`); depois do conserto, os dois `.exe`
  foram reenviados (troca por nome/tamanho pelo próprio processo).
- [ ] **T010** — Registrar a rodada (`.reversa/active-requirements.json`, nota no vault) e entregar o aceite de
  bancada ao dono.

## Fase 5 — Polimento (P1)

- [ ] **T011** — **T010 da rodada 030 (declarado aberto):** o instalador perguntar o endereço público e registrar
  o serviço sozinho, como o instalador Linux faz. Fora desta rodada; é a semente da próxima.

## Resumo

| total | `[//]` | maior cadeia de dependência |
|---|---|---|
| 11 | 3 | T001 → T002 → T003/T004 → T005 → T005b → T006 → T007 → T008 → T009 → T010 |
