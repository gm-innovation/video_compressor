# 058 — actions (o que mudou, arquivo por arquivo)

| # | arquivo | mudança |
|---|---|---|
| A1 | `ground/ingestao.py` | `ligar_camera` (ramo `dshow`) passa `camera_id=cam["id"]` ao `ao_vivo`. |
| A2 | `ground/ingestao.py` | nova `_camera_do_gravador(camera_id)`: a câmera é de algum gravador desta máquina (usa `dono_da_camera` e, como reforço, `nome_da_camera_do_cadastro` ∈ `cameras_de_gravacao()`). |
| A3 | `ground/ingestao.py` | `ao_vivo`: ramo `elif tipo == "camera" and _camera_do_gravador(camera_id)` que devolve recusa (`do_gravador: True`) — colocado **antes** do ramo que chama `liberar_camera()`. |
| A4 | `ground/api.py` | `/api/cameras`: `motivo` passa a sair de `estado_bordo` (do bordo). |
| A5 | `ground/api.py` | `_NOME_DO_ESTADO_DO_BORDO` (o que a tela diz quando o bordo conta um estado sem motivo). |
| A6 | `ground/api.py` | `elif ult["erro"] and "de captura" not in ult["erro"]` — o recado local sobre ESTA máquina não vai ao cliente. |
| A7 | `ground/gravacao_continua.py` | `resumo(nome)`: `fluxo_do_relay(nome)`/`url_do_relay(nome)`/`gravador_de_pe(nome)`. |
| A8 | `tests/test-radar-do-gravador-le-o-rele.py` | a prova (16 checks; 10 vermelhos no HEAD). |
| A9 | `.hermes/plans/2026-12-11-radar-nao-sobe-ao-vivo.md` | o plano (iterado com o dono; "prossiga" em 11/12/2026). |
| A10 | `ground/agente_de_ordens.py` | nova `_no_ar_medido(fluxo_id)`: lê o `/v3/paths/list` do mediamtx **DESTA máquina** (True/False — `None` sem medida). |
| A11 | `ground/agente_de_ordens.py` | `aplicar_flag`: com a flag ligada e o fluxo **ausente**, conta `erro` com motivo escrito (antes contava `no_ar` pela memória `LIGADOS`); com o fluxo publicado segue `no_ar`; sem medida, o motivo declara a dúvida. |
| A12 | `tests/test-o-bordo-conta-o-no-ar-medido.py` | a prova da Fase 4b (12 checks; vermelho no HEAD `bd1a8a6`). |

## Ordem dos ramos em `ao_vivo` (importa — é a regra dura)

1. `if tipo == "camera" and _rele_do_gravador(camera_id):` → imprime e segue (a fonte é o relé).
2. `elif tipo == "camera" and _camera_do_gravador(camera_id):` → **recusa** (nunca solta o dispositivo).
3. `elif tipo == "camera":` → `_camera_em_uso` + `liberar_camera` (só para câmera que NÃO é do gravador).

## Evidência

- Verde: `python tests/test-radar-do-gravador-le-o-rele.py` → **16/16**, `rc=0`.
- Vermelho: `git stash push -- ground/ingestao.py ground/api.py ground/gravacao_continua.py` → **10 FALHA**
  no HEAD `f27d84b`.
- `python -m py_compile ground/ingestao.py ground/api.py ground/gravacao_continua.py` → OK.
