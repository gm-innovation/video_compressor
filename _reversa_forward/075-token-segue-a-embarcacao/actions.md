# 075 — actions (to-do) · D15: o token segue a EMBARCAÇÃO

**Rodada:** 075 · **fase do Reversa:** `coding` · **status:** aprovada em 29/12 — **F1–F6 no código, commitadas e
empurradas** (`3295bee`; `9551e62` sobe a 0.96.0), **build e release `v0.96.0`** (id `502702455`, 4/4 assets) com o
portão do ambiente medido no build; prova `test-089` **19 falhas na base → 22 OK na corrigida** e a suíte da área
`test-080..090` OK; **aceite ainda não feito** (só na tela do Servidor 2, agora em `10.10.100.25`, hoje v0.87.3 —
exige instalar por cima a `v0.96.0`) · **uma frente de cada vez** · commit sozinho, push sozinho, release só validada.

**Notas de execução:** a codificação sai pelos artefatos já fechados (`requirements`/`clarify`/`plan`/`to-do`).
**Nenhum valor de token** em comando, log, mensagem de commit ou artefato. A prova vermelha vem **antes** do fix.
A bancada segue gravando na 0.95.0 — nenhum passo desta rodada pode parar a operação dela.

## Fase 1 — Preparação

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T001 [x] | Medir e registrar o estado (régua de aceitação, nascimento do token, o que o pacote leva, o que o boot e o `carregar_ambiente` fazem) — a tabela §2 do `requirements.md` conferida linha a linha no HEAD | `ground/api.py`, `ground/ferramentas.py`, `desktop/construir-instaladores.sh` | `[//]` | [x] |
| T002 [x] | Confirmar os `allowedPaths` do gate **no arquivo** e pedir ao dono a liberação por fase (F1 `ferramentas.py`; F3 `construir-instaladores.sh`; F4 `bordo/index.html`; F5 `tests/test-089-*.py`; F6 `admin/*`) | `.reversa/reversa-config.json` (leitura) | `[//]` | [x] |
| T003 [x] | Fechar as 4 dúvidas do checkpoint (rotação, régua do terra, build sem release, ordem das frentes) | `clarify.md` | `[//]` | [x] |

## Fase 2 — Testes

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T004 [x] | Escrever `tests/test-089` (vermelho→verde) e rodá-lo na **cópia do repo no HEAD (0.95.0)**: tem de sair **VERMELHO** nomeando as falhas (401 + `nunca_visto`) | `tests/test-089-o-token-de-ingestao-segue-a-embarcacao.py` |  | [x] |
| T005 [x] | Rodar a regressão da área `test-080..090` na base e registrar o vermelho herdado **por NOME** | `tests/suite.py` via `LECSOR_SUITE_APENAS` | `[//]` | [x] |

## Fase 3 — Núcleo

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T006 [x] | `carregar_ambiente`: não adotar token de embarcação ≠ a da licença; o env herdado do pacote não vale | `ground/ferramentas.py:129-155` |  | [x] |
| T007 [x] | Boot: provisionar quando **ausente ou descasado** (token pela chave) e gravar a embarcação da licença | `ground/api.py:788-812` | T006 | [x] |
| T008 [x] | **Lado terra** na mesma régua: descartar token de embarcação alheia e retomar o da própria licença pela chave | `ground/api.py` (`_token_do_bordo`/boot) | T007 | [x] |
| T009 [x] | Auditoria e motivo do descarte (sem valor de token), expostos para a tela | `ground/api.py` | T008 | [x] |
| T010 [x] | `enviar_saude`: **401 ⇒ retoma o token pela chave ⇒ uma nova tentativa da mesma entrega** (sem laço) | `ground/agente_de_ordens.py:1147-1207` |  | [x] |
| T011 [x] | Portão do build: pacote do PC de captura **sem** `LECSOR_TOKEN_INGESTAO`/`LECSOR_EMBARCACAO`; build **falha** se levar | `desktop/construir-instaladores.sh:31-45` |  | [x] |
| T012 [x] | Rotação do token da embarcação (forma confirmada no checkpoint), com auditoria e sem valor | `ground/api.py` (`rotacionar_token_de_ingestao`, ação `rotacionar_token`) + `admin/admin.js` | T008 | [x] |

