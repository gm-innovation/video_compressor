# Actions: o envio que volta (e a câmera gravada transmite)

> Identificador: `035-o-envio-que-volta-sozinho`
> Data: `2026-12-08`
> Roadmap: `_reversa_forward/035-o-envio-que-volta-sozinho/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 11 |
| Paralelizáveis (`[//]`) | 4 |
| Maior cadeia de dependência | 5 |

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Extrair a tradução "câmera → fluxo do relé" numa função pura `_fluxo_do_relay_da(cam)` (id, `fluxo_id` e nome interno), reusada por `fluxo_do_relay` | - | - | `ground/gravacao_continua.py` | 🟢 | `[X]` |
| T002 | Escrever o dobrador do teste: banco com **duas** câmeras gravadas (`hd_cameras`) + `api` dobrado + `laco` de pé nas duas | - | `[//]` | `tests/test-o-do-gravador-e-por-camera.py` | 🟢 | `[X]` |

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T003 | **Prova VERMELHA**: `_rele_do_gravador(2ª câmera)` devolve `""` hoje → o vivo abre o `dshow` (o defeito medido); a prova tem de ficar vermelha ANTES do fix | T002 | - | `tests/test-o-do-gravador-e-por-camera.py` | 🟢 | `[X]` |
| T004 | Prova de compatibilidade: sem argumento, `fluxo_do_relay()`/`url_do_relay()`/`dono_da_camera()` respondem **igual a hoje** (a câmera de sempre) | T001, T002 | `[//]` | `tests/test-o-do-gravador-e-por-camera.py` | 🟢 | `[X]` |
| T005 | Prova de que o relé da 1ª câmera e o da 2ª são **caminhos diferentes** (`gravador-…` distintos) | T001, T002 | `[//]` | `tests/test-o-do-gravador-e-por-camera.py` | 🟢 | `[X]` |

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T006 | `fluxo_do_relay(cam="")`, `url_do_relay(cam="")` e `destino_do_relay(cam="")`: sem argumento = `camera_id()` (hoje); com argumento = a câmera pedida | T001 | - | `ground/gravacao_continua.py` | 🟢 | `[X]` |
| T007 | `dono_da_camera(alvo)` percorre `cameras_de_gravacao()` e responde verdadeiro para **qualquer** câmera gravada (id, `fluxo_id`, nome interno ou caminho do relé) | T006 | - | `ground/gravacao_continua.py` | 🟢 | `[X]` |
| T008 | `gravador_de_pe(cam="")` / `_laco_vivo(cam)`: o "de pé" passa a ser **por câmera** (o sufixo do estado de cada uma) | T006 | - | `ground/gravacao_continua.py` | 🟢 | `[X]` |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T009 | `ingestao._rele_do_gravador(camera_id)` devolve `gc.url_do_relay(camera_id)` — o relé **daquela** câmera | T007, T008 | - | `ground/ingestao.py` | 🟢 | `[X]` |
| T010 | Acrescentar `tests/test-o-do-gravador-e-por-camera.py` à lista da regressão | T003 | `[//]` | `tools/regressao-0130.py` | 🟢 | `[X]` |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T011 | O log do ramo do relé diz **qual** câmera e **qual** caminho (o operador precisa saber de quem é o relé) | T009 | - | `ground/ingestao.py` | 🟢 | `[X]` |
| T012 | Bump 0.63.0 → **0.64.0** (`tools/_tmp_035b_bump.py`) e o pacote do bordo | T009 | - | `tools/publicar-releases.py` · `desktop/package.json` · `VERSION` | 🟢 | `[X]` |

## Notas de execução

CODING (08/12/2026): T001-T012 concluídas.
- T001-T005: a prova `tests/test-o-do-gravador-e-por-camera.py` (blocos A-E) nasceu VERMELHA no código de ontem (rc=1) e passou verde (rc=0).
- T006-T008: `gravacao_continua.py` — relé por câmera (`fluxo_do_relay/url_do_relay/destino_do_relay(cam)`, `dono_da_camera` sobre `cameras_de_gravacao()`, `gravador_de_pe(nome)`).
- T009: `ingestao.py` — DOIS pontos (`_args_fonte_viva` e `_rele_do_gravador`) passam a câmera; o primeiro só apareceu porque a prova reprovou a primeira rodada verde.
- T010: prova na `tools/regressao-0130.py`. T011: o log do ramo do relé já nomeia a câmera e o caminho DELA.
- T012: bump 0.63.0 -> 0.64.0 (`tools/_tmp_035b_bump.py`).
- Compatibilidade: `test-rele-do-gravador-e-supervisor.py` (ffmpeg+mediamtx de verdade) TUDO OK.

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-08 | Versão inicial gerada por `/reversa-to-do` | reversa |
