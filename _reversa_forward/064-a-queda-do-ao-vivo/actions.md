# 064 — Ações (o to-do)

**Resumo:** 14 ações · 14 fases-1..5 · nenhuma `[//]` (o mesmo arquivo `agente_de_ordens.py` é tocado pela
Fase 1 e pela Fase 2) · maior cadeia: T003 → T004 → T006 → T012.

Cada linha termina no checkbox do Reversa. As chaves fecham na ordem; nenhum `[X]` antes de a prova entrar.

## Fase 1 — O bordo volta a conseguir medir o vivo

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T001 | O `_no_ar_medido` deixa de tratar timeout/erro de rede como "não está no ar": **retry** + timeout maior, e um resultado incerto **não** derruba a câmera | `ground/agente_de_ordens.py:309` | 1 | P0 | [X] |
| T002 | O `_chamar_local` ganha retry com espera no caso `nao alcancei a API local (TimeoutError)` | `ground/agente_de_ordens.py:438` | 1 | P0 | [X] |
| T003 | A prova: a queda não gera mais `nao consegui medir o fluxo` no log do bordo e a câmera não cai por timeout | `tests/test-064…` (chk 6) | 1 | P0 | [X] |

## Fase 2 — O vivo se reconecta sozinho (a queda interna)

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T004 | A reconciliação: se o `ligados.json` diz aberto mas a path `cam-…` não existe no `mediamtx`, o bordo **REABRE** o vivo | `ground/agente_de_ordens.py:457` (`_reconciliar`) + `:361` | 2 | P0 | [X] |
| T005 | O reparo na origem: o vivo que morre lendo o relé do gravador é religado (o mesmo tratamento da câmera em uso) | `_reconciliar` (solta + reabre) | 2 | P0 | [X] |
| T006 | A prova: derrubar o `ffmpeg` do vivo à mão e a path `cam-…` volta no `mediamtx` sem nenhum comando do terra | `tests/test-064…` (chk 4, 4b) | 2 | P0 | [X] |

## Fase 3 — O terra não encerra o ao vivo por "sem resposta"

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T007 | O vigia (`_vigiar_uma_vez`, bloco `sem_resp`) para de fechar a sessão como `sem_sinal` quando o bordo está no ar | `ground/api.py` (`_fluxo_no_ar_neste_lado` + bloco `sem_resp`) | 3 | P0 | [X] |
| T008 | A prova: sessão com o bordo publicando não é encerrada; a que cai de verdade continua sendo (sem regressão da 062) | `tests/test-064…` (chk 1–3) | 3 | P0 | [X] |

## Fase 4 — O dono enxerga a verdade e o Radar

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T009 | O painel do bordo mostra o estado **medido** (a path no `mediamtx`), não só a ordem do `ligados.json` | `ground/api.py` (`_processos_do_bordo`) + `bordo/index.html` | 4 | P1 | [X] |
| T010 | Investigar por que o desejo do Radar oscila (`LIGAR`/`PARAR` repetidos de 16:52 a 17:11) — quem liga/desliga em sequência | `ground/` + bordo | 4 | P1 | [ ] |

| T011 | Se o Radar voltar a cair sozinho com os itens acima, abrir item próprio com a medição | Reversa | 4 | P2 | [ ] |

**MEDIÇÃO do T010 (15/12/2026, bordo `DESKTOP-78DSH57`):** o `agente-de-ordens.log` registra o Radar
`LIGAR` às **08:23:24** e `PARAR` às **08:24:59** — **95 s**, o mesmo ~90 s de `SEGUNDOS_ENTREGA_LENTA`;
Cam1/Cam2 abrem às 08:23:36/08:23:39, o Cam2 para às 08:25:00 e o Cam1 às 08:33:57. A oscilação é,
portanto, **consequência** do vigia de terra encerrando a sessão — o próprio defeito que a Fase 3 cortou
(e a Fase 3 ainda NÃO está instalada). Refazer a medição depois de instalar.

**Dois achados novos na mesma sessão:** (a) o `mediamtx` do bordo tem só as 2 paths `gravador-…`
(`ready` desde 14/12 17:28) — o vivo `cam-…` **continua fora**, que é o que a Fase 1-2 corrige;
(b) a API LOCAL do bordo (`127.0.0.1:8085`) **não responde** (`Unable to connect to the remote server`)
e o agente acumula `URLError: WinError 10060/10065` — a máquina não alcança o terra de vez em quando.
Sem a 8085 no ar o painel do bordo (T009) nem roda: item próprio, P1, com esta medição.

## Fase 5 — O fecho

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T012 | As suítes 062 e 063 verdes **sem regressão** + um teste novo da 064 (o vivo se reabre sozinho) | `tests/` (062 ✔ 063 ✔ 064 ✔) | 5 | P0 | [X] |
| T013 | O `audit` → a release (bump + nota + instalação no bordo) e a **ida-e-volta** | `tools/publicar-releases.py` | 5 | P0 | [ ] |
| T014 | O teste do dono: Cam1 e Radar de óleo de pé, quedas internas se recuperando sozinhas | bordo | 5 | P1 | [ ] |
