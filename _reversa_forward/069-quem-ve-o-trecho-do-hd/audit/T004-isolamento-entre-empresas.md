# 069 · T004 — o isolamento do trecho, medido (duas empresas, dois clientes da mesma empresa, observador)

> Data: `2026-12-18` · Sonda: `audit/069-isolamento.py` (md5 `980700094d22852a5102be171c3e2111`)
> Saída bruta: `audit/T004-isolamento.log.txt` (md5 `25c66752c32dc0a43dea5efe42e98b8e`)
> Código medido: `ground/api.py` de HOJE, sem uma linha alterada. Dados de teste, banco descartável.

## Como foi medido

A sonda **sobe a API de verdade** (`ground/api.py`) em loopback, com banco temporário, e usa **sessões de
verdade** (mesma técnica dos e2e do repositório, `tests/e2e-dois-clientes-um-sai.py`). Cada linha é um **código
HTTP real** ou um **id de pedido presente na resposta real** — nada "por olho".

| Papel | Quem | Empresa | O que o Q1 manda ver |
|---|---|---|---|
| cliente | `cli-a1` (`a1@alfa.test`, dono de `p-a1`) | alfa | pedidos da **empresa dele** |
| cliente | `cli-a2` (`a2@alfa.test`, dono de `p-a2`) | alfa | pedidos da **empresa dele** |
| cliente | `cli-b` (`b1@beta.test`, dono de `p-b1`) | beta | pedidos da beta |
| observador | `obs` (`obs@demo.test`, dono de `p-obs`) | — | **só os próprios**, só radar de óleo/FLIR |
| admin | `adm` (`adm@lecsor.test`) | — | **tudo** |

Câmeras `cam-alfa`/`cam-beta` do tipo **`radar`** (o tipo que o observador enxerga — sem isso o observador não
tem conteúdo e o defeito dele não se mede). Todos os pedidos `estado='enviado'`, com arquivo em terra.

## Medição (saída real, verbatim)

```
usuario   rota                                                 medido                      o que o Q1 exige
cli-a2    GET /api/hd/catalogo (lista)                         200, ['p-a1','p-a2','p-obs'] pode conter p-a1 (mesma empresa)      OK
cli-a2    GET /api/hd/catalogo?camera_id=cam-alfa              200, ['p-a1','p-a2','p-obs'] pode conter p-a1 (mesma empresa)      OK
cli-b     GET /api/hd/catalogo (lista)                         200, ['p-b1']                NAO conter p-a1/p-a2 (outra empresa)  OK
obs       GET /api/hd/catalogo (lista)                         200, ['p-a1','p-a2','p-obs','p-b1'] SO' os proprios   <<< FALHA DO Q1
obs       GET /api/hd/catalogo (lista)                         200, ['p-a1','p-a2','p-obs','p-b1'] conter p-obs (o proprio)      OK
cli-a2    GET /api/hd/baixar?id=p-a1                           403                          403 (pedido de outro usuario)         OK
cli-a2    GET /api/hd/tocar?id=p-a1                            403                          403                                   OK
cli-a1    GET /api/hd/baixar?id=p-a1 (o dono)                  200, 4096 B                  200                                   OK
adm       GET /api/hd/baixar?id=p-a1                           200, 4096 B                  200 (admin ve tudo)                   OK
cli-b     GET /api/hd/baixar?id=p-a1 (outra empresa)           403                          403                                   OK
obs       GET /api/hd/baixar?id=p-a1 (de outro usuario)        403                          403                                   OK
obs       GET /api/hd/baixar?id=p-obs (o proprio)              200, 4096 B                  200                                   OK
obs       GET /api/hd/intervalo?chave=...&camera_id=cam-alfa   200                          403 (nao ha pedido dele)   <<< FALHA DO Q1
cli-b     GET /api/hd/intervalo?...&camera_id=cam-beta         200                          403   <<< FALHA DO Q1  (ver a falha 3)
cli-a2    GET /api/hd/intervalo?...&camera_id=cam-alfa         200                          mesma empresa x so' o dono -> DECIDIR  <<< CONFLITO
```

## As três falhas do Q1 (com `arquivo:linha`)

