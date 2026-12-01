# 010 — acervo contínuo no bordo + gravação de mais de uma câmera

**Origem:** conversa do dono de 01/12/2026, plano aprovado no mesmo dia
(`.hermes/plans/2026-12-01-arquivo-continuo-no-bordo-e-mais-cameras.md`).
**Método:** Reversa. Nada de código antes de cada fase medida (F1 primeiro).

## O pedido (verbatim)

> "a divisão por blocos é apenas para a compressão, depois de comprimido, o armazenamento e streaming pode ser um
> arquivo contínuo, mas à medida que mais blocos são comprimidos, os blocos precisam ser integrados ao restante do
> arquivo, isso seria possível?"

> "sim, só não podemos esquecer de que a **qualidade pode ser alterada de acordo com a definição do admin** e também
> podemos precisar **gravar outras câmeras além do radar de óleo**"

## Decisões fechadas pelo dono (01/12/2026)

| # | Decisão |
|---|---|
| **D-01** | O acervo contínuo **mantém o mesmo arquivo** → container **MPEG-TS append-only** (o fMP4 fica fora: a troca de resolução obrigaria a fechar o arquivo). |
| **D-02** | A resolução muda **só a partir do momento da troca** — sem transcodificar e sem reescrever para trás. |
| **D-03** | **Quais câmeras gravam e o teto são sempre do admin** — o produto não fixa 2, 4 ou 8. |
| **D-04** | O **acervo já gravado não muda** — nenhuma conversão retroativa; vale a partir da versão nova. |

## Fatos medidos que sustentam o desenho

- O bloco de hoje é *fragmented MP4* (`movflags=+frag_keyframe+empty_moov+default_base_moof`,
  `ground/gravacao_continua.py:1017`) e reinicia o relógio (`-reset_timestamps 1`, `:1019`).
- O mesmo vídeo no TS custa **+76 kbps** que no MP4 (892,0 contra 816,7 a 800 kbps), e **−29 kbps** disso volta
  trocando a PSI para cadência padrão (`-pat_period 1 -sdt_period 1`: 863,2 kbps).
- O arquivo TS medido tem **zero** pacote NULL: os +92 kbps são vídeo (858,9), cabeçalhos (17,4), *stuffing* (25,8) e
  PSI (33,3).

## Fases (do plano aprovado)

1. **F1 — medir antes de mexer (P0):** a troca de resolução no mesmo arquivo (com a prova vermelha do `cat` cru), o
   custo de IO do append, o índice e a busca por minuto.
2. **F2 — o acervo contínuo no bordo (P0):** arquivo que cresce + índice lado a lado + o anel pela frente do arquivo.
3. **F3 — a qualidade do admin com o gravador de pé (P1):** a troca sem perder o acervo e sem trocar de arquivo.
4. **F4 — mais de uma câmera (P1):** N gravadores/acervos/fitas, uma cota de disco, câmeras e teto pelo admin.
5. **F5 — prova e publicação (P0 no fim).**
