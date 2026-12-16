<!-- GENERATED, DO NOT EDIT: regenerado por /reversa-debugger-graph em 2026-12-16T12:45:00-03:00 a partir de 6 bugs -->

# Matriz de relacoes - `bordo-transmissao-ao-vivo`

| origem | tipo | destino | state | evidencia |
|---|---|---|---|---|
| BUG-20261215-EXPA | caused-by | BUG-20261215-S6IU | rejected | - |
| BUG-20261215-S6IU | related-to | BUG-20261215-EXPA | proposed | - |
| BUG-20261216-PCAP | related-to | BUG-20261215-EXPA | proposed | - |
| BUG-20261216-REEN | related-to | BUG-20261216-SENS | proposed | reciproca (declarada nas duas pontas) |
| BUG-20261216-REEN | related-to | BUG-20261216-IDLO | proposed | reciproca (declarada nas duas pontas) |
| BUG-20261216-REEN | related-to | BUG-20261216-PCAP | proposed | - |
| BUG-20261216-SENS | related-to | BUG-20261216-PCAP | proposed | - |
| BUG-20261216-SENS | related-to | BUG-20261216-REEN | proposed | reciproca (declarada nas duas pontas) |
| BUG-20261216-SENS | related-to | BUG-20261215-EXPA | proposed | - |
| BUG-20261216-IDLO | related-to | BUG-20261216-REEN | proposed | reciproca (declarada nas duas pontas) |
| BUG-20261216-IDLO | related-to | BUG-20261216-SENS | proposed | - |

Cluster: os 6 bugs convergem no caminho da **captura do bordo** (abrir a camera, publicar o vivo e perceber o que a imagem mostra). Os tres ultimos nascem do relatorio do Muse de 16/12/2026.
Ordem sugerida: **IDLO** -> **REEN** -> **SENS** (o PCAP, ja corrigido na 0.72.0, e o vizinho direto do SENS).
