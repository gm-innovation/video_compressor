<!-- GENERATED, DO NOT EDIT: regenerado por /reversa-debugger-graph em 2026-12-16T09:01:37-03:00 a partir de 3 bugs -->

# Matriz de relações — `bordo-transmissao-ao-vivo`

| origem | tipo | destino | state | evidência |
|---|---|---|---|---|
| BUG-20261215-EXPA | caused-by | BUG-20261215-S6IU | rejected | — |
| BUG-20261215-S6IU | related-to | BUG-20261215-EXPA | proposed | — |
| BUG-20261216-PCAP | related-to | BUG-20261215-EXPA | proposed | — |

Cluster: os bugs convergem no caminho do **vivo do bordo** (`ground/ingestao.py`, `ground/agente_de_ordens.py`, `ground/enviar_para_vps.py`). Nota: a aresta `caused-by` do EXPA para o S6IU foi **refutada** (`rejected`) — o thread do vivo não morreu; o defeito era de alvo. As demais são `proposed` (hipótese).
