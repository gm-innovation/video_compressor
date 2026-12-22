# 073 — actions (to-do). IDs na ordem de execução. `[//]` = não compartilha arquivo alvo com a tarefa anterior.

## Notas de execução

- A codificação do **Bloco A** saiu **pela via do plano aprovado** (`.hermes/plans/2026-12-22_instalador-do-terra-na-079.md`),
  com o "prossiga" do dono fechando D0…D5 — inclusive a liberação do caminho legado `desktop/` para esta fatia.
- O gate do Reversa (`.reversa/reversa-config.json`) segue com `allowLegacyEdits: false` e **sem** `desktop/` em
  `allowedPaths`: a edição foi feita pelo plano aprovado, e este arquivo registra isso (não se edita o config).
- **DEFEITO D1 (aceite de campo, 22/12/2026): *"não está abrindo o app terra"*** — a superfície `terra` não
  existia no mapa `SUPERFICIES` do `desktop/main.js` → `TypeError … 'titulo'` e **nenhuma janela**. Conserto:
  entrada `terra` no mapa, prova `tests/test-079-superficie-de-cada-instalador.py`, commit `39d543f`.
- **BLOCO A FECHADO** (instalador + release v0.79.0, id 492845930). O **Bloco B** (o app do terra pede SÓ a
  chave) nasce do defeito **D2** e é o que esta lista passa a numerar a partir do **T012**.
- **BLOCO B: nada de código antes do `aprovado` do dono** (checkpoint em T013). A prova vermelha (T014) vem antes
  do fix, sempre.

## Fase 1 — Preparação (P0) — BLOCO A

- [X] **T001** — Medir o estado: o terra só saía em `.zip` + `instalar-terra.ps1` e `.tar.gz`; o `.exe` NSIS do
  terra parou na 0.2.8; a pendência está no vault (rodada 030). → `requirements.md`.
- [X] **T002** — Escrever o plano com D0…D5 e o aceite; receber o "prossiga" do dono.
  → `.hermes/plans/2026-12-22_instalador-do-terra-na-079.md`.
- [X] **T003** `[//]` — `desktop/construir-instaladores.sh`: voltar a construir o papel `terra`. Commit `9f30df7`.
- [X] **T004** `[//]` — `tools/publicar-releases.py`: `instaladores()` com o `.exe` do terra; `VERSOES_PUBLICADAS`;
  `NOTAS["0.79.0"]`. Commit `9f30df7`.
- [X] **T005** `[//]` — Bump `0.78.0 → 0.79.0` (`VERSION`, `desktop/package.json`). Commits `9f30df7`, `39d543f`.
- [X] **T005b** — `desktop/main.js`: superfície `terra` no mapa `SUPERFICIES` (conserto do D1). Commit `39d543f`.
- [X] **T006** — Build dos 4 artefatos a partir do `main`.
- [X] **T007** — Limpeza conferida **dentro** de cada pacote (`EXE DO TERRA PRESENTE E LIMPO`; zip/tar.gz
  `LIMPO E COMPLETO`).
- [X] **T008** — Prova de que o `.exe` do terra ABRE (janela `LECSOR · entrar`, 0 `TypeError`, CDP).
- [X] **T009** — Release **v0.79.0** com os 4 assets (id 492845930); os dois `.exe` reenviados após o conserto.
- [X] **T010** — Registro da rodada (`.reversa/active-requirements.json` + nota no vault) e aceite de bancada.
- [ ] **T011** — (P1) T010 da rodada 030 — passa a **T022** neste listado.

## Fase 1b — Preparação do BLOCO B (P0)

- [X] **T012** — Medir o fluxo do terra de hoje (defeito **D2**): superfície → `/entrada`, papel `terra` sem
  `capturaLocal`, `/licenca` só com captura ligada, menu pedindo IP (`desktop/main.js:501`/`:517`). → §2 do
  `roadmap.md` + tabela do `requirements.md`.
