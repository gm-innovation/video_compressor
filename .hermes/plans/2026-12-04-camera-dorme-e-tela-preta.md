# Plano — "câmera que dorme" e a tela preta na transmissão (feature 023)

## O pedido (dono, 04/12/2026)

> "quando as câmeras ficam muito tempo sem transmitir e eu as ligo na tela de transmissão, as telas ficam
> pretas, eu desligo e ligo novamente a energia das câmeras e as imagens retornam. haveria alguma forma de
> corrigirmos isso com software?"

## O que já está verificado

- O repasse do ao vivo (`ground/repasse.py`, `_comando`) puxa a câmera com `-rtsp_transport tcp` e **não
  tem timeout de leitura** (nenhum `-timeout`/`-rw_timeout`): uma câmera que para de mandar quadros deixa a
  sessão **velha** e a tela preta, e o bordo **não percebe**.
- O `ground/mediamtx.yml` já tem `runOnAvailableRestart: yes` — dá para reiniciar o repasse de um fluxo.
- O bordo já tem um caminho de **"reabre"** para a queda de rede (`ground/ingestao.py`, ~l.617: "foi da rede
  (reabre) ou se foi a tela que desligou (não reabre)").

## Hipótese a MEDIR antes de codar

A câmera entra em "sono" (o encoder dela não reinicia sozinho depois de um longo ócio) e o bordo mantém a
sessão RTSP antiga — a tela preta. O "desliga e liga a energia" **reinicia o encoder da câmera**, e a
imagem volta. Em software, o equivalente é **o bordo reabrir a câmera sozinho** quando não chega quadro.

## Fases (a ordem do Reversa)

- **F1 (P0) — medir.** Reproduzir na bancada: abrir a câmera, cortar os quadros (deixar a câmera "dormir"),
  e medir se o bordo atual (a) mostra preto para sempre ou (b) reabre sozinho. Sonda em `scratch/`.
  **Sem essa medida, não há "provável" — há "não medido".**
- **F2 (P0) — o watchdog de "sem quadro".** No bordo: se nenhum quadro novo chega em **N s** (proposto 5 s),
  mata a sessão e **reabre a câmera** (o "desliga e liga" em software). Preso a SPEC↔CODE↔TEST.
- **F3 (P1) — o timeout de leitura.** `-rw_timeout`/`-timeout` no pull do RTSP (`repasse.py` e a abertura da
  câmera no `ingestao.py`), para o ffmpeg não ficar preso numa sessão morta.
- **F4 (P1) — o keepalive (se a F1 mostrar que a câmera dorme com a sessão aberta).** Um OPTIONS/DESCRIBE
  periódico (ou um "cutucão" no RTSP) para a câmera não adormecer.
- **F5 (P0) — prova e publicação.** Prova e2e (vermelha antes, verde depois); regressão; **o bordo só é
  atualizado na ida presencial** (o app de captura está congelado) — o lado terra segue pelo fluxo normal.

## Por que não é "decidir agora"

O defeito é **intermitente e no bordo** (que está congelado). Sem a F1 medida, qualquer correção seria
chute. Este plano fecha a F1 primeiro.
