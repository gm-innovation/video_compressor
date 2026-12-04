# 023 — a camera que "dorme" (o quadro preto)

**Pedido do dono (04/12/2026, VERBATIM):** *"quando as cameras ficam muito tempo sem transmitir e eu as
ligo na tela de transmissao, as telas ficam pretas, eu desligo e ligo novamente a energia das cameras e as
imagens retornam. haveria alguma forma de corrigirmos isso com software?"* → seguir do **"aprovado"**.

## R-A — o que eu preciso
Corrigir, em **software**, a câmera que depois de um longo ócio passa a entregar um **quadro preto** (tela
preta até alguém **desligar e ligar a energia da câmera**).

## R-B — o que o código faz hoje
O vigia do bordo (`ground/enviar_para_vps.py`) reabre a câmera quando **(a)** o processo morre ou **(b)** os
**BYTES** param de subir (`SEM_BYTES_S = 30`). O lado terra decide "no ar" pelas `tracks` do mediamtx.

## R-C — o que medi (sonda 032)
O quadro **PRETO continua subindo bytes**: **52.264 B/5 s** (~83 kbps) contínuos, contra **697.480 B/5 s** do
quadro normal. Logo o vigia de bytes é **cego** ao preto. O `blackdetect` acha o trecho (4,97 s) — mesmo com
o `-loglevel warning` de hoje, via `metadata=print:file=`.

## R-D — o que mudei
- **`ground/ingestao.py`** — `_comando(..., sidecar_preto=...)`: para `camera`/`rede`, acrescenta
  `-vf "blackdetect=d=2:pic_th=0.98,metadata=print:file=<RELATIVO ao RAIZ>"` (o `:` de `C:\` quebraria o
  filtro — medido); `ao_vivo` passa o sidecar (`<log>.quadro-preto`); novo **`quadro_preto(caminho, segundos)`**.
- **`ground/enviar_para_vps.py`** — `SEM_PRETO_S = 2`; **`_quadro_preto_da_linha(ident)`** (o caminho sai da
  coluna `log`, sem schema novo); o laço **derruba e reabre a câmera** quando o quadro está preto.

## R-E — como provo
`tests/e2e-a-camera-que-dorme-e-o-quadro-preto.py` — (A) o comando da câmera leva o `blackdetect` com caminho
**relativo**; (B) quadro **normal** não é preto; (C) quadro **preto** é detectado (mecânica ponta a ponta).
Sem o fix: o código não existe (a prova não roda). Regressão: **98 → 99**.
