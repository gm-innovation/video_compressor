# 064 — Roadmap (REVISADO — revisão do Muse, 15/12/2026)

**Feature:** `064-a-queda-do-ao-vivo` · **Dono:** Alexandre · **Data da revisão:** 15/12/2026
**Prioridade máxima do dono:** *voltar a funcionar normalmente, sem desconectar câmera fora das regras.*
**Números FECHADOS pelo dono (15/12/2026)** — ver a tabela abaixo; a implementação não os escolhe.
**Estado:** `implementado` (15/12/2026) — F1, F2 e F3 escritas e provadas nas suítes; `faltam T013/T014/T015` (bordo + dono).
**Estado (histórico da revisão):** `plan` (revisado). O código de T001/T002/T004/T007/T009 já está no `main` LOCAL, mas a revisão
**muda o requisito** — as caixas desses itens voltam a `[ ]` até a prova NOVA. **Nada de código** até o
`CONTINUAR` do dono.

## O que a medição provou (mantido da versão anterior)

| # | Item (o que o dono viu) | Prova (`arquivo:linha` / medição) | Onde muda |
|---|---|---|---|
| 1 | O vivo morre e **ninguém reabre** | `ground/ordens/ligados.json` (bordo) marca `cam-…` como **aberto**, mas o `mediamtx` (127.0.0.1:9997) só tem as paths `gravador-…` | `ground/agente_de_ordens.py` — a reconciliação |
| 2 | O bordo **não consegue medir o vivo** | `agente-de-ordens.log`: `aviso: nao consegui medir o fluxo … (TimeoutError: timed out)`; `urllib.urlopen(.../v3/paths/list, timeout=…)` em `ground/agente_de_ordens.py:344` | `ground/agente_de_ordens.py` |
| 3 | A própria **API local** do bordo estoura | `agente-de-ordens.log`: `flag: NAO consegui ligar a camera … (nao alcancei a API local (TimeoutError))` (17:27:52) | `ground/agente_de_ordens.py` (`_chamar_local`) |
| 4 | O **terra** encerra a sessão por "sem resposta" | `ground/api.py:3242-3250` (bloco `sem_resp` de `_vigiar_uma_vez`), `SEGUNDOS_SEM_RESPOSTA = 30` (`:678`), `SEGUNDOS_ENTREGA_LENTA = 90` (`:690`) | `ground/api.py` |
| 5 | O painel do bordo mostra "parada" | `ground/api.py:8230` (`p["transmitindo"] = _fluxo_no_ar_neste_lado(fluxo)`) | painel do bordo (P1) |

## Delta da revisão — os 6 pontos, ponto a ponto

