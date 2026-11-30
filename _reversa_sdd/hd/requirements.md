# Requisitos — HD do radar (gravacao continua no bordo)

> Unit (feature) `hd` — granularidade `feature` (`config.toml [specs]`). Idioma pt-br (RF-10).
> Legado: `ground/gravacao_continua.py:1,87,164,201,286,307,333,346,353`; `ground/api.py:847,852,863,912,927,947,956,991,1014,1251,1339,1367`; `db/schema-transmissao.sql:101-126`

## Objetivo
Gravar full-time as imagens do radar (HDMI) no HD do bordo, em blocos curtos, com retencao em anel; publicar o catalogo e enviar trechos pedidos.

## Requisitos funcionais
- RF1 — ffmpeg proprio (gravador) grava em blocos de 60 s com `-segment_atclocktime`; nome `bloco-AAAAMMDD-HHMMSS.mp4` (`gravacao_continua.py:1`). 🟢
- RF2 — Retencao = ANEL: ao encher o volume, apaga o bloco mais antigo e NAO para (`gravacao_continua.py:1`). 🟢
- RF3 — Nasce DESLIGADA; o admin liga publicando `gravacao_continua`; o bordo escreve o desejo em `ligada.txt` (`gravacao_continua.py:1`, `api.py:1339`). 🟢
- RF4 — Publicar o catalogo ao terra (resumo + lista de blocos) (`api.py:852`, `db/schema-transmissao.sql:104`). 🟢
- RF5 — Cliente PEDIR trecho; o BORDO le a fila e envia (`api.py:947,956`, `hd_pedidos`). 🟢
- RF6 — Fechar pedidos sem resposta (`api.py:1014`). 🟢

## Requisitos nao funcionais
- Disponibilidade: nao depende de internet/sessao/flag (`gravacao_continua.py:1`). 🟢
- Armazenamento: anel de disco, sem parada (`gravacao_continua.py:1`). 🟢

## Criterios de aceitacao (Dado/Quando/Entao)
- Dado o HD ligado, Quando o tempo passa sem ninguem pedir, Entao blocos sao gravados e o catalogo sobe. 🟢
- Dado o volume cheio, Quando o gravador precisa espaco, Entao apaga o mais antigo e segue. 🟢
- Dado o cliente pede um trecho, Quando o bordo le a fila, Entao o bloco sobe e o cliente baixa. 🟢

## MoSCoW
Must (radar de oleo e obrigatorio). 🟢
