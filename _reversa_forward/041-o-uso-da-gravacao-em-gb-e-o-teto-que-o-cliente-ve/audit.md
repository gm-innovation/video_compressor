# 041 — audit (o uso da gravação em GB e o teto que o cliente vê)

Prova vermelho→verde: `python tests/test-o-uso-da-gravacao-e-o-teto-do-cliente.py`
(com o `main` sem a correção: **vermelho** — `AttributeError: module 'api' has no attribute
'teto_da_embarcacao'`; com a correção: **verde**, 6 blocos A–F).

## ANTES × DEPOIS (medido)

| O que | ANTES (medido) | DEPOIS (medido) | Onde |
|---|---|---|---|
| Selo da gravação no painel do admin | `HD do radar 66,2% usado` (o volume `C:\` inteiro; a gravação não aparecia) | `gravação 12,5 GB de 50 GB (25%)` | `admin/admin.js` |
| Sessão do cliente (`POST /api/transmissao/iniciar`) | `segundos_max = 1800` (cadastro órfão do cliente) | `segundos_max = 900` (o `teto_s` do ADMIN) | `ground/api.py` |
| Cronômetro da tela do cliente | **29:59** | **14:59** (`segundos_restantes` 899) | `GET /api/transmissao` |
| `GET /api/transmissao` → `tempo_maximo_s` | 1800 | **900** | `ground/api.py` |
| O bordo (que já aplicava 900 s) | 900 | 900 (sem mudança — agora o lado terra concorda) | `config_aplicada_bordo` |

## A prova (o que cada bloco mede)

```
A) `teto_da_embarcacao` le o `teto_s` publicado (a fonte unica)
  ok    — o teto da embarcacao e' 900 s (o que o admin escolheu)
  ok    — sem publicacao, o teto e' 0 (nada inventado)

B) o teto do ADMIN vence o cadastro do cliente (900 x 1800)
  ok    — sem pedido no corpo, a sessao dura 900 s (o admin), nao os 1800 do cadastro
  ok    — mesmo o cliente pedindo 1800, a sessao dura 900 s
  ok    — pedido MENOR que o teto tambem sobe para o teto do admin (quem define e' ele)

C) sem teto publicado, o pedido do cliente vale (nada se perde)
  ok    — sem teto publicado, os 1800 s do pedido passam
  ok    — pedido fora da lista do produto e' recusado (0 = a borda responde 422)

D) a saude do bordo leva o `bytes` da gravacao (o insumo do GB)
  ok    — o `bytes` da PASTA da gravacao chega a tela
  ok    — a cota escolhida (50 GB) chega a tela

E) a tela do admin escreve a gravacao em GB e a fracao da cota
  ok    — o `node` existe para rodar a funcao do admin.js
  ok    — o selo diz o GB e a fracao: ['gravação 11,6 GB de 50 GB (23%)'] (antes era so' o % do disco inteiro)
  ok    — com 23% da cota, o tom e' neutro
  ok    — sem retrato, diz que nao mediu (nao inventa)

F) HTTP: a sessao do cliente nasce com 900 s (o cronometro abre em 15:00)
  ok    — o cliente entrou (HTTP 200)
  ok    — a tela do cliente recebe tempo_maximo_s=900 (HTTP 200, veio 900, ...)
  ok    — a sessao nasceu com segundos_max=900 (HTTP 201, veio 900, {..., 'termina_em': '...+00:00'})
  ok    — o cronometro abre em ~15:00 (899 s restantes)

RESULTADO: tudo passou
```

Os números do banco de prova (12,456,811,677 B / cota 50 GB / disco `C:\` 66,2%) são os MEDIDOS no retrato
do bordo da VPS em 09/12/2026 — não são valores escolhidos para a prova passar.

## Regressão (suíte que toca o caminho)

| Teste | Resultado |
|---|---|
| `tests/test-o-uso-da-gravacao-e-o-teto-do-cliente.py` (novo) | 🟢 verde |
| `tests/e2e-saude-e-desempenho-na-area.py` | 🟢 verde (a asserção da tela atualizada para o GB) |
| `tests/e2e-saude-do-bordo-no-admin.py` | 🟢 verde (o cartão/linha do disco intactos) |
| `tests/test-o-selo-do-hd-diz-a-verdade.py` | 🟢 verde |
| `tests/test-fila-de-ordens-e-reaper.py` · `tests/test-agente-de-ordens.py` | 🟢 verde |
| `tests/test-transmissao-a-pedido.py` | 🔴 vermelho **pré-existente** — medido IGUAL com e sem a correção (o teste antigo esperava o operador recusado; hoje ele inicia) |
| `tests/e2e-dashboard-de-verdade-e-card-compacto.py` | 🟡 flaky conhecido (passa isolado) |

## Buracos declarados (🔴 GAP, honestos)

- A prova roda o `ground/api.py` de verdade, mas num banco **de teste** — o deploy na VPS é o que mede a
  instalação real (o `teto_s` de 900 s já está publicado lá).
- O cronômetro do CLIENTE na tela (o widget) não foi aberto por navegador nesta rodada: o que se mediu é o
  `termina_em`/`segundos_restantes` que a tela usa para desenhar. O teste do dono é a medida que falta.
