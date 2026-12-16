<!-- GENERATED, DO NOT EDIT: regenerado por /reversa-debugger-graph em 2026-12-16T09:09:59-03:00 a partir de 3 bugs -->

# Grafo — `bordo-transmissao-ao-vivo`

```mermaid
graph LR
  A["1 EXPA<br/>O envio ao vivo (cam-...) não pu"]
  B["2 S6IU<br/>O thread _bombear do envio morre"]
  C["3 PCAP<br/>A placa de captura que dorme (qu"]
  A -. caused-by (rejected) .-> B
  B -. related-to (proposed) .-> A
  C -. related-to (proposed) .-> A
```

- **Cluster:** os 3 convergem no vivo do bordo. Ordem: EXPA → **PCAP** → S6IU.
