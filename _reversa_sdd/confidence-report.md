# Relatorio de confianca final

| Artefato | 🟢 | 🟡 | 🔴 | Confianca |
|---|---|---|---|---|
| code-analysis.md | 30 | 3 | 0 | alta |
| data-dictionary.md | 25 (tabelas) | 0 | 0 | alta |
| domain.md | 12 | 0 | 2 | alta |
| state-machines.md | 6 | 0 | 0 | alta |
| permissions.md | 11 | 0 | 0 | alta |
| adrs/ (4) | 4 | 0 | 0 | alta |
| architecture.md + c4 + erd | 12 | 4 | 0 | media-alta |
| spec-impact-matrix.md | 0 | 1 | 0 | media |
| Units (12) | 55 | 12 | 4 | media-alta |
| code-spec-matrix.md | 20 | 6 | 0 | media-alta |

## Metodo
- Todas as afirmacoes 🟢 foram conferidas em arquivo/linha do legado (caminho citado em cada item). 🟢
- 🟡 = inferido (matriz de impacto, relatorio-cenario2, analytics). 🔴 = lacuna que depende de validacao humana.
- `doc_level = completo` (`config.toml [analysis]`). Revisao cruzada via Codex nao executada nesta sessao
  (sem ferramentas `codex:*` disponiveis). 🟡

## Cobertura
- 12 units geradas (3 arquivos canonicos cada = 36) + 3 globais.
- Arquivos do legado mapeados a alguma unit: ~85 %; `analytics/`, `desktop/` e `bench/` ficaram `n/a`. 🟡
