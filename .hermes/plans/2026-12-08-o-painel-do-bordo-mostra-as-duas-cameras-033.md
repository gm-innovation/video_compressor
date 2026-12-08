# 033 — O painel do app de captura mostra TODAS as câmeras que gravam

Dono, 08/12/2026: *"estou vendo no dashboard do app de captura, ele mostra apenas o radar de óleo
gerando blocos no hd e apenas 1 processo ativo"* → depois: *"então corrija isso"*.

## O defeito (medido, não suposto)

| onde | o que mostrou |
|---|---|
| **catálogo do bordo** (`hd_catalogo`, 18:14:22, app **0.60.0** desde 18:11) | `cam-…345f…` (radar) **5 blocos / 31.938.501 B**; `cam-…534d…` (`USB Video (1)`) **4 blocos / 11.027.633 B** — `ligada: True`, `gravando: True` nas duas |
| **painel do app de captura** | *"Processos ativos: 1 de 1"* e a linha *"Gravação full-time"* com **um** gravador (o do radar) |

Ou seja: **a segunda câmera ESTÁ gravando** (os blocos dela existem e crescem desde a instalação do
0.60.0) — quem mente é a **tela do bordo**, que foi escrita para **um** gravador só.

## A causa (código, conferido)

- `ground/api.py:7330 _processos_do_bordo()` monta a lista `processos` com **um único**
  `gravacao_continua.resumo()` (`:7355-7371`) — uma entrada de gravação, sempre.
- `ground/api.py:7385 _gravacao_do_bordo()` (a chave `gravacao` do payload, `:7523`) lê o **mesmo**
  `resumo()` — um gravador.
- `bordo/index.html:507` escreve *"Processos ativos: N de M"* a partir de `d.processos`; `:515` a linha
  *"Gravação full-time"* a partir de `d.gravacao`.

O `gravacao_continua.resumo(nome)` **já aceita a câmera** (`ground/gravacao_continua.py:1203`) e
`cameras_de_gravacao()` (`:914`) devolve a lista — o dado existe; o painel é que não pergunta.

## A correção (P0 — uma rodada)

1. `ground/api.py`: `_processos_do_bordo()` percorre `cameras_de_gravacao()` e usa `resumo(nome)` por
   câmera (uma entrada por câmera, com o `gravando` medido e o `hd.blocos` do HD dela); `_gravacoes_do_bordo()`
   (nova) devolve a lista; o payload ganha `gravacoes` e o `gravacao` continua (a primeira câmera) para
   não quebrar tela antiga.
2. `bordo/index.html`: a linha *"Gravação full-time"* passa a mostrar **uma por câmera** (rótulo + blocos
   + o último bloco); a lista de processos já sai de graça.
3. **Prova (vermelho antes):** `tests/e2e-o-painel-do-bordo-mostra-as-duas-cameras.py` — com duas câmeras
   marcadas e os dois desejos ligados, o `/api/estado` do bordo tem que trazer **duas** entradas em
   `processos` e as duas em `gravacoes`; hoje traz uma (falha).
4. `tools/regressao-0130.py` ganha a prova.

## P1 — o pacote (o bordo só fica certo com o app)

5. Bump **0.60.0 → 0.61.0**, `desktop/construir-instaladores.sh` (o instalável de bordo é Windows NSIS),
   publicar com `bash tools/publicar-releases.sh`. O painel do bordo vem **embutido no app** — sem
   reinstalar no PC de captura a tela continua mostrando um processo.

## Fora de escopo

- O gravador (a 032 já o fez gravar as duas — provado pelo catálogo).
- O painel do admin (a 032/Fase 3 já mostra o estado por câmera; o `gravacoes` novo fica disponível).