## Fase 4 — Integração

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T013 [x] | `/api/bordo`: `token.embarcacao` + `token.embarcacao_da_licenca` + `token.descasa` + `token.motivo` (antes só `presente`) | `ground/api.py:10209-10235` |  | [x] |
| T014 [x] | Tela do bordo nomeia o descasamento em linguagem simples (selo + ficha) | `bordo/index.html:472-500` | T013 | [x] |
| T015 [x] | `/terra/dados` leva o mesmo aviso quando o terra é quem recusa (entrega recusada **registrada** e **nomeada**) | `ground/api.py` (`registrar_recusa_de_entrega`), `ground/front_do_terra.py:147-165` | T013 | [x] |
| T016 [x] | `test-089` **VERDE** na corrigida: **22 OK / rc=0** (A régua, B 200 + front **BORDO CONECTADO**, C 401→retoma→entrega, D portão do build, E telas nomeando, F rotação) — vermelho na base (19 falhas) | `tests/test-089-o-token-de-ingestao-segue-a-embarcacao.py` | T004 | [x] |

## Fase 5 — Polimento

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T017 [~] | Regressão da área `test-080..090`: **mesmos vermelhos do HEAD**, comparados por nome | `tests/suite.py` | T005 | [x] |
| T018 [x] | Evidência da rodada (`29-12-d15-o-token-segue-a-embarcacao.md`) com `arquivo:linha`, os dois lados do A/B e a marca nova dentro do pacote montado | `_reversa_forward/075-token-segue-a-embarcacao/` | T016 | [x] |
| T019 [ ] | Aceite **na tela do Servidor 2** com as duas câmeras gravando — hoje medido **de pé em `10.10.100.25`** (v0.87.3, front `nunca_visto`); exige instalar por cima a versão com a D15 — ou **bloqueio medido** declarado e rodada **parada no gate** | `10.10.100.25:8765` | T018 | [x] |

## Fase 7 — a troca de chave fala com o SERVIDOR CENTRAL e diz o que mediu (defeito do aceite da 0.96.0)

