<!-- GENERATED, DO NOT EDIT: regenerado por /reversa-debugger-graph em 2026-12-15T10:58:08-03:00 a partir de 2 bugs -->

# Grafo — `bordo-transmissao-ao-vivo`

```mermaid
graph LR
  A["1 EXPA<br/>o vivo nao publica"] -. caused-by (proposed) .-> B["2 S6IU<br/>_bombear morre no lock"]
  B -. related-to (proposed) .-> A
```

- **Arestas:** todas `proposed` (hipótese) — tracejadas.
- **Cluster:** os 2 bugs convergem em `ground/ingestao.py` (o envio ao vivo). Leitura: o `_bombear` morrendo no
  lock do SQLite é o suspeito de derrubar o acompanhamento do vivo — corrija o `BUG-20261215-S6IU` primeiro e reavalie o
  `BUG-20261215-EXPA`.
- **Impact score** (heurística de triagem; só arestas `supported`/`confirmed` contam): `BUG-20261215-EXPA` = 0 e
  `BUG-20261215-S6IU` = 0 (nenhuma aresta confirmada). Não substitui `priority`/`severity`.
