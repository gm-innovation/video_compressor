# 056 — os três níveis do monitoramento — ações

- **A1** `ground/api.py` — `auto_correcoes(dias, embarcacao_id="", empresa_id="")`: recorte por `ingestoes`
  (queda de envio no terra) com `escopo: "envio"`; sem recorte, a telemetria `medicoes` (055).
- **A2** `ground/api.py` — `resumo_da_frota(usuario, empresa="", embarcacao="")`: grupos com id, filtro do
  nível, `empresas_resumo`, `nivel`, `escopo`, `cameras[]`, `causas` por embarcação.
- **A3** `ground/api.py` — rota `/api/frota-resumo` lê `?empresa=` / `?embarcacao=`.
- **A4** `admin/admin.js` — `A.frotaEscopo`, `urlFrota()`, `irParaFrota()`, `linkTrilha()`.
- **A5** `admin/admin.js` — `telaFrota` monta a **trilha** e o esqueleto por nível (níveis 1/2/3).
- **A6** `admin/admin.js` — `aplicarFrota` por nível: título da trilha, KPIs do bordo (nível 3), a lista de
  baixo (Empresas / Embarcações) e a grade de câmeras; guardas `if (F.refs.X)` nos blocos opcionais.
- **A7** `admin/admin.js` — `dashItemDaEmpresa`, `dashItemDaCamera`; `dashItemDaEmbarcacao` ganha `aoAbrir`.
- **A8** `admin/admin.js` — o item do menu "Monitoramento (frota)" zera `A.frotaEscopo`.
- **A9** `fronts/dashboard.css` — `.trilha`, `.trilha a.volta`, `.dash-detalhe.dash-um`, `.dash-item.clique`,
  `.dash-item .abrir`, `.linha-emb`, `.grade-cam`.
- **A10** `tests/test-monitoramento-por-nivel-056.py` — a prova por HTTP (28 checagens).
- **A11** `scratch/prova-visual-056.py` — a prova visual (3 níveis) no navegador real.
- **A12** Reversa 056 + deploy na VPS + runbook no vault.

## A prova (vermelho → verde)

- **VERMELHO no HEAD `6081eb1`** (`git stash` de `ground/api.py admin/admin.js fronts/dashboard.css`):
  **23 falhas** nomeadas (`nivel` None, o recorte não acontece, o `escopo` vazio, as câmeras vazias, a
  auto-correção por envio ausente, a tela sem `urlFrota`/`irParaFrota`/trilha, o CSS sem `grade-cam`).
- **VERDE com a mudança**: 28/28 na prova HTTP; `tests/test-monitoramento-da-frota-055.py` segue verde
  (regressão); a prova visual fecha os 3 níveis e a trilha.
