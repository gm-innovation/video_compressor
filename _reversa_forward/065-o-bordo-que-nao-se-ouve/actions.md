# 065 — Ações (o to-do)

**Resumo:** 12 ações · 5 fases · maior cadeia: T001 → T004 → T010. Nenhuma `[//]`.
Cada linha termina no checkbox do Reversa. As chaves fecham na ordem; nenhum `[X]` antes de a prova entrar.

## Fase 1 — O agente acha a API local do bordo

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T001 | O `base_local()` deixa o `"8085"` próprio e resolve a porta pela MESMA fonte do servidor (`LECSOR_PORTA_LOCAL` → `LECSOR_PORTA_API` → **8765**) | `ground/agente_de_ordens.py:135` | 1 | P0 | [X] |
| T002 | O `ambiente.json` do pacote passa a trazer `LECSOR_PORTA_LOCAL` igual à porta em que o `api.py` sobe | o pacote (installer) | 1 | P1 | [ ] |
| T003 | A prova: `base_local()` aponta para a mesma porta que o servidor (8765) e a chamada local responde no bordo | `tests/test-065…` (chk 1–4) | 1 | P0 | [X] |

## Fase 2 — O vivo sobe de verdade por ordem do agente

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T004 | Com a Fase 1, o `aplicar_flag` (`:372`) e o `_reconciliar` (`:471`) alcançam a API local: o `iniciar` abre o vivo e a path `cam-…` aparece no `mediamtx` | `ground/agente_de_ordens.py` | 2 | P0 | [X] |
| T005 | A prova: o `aplicar_flag` REAL manda o `iniciar` para a porta certa e a path sobe no `mediamtx` | `tests/test-065…` (chk 5–6) | 2 | P0 | [X] |

## Fase 3 — O painel do bordo lê o estado do vivo

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T006 | Com a API local alcançável, o painel do bordo e a coluna "Transmitindo" mostram a medida real (o campo `transmitindo` do `_processos_do_bordo`, medido na 064/T009) | `ground/api.py` + `bordo/index.html:1140` | 3 | P1 | [X] |
| T007 | A prova: o painel diz "transmitindo" com o vivo no ar e "parado" com ele fora | `tests/test-064…` (chk 7/7b, já verde) | 3 | P1 | [X] |

## Fase 4 — A rodada do agente (o `URLError`)

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T008 | O log da rodada passa a dizer QUAL lado falhou (o TERRA, que é onde a rodada começa), para não confundir "o bordo não se ouve" com "o terra está fora" | `ground/agente_de_ordens.py:996` | 4 | P1 | [X] |
| T009 | Se o `URLError 10060/10065` voltar com o terra `active` e alcançável, abrir item próprio com a medição | Reversa | 4 | P2 | [ ] |

## Fase 5 — O fecho

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T010 | As suítes 062 (7/7), 063 (20/20) e 064 (12/12) verdes **sem regressão** + o teste novo da 065 | `tests/` | 5 | P0 | [X] |
| T011 | O `audit` → a release (bump + nota + instalação no bordo) e a **ida-e-volta** | `tools/publicar-releases.py` | 5 | P0 | [ ] |
| T012 | O teste do dono: `LIGAR` no bordo abre o vivo, o `mediamtx` mostra a path `cam-…` e o painel diz "transmitindo" | bordo | 5 | P1 | [ ] |

## Notas de execução

- **T001 — o `minha_porta()` NÃO é reusável aqui.** Ele também varre `sys.argv` procurando um número; no
  processo do agente o `argv` é do AGENTE (`--espera 5` viraria porta 5). Por isso o `base_local()` resolve só
  por ambiente (`LECSOR_PORTA_LOCAL` → `LECSOR_PORTA_API` → 8765), que é o mesmo par que o servidor usa.
- **Medição de 15/12/2026 (bordo `DESKTOP-78DSH57`):** `netstat` → `127.0.0.1:8765 LISTENING` (pid 3020,
  `python …\ground\api.py 8765`); `curl 127.0.0.1:8765/api/saude` → **200**; `curl 127.0.0.1:8085/api/saude`
  → **000**; o terra alcançado do bordo (`187.127.60.250:8085`) → **200**, `pipeline-api` `active`.

**T002 (P1) — NAO e' necessaria no bordo:** a Fase 1 ja' faz o default do agente ser o MESMO default do
servidor (8765), entao o pacote pode seguir sem `LECSOR_PORTA_LOCAL`. Fica aberta so' como cinto de
seguranca para o dia em que o `api.py` subir com outro argumento.
