# Requisitos — Repasse ao lado terra

> Unit (feature) `repasse` — granularidade `feature` (`config.toml [specs]`). Idioma pt-br (RF-10).
> Legado: `ground/repasse.py` (principal: `repasse.py:1,79,97,158,177,187,207,237,282,317,369,388`); chamado pelo `runOnReady` do mediamtx; cadastro em `ground/api.py:1547,4327`

## Objetivo
Repassar para o terra o fluxo JA COMPRIMIDO publicado nesta maquina, sem reencodar, e anunciar cadastro/qualidade/envio.

## Requisitos funcionais
- RF1 — Repassar o fluxo local ao destino SRT com `-c copy`, mantendo os bytes (`repasse.py:1,177`). 🟢
- RF2 — Sem destino (`LECSOR_DESTINO_SRT`/argumento) nao repassar (`repasse.py:1`). 🟢
- RF3 — Voltar sozinho: retentar a cada 2 s enquanto o fluxo existir, com trava de PID por fluxo (`repasse.py:1,158`, `SEGUNDOS_ENTRE_TENTATIVAS=2`). 🟢
- RF4 — Anunciar/publicar o cadastro e a qualidade ao terra (`repasse.py:207,237,282,317`). 🟢
- RF5 — Nao subir para si mesmo quando a maquina E o lado terra (`repasse.py:79 sou_o_lado_terra`). 🟢

## Requisitos nao funcionais
- Performance: `-c copy` (sem re-encode) — `repasse.py:1`. 🟢
- Disponibilidade: retentativa a cada 2 s (`repasse.py:1`). 🟢

## Criterios de aceitacao (Dado/Quando/Entao)
- Dado um fluxo no mediamtx e destino configurado, Quando o `runOnReady` dispara, Entao o fluxo comprimido chega ao terra sem reencode. 🟢
- Dado ausencia de destino, Quando o repasse roda, Entao ele sai sem subir (evita subir para si). 🟢
- Dada queda do link, Quando o fluxo ainda existe, Entao o repasse volta em ~2 s. 🟢

## MoSCoW
Must (caminho critico: sem repasse o cliente nao ve o video). 🟢
