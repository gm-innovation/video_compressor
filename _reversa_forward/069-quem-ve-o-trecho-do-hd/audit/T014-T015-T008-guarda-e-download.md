# T014 + T008 + T015 — a guarda de 7 dias, quem baixou e o rótulo que mentia (MEDIDO 18/12/2026)

Prova: `tests/test-069-a-guarda-de-7-dias.py` (15 checagens, no banco e no **disco**). Log verde:
`audit/T014-guarda-7-dias.log.txt`.
Método do vermelho: `git stash push -- ground/api.py` → prova → `git stash pop` (md5 do arquivo restaurado
conferido: `c037763cf375fc97b11165c5b6fa06ee`).

## O que a Q3 do dono manda (verbatim, 18/12/2026)

> "7 dias corridos, expurgo real do arquivo, download **NAO** apaga (só registra na auditoria), a auditoria
> nunca é apagada."

## Vermelho (sem a correção) — 7 FALHAS

| Checagem | Medido no código de `main` |
|---|---|
| A1 o arquivo VENCIDO saiu do disco | **não saiu** — `['p-novo.mp4', 'p-velho.mp4']` |
| A3 o vencido ficou SEM `trecho` | `trecho='p-velho.mp4'` (a tela seguia oferecendo) |
| A4 a auditoria ganhou `trecho_do_hd_expurgado` | **0** |
| A5 `/api/hd/baixar?id=p-velho` | **200** — entregava trecho de 8 dias |
| C2 a auditoria ganhou `trecho_do_hd_baixado` | **0** |
| C3 a auditoria diz QUEM baixou | vazio — ninguém sabia quem baixou |
| D3 só o pedido COM arquivo vira expurgo | 0 expurgos (nada rodava) |

## Verde (com a correção — `ground/api.py`) — 15/15

| Checagem | Medido |
|---|---|
| A1 o arquivo vencido saiu do disco | saiu (sobrou só o recente) |
| A2 o PEDIDO continua no banco | 1 linha (a trilha é imutável) |
| A3 o vencido ficou sem `trecho` | `''` |
| A4 auditoria: `trecho_do_hd_expurgado` | 1 |
| A5 `/api/hd/baixar?id=p-velho` | **404** ("trecho nao esta' pronto em terra") |
| B1/B2/B3 o recente (agora) | arquivo fica, `trecho` intacto, baixar **200** |
| C1 baixar NÃO apaga | arquivo continua no disco |
| C2/C3 auditoria `trecho_do_hd_baixado` | 1, com o e-mail do dono (`a1@alfa.test`) |
| D1/D2 nenhuma LINHA apagada | `hd_pedidos` igual; auditoria só cresceu |
| D3 o vencido SEM arquivo | não vira expurgo (o expurgo é do ARQUIVO) |

## Onde ficou, no código

- `ground/api.py`: `DIAS_DE_GUARDA_DO_TRECHO = 7` e `expurgar_trechos_vencidos()` — apaga **só o arquivo** e o
  `trecho` do pedido, grava `trecho_do_hd_expurgado` na auditoria; chamada na leitura do catálogo, junto dos
  outros dois fechadores (a tela deixou de ser o único gatilho).
- `ground/api.py` `/api/hd/baixar`: grava `trecho_do_hd_baixado` com **id, trecho, câmera e o e-mail de quem
  baixou** — e **não** apaga nem encurta a guarda.
- T015 (rótulo que mentia): o texto era **"os trechos ficam no terra 7 dias ou até o download"** — e o download
  nunca apagou nada. Virou **"por 7 dias — baixar não apaga"** em `app/index.html:134` e `app/app.js`
  (`2394`, `2426`, `2478`), e a docstring de `_apagar_parcial_do_pedido` passou a dizer a mesma coisa (parcial
  abandonado sai na hora; o trecho guardado/baixado tem prazo).

## Efeito no disco (por que isto é P0)

Antes da guarda existir de verdade, a medição do T002 (18/12/2026) contou **1049 arquivos / 10,46 GiB**, com
blocos de **17,98 dias** no diretório — e o `/api/hd/baixar` entregava todos. Com o teto fechado pelo dono
(**8 GB**, alerta em **70% = 5,6 GB**) e a guarda rodando, o vencido sai sozinho e o ponto de alerta não volta
a ser atingido por trecho esquecido.
