# User story — O admin manda e o bordo obedece

**Como** admin, **quero** publicar banda, teto e liga/desliga de cada camera, **para** controlar o que
sobe ao terra.

## Fluxo
1. Admin publica a config (`api.py:1154 publicar_config`, `config_bordo` em `db/schema-transmissao.sql:184`).
2. O bordo le `/api/config-desejada` e aplica SO a diferenca (`agente_de_ordens.py:311`).
3. O bordo confirma aplicadas/recusadas (`api.py:1510`, `config_aplicada_bordo`).

## Criterios (J8, `docs/smoke.md:29`)
- O bordo grava no formato do ffmpeg (`500k`), confirma no terra, a banda cai com o video de pe; cliente
  que tentar mandar leva 403. 🟢
