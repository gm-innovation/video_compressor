# 034 — O trecho do HD vem da câmera do pedido

Reversa forward · rodada 034 · aberta em 08/12/2026.

**Entrada (dono, verbatim):** *"selecionei a outra câmera na tela app>Gravações e abre o radar de óleo,
não a imagem da outra câmera"* (com print da tela do app e do painel do bordo).

## Defeitos (D) e requisitos (RF)

| # | Defeito medido | Requisito | Prova | Escala |
|---|---|---|---|---|
| D1 | O bordo resolvia o bloco pedido em `g.diretorio()/Path(arquivo).name` — a **pasta plana** (a do radar) — sem olhar a câmera do pedido (`agente_de_ordens.py:494`), e o **nome do bloco é o relógio**: o mesmo nome existe nas duas pastas | RF-01: o bloco é resolvido pela **pasta da câmera do pedido** — `pasta_dos_blocos(camera)`, a MESMA função que escreve o bloco | `test-o-trecho-vem-da-camera-certa.py` A/B | 🟢 CONFIRMED |
| D2 | O pedido chega com o **id do cadastro** (`hd_pedidos.camera_id` = `cam-…534d…`) e quem grava conhece a câmera pelo **nome interno** (o radar é `radar` e mora na pasta plana) | RF-02: `nome_da_camera_do_cadastro(id)` traduz o id → nome interno (o id do radar volta a `radar`); o caminho do radar continua a pasta plana (**D-04**: o acervo instalado não muda) | idem C | 🟢 CONFIRMED |
| D3 | `bloco_fechado`/`pedaco_do_acervo` liam os blocos/o acervo da câmera de sempre, então o bloco da 2ª câmera nunca era encontrado neles (nem o acervo dela) | RF-03: as duas funções aceitam a câmera (`camera_=""` = a de sempre, sem quebrar chamador antigo) | idem B + `--` | 🟢 CONFIRMED |
| D4 | O pedido do cliente tem o **direito** de vir da 2ª câmera e o bordo tem de entregar os bytes **dela** | RF-04: os bytes enviados no `/api/hd/trecho` são os do bloco da câmera do pedido | idem B (777 B da 2ª × 2048 B do radar) | 🟢 CONFIRMED |

## Medição que abriu a rodada (lado terra, 08/12/2026)

| câmera (catálogo) | blocos de 08/12 | bytes |
|---|---|---|
| `cam-…345f…` (**radar**) | `bloco-20261208-153900.mp4`, `…-154000.mp4`, `…-154100.mp4` | 11.203.013 · 11.261.263 · 6.553.628 |
| `cam-…534d…` (`USB Video (1)`) | **os mesmos nomes** | 3.771.680 · 3.769.215 · 2.097.180 |

Os pedidos em `hd_pedidos` estavam certos (`camera_id = cam-…534d…`, `estado=enviado`) — o erro era do
bordo, que lia a pasta do radar.

## Prova

`tests/test-o-trecho-vem-da-camera-certa.py` (11 provas): **vermelho antes** (enviou 2048 B — o bloco do
radar, no pedido da 2ª câmera) e **verde depois** (777 B — o bloco da 2ª câmera). Fica na
`tools/regressao-0130.py`.

## Fora de escopo

- O nome dos blocos (mudá-lo quebraria o acervo e a linha do tempo do cliente).
- O painel do bordo (033) e o gravador (032) — já corrigidos.