- [ ] **T013** — **CHECKPOINT (dono):** entregar `requirements.md` + `clarify.md` + `roadmap.md` + este `actions.md`
  + `plan.html` no preview e **aguardar o `aprovado`**. ⛔ **Sem código antes disto.**

## Fase 2 — Testes (P0)

- [ ] **T014** — **Prova VERMELHA** (antes do fix): `tests/test-080-o-terra-so-a-chave.py` — a) a primeira abertura
  do terra **não** é a tela da chave; b) existem campos de e-mail/senha/IP no caminho de ativação; c) chave
  inválida no papel terra não tem resposta de recusa. Harness sobe o próprio servidor com o diretório dublado
  (hosts sob `.invalid`, sem rede real). **Cola a saída real** no `actions.md`.

## Fase 3 — Núcleo (P0)

- [ ] **T015** `[//]` — `desktop/papeis.json` + `desktop/configuracao.js`: o papel `terra` declara "exige licença"
  (sem subir captura) e o papel manda sobre config velha da máquina. Prova: `configuracao.js` roda sem Electron.
- [ ] **T016** `[//]` — `desktop/main.js`: com esse sinal, a entrada é a **tela da chave** (`/licenca`) na primeira
  abertura e o **painel** depois de ativada; o caminho de menu que pede o IP deixa de ser o caminho do terra.
  Depende de **T015**.
- [ ] **T017** `[//]` — `ground/api.py`: no papel terra, `POST /api/licenca/ativar` **atende em si mesmo** — valida
  a chave no diretório, resolve o `terra_id` (conferindo identidade), grava com `licenca.gravar()` (atômico +
  backup), **audita**, e **recusa sem gravar** quando não vale. Depende de **T015**.
- [ ] **T018** `[//]` — `ground/api.py` + `ground/terras.py`: **anúncio automático do endereço** logo após a
  ativação e na subida do serviço (`terras.anunciar()`), com `pendente` explícito quando não resolve.
  Depende de **T017**.
- [ ] **T019** `[//]` — **Trocar chave no painel do terra**: rota disponível no papel terra e na tela, validando
  antes de substituir (`licenca.trocar_chave()`); chave errada **não derruba a atual**. Depende de **T017**.
- [ ] **T020** — **CHECKPOINT (dono):** mostrar a tela de ativação do terra (só a chave) e o painel abrindo, antes
  de empacotar. ⛔ Sem pacote antes disto.

## Fase 4 — Integração (P0)

- [ ] **T021** `[//]` — Suíte da área + **regressão completa contra o HEAD** (comparar as falhas **linha a linha**);
  acrescentar a prova nova ao `tools/regressao-0130.py` **no mesmo commit** do fix.
- [ ] **T022** — Commit no **`main`** (commit sozinho, push sozinho — regra do gate). Deploy do lado terra na VPS
  **a partir do `main`**, com backup; `/api/saude` = 200; teste da área verde no servidor.
- [ ] **T023** — Bump + pacotes (`LECSOR-Terra-<nova>-x64.exe`, zip, tar.gz) com limpeza conferida **dentro** de
  cada pacote + publicação da release no GitHub. **CHECKPOINT (dono) para publicar.**

## Fase 5 — Polimento (P1/P2)

- [ ] **T024** — (P1) T010 da rodada 030: o instalador Windows **registrar o serviço** e o endereço público sem
  passo manual.
- [ ] **T025** — (P2) Runbook no vault + `README` do instalador com o passo único de ativação.
- [ ] **T026** — **ACEITE FINAL (dono):** tela real do **Servidor 2** — instalar, digitar **só a chave**, conectar.
  Teste verde sozinho **não** fecha.

## Resumo

| total | `[//]` | maior cadeia de dependência |
|---|---|---|
| 26 | 10 | T012 → T013 → T014 → T015 → T016/T017 → T018/T019 → T020 → T021 → T022 → T023 → T024/T025 → T026 |
