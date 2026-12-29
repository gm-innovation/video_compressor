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
| T001 [x] | Medir e registrar o estado (régua de aceitação, nascimento do token, o que o pacote leva, o que o boot e o `carregar_ambiente` fazem) — a tabela §2 do `requirements.md` conferida linha a linha no HEAD | `ground/api.py`, `ground/ferramentas.py`, `desktop/construir-instaladores.sh` | `[//]` | [ ] |
| T002 [x] | Confirmar os `allowedPaths` do gate **no arquivo** e pedir ao dono a liberação por fase (F1 `ferramentas.py`; F3 `construir-instaladores.sh`; F4 `bordo/index.html`; F5 `tests/test-089-*.py`; F6 `admin/*`) | `.reversa/reversa-config.json` (leitura) | `[//]` | [ ] |
| T003 [x] | Fechar as 4 dúvidas do checkpoint (rotação, régua do terra, build sem release, ordem das frentes) | `clarify.md` | `[//]` | [ ] |

## Fase 2 — Testes

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T004 [x] | Escrever `tests/test-089` (vermelho→verde) e rodá-lo na **cópia do repo no HEAD (0.95.0)**: tem de sair **VERMELHO** nomeando as falhas (401 + `nunca_visto`) | `tests/test-089-o-token-de-ingestao-segue-a-embarcacao.py` |  | [ ] |
| T005 [x] | Rodar a regressão da área `test-080..090` na base e registrar o vermelho herdado **por NOME** | `tests/suite.py` via `LECSOR_SUITE_APENAS` | `[//]` | [ ] |

## Fase 3 — Núcleo

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T006 [x] | `carregar_ambiente`: não adotar token de embarcação ≠ a da licença; o env herdado do pacote não vale | `ground/ferramentas.py:129-155` |  | [ ] |
| T007 [x] | Boot: provisionar quando **ausente ou descasado** (token pela chave) e gravar a embarcação da licença | `ground/api.py:788-812` | T006 | [ ] |
| T008 [x] | **Lado terra** na mesma régua: descartar token de embarcação alheia e retomar o da própria licença pela chave | `ground/api.py` (`_token_do_bordo`/boot) | T007 | [ ] |
| T009 [x] | Auditoria e motivo do descarte (sem valor de token), expostos para a tela | `ground/api.py` | T008 | [ ] |
| T010 [x] | `enviar_saude`: **401 ⇒ retoma o token pela chave ⇒ uma nova tentativa da mesma entrega** (sem laço) | `ground/agente_de_ordens.py:1147-1207` |  | [ ] |
| T011 [x] | Portão do build: pacote do PC de captura **sem** `LECSOR_TOKEN_INGESTAO`/`LECSOR_EMBARCACAO`; build **falha** se levar | `desktop/construir-instaladores.sh:31-45` |  | [ ] |
| T012 [x] | Rotação do token da embarcação (forma confirmada no checkpoint), com auditoria e sem valor | `ground/api.py` (`rotacionar_token_de_ingestao`, ação `rotacionar_token`) + `admin/admin.js` | T008 | [ ] |

## Fase 4 — Integração

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T013 [x] | `/api/bordo`: `token.embarcacao` + `token.embarcacao_da_licenca` + `token.descasa` + `token.motivo` (antes só `presente`) | `ground/api.py:10209-10235` |  | [ ] |
| T014 [x] | Tela do bordo nomeia o descasamento em linguagem simples (selo + ficha) | `bordo/index.html:472-500` | T013 | [ ] |
| T015 [x] | `/terra/dados` leva o mesmo aviso quando o terra é quem recusa (entrega recusada **registrada** e **nomeada**) | `ground/api.py` (`registrar_recusa_de_entrega`), `ground/front_do_terra.py:147-165` | T013 | [ ] |
| T016 [x] | `test-089` **VERDE** na corrigida: **22 OK / rc=0** (A régua, B 200 + front **BORDO CONECTADO**, C 401→retoma→entrega, D portão do build, E telas nomeando, F rotação) — vermelho na base (19 falhas) | `tests/test-089-o-token-de-ingestao-segue-a-embarcacao.py` | T004 | [ ] |

## Fase 5 — Polimento

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T017 [~] | Regressão da área `test-080..090`: **mesmos vermelhos do HEAD**, comparados por nome | `tests/suite.py` | T005 | [ ] |
| T018 [x] | Evidência da rodada (`29-12-d15-o-token-segue-a-embarcacao.md`) com `arquivo:linha`, os dois lados do A/B e a marca nova dentro do pacote montado | `_reversa_forward/075-token-segue-a-embarcacao/` | T016 | [ ] |
| T019 [ ] | Aceite **na tela do Servidor 2** com as duas câmeras gravando — hoje medido **de pé em `10.10.100.25`** (v0.87.3, front `nunca_visto`); exige instalar por cima a versão com a D15 — ou **bloqueio medido** declarado e rodada **parada no gate** | `10.10.100.25:8765` | T018 | [ ] |

## Fase 7 — a troca de chave fala com o SERVIDOR CENTRAL e diz o que mediu (defeito do aceite da 0.96.0)

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T020 [ ] | **P0** — a validação da troca usa `endereco_do_diretorio(lic)` (RN-22): o endereço do **servidor central**, nunca o que veio dentro da chave nova | `ground/api.py:10561-10580` |  | [ ] |
| T021 [ ] | **P0** — re-resolve antes de desistir: se o endereço não atende, **cura** uma vez (`curar_endereco_do_terra`) e **repete** a validação; auditoria grava `antes -> depois` | `ground/api.py` | T020 | [ ] |
| T022 [ ] | **P0** — a tela nomeia: **"servidor central"** + endereço tentado + tempo (o teto hoje é **15 s**) + motivo medido; a palavra "lado terra" sai da mensagem de erro da troca | `ground/api.py` (`_trocar_licenca`), `admin/admin.js` se preciso | T021 | [ ] |
| T023 [ ] | **P0** — prova nova `tests/test-090-…`: **vermelho** (endereço que não atende ⇒ `TimeoutError`) → **verde** (troca validada pelo central + mensagem nomeando endereço, tempo e motivo) | `tests/test-090-troca-de-chave-fala-com-o-servidor-central.py` | T022 | [ ] |
| T024 [ ] | **P1** — custo medido da central registrado (rota de validação + teto do timeout), sem "aumentar no escuro" | `_reversa_forward/075-token-segue-a-embarcacao/` | T023 | [ ] |
| T025 [ ] | **P0** — aceite: na tela do Servidor 2 trocar para a **chave da bancada** ⇒ troca validada, front fora de **SEM SINAL** e entrega do bordo aceita | `10.10.100.25:8765` | T023 | [ ] |

## Resumo

| Total | `[//]` | Maior cadeia de dependência |
|-------|--------|-----------------------------|
| 25 | 7 | T006 → T007 → T008 → T012 (e T013 → T014) |

## Dívidas desta rodada (não entram aqui)

**D-074-1..5** — frentes próprias, na ordem **D15 → D-074-4/5 → D-074-1..3** (o dono pode inverter).
