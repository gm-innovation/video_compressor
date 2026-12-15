# 065 — Roadmap

**Feature:** `065-o-bordo-que-nao-se-ouve` · **Dono:** Alexandre · **Data:** 15/12/2026
**Estado:** `plan` — delta sobre o legado, sem código ainda (regra do Reversa).

## O que a medição provou e o que cada item exige

| # | Item (o que foi medido) | Prova (`arquivo:linha` / medição) | Onde muda |
|---|---|---|---|
| 1 | A API local do bordo atende em **8765** | bordo: `netstat` → `TCP 127.0.0.1:8765 LISTENING`; `Get-CimInstance` → `python …\ground\api.py 8765` (pid 3020); `curl 127.0.0.1:8765/api/saude` → **200** | — (é o certo) |
| 2 | O agente fala com a API local em **8085** | `ground/agente_de_ordens.py:135-137` — `base_local()` → `LECSOR_PORTA_LOCAL or LECSOR_PORTA_API or "8085"`; `curl 127.0.0.1:8085/api/saude` → **000** | `ground/agente_de_ordens.py` — a fonte da porta local |
| 3 | O default do servidor é **8765**, não 8085 | `ground/ferramentas.py:144-165` (`minha_porta()` → `LECSOR_PORTA_API` → o argumento → **8765**) | a fonte única (reusar) |
| 4 | O `ambiente.json` do bordo **não** traz porta local | `…\resources\servidor\ground\ambiente.json`: 5 chaves, só `LECSOR_LADO_TERRA_API=http://187.127.60.250:8085` | o pacote (opcional) |
| 5 | Por isso o vivo **não sobe** por ordem do agente | `ground/agente_de_ordens.py:372` (`_chamar_local(local, "iniciar", cam_id)`) e `:471` (`_reconciliar`) — batem em 8085 morto | `ground/agente_de_ordens.py` |
| 6 | O `mediamtx` do bordo só tem as **2 paths do gravador** | `curl 127.0.0.1:9997/v3/paths/list` → `itemCount: 2` (`gravador-…-345f`, `gravador-…-534d-37f`, `ready` 09:25); nenhuma `cam-…` | o efeito (item 5) |
| 7 | O terra **está de pé** e o bordo o alcança | terra: `pipeline-api` `active`, `LISTEN 0.0.0.0:8085`; bordo: `curl 187.127.60.250:8085/api/saude` → **200** (0,47 s), `ping` 0% | — (não é o defeito) |

## Decisões técnicas (com a confiança da fonte)

- 🟢 **A porta local tem UMA fonte** — o agente passa a resolver a porta local pela mesma **fonte de ambiente**
  do servidor (`LECSOR_PORTA_API` → o default **8765**), em vez de manter a segunda constante `8085` (que é o
  default do **lado terra**). Não reusa `minha_porta()`: ela também varre o `sys.argv` e, no processo do
  agente, o `argv` é do agente (`--espera 5` viraria porta 5). Medido: 8765 responde, 8085 não.
- 🟢 **O vivo `cam-…` fora do `mediamtx` é o MESMO defeito** (na parte de ABRIR): o `iniciar` nunca chega à API
  local. A **morte** de um vivo já aberto continua sendo a lacuna declarada da 064 — fora desta rodada.
- 🟢 **O `URLError` do log não é o terra fora do ar** — medido agora: o bordo alcança o terra (200) e o
  `pipeline-api` está `active`. O erro da rodada é a chamada local (item 2) ou uma janela antiga — a fechar.

## Fases

### Fase 1 — O agente acha a API local do bordo (a base de tudo) — P0

- **P0** — O `base_local()` (`ground/agente_de_ordens.py:135-137`) deixa de ter o `"8085"` próprio e passa a
  resolver a porta pela **fonte de ambiente** do servidor (`LECSOR_PORTA_API` → o default **8765**; sem reusar
  `minha_porta()`, que varre o `sys.argv` do processo); `LECSOR_PORTA_LOCAL` continua vencendo, como válvula de escape.
- **P0** — A prova: no bordo, a chamada local do agente responde (hoje `curl 127.0.0.1:8085` → `000`); um teste
  de mesa prova que `base_local()` aponta para a mesma porta que `minha_porta()`.
- **P1** — O `ambiente.json` do pacote passa a trazer `LECSOR_PORTA_LOCAL` **igual** à porta em que o `api.py`
  sobe — as duas fontes escritas juntas, para não voltar a divergir.

### Fase 2 — O vivo sobe de verdade por ordem do agente — P0

- **P0** — Com a Fase 1, o `aplicar_flag` (`:372`) e o `_reconciliar` (`:471`) passam a alcançar a API local:
  o `iniciar` abre o vivo e a path `cam-…` **aparece** no `mediamtx` do bordo.
- **P0** — A prova: dar um `LIGAR` de terra no bordo e ver `itemCount` do `/v3/paths/list` **subir** com a
  path `cam-…` (hoje: só as 2 `gravador-…`).

### Fase 3 — O painel do bordo lê o estado do vivo — P1

- **P1** — Com a API local alcançável, o painel do bordo (`bordo/index.html:1140`) e a coluna "Transmitindo"
  passam a mostrar a medida real (`_processos_do_bordo`, o campo `transmitindo` — já medido na 064/T009).
- **P1** — A prova: o painel mostra "transmitindo" com o vivo no ar e "parado" com ele fora, sem depender da
  ordem gravada.

### Fase 4 — A rodada do agente (o `URLError`) — P1/P2

- **P1** — Distinguir no log o erro da **chamada local** (item 2) do erro do **terra**: a mensagem passa a
  dizer qual dos dois falhou, para não confundir "o bordo não se ouve" com "o terra está fora".
- **P2** — Se o `URLError 10060/10065` voltar com o terra `active` e alcançável, abrir item próprio com a
  medição (é janela de rede, não o terra).

### Fase 5 — O fecho

- **P0** — As suítes **062** (7/7), **063** (20/20) e **064** (12/12) verdes **sem regressão** + um teste novo
  da 065 (o agente acha a API local).
- **P0** — O `audit` → a release (bump + nota + instalação no bordo) e a **ida-e-volta** (a emenda do dono).
- **P1** — O teste do dono: `LIGAR` no bordo abre o vivo, o `mediamtx` mostra a path `cam-…` e o painel diz
  "transmitindo".

## Princípios Aplicados

- Nenhum conflito com os princípios do repo. Vale o de sempre: **nada é "consertado" com um ritual** — ou a
  causa é corrigida com prova, ou não é entrega.

## Regressão aberta (não é desta rodada)

- `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` já falhava no HEAD (registrado na 062).