*Aprovada pelo dono em 29/12 ("valida no servidor central, teto de 15s"). Status: **implementada e provada**; o
aceite (T025) depende da tela do dono.*

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T020 [x] | **P0** — a validação da troca usa o **servidor central**: `_validar_chave_no_central` fala com `endereco_do_diretorio(lic)` e, sem ele, com `base_do_lado_terra()` (o do ambiente) — nunca o endereço do cache/chave; teto por tentativa `TETO_CENTRAL_S = 15` | `ground/api.py` |  | [x] |
| T021 [x] | **P0** — re-resolve antes de desistir: o endereço que não atende leva à tentativa do **outro endereço do central** (ambiente), com a auditoria gravando endereço + tempo + motivo de cada tentativa. **Correção declarada:** `curar_endereco_do_terra` **não** é usado — medido na fonte, ele cura o endereço do **TERRA**, não o do central (usá-lo gravaria o endereço do terra por cima do diretório) | `ground/api.py` | T020 | [x] |
| T022 [x] | **P0** — a tela nomeia: `"nao falei com o SERVIDOR CENTRAL — <endereço> em <N>s: <motivo>; … (teto de 15s por tentativa; a chave atual continua valendo)"`; a expressão "lado terra" sai da mensagem de erro da troca e o texto de caminho da tela passa a "Falando com o servidor central…" | `ground/api.py` (`_trocar_licenca`), `licenca/index.html:157` | T021 | [x] |
| T023 [x] | **P0** — prova nova `tests/test-090-…`: **14 falhas no código antigo** (caso A: `http 502 em 15.0s`, "nao falei com o lado terra") → **tudo passou** (troca validada no central em **0,1 s**; tentativas, teto e tempo declarados; a chave antiga mantida na falha) | `tests/test-090-troca-de-chave-fala-com-o-servidor-central.py` | T022 | [x] |
| T024 [x] | **P1** — custo medido da central registrado: central real `/api/saude` 200 em 0,07 s e `POST /api/licenca/ativar` **404 em 0,20 s** (a central em produção é a **0.89.0**, sem a rota); na prova, central local 0,1 s e porta fechada 2,0 s por tentativa com teto de 15 s — **nada foi aumentado no escuro** | `_reversa_forward/075-token-segue-a-embarcacao/roadmap.md` §Fase 7 | T023 | [x] |
| T025 [ ] | **P0** — aceite: na tela do Servidor 2 (instalar por cima a **0.97.0**) trocar para a **chave da bancada** ⇒ troca validada, front fora de **SEM SINAL** e entrega do bordo aceita. **Bloqueio anterior REMOVIDO por medição nesta rodada:** o central foi atualizado para a **0.97.0** (backup `/opt/pipeline/antes-0.97.0-20261229-183321`) e `POST /api/licenca/ativar` responde **422** (= a rota existe; antes a 0.89.0 devolvia 404). Falta só a instalação na tela do dono | `10.10.100.25:8765` · central `187.127.60.250:8085` | T023 | [x] |


## Fase 8 — a tela do terra mostra UM bordo só (defeito do aceite de 29/12 15:56; reabre a rodada)

| ID | tarefa | alvo | depende | feito |
|---|---|---|---|---|
| T026 [x] | **P0** — prova vermelha: fixture com o cadastro de OUTRA instalação no lado terra + o bordo desta entregando; a grade do terra mostra a câmera alheia (reproduz 8.1/8.2/8.3) | `tests/test-091-a-tela-do-terra-mostra-um-bordo-so.py` | — | [x] |
| T027 [x] | **P0** — `_buscar_do_lado_terra` resolve câmeras/radar/recusas pela regra da entrega (8.A) | `ground/api.py:9776-9820` | T026 | [x] |
| T028 [x] | **P0** — linha genérica de radar só quando não há câmera de tipo radar (8.B) | `ground/front_do_terra.py:203,234-238` | T026 | [x] |
| T029 [x] | **P0** — uma fonte para "último sinal"; `mudo_s` nomeia a idade medida (8.C) | `ground/front_do_terra.py:129-198`, `ground/api.py:3938-3957` | T026 | [x] |
| T030 | **P0** — regra da entrega (RN-42) aplicada no agente + cura; sinal contínuo medido (8.D) | `ground/agente_de_ordens.py:117,1247-1270,1285,1331` | DÚVIDA 7 ✅ | **[ ] FRENTE PRÓPRIA (não feita)** |
| T031 | **P1** — faixa de recusas nomeada (quem/quando) e com desfecho; identidade da tela = a desta máquina (8.E/8.F) | `ground/front_do_terra.py:284-294,429-432,512`, `ground/api.py:737-752` | T027 | [x] |
| T032 | **P2** — rodapé de leitura por bloco na página `/terra` (8.G) | `ground/front_do_terra.py:399` | T027 | [x] |

| T033 [x] | **P1** — grade/radar/fluxos isolados pela chave embarcação+equipamento (RN-41); fluxo sem cadastro só com a origem escrita (8.10/8.11) | `ground/api.py:7076-7081,7136-7145,6074-6084` | T027 | [x] |
| T034 [x] | **P1** — cada linha da grade declara a embarcação/equipamento de onde veio (8.12) | `ground/front_do_terra.py:470-478` | T033 | [x] |
| T035 | **P0** — prova da chave: fixture com 2 embarcações + 1 fluxo sem cadastro ⇒ a tela desta instalação mostra só esta embarcação+equipamento | `tests/test-091-*.py` | T026 | [x] |

