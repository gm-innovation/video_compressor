# 050 — audit (o que foi medido, com que instrumento)

Escala: 🟢 CONFIRMED (medido nesta rodada, instrumento nomeado) · 🟡 INFERRED · 🔴 GAP.

## A. A estrutura da tela — 🟢

| contrato | instrumento | medido |
|---|---|---|
| cabeçalho como 1º filho, 5 seções depois | `tests/e2e-a-renovacao-da-tela-da-embarcacao.py` (A) | `['DIV.cab-emb','DIV.zona-form','SECTION[transmissao]','[gravacao]','[cameras]','[saude]','[licenca]']` — **7 filhos** |
| cinco títulos `<h3>` | idem | `Transmissão · Gravação · HD do radar · Câmeras · Saúde do PC de captura · Licença do PC de captura` |
| o defeito existia | **prova vermelha** (`git stash` de `admin.js`/`admin.css`, mesmo teste) | **12 filhos sem seção**, 1ª falha em "o cartão tem o CABECALHO como 1o filho" (`['IMG.foto-embarcacao','H2.']`) |

## B. Nada espremido — 🟢

| contrato | instrumento | medido |
|---|---|---|
| nenhum texto estoura a caixa | `MEDIR_ESTOURO` no teste (varre `h2, h3, .nota, .exp, .rot, .conta, .sub, .val, .meta, summary` e compara `scrollWidth > clientWidth`) | **0 estouros** |
| rótulo em coluna própria | teste (C) — `getBoundingClientRect()` de `.rot` | **240 px** nas 3 linhas |
| explicação na coluna do controle, abaixo dele | teste (C) | `mesma_coluna` e `abaixo_do_controle` = **True** nas 3 |
| altura da explicação | teste (C) | **18 / 18 / 17 px** (era **34 px** com a frase cortada em 33% da linha) |
| botão "editar embarcação" no cabeçalho | teste (H) | **137 px**, dentro de `.cab-emb` (era **1156 px = 100% da linha**) |

## C. O bloco de gravação com QUANTIDADE — 🟢

Instrumento: teste (D), lendo `.numeros .num-card` (rótulo, valor, sub, barra) com retrato semeado
(`hd_radar_bytes = 3.000.000.000`, `cota_gb = 50`, disco `800/1000 GB`):

- **Usado pela gravação: `2,8 GB`** · "de 50,0 GB de cota · 6%" · barra 6% 🟢
- **Livre no disco do radar: `800,0 GB`** · "de 1.000,0 GB · 200,0 GB usados (20,0%)" · barra 20% 🟢
- **Gravação contínua: `gravando`** · "no HD do radar · gravador no ar" 🟢

Sem retrato → **"—" + "o bordo ainda não mandou o retrato"** (testado indiretamente: nenhum zero inventado).

## D. As câmeras recolhidas — 🟢

| contrato | medido |
|---|---|
| 5 câmeras, **0 abertas** ao abrir a tela | teste (E) |
| secção Câmeras ≤ 500 px | **328 px** (era **1140 px**) |
| cartão inteiro ≤ 1700 px | **1601 px** (era **2136 px**) |
| nome + selos + "testar ao vivo" visíveis recolhida | teste (E): `nome/selos/vivo` = True nas 5 |
| clicar na linha abre o corpo (com o teto) | teste (F): `open=1`, `input#cfg-teto-*` = 1 |
| "expandir todos" abre as 5 · "recolher todos" fecha | teste (F): 5 e 0 |

## E. O player ao vivo na própria tela — 🟢

| contrato | medido |
|---|---|
| "▶ testar ao vivo" abre `<dialog class="janela-ao-vivo">` | teste (G): `open=True`, `video=True`, título "Camera 1" |
| sem imagem **diz** que está aguardando o bordo | `aviso = 'aguardando o bordo ligar esta câmera… (a imagem sobe em alguns segundos)'` |
| a tela da embarcação continua atrás | `na_tela_da_embarcacao = True` |
| "parar e fechar" fecha (e encerra a sessão) | `count(dialog) = 0`; `pararCameraNoAdmin` no `close`/`cancel` |

## F. Regressão — 🟢 (com 1 vermelho pré-existente provado)

| teste | antes da rodada | depois |
|---|---|---|
| `e2e-a-renovacao-da-tela-da-embarcacao` (novo) | — | **34 checagens, 0 falhas** |
| `e2e-os-cartoes-em-coluna-e-a-foto-da-embarcacao` (048) | 3 falhas | **0** — adaptado ao cabeçalho novo (form abaixo do cabeçalho, foto no cabeçalho, 96 px) |
| `e2e-admin-unificado` | 2 falhas + timeout | **0** — resumo lido na `.meta`, texto do ajuste no `textContent`, câmera aberta antes do `select_option` |
| `e2e-o-cartao-da-embarcacao-so-foto-nome-e-saude` (049) | 0 | **0** |
| `e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo` | 0 | **0** |
| `e2e-saude-do-bordo-no-admin` | **1 falha no HEAD** (provada com `git stash`: o cartão compacto da 049 não tem mais a linha "publicada LIGADA") | **0** — um clique a mais + a cota verificada por seção |
| `test-a-embarcacao-e-o-endereco` | 0 | **0** |

## G. Riscos que ficaram — 🟡 / 🔴

- 🟡 **O player depende do bordo** para subir a imagem: com a câmera fora do ar a janela fica em "aguardando o
  bordo ligar esta câmera…" e relê a árvore a cada 4 s. Não foi possível provar o vídeo tocando (não há PC de
  captura nesta máquina) — **GAP consciente**, coberto pelo caminho do `window.Video.ligar`, o mesmo do
  Monitoramento da frota.
- 🟡 **A seção Gravação ainda carrega o painel do HD antigo** (`hd-painel`, 326 px): não foi reescrito nesta
  rodada; é o maior bloco restante.
- 🟢 **Servidor/banco/bordo intocados**: nenhuma rota, coluna ou chave nova (`git diff --stat` = `admin/admin.js`,
  `fronts/admin.css`, os testes e os documentos).
