# Ações: O intervalo contínuo (baixar o período em UM arquivo)

> Feature: `003-intervalo-continuo` · Rodada: **0.36.0**
> Base: `roadmap.md` · `[//]` = pode rodar em paralelo (arquivos diferentes, sem dependência)

| ID | Ação | Arquivo alvo | Depende de | Estado |
|----|------|--------------|------------|--------|
| A-01 | `INTERVALO_MAX_MINUTOS = 120` e `_hora_do_bloco()` (lê o `inicio` ISO com fuso, sem estourar em dado velho) | `ground/api.py` | — | FEITA |
| A-02 | `_intervalo_chave()` — a chave estável (`camera_id\|de\|minutos`) do cache da junção | `ground/api.py` | — | FEITA |
| A-03 | `_blocos_do_intervalo()` — os blocos do CATÁLOGO em `[de, de+minutos)`, ordenados | `ground/api.py` | A-01 | FEITA |
| A-04 | `_juntar_intervalo()` — `ffmpeg -f concat -c copy` num MP4 só, com cache por chave e erro dito | `ground/api.py` | A-02 | FEITA |
| A-05 | `intervalo_do_hd()` — pede cada bloco pelo canal `hd_pedidos`, conta os prontos e só junta com o período completo | `ground/api.py` | A-03, A-04 | FEITA |
| A-06 | [//] A rota `POST /api/hd/intervalo` (pede/acompanha) e `GET /api/hd/intervalo?chave=` (entrega o arquivo) | `ground/api.py` | A-05 | FEITA |
| A-07 | [//] O nó `#ldd-intervalo` na linha do tempo | `app/index.html` | — | FEITA |
| A-08 | A faixa: seletor 5/10/15/30/60 min + botão + estado; começa no primeiro bloco gravado da hora | `app/app.js` | A-06, A-07 | FEITA |
| A-09 | `pedirIntervalo()` e `atualizarIntervalo()`; o ciclo de 15 s acompanha o intervalo em voo | `app/app.js` | A-08 | FEITA |
| A-10 | [//] O estilo da faixa (`.ldd-intervalo` e `.ldd-int-*`) | `fronts/vms.css` | — | FEITA |
| A-11 | Prova do terra: a fronteira do intervalo, a junção num MP4 que ABRE (ffprobe), o que falta e o teto | `tests/test-intervalo-continuo.py` | A-05 | FEITA — 15/15 |
| A-12 | Prova de TELA: a faixa aparece na hora com bloco, o pedido chega ao bordo e a tela conta os minutos | `tests/e2e-pagina-unica-de-gravacoes.py` (§9) | A-08, A-09 | FEITA — 5/5 novas |
| A-13 | Entrar na regressão (bloco `RODADA 0.36.0`) | `tools/regressao-0130.py` | A-11, A-12 | FEITA — 67/67 |
| A-14 | Bump 0.36.0, instalador, commit/push, deploy na VPS, release e vault | `VERSION`, `desktop/package.json`, `tools/publicar-releases.py` | A-13 | PENDENTE (aguarda o portão) |

## Fora do escopo desta rodada (declarado)

| ID | Ação | Por quê |
|----|------|---------|
| B-01 | Gravar o vídeo contínuo num **arquivo único no bordo** | o bloco de 60 s continua sendo a unidade de gravação; o "contínuo" desta rodada é a **leitura** |
| B-02 | Miniaturas na fita | herdado da Fase 4 P2 (`001`/`002`) |
| B-03 | Lista de blocos de um dia ANTIGO sob demanda | herdado da `002` (B-01) |
| B-04 | Recuperar os 3.998 blocos apagados em 30/11/2026 | os arquivos não existem mais |