**Números desta fase (fecham com o dono):** 0 câmera alheia na grade · 1 radar por radar físico · 0 frase
contraditória · 0 recusa sem nome/hora · ≥ 5 min de sinal contínuo no aceite · 0 divergência de endereço entre
os blocos 1 e 4.

## Resumo

| Total | `[//]` | Maior cadeia de dependência |
|-------|--------|-----------------------------|
| 25 | 7 | T006 → T007 → T008 → T012 (e T013 → T014) |

## Dívidas desta rodada (não entram aqui)

**D-074-1..5** — frentes próprias, na ordem **D15 → D-074-4/5 → D-074-1..3** (o dono pode inverter).


## Fase 9 — ações (adendo 16:46; NADA de código antes do `aprovado` + DÚVIDAS 12–15 fechadas)

- [x] **T036** (P0) — a linha "quais câmeras gravam" declara, por câmera, a origem da marcação e a idade do
  último retrato; câmera sem retrato não fica marcada sem a declaração (9.A). Arquivo: `admin/admin.js:4512-4515`,
  `:2758-2771`.
- [x] **T037** (P0) — "aguardando o bordo" declara idade e origem, na varredura e nos chips (9.B). Arquivo:
  `admin/admin.js:4391-4395`, `:4435`, `:4628-4629`.
- [x] **T038** (P0) — prova vermelha→verde das duas telas (T036/T037), com fixture de câmera que não reporta e
  pedido de 4 dias.
- [x] **T039** (P1) — o selo "sem retorno do bordo" nomeia a idade do último retrato (ou "nunca reportou") (9.C).
  Arquivo: `admin/admin.js:3086`.
- [x] **T040** (P1) — o caminho nomeado da limpeza: o roteiro já existente vira caminho declarado na tela, com
  backup consistente e linha de auditoria (9.D). Arquivo: `tools/limpar-cameras-teste.py`,
  `tools/limpar-dados-de-teste.py` + `admin/admin.js`.
- [x] **T041** (P1) — prova da limpeza: em seco mostra o que sai; com `--confirmar` grava o backup nomeado
  (`pipeline.db.antes-limpeza`) e a linha `dados_de_teste_apagados` na auditoria.


## Fase 10 — ações (8.8/RN-42; NADA de código antes do `aprovado`)

- [x] **T042** (P0) — a ordem de preferência do endereço de entrega: terra ANUNCIADO da embarcação da chave
  primeiro; diretório como queda; o endereço de dentro da chave deixa de vencer sozinho (10.A). Arquivos:
  `ground/licenca.py` (`:249-254`, `:502-529`, `resolver_terra`), `ground/agente_de_ordens.py:117-131`.
- [x] **T043** (P0) — a conferência de identidade vale TAMBÉM para o terra anunciado (nunca adotar o de outra
  embarcação) (10.A).
- [x] **T044** (P0) — o caminho usado é declarado nas duas telas, com endereço e hora da última entrega aceita
  (10.B). Arquivos: `ground/agente_de_ordens.py:1285,1331`, `ground/front_do_terra.py`, `bordo/index.html`.
- [x] **T045** (P0) — prova VERMELHA com o comportamento de hoje (entrega no central com o anunciado de pé) e
  VERDE (entrega no anunciado, aceita) (10.C).
- [x] **T046** (não foi necessário — sinal fecha sem o uid) (P0/P1) — nível equipamento/uid do RN-41, se necessário para o sinal fechar (10.D).
- [ ] **T047** (ACEITE DO DONO — pendente) (P0) — o critério de pronto medido na máquina real: sinal contínuo ≥ 5 min, último sinal fresco,
  entrega aceita sem recusa nova, foto da tela do dono; e a limpeza do ruído pelo caminho nomeado (10.E).
