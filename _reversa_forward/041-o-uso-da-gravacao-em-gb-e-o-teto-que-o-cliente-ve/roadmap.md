# 041 — roadmap (o uso da gravação em GB e o teto que o cliente vê)

## Fase 1 — o uso da gravação em GB no admin (P0)
- **T1.1** `ground/api.py` (`_saude_resumida`): expor `hd_radar_bytes` (o `bytes` da pasta da gravação) e
  `hd_radar_blocos` — o insumo vem do próprio retrato do bordo, nada de medir disco no lado terra.
- **T1.2** `admin/admin.js`: substituir o selo `'HD do radar N% usado'` (o disco INTEIRO) por
  `textoDaGravacao(s)` — "gravação 12,5 GB de 50 GB (25%)" — e `tomDaGravacao(s)` (o tom por faixa da cota).

## Fase 2 — o teto do admin como fonte única do tempo (P0)
- **T2.1** `ground/api.py`: `teto_da_embarcacao(embarcacao_id)` — lê o `teto_s` PUBLICADO (o mesmo que o
  bordo aplica); `tempo_do_cliente` como módulo (o cadastro antigo vira último recurso); e
  `duracao_da_transmissao(embarcacao_id, usuario_id, pedido)` — a ordem: **admin → pedido/cadastro do
  cliente → teto do produto**.
- **T2.2** `POST /api/transmissao/iniciar`: usar `duracao_da_transmissao` (o defeito estava em
  `api.py:6212`, que lia o cadastro do cliente e ignorava o `teto_s`).
- **T2.3** `GET /api/transmissao`: o `tempo_maximo_s` da tela do cliente sai da MESMA função — é o
  cronômetro que abre em 15:00.

## Fase 3 — a prova e o fechamento (P1)
- **T3.1** prova vermelho→verde em `tests/test-o-uso-da-gravacao-e-o-teto-do-cliente.py` (A–F: a fonte
  única, o admin vencendo o cliente, o pedido valendo sem teto, o `bytes` na saúde, o GB na tela pelo
  `node`, e a sessão HTTP nascendo em 900 s).
- **T3.2** deploy na VPS (`ground/` inteiro + `admin/`), pois é a VPS que serve a tela do admin e do cliente.
- **T3.3** audit + sync + nota no vault.