| # | Ponto do dono (verbatim resumido) | O que o código faz HOJE (medido) | O que a revisão exige |
|---|---|---|---|
| 1 | "reconciliação com freio: ciclo de 2 s, sem backoff, teto nem circuit breaker" | o ciclo é 2 s (`ground/agente_de_ordens.py:1009` `time.sleep(2)`; `intervalo_da_flag()` padrão 2 s em `:792`). `aplicar_flag:377-379` reabre quando `(agora-desde) > 20` e a medição dá `False` — **sem espera progressiva, sem teto, sem cooldown** | espera progressiva **5 → 15 → 30 → 60 s**; **teto de 5 reaberturas por câmera em 10 min**; **cooldown** depois do teto; **log de cada reabertura com motivo**; reabrir **só** se o desejo continua `ligar` e a sessão continua válida pelas regras |
| 2 | "medição em três estados: no ar, ausente confirmado, incerto" | `_no_ar_medido` (`:319`) já devolve `True`/`False`/`None`, mas **um único `False` já reabre**; e o `aplicar_flag` mede **2× por câmera por ciclo** (`:378` e `:411`) — 2 tentativas × `timeout=10` + `sleep(1.5)` ≈ até **~43 s** por câmera num ciclo de 2 s | timeout/incerto **nunca** vira queda; **ausência só após 3 medições seguidas** (1 por ciclo); orçamento total dentro das 3 medições, **muito abaixo dos 90 s** do vigia (`SEGUNDOS_ENTREGA_LENTA`) |
| 3 | "T007 sem sessão zumbi … janela máxima de **180 s** e prova de publicação, não só heartbeat" | `_vigiar_uma_vez:3246` manda `continue` quando `_fluxo_no_ar_neste_lado` é `True` — **sem teto**: a sessão nunca encerra (sessão zumbi). `_fluxo_no_ar_neste_lado:3154-3156` já exige `ready` + `tracks`/`bytesReceived` (é **publicação**, não batimento) | manter a isenção **dentro de 180 s** (alinhado com `SEGUNDOS_SEM_BORDO = 180`, `api.py:685`); fora dela **encerra pela regra** e **registra o motivo**; e `_fluxo_no_ar_neste_lado:3157` não pode devolver `False` no `except` ("não medi" ≠ "não está no ar") |
| 4 | "causa raiz da queda do ffmpeg entra no plano … T005 vago" | `_motivo_da_falha` (`ground/ingestao.py:575`) + `_redigir_log` (`:620`) já existem e o `finally` do `_bombear` (`:686`) grava `erro`; mas o thread **morre antes** no `database is locked` (BUG-20261215-S6IU) e o registro **some** | cada queda deixa registro **diagnosticável**: **quem** morreu (fluxo), **quando** (carimbo) e **último erro** (cauda do log) — mesmo quando o thread do acompanhamento morre |
| 5 | "critério de aceite numérico" | não há critério numérico no artefato | sessão de teste com **Cam1, Cam2 e Radar**; **zero** encerramentos fora das regras legítimas; **tempo máximo de recuperação** após derrubar o `ffmpeg` à mão; **teto de reaberturas por câmera na janela**; **todo encerramento registra no log qual regra disparou** |
| 6 | "ordem: T007, só terra, primeiro. Dependência T001/T002 para T004 explícita" | a ordem era Fase 1 (bordo) → Fase 3 (terra) | **T007 (terra) vira a Fase 1**; **T001/T002 → T004** declarado no `actions.md` |

## Números FECHADOS (dono, 15/12/2026) — a implementação não escolhe

| parâmetro | valor |
|---|---|
| Ausência confirmada | **3 medições seguidas**, 1 por ciclo |
| Janela máxima de recuperação no vigia | **180 s** — alinhada com a regra do bordo mudo (`SEGUNDOS_SEM_BORDO = 180`, `ground/api.py:685`) |
| Freio entre reaberturas | espera de **5, 15, 30, 60 s** |
| Teto de reaberturas | **5 por câmera em 10 min**, depois **cooldown + log** |
| Recuperação após derrubar o `ffmpeg` | path de volta em **até 30 s** |
| Sessão de teste | **30 min** com Cam1, Cam2 e Radar; **zero** encerramentos fora das regras |

**Restrições medidas que o alvo de 30 s impõe** (senão o número não fecha):
- o `_no_ar_medido` de hoje custa até **~21,5 s por chamada** (`timeout=10` ×2 + `sleep(1,5)`, `ground/agente_de_ordens.py:342-350`) — **3 medições seguidas ≈ 64 s** e **não** cabem nos 30 s; o T001 tem de caber no orçamento;
- a **folga de 20 s** antes da 1ª medição (`aplicar_flag:377`) é consumida dentro dos mesmos 30 s;
- o ciclo é **2 s** (`:1009`), então "1 por ciclo" = 3 ciclos ≈ 6 s nominais.

## Fases (nova ordem, P0/P1/P2 dentro de cada uma)

