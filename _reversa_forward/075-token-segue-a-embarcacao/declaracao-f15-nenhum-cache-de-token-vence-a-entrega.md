# Declaração — F15: nenhum cache de token vence a entrega

**Ordem do dono (30/12/2026 11:43):** *"precisa resolver agora essa questão de cache, de usar token antigo, e
cuidar pra que isso não aconteça mais"*. Frente: **075 / F15** (frente do token).

## A causa, declarada antes do código

Os **dois pareamentos** pararam pela **mesma raiz**: um **cache de token** continuava mandando.

- **Bancada (bordo 0.95.0 → central novo):** o app 0.95.0 apresenta o token que veio **dentro do pacote**; o
  central usa o token do **registro novo** (D15/RN-40). Sem retomada no app velho, cada envio levava **401** —
  **7 019 recusas** de 29/12 18:53:29 a 30/12 14:33:25 (1 a cada ~10 s), com a última `saude_do_bordo_recebida`
  em 29/12 18:53:17.
- **Notebook (bordo novo → terra do Servidor 2):** o processo do terra estava **de pé desde antes da troca** e
  guardava o token da embarcação **antiga** (`bancada`) contra a licença nova (`Bancada testes 2`, `…7UBN`).

## O conserto (075 F15)

| Regra | O que garante |
|---|---|
| **RN-64** | Token do **pacote/instalador** nunca vale: marcado `origem=pacote` e recusado mesmo com a embarcação certa; o boot **retoma pela chave** em vez de esperar 401. |
| **RN-65** | **401 descarta o token na hora** (ambiente **e** arquivo) e a **mesma entrega é repetida** com o retomado; no terra, o cache velho é descartado e retomado na mesma rodada — **o cache velho não veta nem atrasa** a entrega. |
| **RN-66** | A recusa repetida vira **alerta nomeado** (nome, causa, contagem, desde, última e **a ação que resolve**) nas telas do bordo e do terra. |
| **RN-67** | O **portão do build** recusa pacote com `LECSOR_TOKEN_INGESTAO`, `LECSOR_EMBARCACAO` ou `LECSOR_TOKEN_ORIGEM`. |
| **RN-68** | **Regressão permanente** na suíte: `tests/test-107-cache-de-token-nao-vence-a-entrega.py`. |

## A prova

`tests/test-107-cache-de-token-nao-vence-a-entrega.py` monta o **estado real** (diretório + terra + licença +
`ambiente.json`) e prova cinco casos: **(A)** o token do pacote não é aceito; **(B)** o 401 descarta (ambiente e
arquivo) e a entrega passa com o retomado; **(C)** a rotação no diretório — o velho é recusado com causa
nomeada, e o **cache velho do terra não veta** a entrega de quem tem o token vigente; **(D)** a recusa repetida
vira alerta nomeado com ação, sem valor de token; **(E)** o portão do build filtra e recusa.

**Vermelho** na árvore anterior (`cb2a30e`) e **verde** na árvore do conserto.

## Segurança

**Nenhum valor de token** aparece em tela, log, auditoria, prova ou nesta declaração — só nomes de embarcação,
contagem e causa.

## O que ainda não fecha

O **aceite na máquina do dono** (entrega aceita + sinal contínuo ≥ 5 min nos dois pareamentos, vivo na grade,
foto das duas telas com a versão no cabeçalho) depende de **deploy do central** (só com `aprovado`) e da
instalação do app novo no **Servidor 2** e na **bancada**.
