# 066 — Ações (o to-do)

**Resumo:** 31 ações · 5 fases · maior cadeia: T001 → T004 → T009 → T016. Após a revisão do Muse (16/12) e das
sondas de 16/12: o único defeito REAL de produto é **A005** (T014c); **A003** (T014b) era **prova podre por data fixa**
(o fixture publica `2026-12-10T…Z` e a tela filtra pelo dia de hoje — 0 faixa com 12 blocos no catálogo); **A004**
(T014a/T014a-bis), **A001** e **A002** (T014d) entram na **sonda antes do patch** — A004 lê a raiz do HD e o
`pasta_dos_blocos()` grava em `blocos/<camera>/` (já medido: prova congelada). A Fase 2 ganhou T009b–T009h. Nenhuma `[//]`.
Cada linha termina no checkbox do Reversa. As chaves fecham na ordem; nenhum `[X]` antes de a prova entrar.

## Fase 1 — A suíte da tela rodada inteira, contra a instalação real

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T001 | Rodar as provas da tela (as 22 e2e + os 8 unit da área) e escrever o mapa verde/vermelho por prova | `tests/e2e-*gravaco*`,`e2e-*fita*`,`e2e-*agulha*`,`e2e-*trecho*`,`e2e-*player*` + `tests/test-*` da área | 1 | P0 | [X] |
| T001b | **FEITO 15/12/2026:** 38 provas rodadas → **32 verdes, 6 vermelhos** (`scratch/066/fase1-resumo.txt`) | `scratch/066/` | 1 | P0 | [X] |
| T002 | Classificar CADA vermelho: da rodada × pré-existente, linha a linha | `scratch/066/*` | 1 | P0 | [X] |
| T002b | **FEITO 15/12/2026:** a classificação é MEDIDA — `app/app.js`/`app/index.html`/`ground/api.py` com **0 linhas de diff** contra `d3a1de5` ⇒ os 6 são **pré-existentes**. A re-rodada fechou: **5 repetiram vermelho** (A001, A002, A003, A004, A005 = defeitos) e **1 virou VERDE** (A006, `test-o-nome-da-camera-e-a-agulha.py`, 23 s = **flake do driver**, não defeito) | `scratch/066/fase1-vermelhos.txt` + `audit/cross-check.md` | 1 | P0 | [X] |
| T003 | Medir e fechar a D2: o custo real do pedido de HD no ambiente da prova (nº de pedidos, `estado`, consumo) | `/api/hd/pedido/<id>` + o bordo | 1 | P1 | [X] | **MEDIDO 16/12/2026 (T009h):** 6 pedidos {enviado 1, erro 2, pedido 2, sem_resposta 1}; os que **morreram somam 0 B**; o que **chegou custou 36 B** = o BLOCO (com 3 no catálogo) e não o acervo; o acompanhamento (o que a tela polla) = **3.122 B por consulta**. Unidade real do bordo: bloco de 1 min ≈ **11.136.572 B** (`ground/api.py:2945`). Evidência: `audit/T009h-T003-custo-real-do-pedido-20261216.txt` |

