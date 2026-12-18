# D6 — o cache do vizinho: as três travas, MEDIDAS (18/12/2026)

Prova: `tests/test-069-o-cache-do-vizinho.py` — **22 checagens**, no banco **e** no disco (arquivos de
verdade). Verde: `audit/D6-cache-verde.log.txt` · Vermelho: `audit/D6-cache-vermelho.log.txt`.

## O que foi implementado

| Peça | Onde (nomes reais) |
|---|---|
| A coluna e a migração | `ground/api.py`: `ALTER TABLE hd_pedidos ADD COLUMN origem TEXT DEFAULT 'pedido'` (bloco de migração, junto do `batimento_em`), `_origem_do_pedido(p)` |
| O cache pedido pela tela | `POST /api/hd/pedir` aceita `origem='cache'` → `pedir_trecho_do_hd(..., origem=)`; auditoria própria `trecho_do_hd_cache` ("o sistema pediu sozinho" ≠ "o cliente pediu") |
| Nunca na lista, nem do dono | filtro no SQL dos dois ramos do catálogo **e** dentro do `pedido_na_lista_do_usuario` (a regra única da lista, que vale em toda rota) |
| A guarda de 7 dias não pega cache | `expurgar_trechos_vencidos`: `COALESCE(origem,'pedido')<>'cache'` |
| Expiração: arquivo **e** linha | `fechar_pedidos_do_hd_sem_batimento` (60 s): cache → `DELETE` da linha + arquivo; pedido de verdade → só `cancelado` (a trilha é imutável) |
| Na subida | `expurgar_cache_do_hd_na_subida()` (o cache não sobrevive ao boot) |
| Guardar (a promoção deliberada) | `POST /api/hd/guardar` → `origem='guarda'` + `trecho_do_hd_guardado` com **quem promoveu**; é o único caminho para os 7 dias |
| A janela por sessão | `_soltar_do_cache(u, cam, manter=2)` → `LIMITE_DE_CACHE_POR_SESSAO = 3` (foco + 1 para cada lado) |
| O teto total | `limpar_cache_do_hd_no_teto()` → `TETO_DO_CACHE_EM_BYTES = 200 MB`, sai o mais antigo |
| A tela | `app/app.js`: `pedirSeFalta(..., 'cache')` nos **dois** vizinhos (`proximoBlocoDe` e `blocoAnteriorDe`), dentro do caminho da tela "Gravado do HD" — a transmissão ao vivo não passa por aqui |

## Verde — 22/22 (o que cada trava virou)

| Trava do dono | Checagens | Medido |
|---|---|---|
| 1. cache não vira guarda | A2–A5, B1–B4 | a linha nasce `origem='cache'`; **nem o dono nem o admin** veem o cache na lista (o pedido de verdade continua lá); `guardar` → `origem='guarda'`, auditoria com o e-mail, e o trecho **passa a aparecer** na lista |
| 2. expiração provada | A1, C1–C5, D0–D3 | com o batimento morto: **linha e arquivo do cache somem**, e o pedido de verdade na mesma situação **mantém a linha** (só `cancelado`); no **reinício** da API o cache inteiro sai (linhas e arquivos) e o pedido/guardado continuam |
| 3. teto além de 1 para cada lado | E1–E3 | 4 pedidos de cache na mesma sessão deixam **3** linhas (a janela); com 240 MB de cache em câmeras diferentes, a varredura do teto derrubou o mais antigo e o cache ficou **≤ 200 MB** |

## Vermelho (o `ground/api.py` de `main`) — a trava não existe

```
FALHA A1 o vizinho entra como cache (201) — status=201 {'ok': True, 'id': '566e8a6393894b37',
      'recado': 'pedido enviado ao PC de captura: o trecho chega em instantes'}
sqlite3.OperationalError: no such column: origem
```

Duas verdades no mesmo minuto: em `main` o vizinho entra como **pedido comum** (a tela pergunta
`origem='cache'` e o servidor ignora — foi assim que nasceram 2 dos 9 pedidos no mesmo segundo) e a **coluna
não existe**. O teste para na leitura porque o que ele mede não está lá: é a definição de vermelho.

## O que esta prova NÃO mede (honestidade, não promessa)

- **O ato de "guardar" na tela** (o botão e a aba dos três estados) é a **T010** — hoje existe só a rota do
  servidor, provada (B1–B4). O botão entra com a T010.
- **O cancelamento no clique** (trocar de trecho/câmera) é feito pela janela de 3 no servidor + o sem-batimento
  de 60 s; a prova por **navegador** (clique a clique) fica com a T010–T013, que é onde a tela é mexida.
- A prioridade de banda "não compete com o vivo" é **por construção**: o código da pré-busca vive só no
  caminho da tela "Gravado do HD"; a tela do ao vivo não chama `pedirSeFalta`. Não há teste que force os dois
  ao mesmo tempo.
