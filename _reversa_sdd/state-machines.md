# Máquinas de estado

## Transmissão — `db/schema-transmissao.sql:28`
```mermaid
stateDiagram-v2
  [*] --> pedida
  pedida --> no_ar: bordo liga e confirma
  no_ar --> encerrada: cliente/operador para
  no_ar --> expirada: segundos_max estoura (se nao gravando)
  no_ar --> sem_sinal: fluxo cai
  pedida --> erro
  no_ar --> erro
```
Valores: `pedida | no_ar | encerrada | expirada | sem_sinal | erro` (`schema-transmissao.sql:28`). 🟢

## Ordem do bordo — `db/schema-transmissao.sql:50`
```mermaid
stateDiagram-v2
  [*] --> pedido
  pedido --> entregue: bordo le
  entregue --> atendida: acao executada
  entregue --> erro
```
Valores: `pedido | entregue | atendida | erro` (`schema-transmissao.sql:50`). 🟢

## Câmera (estado real contado pelo bordo) — `db/schema-transmissao.sql:91`
```mermaid
stateDiagram-v2
  [*] --> parado
  parado --> no_ar: ordem iniciar
  no_ar --> parado: ordem parar / teto / sem sessao
  no_ar --> sem_entrada: dispositivo ausente
  no_ar --> erro
```
Valores: `no_ar | parado | erro | sem_entrada` (`schema-transmissao.sql:91`). 🟢

## Licença — `ground/licenca.py:211-223`
```mermaid
stateDiagram-v2
  [*] --> ativa
  ativa --> vencida: validade_tipo=ate e passou a data
  ativa --> revogada: admin revoga
  revogada --> ativa: reativacao
```
Estados: `ativa | vencida | revogada` (`licenca.py:211`). 🟢

## Ingestão de teste — `db/schema-ingestao.sql:16`
`iniciando → no_ar → parado | erro`. 🟢

## Pedido de HD — `db/schema-transmissao.sql:119`
`pedido → enviado | erro`. 🟢
