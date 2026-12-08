# 034 — O trecho do HD vem da câmera certa (a tela abre a câmera escolhida)

Dono, 08/12/2026: *"outro erro! selecionei a outra câmera na tela app>Gravações e abre o radar de óleo,
não a imagem da outra câmera"*.

## O defeito (medido — código + banco do lado terra)

Os NOMES dos blocos são iguais entre as câmeras (o nome é o relógio) e o bordo procura o bloco pedido
numa pasta só:

| câmera (catálogo de terra) | blocos (08/12) | tamanhos |
|---|---|---|
| `cam-…345f…` (**radar**) | `bloco-20261208-153900.mp4`, `…-154000.mp4`, `…-154100.mp4` | 11.203.013 · 11.261.263 · 6.553.628 B |
| `cam-…534d…` (`USB Video (1)`) | **os MESMOS nomes** | 3.771.680 · 3.769.215 · 2.097.180 B |

Os pedidos na fila (`hd_pedidos`) estão **certos**: `camera_id = cam-…534d…` (a `USB Video (1)`) e os
nomes `bloco-20261208-1532xx.mp4`, todos `enviado`.

A causa é uma linha — `ground/agente_de_ordens.py:494`:

```python
caminho = g.diretorio() / Path(arquivo).name      # a pasta PLANA (a do radar), sem a câmera do pedido
```

`pasta_dos_blocos(nome)` (`ground/gravacao_continua.py:882`) põe a câmera "radar" na pasta **plana** e as
**outras** em `diretorio()/blocos/<slug>` — a docstring da própria função diz: *"duas cameras no MESMO
diretorio escreveriam o mesmo nome e uma sobrescreveria a outra"*. Como o nome do bloco pedido existe
também na pasta plana (o radar grava no mesmo relógio), `caminho.exists()` dá `True` e o bordo envia o
**bloco do radar** (11,2 MB) no pedido da `USB Video (1)`. O cliente recebe a câmera errada.

O `pedido` que chega ao bordo **já tem** o `camera_id` (`hd_pedidos`), e o `atender_pedidos` não o usa.

## A correção (P0)

1. `ground/agente_de_ordens.py::atender_pedidos`: resolver o bloco **pela câmera do pedido** —
   `pasta_dos_blocos(camera_id)` (a mesma função que ESCREVE o bloco), não a pasta plana; o mesmo para o
   `bloco_fechado` e o `pedaco_do_acervo` (o acervo também é por câmera). Sem `camera_id` (pedido
   antigo), mantém a pasta plana como hoje.
2. `ground/gravacao_continua.py`: garantir as variantes por câmera de `bloco_fechado`/`pedaco_do_acervo`
   (por nome de câmera), sem mudar a pasta da câmera "radar".
3. **Prova (vermelho antes):** um teste que enfileira um pedido da 2ª câmera com um nome que EXISTE
   também na pasta do radar e exige que os bytes enviados sejam os da 2ª câmera (hoje envia os do radar).
4. `tools/regressao-0130.py` ganha a prova.

## P1 — o pacote

5. Bump **0.61.0 → 0.62.0**, `desktop/construir-instaladores.sh` + os dois de terra, publicar com
   `bash tools/publicar-releases.sh`. **É código do bordo**: só o app novo no PC de captura manda o
   bloco da câmera certa.

## Fora de escopo

- Os nomes dos blocos (mudá-los quebraria o acervo e a linha do tempo do cliente).
- O painel do bordo (033) e o gravador (032) — já corrigidos.
