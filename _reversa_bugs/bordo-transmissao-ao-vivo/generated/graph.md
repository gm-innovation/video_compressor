<!-- GENERATED, DO NOT EDIT: regenerado por /reversa-debugger-graph em 2026-12-16T12:45:00-03:00 a partir de 6 bugs -->

# Grafo - `bordo-transmissao-ao-vivo`

```mermaid
graph LR
  A["1 EXPA<br/>O envio ao vivo (cam-...) não publica "]
  B["2 S6IU<br/>O thread _bombear do envio morre em sq"]
  C["3 PCAP<br/>A placa de captura que dorme (quadro p"]
  D["4 REEN<br/>O ligar_camera reusa a fonte do ultimo"]
  E["5 SENS<br/>Gravador e vivo preto ou congelado nao"]
  F["6 IDLO<br/>O agente repete camera nao encontrada "]
  A -. caused-by (rejected) .-> B
  B -. related-to (proposed) .-> A
  C -. related-to (proposed) .-> A
  D -. related-to (proposed) .-> E
  D -. related-to (proposed) .-> F
  D -. related-to (proposed) .-> C
  E -. related-to (proposed) .-> C
  E -. related-to (proposed) .-> D
  E -. related-to (proposed) .-> A
  F -. related-to (proposed) .-> D
  F -. related-to (proposed) .-> E
```

- **Cluster:** os 6 convergem na captura do bordo.
- **Impact score** (heuristica de triagem, so arestas `supported`/`confirmed`): todos marcam **0**, porque as arestas do registro nascem `proposed`. Nao substitui prioridade/severidade.
- **Ordem sugerida:** IDLO -> REEN -> SENS.
