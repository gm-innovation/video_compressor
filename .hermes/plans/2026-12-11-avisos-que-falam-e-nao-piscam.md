# Plano — avisos que falam (e não piscam) — 2026-12-11 (rota 057)

**Status:** aprovado

## Pedido (dono, verbatim, 11/12/2026)

> "por que está crítico?" (print da grade de câmeras do nível 3, 4 câmeras, todas "Crítico")
> "aqui também... qual o alerta?" (print do cartão de causa "EQUIPAMENTO — COMPUTADOR DE CAPTURA A BORDO · 1 alerta")

Luz verde: **`prossiga`**.

## Evidência (medida ANTES de escrever as fases — "fato | como foi verificado")

| Fato | Como foi verificado |
|---|---|
| A grade do nível 3 pinta **Crítico** toda câmera não-ao-vivo: `dashItemDaCamera` faz `c.no_ar ? 'ok' : 'problema'`. | `admin/admin.js:3004-3007` |
| `no_ar` = prontidão do mediamtx (`ready` **e** `tracks`), não o estado do bordo. | `ground/api.py:2072` |
| O `cameras[]` do resumo **não leva** o `estado` do bordo — só `no_ar/ativo/tipo`. A tela não distingue "parada" de "erro". | `ground/api.py:2519-2522` |
| O bordo **reporta**: última telemetria de `bancada` hoje **12:41:39**, `estado_bordo.estado='parado'`, `motivo='parada (ninguem assistindo)'`; o mediamtx do terra só tem o caminho `vps-sintetica` (não é câmera nenhuma do bordo). | `ssh VPS` + `python3` no `db/pipeline.db` e `curl :9997/v3/paths/list` |
| O cartão de causa mostra só o rótulo fixo + a contagem; **não diz qual sinal** disparou. | `admin/admin.js:3114-3122` e `3218-3226` |
| O alerta "1" de equipamento era o **CPU** do `DESKTOP-78DSH57` ≥ 75% (limiar de atenção): retratos 12:29→12:41 oscilam 61→88%, e todo retrato ≥75 vira "atencao". | `LIMIARES_DE_SAUDE` `ground/api.py:2552`; retratos lidos no `db/pipeline.db` |
| O alerta **pisca**: o retrato 12:39:25 tem CPU 79,2 (atenção) e o 12:41:39 tem 71,2 (ok) — a cada ~1 min o cartão liga e desliga. | idem |

## Plano (fases com prioridade dentro de cada fase)

### Fase 1 — P0 — a grade de câmeras usa o ESTADO do bordo (encerra o "tudo Crítico")
- **Servidor** (`ground/api.py`, `resumo_da_frota`, ~2519): o `cameras[]` passa a levar `estado` e `motivo`
  (do `estado_bordo`, que a árvore já carrega em `estado`).
- **Tela** (`admin/admin.js`, `dashItemDaCamera` ~3002): regra nova —
  `no_ar` ⇒ **ok** ("no ar"); `!ativo` ⇒ **neutro** ("desativada"); `estado='erro'/'sem_entrada'` ⇒
  **problema**; `estado='parado'` ⇒ **neutro** ("parada — ninguém assistindo"); vazio/`sem retorno` ⇒
  **atenção** ("sem retorno do bordo"). `item.className` usa o mesmo tom.
- **Aceite:** no banco de prova, `bancada` sai de 4× "Crítico" para 3× neutro (parada/desativada) e 0 crítico;
  uma câmera com `estado='erro'` sai "Crítico".

### Fase 2 — P0 — o cartão de causa diz QUAL alerta
- **Tela** (`admin/admin.js`, `aplicarFrota` ~3224): em vez de só `"1 alerta"`, escrever
  `"1 alerta · CPU 79%"` — nome curto do sinal (`SINAL_NOME`) + valor com unidade.
- **Aceite:** o cartão de "equipamento" escreve `cpu_pct` como "CPU 79%" (não mais só "1 alerta").

### Fase 3 — P0 — o alerta não pisca (segura por uma janela)
- **Servidor** (`ground/api.py`, `_saude_resumida` ~2149): os sinais do painel passam a fundir os retratos
  dos **últimos 5 min** (`JANELA_ALERTA_S`), por sinal (pior estado manda) — o alerta que apareceu fica de
  pé a janela inteira, em vez de cair no retrato seguinte.
- **Aceite:** um sinal que esteve ≥ limiar no retrato anterior e caiu no atual continua "atenção" até a
  janela vencer; o KPI numérico (`cpu_pct`) continua sendo o do retrato mais novo.

### Fase 4 — P0 — a prova
- `tests/test-avisos-que-falam-057.py` (HTTP, vermelho→verde): `cameras[].estado` existe; a tela tem
  `SINAL_NOME` e o `dashItemDaCamera` com a regra nova; o cartão de causa monta `" · "` + nome do sinal; a
  janela funde (dois retratos no banco de prova, um em alerta, o mais novo ok ⇒ ainda alerta).
- Regressão: `tests/test-monitoramento-por-nivel-056.py` e `tests/test-monitoramento-da-frota-055.py` seguem
  verdes; `node --check admin/admin.js` e `py_compile ground/api.py` OK; prova visual `prova-visual-057.py`.

## Arquivos que mudam
- `ground/api.py` (`resumo_da_frota`, `_saude_resumida`, `JANELA_ALERTA_S`).
- `admin/admin.js` (`dashItemDaCamera`, `aplicarFrota`, `SINAL_NOME`).
- `fronts/dashboard.css` (só se faltar tom; `.dash-item.neutro` já cai no cinza padrão).
- `tests/test-avisos-que-falam-057.py` (novo), `scratch/prova-visual-057.py` (novo).
- Reversa `_reversa_forward/057-avisos-que-falam/…`; vault `20-runbooks/2026-12-11-avisos-que-falam-057.md`.

## Riscos e limites (declarados)
- **Sem bump/release** (VERSION segue 0.66.0) até o teste do dono.
- A **janela de 5 min** é decisão declarada: se o dono preferir "zero pisca" a mais tempo, muda-se a
  constante. Ela segura o alerta, não o inventa.
- O nível 3 continua **sem player ao vivo** por câmera (melhoria nomeada da 050).

## Decisões do dono (recomendação marcada)
1. **Janela do alerta:** 5 min (`JANELA_ALERTA_S = 300`) — **recomendo**; menos pisca sem esconder nada.
