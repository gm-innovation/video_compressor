# 047 — actions (o que mudou)

| # | Arquivo | Mudança |
|---|---|---|
| 1 | `admin/admin.js` (`login`) | + `A.timerSaude = setInterval(atualizarPainelDeSaude, 60000)` (ao lado do timer de 15 s) |
| 2 | `admin/admin.js` (`painelDeSaude`, `:3091`) | o nó ganha `data-emb = emb.id` (o marcador do refresco cirúrgico) |
| 3 | `admin/admin.js` (`painelDeSaude`) | a linha do retrato ganha a **idade** (`último retrato … (há 12 min)`) |
| 4 | `admin/admin.js` (`painelDeSaude`) | + botão "ver o JSON do bordo" (`linhaDoJsonDoBordo`) |
| 5 | `admin/admin.js` | + `idadeDoRetrato(em)` |
| 6 | `admin/admin.js` | + `linhaDoJsonDoBordo(emb)` |
| 7 | `admin/admin.js` | + `abrirJsonDoBordo(emb)` — `<dialog class="json-bordo">` com `atual.retrato` cru + "copiar"; `close` → `remove()` |
| 8 | `admin/admin.js` | + `atualizarPainelDeSaude()` — lê `/api/empresas` e troca **só** os `.saude-emb[data-emb]` |
| 9 | `fronts/admin.css` | estilos `dialog.json-bordo` / `pre.json-do-bordo` / botão do JSON |
| 10 | `tests/e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo.py` | **novo** — a prova (A/B/C/D) |

**Sem mudança** em `ground/api.py` (a rota `GET /api/saude-do-bordo` já entrega `atual.retrato`), **sem**
mudança no bordo e **sem** bump/release.
