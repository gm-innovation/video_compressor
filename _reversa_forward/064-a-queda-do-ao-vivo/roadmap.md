# 064 — Roadmap

**Feature:** `064-a-queda-do-ao-vivo` · **Dono:** Alexandre · **Data:** 14/12/2026
**Estado:** `plan` — delta sobre o legado, sem código ainda (regra do Reversa).

## O que a medição provou e o que cada item exige

| # | Item (o que o dono viu) | Prova (`arquivo:linha` / medição) | Onde muda |
|---|---|---|---|
| 1 | O vivo morre e **ninguém reabre** | `ground/ordens/ligados.json` (bordo) marca `cam-…-534d-37f` e `cam-…-345f` como **abertos** (`desde` 17:28), mas o `mediamtx` (127.0.0.1:9997) só tem as paths `gravador-…` — **nenhuma** `cam-…` | `ground/agente_de_ordens.py` — a reconciliação |
| 2 | O bordo **não consegue medir o vivo** | `agente-de-ordens.log` (bordo): `aviso: nao consegui medir o fluxo 'cam-…-345f…' no mediamtx local (TimeoutError: timed out)`; o `urllib.urlopen(.../v3/paths/list, timeout=5)` estoura (`ground/agente_de_ordens.py:329`) | `ground/agente_de_ordens.py` |
| 3 | A própria **API local** do bordo estoura | `agente-de-ordens.log`: `flag: NAO consegui ligar a camera cam-…-534d-37f (nao alcancei a API local (TimeoutError: timed out))` (17:27:52); o `8085` não respondeu ao teste | `ground/agente_de_ordens.py` (timeout + retry) e o `api` local |
| 4 | O **terra** encerra a sessão por "sem resposta" | `ground/api.py:3176-3226` (`_vigiar_uma_vez`, bloco `sem_resp`), com `SEGUNDOS_SEM_RESPOSTA = 30` (`:678`) e `SEGUNDOS_ENTREGA_LENTA = 90` (`:690`) | `ground/api.py` |
| 5 | O painel do bordo mostra "parada" | `bordo/index.html:1140` lê o **processo** do vivo (`TRANSMITINDO[p.estado]`), não o recado do terra | o painel do bordo (P1) |

## Decisões técnicas (com a confiança da fonte)

- 🟢 **O Radar NÃO é caso à parte** — decidido pelo **medido**: o agente abre o `345f` e, logo depois, não
  consegue medir o fluxo (item 2). Não haverá tratamento por dispositivo nesta rodada.
- 🟢 **A queda é por problema interno → o bordo se reconecta sozinho, o mais rápido possível** (D1 do dono):
  o `ligados.json` **deixa de ser a palavra final**; o `mediamtx` passa a ser a fonte de verdade do "no ar".
- 🟢 **A gravação (HD) tem prioridade** sobre um envio ao vivo extra — herdado da 063, continua valendo.

## Fases

### Fase 1 — O bordo VOLTA a conseguir medir o vivo (a base de tudo) — P0

- **P0** — O `_no_ar_medido` (`ground/agente_de_ordens.py:329`) para de tratar um **`TimeoutError` como "não
  está no ar"**: timeout/erro de rede ≠ fluxo ausente; a medição ganha **retry** e um timeout maior, e um
  resultado incerto **não** derruba a câmera (nem alimenta o vigia de terra).
- **P0** — O `_chamar_local` (a API local `127.0.0.1:8085`) ganha **retry com espera** para o caso
  `nao alcancei a API local (TimeoutError)` — hoje uma oscilação da API local vira "não consegui ligar".
- **P0** — A prova: o `agente-de-ordens.log` do bordo deixa de registrar `nao consegui medir o fluxo` na
  sequência de uma queda, e a câmera não cai por causa de um timeout.

### Fase 2 — O vivo se reconecta sozinho (a queda interna) — P0

- **P0** — A **reconciliação**: se o `ligados.json` diz que a câmera está aberta mas a path `cam-…` **não
  existe** no `mediamtx`, o bordo **reabre** o vivo (o `_ligado()` deixa de ser a palavra final) — é a opção
  **a** do D1 ("reconectar o mais rápido possível").
- **P0** — O **reparo na origem**: o vivo morre lendo o relé do gravador (o
  `[vf#0:0] More than 1000 frames duplicated`); a causa (o relé some / o dispositivo fica ocupado) precisa do
  mesmo tratamento que já existe para a câmera em uso, e o bordo **religa** o vivo depois.
- **P0** — A prova: derrubar o `ffmpeg` do vivo à mão no bordo e ver a path `cam-…` **voltar** no `mediamtx`
  sem nenhum comando do terra.

### Fase 3 — O terra não encerra o ao vivo por "sem resposta" — P0

- **P0** — O **vigia** (`ground/api.py:3176-3226`, bloco `sem_resp`) para de fechar a sessão como `sem_sinal`
  quando o bordo, na verdade, **está no ar** — um canal que o bordo novo deixou de usar não pode encerrar a
  tela do cliente (critério de aceite 2 do `requirements`).
- **P0** — A prova: uma sessão de ao vivo em que o bordo está publicando **não** é encerrada pelo vigia; e a
  que cai de verdade continua sendo encerrada com o motivo (sem regressão da 062).

### Fase 4 — O dono enxerga a verdade (P1) e o Radar (P1/P2)

- **P1** — O painel do bordo (`bordo/index.html:1140`) e a tela do admin passam a mostrar o **estado medido**
  (o `mediamtx`), não só o processo — a coluna "Transmitindo" deixa de dizer "parada" com o vivo no ar.
- **P1** — Investigar por que o **desejo do Radar** oscila (`LIGAR`/`PARAR` repetidos de 16:52 a 17:11 no
  `agente-de-ordens.log`) — quem está ligando/desligando o radar em sequência.
- **P2** — Se o Radar voltar a cair sozinho com os itens acima corrigidos, abrir item próprio com a medição.

### Fase 5 — O fecho

- **P0** — As suítes **062** e **063** verdes **sem regressão** + um teste novo da 064 (o vivo se reabre
  sozinho).
- **P0** — O `audit` → a release (bump + nota + instalação no bordo) e a **ida-e-volta** (a emenda do dono).
- **P1** — O teste do dono: Cam1 e Radar de óleo **de pé**, quedas internas se recuperando sozinhas.

## Princípios Aplicados

- Nenhum conflito com os princípios do repo. Vale o de sempre: **nada é "consertado" com um ritual** — ou a
  causa é corrigida com prova, ou não é entrega.

## Regressão aberta (não é desta rodada)

- `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` já falhava no HEAD (registrado na 062).
