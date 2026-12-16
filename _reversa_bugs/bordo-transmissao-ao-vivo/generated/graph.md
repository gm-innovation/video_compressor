<!-- GENERATED, DO NOT EDIT: regenerado por /reversa-debugger-graph em 2026-12-16T09:01:37-03:00 a partir de 3 bugs -->

# Grafo — `bordo-transmissao-ao-vivo`

```mermaid
graph LR
  A["1 EXPA<br/>O envio ao vivo (cam-...) não publ"]
  B["2 S6IU<br/>O thread _bombear do envio morre e"]
  C["3 PCAP<br/>A placa de captura que dorme (quad"]
  A -. caused-by (rejected) .-> B
  B -. related-to (proposed) .-> A
  C -. related-to (proposed) .-> A
```

- **Arestas:** `caused-by` EXPA→S6IU **rejeitada** (o thread do vivo não morreu); as demais `proposed` (hipótese).
- **Cluster:** os 3 bugs convergem no caminho do vivo do bordo. Ordem sugerida: EXPA (corrigido, `cd5fb6a`) → **PCAP** → S6IU.
- **Impact score** (só arestas `supported`/`confirmed`): todos 0 (nenhuma aresta confirmada).
