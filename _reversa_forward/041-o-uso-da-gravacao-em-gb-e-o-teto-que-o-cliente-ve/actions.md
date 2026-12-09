# 041 — actions (o uso da gravação em GB e o teto que o cliente vê)

Rodada **sem bump de versão** (a regra do dono: nada de versão nova antes do teste dele). A correção
entra na VPS e no `main`; o release continua o **v0.66.0**.

| # | Ação | Onde | Estado |
|---|---|---|---|
| T1.1 | `_saude_resumida` passa o `hd_radar_bytes` (o `bytes` da pasta) e o `hd_radar_blocos` | `ground/api.py` | [X] |
| T1.2 | o selo do painel de saúde vira `textoDaGravacao`/`tomDaGravacao` ("gravação 12,5 GB de 50 GB (25%)") | `admin/admin.js` | [X] |
| T2.1 | `teto_da_embarcacao`, `tempo_do_cliente` (módulo) e `duracao_da_transmissao` — a ordem: admin → cliente → produto | `ground/api.py` | [X] |
| T2.2 | `POST /api/transmissao/iniciar` usa `duracao_da_transmissao` (o defeito em `api.py:6212`) | `ground/api.py` | [X] |
| T2.3 | `GET /api/transmissao` (o `tempo_maximo_s` da tela) sai da MESMA função | `ground/api.py` | [X] |
| T3.1 | prova vermelho→verde em `tests/test-o-uso-da-gravacao-e-o-teto-do-cliente.py` (A–F) | teste | [X] |
| T3.1b | `tests/e2e-saude-e-desempenho-na-area.py`: a asserção da tela deixa de cobrar "HD do radar" e passa a cobrar o GB da gravação (com o `bytes`/`cota_gb` no retrato semeado) | teste | [X] |
| T3.2 | deploy na VPS (`ground/` inteiro + `admin/`) | VPS | [X] |
| T3.3 | audit + sync + nota no vault | reversa/vault | [X] |

## O que mudou de comportamento (medido)

- **Antes:** o painel dizia `HD do radar 66,2% usado` — o **volume `C:\` inteiro** — e a gravação
  (12,5 GB de 50 GB) não aparecia em lugar nenhum. **Depois:** `gravação 12,5 GB de 50 GB (25%)`.
- **Antes:** a sessão de transmissão nascia com `segundos_max = 1800` (o cadastro órfão do cliente) e o
  cronômetro do cliente abria em **29:59**. **Depois:** `segundos_max = 900` (o `teto_s` que o ADMIN
  publicou para a embarcação) e o cronômetro abre em **14:59** — o mesmo número que o bordo aplica.

## Notas de implementação

- A régua do GB é a mesma da cota (`cota_bytes()` = `cota_gb × 1024³`, em `gravacao_continua`), por isso a
  fração bate com o que o bordo usa para apagar o mais velho.
- `configs_do_cliente.tempo_maximo_s` **não** é apagada: virou o último recurso de `duracao_da_transmissao`
  (sem teto publicado). Nada se perde e a coluna pode sair depois, sozinha.
- A chave antiga `cortado_pelo_teto_do_produto` continua na resposta (nada a lê); `cortado_pelo_teto` é a
  nova e diz a verdade para os dois tetos.

## Pendências herdadas (não são desta rodada)

- **038, 039 e 041** — falta o teste do DONO na tela.
- 1 vermelho pré-existente (fora do meu caminho, medido igual com e sem esta correção):
  `tests/test-transmissao-a-pedido.py` (o operador inicia a transmissão e o teste antigo esperava recusa).
