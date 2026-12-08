# 035 — O envio que caiu com o reinício volta sozinho

Reversa forward · rodada 035 · aberta em 08/12/2026.

**Entrada (dono, verbatim):** *"a cam 1 não transmite mais no player de transmissão ao vivo, e na tela
de gravações o funcionamento da agulha na fita está instável, às vezes funciona, às vezes não"* (2 prints).

## Defeitos (D) e requisitos (RF)

| # | Defeito medido | Requisito | Prova | Escala |
|---|---|---|---|---|
| D1 | O bordo reinicia (update/app) e o `limpar_vivos_mortos()` (`ground/ingestao.py`) encontra o ffmpeg morto: ele **marca** o fluxo como parado e **não religa** | RF-01: o mesmo fluxo é **retomado** na subida, pela receita da própria linha (fonte/alvo/rótulo/câmera) | `test-o-envio-que-volta-sozinho.py` A/B | 🟢 CONFIRMED |
| D2 | Medido no lado terra (`ingestoes`, 16:26:45): os 4 fluxos da `bancada` `parado` com “o envio caiu quando o servico foi reiniciado” — inclusive a `USB Video (1)` (a “cam 1”), o único que **nunca mediu** bitrate/fps (`null`) | RF-02: o que estava `no_ar`/`iniciando` com processo morto volta sozinho | idem A + sonda na VPS | 🟢 CONFIRMED |
| D3 | A retomada **não pode** desfazer o “parar” do usuário | RF-03: `parar()` grava `parado` e a passada só olha `no_ar`/`iniciando` — o parado na mão **não** entra | idem C | 🟢 CONFIRMED |
| D4 | Linha sem receita de retomada não pode derrubar as outras | RF-04: tipo/`fonte` fora dos formatos do `ao_vivo` só avisa no log; o resto retoma | idem E | 🟢 CONFIRMED |
| D5 | **A agulha da fita** (“às vezes funciona, às vezes não”) | RF-05 (**P0, ainda não medido**): sonda no navegador real (padrão da 025) com 10+ cliques/arrastes antes de tocar no código | — | 🔴 **GAP** |

## O que NÃO é o caso (medido, para não repetir a suspeita)

- **Não é conflito de dispositivo com a gravação:** o `ao_vivo` já trata a câmera do gravador
  (`_rele_do_gravador`, 27/11/2026) e o vivo **lê o relê** em vez de abrir o `dshow`. A coluna `fonte`
  das ingestões é **rótulo de origem** (`dshow:<dispositivo>`), não prova de que o dispositivo foi aberto.
- **Não é o `AFN-USB`** (id 197): `parado` desde 26/11, sem erro — câmera fora, estado normal.

## Escopo

**P0** D1–D4 (código do bordo: `ground/ingestao.py` + o boot em `ground/api.py`). **P0** D5 é medição.
**P1** o pacote (0.63.0) — é código do bordo: só vale no PC de captura com o app novo.

## Fora de escopo

O nome dos blocos/gravador (032), o painel do bordo (033), o trecho por câmera (034) e a agulha antes
de medida (D5).
