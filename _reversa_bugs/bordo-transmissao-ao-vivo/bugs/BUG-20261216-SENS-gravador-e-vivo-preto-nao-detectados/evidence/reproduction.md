# Reproducao - BUG-20261216-SENS

- **Commit base:** `dfd8f0c` (main, 0.72.0 publicada).
- **Ambiente:** PC de captura do bordo, app 0.72.0 (app reiniciado 11:28:03), Cam1 (Porta USB 1) e
  Radar (o caminho saudavel, para contraste).
- **Taxa medida (Muse), mesmo episodio:** Cam1 preta e depois congelada
  (`YAVG` 7,28 constante, `YDIF` proximo de zero; depois preto uniforme `YMAX` 8); Radar normal
  (`YAVG` 79 a 81, em movimento); o repasse declarando ~870 kbps no caminho preto.
- **Sinal que faltou:** o lateral `quadro-preto` da Cam1 com **0 bytes** mesmo com a tela preta.
- **Classificacao:** intermitente (2 de 3 caminhos do mesmo episodio).
- **`reproduced_in_lab: false`** - a medicao foi a do PC de captura, feita pelo Muse (relatorio de
  16/12/2026).

## Caminho causal (codigo)

1. `ground/gravacao_continua.py` (`comando_do_gravador`) - o gravador **nao** tem medicao de imagem.
2. `ground/ingestao.py:341` - `if sidecar_preto and not copiar:`: o `blackdetect` so entra no comando
   no caminho que **nao copia**. O vivo que le do gravador copia o fluxo: filtro nenhum roda.
3. `ground/ingestao.py:352` - o filtro (`blackdetect=d=2:pic_th=0.98,metadata=print:file=...`) e o
   unico produtor do lateral, e so existe no caminho que decodifica.
4. `ground/agente_de_ordens.py:319` (`_no_ar_medido`) e `:418` (`_quadro_preto_do_fluxo`) - o agente so
   olha publicacao (paths, faixas) do mediamtx e o lateral **do vivo**.

## Contraste medido (assistente, no bordo, 16/12/2026)

Abrindo o `-253` do zero, o `blackdetect` **funciona** e escreve o lateral (`lavfi.black_start`).
Isso isola a causa: o filtro esta bom; o que falha e **onde** ele e (ou nao e) aplicado (o gravador, e
o vivo que copia).
