# Plano — 0.59.0 (feature 026): "não estou conseguindo visualizar as imagens gravadas no HD"

Dono, 07/12/2026 (a tela em `07/12/2026`, câmera Radar de óleo, trecho em 08:13):
*"não estou conseguindo visualizar as imagens gravadas no hd"* — o palco diz
**"o bordo não conseguiu enviar este trecho: bloco saiu do HD (anel de disco)"**, com o botão "pedir de novo".

## O que está MEDIDO (VPS, 07/12/2026 11:27 UTC)

- `hd_pedidos`: **5 pedidos em `erro`** com o motivo **"bloco ja saiu do HD (anel de disco)"**, um por bloco —
  `bloco-20261207-0812/0814/0815/0816.mp4`; e **`bloco-20261207-081300.mp4` FOI `enviado`** (11:23:51). Ou
  seja: o bordo ainda tinha o 08:13 e **já não tinha** os vizinhos.
- `hd_catalogo` (o que a TELA oferece), atualizado **07/12 11:27**: **1620 blocos**, de **06/12 05:53** a
  **07/12 08:27** — e **os blocos de 08:12–08:16 ESTÃO nessa lista**. A tela oferece o que o bordo já não tem.
- O **resumo do bordo** (`resumo.blocos`) diz **8845 blocos / 90,66 GB** — muito mais do que os **1620** que
  chegaram ao catálogo do terra.
- A terra guarda só o **trecho recebido**: há **1** `.mp4` em `ground/gravacoes/hd/`
  (`0b67c291d3b3ade9-bloco-20261207-081300.mp4`). Não há acervo de HD na terra.

## O que NÃO está medido (e é o que decide a correção)

**Por que o anel do bordo não tem um bloco de 3 h atrás.** O bordo é o PC de captura da bancada — **não é esta
máquina** (procurei os `bloco-20261207-*.mp4` no disco local: **0**), e o app de captura está **congelado**.
Não dá para listar o HD do bordo daqui. As hipóteses, a medir:

- **H1 — o anel/cota do bordo é curto** (a cota do HD configurada pelo admin): 8845 blocos ≈ 10,2 MB cada
  (90,66 GB) sugerem ~6 dias; um bloco de 3 h atrás deveria caber. **H1 não fecha com a conta** e é a primeira
  a derrubar.
- **H2 — o relógio do bordo está adiantado/atrasado**, deslocando a janela do anel.
- **H3 — o catálogo do terra (1620) é um RECORTE do que o bordo manda (8845)** — a tela lista um pedaço e a
  checagem do bordo é outra. É a hipótese que melhor explica "a tela oferece o que o bordo não tem".

## MEDIDO em 07/12/2026 11:37 UTC (o dono apontou o erro de 3h — confirmado na FONTE)

- **O fuso do bordo está no próprio retrato dele:** `saude_bordo.retrato.gerado_em = "2026-12-07T08:37:18-03:00"`
  (**BRT**), enquanto a terra grava `recebido_em = 2026-12-07T11:37:19+00:00` (**UTC**) — **3 h exatos**. Os
  nomes dos blocos vêm da hora LOCAL do bordo (`ground/gravacao_continua.py:1290`,
  `bloco-%Y%m%d-%H%M%S`) e todo o lado terra usa `datetime.now(timezone.utc)`. **O bloco que o dono clicou
  tinha 14 minutos, não horas** — ele está certo.
- **O admin TEM o disco e a cota:** `admin/admin.js` traz os campos `hd_disco` e `hd_cota_gb` (o input da cota
  existe) e a rota em `api.py:1300-1317`. Na tela do dono (card da embarcação) o HD aparece como
  **"HD do radar: C:\ (114.9 GB livres de 254.0 GB) · sem cota escolhida · padrão da instalação"** com a nota
  **"esta máquina tem um disco só: a gravação fica nele — não há disco para escolher"** — ou seja, **a cota não
  foi escolhida** (o produto usa o padrão da instalação) e **falta o caminho visível para escolher a cota**.
- **Quais câmeras gravam NÃO é escolha de tela:** o backend diz "as câmeras que gravam vêm da instalação —
  veja `LECSOR_HD_CAMERAS`" (`api.py:1455`) e essa variável **não existe** no `.env.local` da VPS → só o radar.
- **A saúde do bordo está em `problema`, com `cpu_pct = 100.0`** (o próprio alerta diz "CPU no limite"), e o
  `estado_bordo` da câmera está `parado` / `gravando = 0`. Isso é medida, e é o candidato mais forte para os
  blocos que não aparecem: uma gravação que não acompanha perde bloco no anel.

## Fase 1 — MEDIR (P0, antes de mexer em qualquer linha)

1. **O que o bordo manda no scan** × **o que o terra guarda**: comparar o `blocos` do `resumo` (8845) com o
   `json_array_length(blocos)` do `hd_catalogo` (1620) — o mesmo scan, dois números. Medir onde o recorte
   acontece (limite de tamanho da rota de scan? de gravação do catálogo?).
2. **A janela real do anel do bordo**: pedir ao bordo, pelo canal que já existe, o **listing** do HD (o scan
   já o manda) e comparar com os blocos que a tela oferece — bloco a bloco, para os 5 que falharam.
3. **Sonda de campo** (o dono ou eu, na bancada): pedir de novo os 5 blocos e olhar o `motivo` na volta; e
   pedir um bloco que o bordo **acabou de gravar** (o de agora) para separar "anel curto" de "catálogo torto".

## Fase 2 — CORRIGIR (P0) — o que a Fase 1 decidir

- **Se H3 (o catálogo do terra é um recorte):** a tela não pode oferecer bloco que o bordo não confirmou —
  marcar na fita o que está **fora do que o bordo listou** e não deixar o "baixar" pedir o que já se sabe
  que saiu. Corrigir o recorte (guardar o catálogo inteiro que o bordo manda).
- **Se H2 (relógio):** alinhar o relógio do bordo no scan (o bordo já manda a hora; a terra passa a guardar o
  desvio e a fita usa o eixo do BORDO).
- **Se H1 (cota curta):** é o admin quem define a cota do HD (feature da tela do admin); a fita passa a
  mostrar o **início do anel** (onde o acervo começa) em vez de pintar o dia inteiro.

## Fase 3 — PROVAR + REGRESSÃO + PUBLICAR (P0)

- Prova NOVA com o terra de verdade: bloco **fora do anel** → a tela marca e **não** deixa pedir; bloco
  **dentro** → pede e toca; o recorte do catálogo (o que o bordo manda == o que a tela oferece).
- Regressão alvo **103/103** (a 025 e a varredura dentro do net).
- Publicar: bump 0.59.0, deploy na VPS, commit + push (separados), build, release, vault.

## Pendências que continuam abertas

- **Confirmação do dono (0.58.0/025):** a agulha voltando ao `de` no fim do trecho.
- **`sem_resposta` com `batimento_em` vazio** (2 pedidos) e os `erro` "nao consegui ler o trecho recebido"
  ([Errno 2]): investigar à parte.
- **O bordo congelado:** qualquer correção do lado do bordo só na ida presencial.

## Aprovação

Aguardando **"aprovado"** para começar pela Fase 1 (a medição).