| # | Linha | Medido | O Q1 exige | Causa no código |
|---|---|---|---|---|
| 1 | `obs` · lista | `['p-a1','p-a2','p-obs','p-b1']` — inclusive pedido de **outra empresa** | só os próprios | `catalogo_do_observador` (`ground/api.py:1239-1254`) filtra **só o tipo da câmera** (`1250-1253`), **nunca** por `usuario_email` — é o defeito que abriu a 069 |
| 2 | `obs` · `GET /api/hd/intervalo` | **200** (arquivo entregue) | 403 | a rota checa só `pode_ver_camera` (`ground/api.py:5531`) e depois serve o arquivo pela `chave` (`5535-5538`); **nenhuma** checagem de dono |
| 3 | `cli-b` · `GET /api/hd/intervalo?chave=…&camera_id=cam-beta` | **200** — recebe o arquivo **da câmera da alfa** | 403 | **a `chave` não é amarrada à câmera**: o `camera_id` da URL só passa por `pode_ver_camera`; o arquivo servido é `hd/intervalos/<chave>.mp4`, e a `chave` sozinha o identifica. Quem vê **qualquer** câmera busca **qualquer** intervalo |

A falha 3 é mais grave que a 2: derruba o isolamento **entre empresas** na rota do intervalo — o ponto onde ele
parecia firme. As demais rotas (lista do cliente, `baixar`, `tocar`) respeitam o limite de empresa.

## O conflito de regra (uma linha que precisa da palavra do dono)

`cli-a2` (mesma empresa, **não** dono do `p-a1`) recebe **200** no `GET /api/hd/intervalo` da câmera da empresa dele.

- O texto do **Q1** diz "cliente vê os pedidos da **empresa dele**" → 200 estaria certo;
- o **aceite** do dono pede "teste negativo de acesso direto ao trecho de **outro usuário**", e a regra inline que
  já vive em `baixar`/`tocar` (`5512-5515`, `5554-5557`) é **mais estrita**: só o dono do pedido (ou operador/admin,
  ou técnico) → 200 estaria errado.

A escolha muda a implementação da Fase 2 (uma função `pode_ver_trecho` com ramos diferentes para a **lista** e
para o **arquivo**), por isso está declarada como conflito, não como defeito assumido.

## O que já está certo hoje (o fix não pode estragar)

- **`baixar`/`tocar` de trecho de outro usuário: 403** nas três direções medidas (mesma empresa, outra empresa,
  observador) — a regra inline funciona nessas rotas; o dono baixa o dele (200) e o admin baixa qualquer (200).
- **Outra empresa na lista**: `cli-b` só vê `p-b1`.
- **Observador vê o próprio pedido**: a lista contém `p-obs` e o `baixar` do `p-obs` dá 200.

## Armadilhas medidas na sonda (para quem repetir)

- **`hd_dir()` não é `LECSOR_HD_DIR`**: é `gravacao_modulo.diretorio()/"hd"` = **`LECSOR_GRAVACOES_DIR/hd`**
  (medido: com `LECSOR_HD_DIR` apontando para `X`, `hd_dir()` continuou em `…/ground/gravacoes/hd`). Trechos em
  `<LECSOR_GRAVACOES_DIR>/hd/` e intervalos em `…/hd/intervalos/`.
- **`hd_pedidos` tem 12 colunas**: `id, embarcacao_id, camera_id, arquivo, usuario_email, estado, trecho, bytes,
  motivo, criado_em, pronto_em, batimento_em` (`PRAGMA table_info`).
- **`estado='enviado'`** fica fora dos dois vigias (`fechar_pedidos_do_hd_sem_resposta` só `estado='pedido'`;
  `fechar_pedidos_do_hd_sem_batimento` só `pedido`/`pedindo`) — é o estado para semear um pedido baixável.
- **O observador só aparece se a câmera for do tipo `radar`/`flir`** (`pode_o_observador_ver`, `ground/api.py:655-660`;
  o tipo é a coluna `cameras.tipo`, com queda pelo nome em linha antiga).
- **`_local()` é o IP de origem** (`127.0.0.1`): em loopback vários atalhos de "sem login" valem — por isso se mede
  **com sessão**, e a limitação fica registrada na evidência.
- **A UI não é o juiz**: as duas linhas da lista do cliente dão `200` **de propósito** (mesma empresa); o vazamento
  do observador é do **servidor**.

## O que esta evidência alimenta

- **T007** (prova vermelha em `tests/test-069-*.py`): as três falhas acima viram verde na Fase 2.
- **T005/T006**: extrair `pode_ver_trecho` das 3 cópias inline e aplicá-la em `catalogo_do_observador`
  (`1239-1254`) e no `GET /api/hd/intervalo` (`5531`) — **e amarrar a `chave` à câmera** (falha 3), que o plano
  não previa.
