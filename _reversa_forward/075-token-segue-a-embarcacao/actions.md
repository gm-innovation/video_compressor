# 075 — actions (to-do) · D15: o token segue a EMBARCAÇÃO

**Rodada:** 075 · **fase do Reversa:** `to-do` · **status:** aguardando `aprovado` (nenhuma linha de produção
escrita) · **uma frente de cada vez** · commit sozinho, push sozinho, release só validada.

**Notas de execução:** a codificação sai pelos artefatos já fechados (`requirements`/`clarify`/`plan`/`to-do`).
**Nenhum valor de token** em comando, log, mensagem de commit ou artefato. A prova vermelha vem **antes** do fix.
A bancada segue gravando na 0.95.0 — nenhum passo desta rodada pode parar a operação dela.

## Fase 1 — Preparação

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T001 | Medir e registrar o estado (régua de aceitação, nascimento do token, o que o pacote leva, o que o boot e o `carregar_ambiente` fazem) — a tabela §2 do `requirements.md` conferida linha a linha no HEAD | `ground/api.py`, `ground/ferramentas.py`, `desktop/construir-instaladores.sh` | `[//]` | [ ] |
| T002 | Confirmar os `allowedPaths` do gate **no arquivo** e pedir ao dono a liberação por fase (F1 `ferramentas.py`; F3 `construir-instaladores.sh`; F4 `bordo/index.html`; F5 `tests/test-089-*.py`; F6 `admin/*`) | `.reversa/reversa-config.json` (leitura) | `[//]` | [ ] |
| T003 | Fechar as 4 dúvidas do checkpoint (rotação, régua do terra, build sem release, ordem das frentes) | `clarify.md` | `[//]` | [ ] |

## Fase 2 — Testes

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T004 | Escrever `tests/test-089` (vermelho→verde) e rodá-lo na **cópia do repo no HEAD (0.95.0)**: tem de sair **VERMELHO** nomeando as falhas (401 + `nunca_visto`) | `tests/test-089-o-token-de-ingestao-segue-a-embarcacao.py` |  | [ ] |
| T005 | Rodar a regressão da área `test-080..090` na base e registrar o vermelho herdado **por NOME** | `tests/suite.py` via `LECSOR_SUITE_APENAS` | `[//]` | [ ] |

## Fase 3 — Núcleo

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T006 | `carregar_ambiente`: não adotar token de embarcação ≠ a da licença; o env herdado do pacote não vale | `ground/ferramentas.py:129-155` |  | [ ] |
| T007 | Boot: provisionar quando **ausente ou descasado** (token pela chave) e gravar a embarcação da licença | `ground/api.py:788-812` | T006 | [ ] |
| T008 | **Lado terra** na mesma régua: descartar token de embarcação alheia e retomar o da própria licença pela chave | `ground/api.py` (`_token_do_bordo`/boot) | T007 | [ ] |
| T009 | Auditoria e motivo do descarte (sem valor de token), expostos para a tela | `ground/api.py` | T008 | [ ] |
| T010 | `enviar_saude`: **401 ⇒ retoma o token pela chave ⇒ uma nova tentativa da mesma entrega** (sem laço) | `ground/agente_de_ordens.py:1147-1207` |  | [ ] |
| T011 | Portão do build: pacote do PC de captura **sem** `LECSOR_TOKEN_INGESTAO`/`LECSOR_EMBARCACAO`; build **falha** se levar | `desktop/construir-instaladores.sh:31-45` |  | [ ] |
| T012 | Rotação do token da embarcação (forma confirmada no checkpoint), com auditoria e sem valor | `ground/api.py` (+ `admin/*` se for rota de tela) | T008 | [ ] |

## Fase 4 — Integração

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T013 | `/api/bordo`: `token.embarcacao` + `token.descasa` + `token.motivo` (hoje só `presente`) | `ground/api.py:10139` |  | [ ] |
| T014 | Tela do bordo nomeia o descasamento em linguagem simples | `bordo/index.html` | T013 | [ ] |
| T015 | `/terra/dados` leva o mesmo aviso quando o terra é quem recusa | `ground/api.py` | T013 | [ ] |
| T016 | `test-089` **VERDE** na corrigida (200 + sinal + front **BORDO CONECTADO** + caminho 401→retoma→entrega + portão do build nos dois lados) | `tests/test-089-*.py` | T004 | [ ] |

## Fase 5 — Polimento

| ID | Tarefa | Arquivo alvo | `[//]` | Reversa |
|----|--------|--------------|--------|---------|
| T017 | Regressão da área `test-080..090`: **mesmos vermelhos do HEAD**, comparados por nome | `tests/suite.py` | T005 | [ ] |
| T018 | Evidência da rodada (`29-12-d15-o-token-segue-a-embarcacao.md`) com `arquivo:linha`, os dois lados do A/B e a marca nova dentro do pacote montado | `_reversa_forward/075-token-segue-a-embarcacao/` | T016 | [ ] |
| T019 | Aceite **na tela do Servidor 2** com as duas câmeras gravando — ou **bloqueio medido** declarado e rodada **parada no gate** | `10.10.100.63:8765` | T018 | [ ] |

## Resumo

| Total | `[//]` | Maior cadeia de dependência |
|-------|--------|-----------------------------|
| 19 | 7 | T006 → T007 → T008 → T012 (e T013 → T014) |

## Dívidas desta rodada (não entram aqui)

**D-074-1..5** — frentes próprias, na ordem **D15 → D-074-4/5 → D-074-1..3** (o dono pode inverter).