### Fase 1 — Terra: o vigia não encerra com o bordo vivo, mas tem janela (T007) — SÓ TERRA — P0
- **P0** — `_vigiar_uma_vez` (`ground/api.py:3242-3250`): a isenção do `sem_resp` vale **dentro da janela
  máxima de recuperação de **180 s** (medida desde o 1º `sem_resp`); a prova de vida é a **publicação**
  (`_fluxo_no_ar_neste_lado`, `:3143`), **não** o batimento.
- **P0** — Fora da janela, a sessão **encerra pela regra** e o log/`motivo` diz **qual regra disparou**.
- **P0** — `_fluxo_no_ar_neste_lado:3157` passa a 3 estados (o `except` não devolve mais `False`).
- **P0** — A prova: sessão com o bordo publicando **não** encerra dentro da janela; publicando **além** dela,
  encerra com motivo; sem publicação, encerra pela regra (sem regressão da 062).

### Fase 2 — O bordo mede em 3 estados e a reconciliação ganha FREIO (T001, T002, T004) — P0
- **P0** — T001: `_no_ar_medido` (`:319`) com **ausência só após N medições seguidas** (N medido no teste
  de bancada) e **orçamento total** da medição (uma medição por câmera por ciclo; teto bem abaixo dos 90 s).
- **P0** — T002: `_chamar_local` (`:448`) mantém o retry; o orçamento entra no teto do T001.
- **P0** — T004: a reconciliação (`_reconciliar`, `:467`) ganha **freio**: espera **5 → 15 → 30 → 60 s**,
  **teto de 5 reaberturas/câmera em 10 min**, **cooldown** e **log de cada reabertura com motivo**; reabre **só** se o desejo continua `ligar`
  **e** a sessão continua válida pelas regras.
  **Depende de T001 e T002** (a medição é o gatilho; o `_chamar_local` é o braço).
- **P0** — A prova: derrubar o `ffmpeg` à mão → a path volta; e o freio **não** deixa reabrir em laço.

### Fase 3 — Cada queda do `ffmpeg` deixa registro diagnosticável (T005) — P0
- **P0** — T005 (deixa de ser vago): o `finally` do `_bombear` (`ground/ingestao.py:686`) grava **quem**
  (fluxo), **quando** (carimbo) e **último erro** (cauda do log, via `_motivo_da_falha:575`) — e o registro
  **sobrevive** à morte do thread do acompanhamento (é o BUG-20261215-S6IU).
- **P0** — A prova: matar o `ffmpeg` à mão e ler o registro (fluxo + hora + último erro) no banco/log.

### Fase 4 — O dono enxerga a verdade (T009) e o Radar — P1/P2
- **P1** — T009: painel do bordo / admin mostram o estado **medido** (`ground/api.py:8230`), não só o processo.
- **P1** — T010: a oscilação do Radar (medição de 15/12: `LIGAR` 08:23:24 → `PARAR` 08:24:59 = 95 s ≈ os 90 s
  do vigia) é **consequência** do vigia de terra; refazer depois da Fase 1 instalada.
- **P2** — T011: só abrir item próprio se o Radar voltar a cair com as fases acima no ar.

### Fase 5 — O fecho, com aceite NUMÉRICO — P0
- **P0** — T012: suítes **062/063 sem regressão** + a prova nova da 064.
- **P0** — T013 (aceite numérico do dono): **30 min** de sessão com **Cam1 + Cam2 + Radar**; (a) **zero**
  encerramentos fora das regras legítimas; (b) recuperação **≤ 30 s** após derrubar o `ffmpeg` à mão;
  (c) **≤ 5 reaberturas por câmera em 10 min**; (d) **todo encerramento registra no log qual regra disparou**.
- **P0** — T014: release + instalação no bordo (só depois do teste do dono).
- **P1** — T015: o teste do dono.

## Critério de pronto

As caixas só fecham com a **medição correspondente rodada**. O fecho é o **aceite numérico** da Fase 5 —
e o veredito é `funcionou 100%` / `com ressalvas` / `não funcionou`.

## Regressão aberta (não é desta rodada)

- `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` já falhava no HEAD (registrado na 062).
