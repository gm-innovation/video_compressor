# 055 — o monitoramento (frota) — actions

| # | ação | arquivo | estado |
|---|------|---------|--------|
| A1 | mapa `CAUSA_DE_SAUDE` (sinal → sistema/equipamento/internet) | `ground/api.py` | 🟢 |
| A2 | `_sinal(...)` passa a devolver `"causa"` | `ground/api.py` | 🟢 |
| A3 | o alerta da frota carrega `"causa"` (e o `o_que_fazer`) | `ground/api.py` | 🟢 |
| A4 | `auto_correcoes(dias)` mede a telemetria (`medicoes`): `caiu`/`corrigidas`/`hoje`/`pct`/`por_dia` | `ground/api.py` | 🟢 |
| A5 | `/api/frota-resumo` devolve `"auto_correcoes"` | `ground/api.py` | 🟢 |
| A6 | menu reordenado: `frota` antes de `empresas`, `class="item on"` na frota | `admin/index.html` | 🟢 |
| A7 | `id="lateral"`, `#btn-recolher` e `#btn-tela-cheia` no cabeçalho | `admin/index.html` | 🟢 |
| A8 | `A.tela: 'frota'` (tela inicial) | `admin/admin.js` | 🟢 |
| A9 | `atualizar()`/`atualizarDoRelogio()` desviam para `atualizarFrota()` | `admin/admin.js` | 🟢 |
| A10 | `telaFrota` reescrita: esqueleto montado UMA vez + `aplicarFrota` incremental (`_bloco`) | `admin/admin.js` | 🟢 |
| A11 | faixa de causas, cartão de auto-correções, títulos com contagem | `admin/admin.js` | 🟢 |
| A12 | auto-refresh de 5 s; recolher (localStorage) e tela cheia (botão + `Escape`) | `admin/admin.js` | 🟢 |
| A13 | CSS: `.dash-causas`/`.dash-causa`, `.num-card`, topo estável, `body.tela-cheia` | `fronts/dashboard.css` | 🟢 |
| A14 | prova HTTP (28 checagens) | `tests/test-monitoramento-da-frota-055.py` | 🟢 |
| A15 | prova visual (navegador real: ordem, causa, auto-correção, colapsar, tela cheia, sem remontagem) | `scratch/prova-visual-055.py` | 🟢 |

## Prova vermelha (o defeito preso antes da correção)

Com `git stash` das mudanças de código, a prova HTTP falha em **23 checagens** contra o HEAD `a72a095`
(`alertas` sem `causa`; sem `auto_correcoes`; a frota DEPOIS de empresas; sem `btn-recolher`/`btn-tela-cheia`;
`A.tela` não é `'frota'`; sem `atualizarFrota`; sem `.dash-causas`/`body.tela-cheia`). Com o código da 055:
**28/28 verdes**.

## Regressão

- `tests/test-dashboard-frota.py` → 100% verde.
- `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` → 1 falha (`camera comum 403`), **idêntica
  no HEAD** (confere no `git stash`) — dívida pré-existente, não é da 055.