## Fase 2 — A medição funcional dos cinco blocos da emenda (papel cliente)

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T004 | Provar a **seleção do trecho** no SEGUNDO (clique em segundo ímpar; ler `S.cursor` e `minutosDaSelecao`) | `app/app.js:1201/:1458/:1535` | 2 | P0 | [ ] |
| T005 | Provar o **download**: o link só sai com o arquivo em terra; sem ele, o 404 "trecho não está pronto em terra" | `app/app.js:637/:2295/:2496` + `ground/api.py:5356/:5371` | 2 | P0 | [ ] |
| T006 | Provar a **agulha** onde se clica e que o desenho do vídeo NÃO sobrescreve `S.cursor` | `app/app.js:1413/:1310/:1545` | 2 | P0 | [ ] |
| T007 | Provar o **início da reprodução** (`/api/hd/tocar`, o bloco que cresce) e a recuperação do player do erro | `app/app.js:1753/:1659/:902` | 2 | P0 | [ ] |
| T008 | Provar o **fim do trecho (o `até`)**: fecha no `até` certo, sem o "agora" invadir | `app/app.js:1444-1483/:1462` | 2 | P1 | [ ] |
| T009 | A varredura visual (tela cheia, caber na tela, o piscar) como sintoma — não como prova principal | a tela `/app` | 2 | P2 | [ ] |
| T009b | **REVISÃO DO MUSE (16/12)** — trocar embarcação/câmera/dia/zoom **sem perder** a seleção e o player | `app/app.js` | 2 | P0 | [X] | **MEDIDO 16/12/2026** (`audit/T009b-trocar-sem-perder-20261216.txt`): trocar o **zoom** e trocar a **embarcação** PRESERVAM a seleção marcada; trocar a **câmera** (`app/app.js:3568`) e trocar o **dia** (`:1310`,`:3544`,`:3560`) **APAGAM** a seleção → defeito real **A007**, precisa de `app/app.js` (fora do `allowedPaths`). A invariante do **player** não é medível nesta prova (os blocos do catálogo não têm bytes em terra) — fica para a prova do cliente. Prova: **2 FALHA(S) de 45 checagens** (4 novas) |
| T009c | **REVISÃO DO MUSE — MEDIDO 16/12/2026:** (a) **fuso** já tinha prova própria e **TUDO VERDE** (`test-o-fuso-do-bloco-e-do-dono.py`, 8 checagens: `inicio` com fuso, catálogo velho = hora do bordo, `LECSOR_FUSO_BORDO`); (b) **meia-noite**: o dia do `inicio` é o dono do bloco e o bloco do outro dia **não invade** a fita — **4 checagens novas, todas verdes**; **achado A008**: o bloco que **cruza a meia-noite** (23:58→00:03) é **recortado às 23:59** e no dia seguinte a fita começa 00:01 — os 4 min do rabo não aparecem em dia nenhum (`app/app.js:1060` `blocosDoDia`); decisão do dono. Prova: **49 checagens, 2 falhas** (as 2 da T009b/A007) — `audit/T009c-dia-fuso-meia-noite-20261216.txt` | `tests/e2e-gravacoes-por-embarcacao.py` + `tests/test-o-fuso-do-bloco-e-do-dono.py` | 2 | P0 | [X] |
| T009d | **REVISÃO DO MUSE — FECHADO 16/12/2026 (MEDIDO):** (1) **repetido** — pedir o mesmo trecho duas vezes devolve o **mesmo id** com `ja_tinha: true` (não cria dois pedidos para o bordo); (2) **erro** — o bordo respondendo com motivo deixa o pedido em `erro` **com o motivo na tela**; (3) **expirado** — o pedido sem resposta vira `sem_resposta` com o motivo escrito (“nao respondeu em 10 min…”), **não é apagado** (arquivo e idade ficam) e a tela volta a oferecer “pedir”; `limite_sem_resposta_s = 600`. Prova inteira: **39 checagens ok** (era 34) — `audit/T009d-os-tres-estados-do-pedido-20261216.txt` | `tests/e2e-gravacoes-por-embarcacao.py` + `/api/hd/pedir`, `/api/hd/trecho` | 2 | P0 | [X] |
| T009e | **REVISÃO DO MUSE — MEDIDO 16/12/2026 (7 checagens novas, TODAS VERDES):** (a) **bloco ilegível** — o bordo manda um corpo que não é mp4 que fecha (72 B) → `200` com `estado: erro` e motivo *"o trecho chegou cortado…"*, o pedido **não vira 'enviado'**, `baixar` → **404** e `tocar` → **409 com o motivo** (o lixo não é servível); mp4 sem SPS/PPS cai no outro motivo (*"sem SPS/PPS… o player não abre"*). (b) **download parcial** — o trecho que **ainda chega** → `baixar` **404** ("não está pronto em terra"); trecho pronto de 36 B → `baixar` **200/36 B**; com `Range: bytes=0-15` → `baixar` **200 e 36 B (Range IGNORADO)** enquanto `tocar` → **206 e 16 B**. **Achado A009**: o BAIXAR não tem download parcial/retomada (`_enviar_arquivo`, `ground/api.py:4197`, lê tudo p/ a memória) — só `tocar` tem Range (`_enviar_video_parcial`, `:4210`) — P2, decisão do dono. A prova agora isola o HD (`LECSOR_HD_DIR` em pasta temporária). Prova: **58 checagens, 2 falhas** (as da T009b/A007) — `audit/T009e-download-parcial-e-bloco-ilegivel-20261216.txt` | `tests/e2e-gravacoes-por-embarcacao.py` + `/api/hd/baixar`, `/api/hd/tocar` | 2 | P1 | [X] |
| T009f | **REVISÃO DO MUSE — FECHADO 16/12/2026 (MEDIDO, não lido):** 4 checagens novas dentro da prova por embarcação, pedindo pela SESSÃO de verdade (fetch no contexto do cliente): (1) cliente pede o radar da **própria** empresa → **201** (caminho bom continua bom); (2) cliente pede o radar de **OUTRA** empresa → **403** `esta camera nao e' da sua empresa` (no PEDIDO, não só na lista); (3) observador pede o radar de outra empresa → **201** (é o escopo dele, por desenho); (4) cliente tenta abrir o pedido do observador pelo id → **403** `este trecho nao e' seu` (**o id sozinho não dá acesso**). Prova inteira: **34 checagens ok** (era 30) | `tests/e2e-gravacoes-por-embarcacao.py` + `/api/hd/pedir`, `/api/hd/tocar` | 2 | P1 | [X] |
| T009g | **REVISÃO DO MUSE — MEDIDO 16/12/2026 (4 checagens novas, TODAS VERDES):** download em curso + `F5` no meio: (1) o **pedido sobrevive** (mesmo id, mesmo estado `enviado`, mesmos 36 B — o estado mora no SERVIDOR); (2) a **tela volta a enxergar** o pedido; (3) o **abort não deixa arquivo pela metade** (o download refeito vem 200/**36 B** inteiros); (4) **o refresh SINCRONIZA** — a tela estava desatualizada antes do F5 (0 em voo × 2 na terra) e depois conta os mesmos 2 do servidor. **Sem defeito novo** (não há A0xx). Nota: a retomada continua sendo o achado **A009** — o download recomeça do zero e chega inteiro, mas não retoma. Prova: **63 checagens, 2 falhas** (as da T009b/A007) — `audit/T009g-refresh-no-meio-do-download-20261216.txt` | `tests/e2e-gravacoes-por-embarcacao.py` | 2 | P1 | [X] |
| T009h | **REVISÃO DO MUSE — MEDIDO 16/12/2026 (= T003, 4 checagens novas TODAS VERDES):** 6 pedidos {enviado 1, erro 2, pedido 2, sem_resposta 1} — todos em estados previstos; **pedido que morre = 0 B**; **pedido que chega = o BLOCO (36 B), não o acervo (3 blocos no catálogo)**; acompanhamento = **3.122 B/consulta**. Sem defeito novo. Prova: **67 checagens, 2 falhas** (as da T009b/A007) — `audit/T009h-T003-custo-real-do-pedido-20261216.txt` | `tests/e2e-gravacoes-por-embarcacao.py` | 2 | P1 | [X] |

## Fase 3 — O relatório

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T010 | Escrever o `audit/cross-check.md`: ID, severidade e evidência por achado; causa de runtime **sem medição de runtime** entra como INFERÊNCIA | `_reversa_forward/066-*/audit/cross-check.md` | 3 | P0 | [ ] |
| T011 | Cruzar achado × cobertura: o que passou verde e mesmo assim é defeito é **lacuna de prova** | idem | 3 | P1 | [ ] |
| T012 | Anexar os artefatos brutos (logs, o JSON do resultado da suíte, capturas) | `_reversa_forward/066-*/audit/` | 3 | P2 | [ ] |

## Fase 4 — As correções

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T013 | A **prova vermelha antes**: rodar a prova do defeito contra o código antigo e guardar a saída | `tests/` (a prova nova) | 4 | P0 | [ ] |
| T014 | Corrigir cada defeito achado dentro do escopo (patch mínimo) | `app/app.js` / `ground/api.py` | 4 | P0 | [ ] |
| T014a | **A004 — SONDA, não patch** (a leitura estava invertida): listar o `tmp` do harness e ler o `hd.log`; a prova usa `LECSOR_HD_CAMERA=radar-01` e lê a **raiz** do HD, mas `pasta_dos_blocos()` grava em `blocos/radar-01/` — se for defeito, o arquivo é `ground/gravacao_continua.py` | `tests/` (a sonda) + `ground/gravacao_continua.py` | 4 | P1 | [X] |
| T014a-bis | **CONSERTADO (16/12/2026):** o glob da prova lia a RAIZ do HD (`hd.glob("bloco-*.mp4")`), mas `pasta_dos_blocos()` só grava plano para `CAMERA_PADRAO="radar"` — `radar-01` vai para `blocos/radar-01/`. Trocado por `hd.rglob("bloco-*.mp4")` (helper `blocos_no_hd()`): a prova saiu de *"a gravacao continua encheu o HD (0 bloco(s))"* (**FALHA**) para **OK (2 bloco(s))** | `tests/e2e-hd-do-radar-cliente-pede-trecho.py` | 4 | P1 | [X] |
| T014b | **A003 (P1) — FECHADO: prova podre por DATA FIXA, não defeito de produto.** A sonda instrumentada mediu 0 faixa em C, D e G com 12 blocos no catálogo e a tela em 2026-12-16, porque o fixture publicava `inicio="2026-12-10T…Z"` fixo (`:156`, escrito na rodada 054) e a tela filtra pelo dia do campo (`app/app.js:1252`/`:1060`) → `blocosDoDia(hoje)`=0. **CONSERTO FEITO no `tests/`** (`import datetime` + `hoje = datetime.date.today().isoformat()`): a prova de verdade saiu de **3 FALHAS de 30** para **30 checagens ok** — fita desenha, títulos e nota voltam. Sonda: `audit/A003-sonda-20261216.txt` | `tests/e2e-gravacoes-por-embarcacao.py` | 4 | P1 | [X] |
| T014c | **A005 (P1)** — o contador do destaque aparece e anda com o tick (regra do dono, 25/11 — **não** é regra congelada) | `app/app.js` | 4 | P1 | [ ] |
| T014d | **A001 + A002 — FECHADO (prova congelada, não defeito).** O docstring da A002 declara a regra VELHA (*"O CLIQUE NA FITA NAO MEXE NO PLAYER"*, 0.49.0) e o `app/app.js` (`ligarTrilha`) segue a regra do dono (feature 021, 03/12: *"clique = levar o cursor e assistir dali; arrastar = marcar o trecho"*). MEDIDO 16/12: A001 — clique em 80% levou a agulha ao minuto exato (`965.000`) e abriu `bloco-…-160500.mp4`; A002 — clique em 55% abriu `bloco-…-131200.mp4` (13:12), player aberto e marcação intacta. **Consertadas as 4 checagens congeladas** (agora exigem a regra nova): as duas provas saíram de **FALHOU (2)/FALHARAM (2)** para **TUDO VERDE**. Sondas: `audit/A001-sonda-20261216.txt`, `audit/A002-sonda-20261216.txt` | `tests/e2e-a-agulha-onde-eu-clico.py`, `tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py` | 4 | P1 | [X] |
| T015 | A **prova verde depois** + a suíte inteira comparada contra o `HEAD` | `tests/` | 4 | P0 | [ ] |

## Fase 5 — O re-teste e o fechamento

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T016 | Rodar a suíte da Fase 1 de novo, inteira: nenhum verde de antes pode virar vermelho | `tests/` | 5 | P0 | [ ] |
| T017 | O **teste do dono** no `/app` — é ele que fecha a rodada (sem release antes) | a tela `/app` | 5 | P0 | [ ] |
| T018 | A comparação do mapa antes × depois, prova por prova | `scratch/066/*` | 5 | P1 | [ ] |
| T019 | O sync para `_reversa_sdd/addenda/066-*.md` | `_reversa_sdd/addenda/` | 5 | P2 | [ ] |
| T020 | Registrar os achados que sobrarem (o que não for defeito vira nota, não patch) | o relatório | 5 | P2 | [ ] |
