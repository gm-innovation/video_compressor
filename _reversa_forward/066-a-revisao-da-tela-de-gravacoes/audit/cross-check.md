# 066 — cross-check (o relatório da revisão)

**Rodada:** 15/12/2026 · **Estágio:** coding (Fase 1 fechada; Fase 2 em curso).
**Regra:** cada achado com ID, severidade e evidência; **causa de runtime afirmada sem medição de runtime** entra marcada como **INFERÊNCIA** (a lição da 065, em que o achado A001 foi refutado pela medição direta).

## Fase 1 — o mapa da suíte da tela (38 provas: 32 verdes, 6 vermelhos)

Artefatos brutos (cópias versionadas desde a T012, 17/12): `audit/brutos/fase1-resumo.txt` (o mapa),
`audit/brutos/fase1-resultado.txt` (prova por prova, com o tempo de cada uma), `audit/brutos/fase1-vermelhos.txt`
e o script que os gera, `audit/brutos/rodar-fase1.sh` — ver `audit/LEIA-OS-ARTEFATOS.md`. As capturas do round
estão em `audit/brutos/capturas/`.

**A classificação é MEDIDA, não suposta:** `app/app.js`, `app/index.html` e `ground/api.py` — os três arquivos que as 6 provas vermelhas exercitam — têm **0 linhas de diff** entre `d3a1de5` (o pacote instalado nos dois lados) e o `HEAD` (`git diff d3a1de5..HEAD -- <arquivo> | wc -l` = 0 nos três). A única mudança da rodada anterior é `ground/ingestao.py` (o BUG-EXPA) + o `VERSION`/`package.json` do bump. **Logo: os 6 vermelhos são PRÉ-EXISTENTES** — nenhum deles foi introduzido pela 066 (que ainda não mexeu em código nenhum).

| ID | Prova | Sintoma MEDIDO (a própria saída da prova) | Severidade (leitura) | Veredito |
|---|---|---|---|---|
| A001 | `tests/e2e-a-agulha-onde-eu-clico.py` | **MEDIDO 15/12/2026 (rodada instrumentada):** `clique B esperado=1070.000 \| cursor depois=1070.000` (a agulha foi EXATAMENTE ao minuto clicado) e `ainda tocando=bloco-20261215-175000.mp4` — 17:50 = **o minuto 1070, o próprio bloco clicado**. O app faz o que o dono pediu (`app/app.js:1557`: *"clique = levar o cursor e assistir dali"*) | — **NÃO é defeito**: o clique move a agulha E abre o bloco clicado | **PROVA CONGELADA — CONSERTADA 16/12/2026**: o teste exigia a regra da 0.53.0 (*"o player NÃO troca"*); medido de novo (`audit/A001-sonda-20261216.txt`): clique em 80% → agulha em `965.000` (o minuto clicado) e abriu `bloco-…-160500.mp4` → as 4 checagens velhas viraram a regra do dono (clique abre o bloco e a agulha acompanha) e a prova ficou **TUDO VERDE** |
| A002 | `tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py` | *"FALHARAM (2): o clique na fita NAO troca o trecho que esta' tocando por um bloco sem bytes \| o titulo do player continua o mesmo trecho"* — a MESMA regra congelada do A001 (*"o player não troca"*), agora na faixa. **O próprio docstring da prova (linhas 11-14) declara a regra velha** — *"O CLIQUE NA FITA NAO MEXE NO PLAYER"* — e reconhece na linha 14 que o app hoje faz `tocarTrecho` do bloco sob o cursor | a confirmar com a mesma sonda (Fase 2) | **PROVA CONGELADA — CONSERTADA 16/12/2026**: medido (`audit/A002-sonda-20261216.txt`): clique em 55% abriu `bloco-…-131200.mp4` (13:12), **player aberto e marcação intacta** = a regra do dono; as 2 checagens velhas viraram "abre o bloco de baixo" + "o título acompanha" e a prova ficou **TUDO VERDE** |
| A003 | `tests/e2e-gravacoes-por-embarcacao.py` | *"C. a nota do dia lista as embarcacoes somadas [nenhum minuto gravado neste dia · o HD do barco tem 9 bloco(s)]"* + *"D. a faixa diz o nome da embarcacao escolhida  [[]]"* | P1 — e **maior que rótulo** (correção do Muse, 16/12): `titulos: [[]]` = **nenhuma faixa renderizada** para a embarcação escolhida, com a nota dizendo "nenhum minuto neste dia" e 9 blocos no HD — **catálogo certo, fita vazia** (defeito entre o catálogo e o desenho da linha do tempo) | **REPETIU** na re-rodada (59 s) — **NÃO é defeito de produto: prova podre por DATA FIXA** (medido abaixo). **SONDA 16/12/2026 (~15:33):** 3 falhas de 30 checagens — *"C. em 'todas' a faixa diz que sao embarcacoes diferentes `[[]]`"*, *"C. a nota do dia lista as embarcacoes somadas `[nenhum minuto gravado neste dia · o HD do barco tem 9 bloco(s)]`"* e *"D. a faixa diz o nome da embarcacao escolhida `[[]]`"* — Sonda instrumentada (16/12 ~15:45, `probe_a003.py`): com os 12 blocos no catálogo, `dia`=`diaEscolhido`=**2026-12-16** e a fita com **0 faixa em C, D e G** — a checagem G **não lê a fita** (lê `S.hd.catalogos`+nomes, `tests/e2e-gravacoes-por-embarcacao.py:346-349`), então o verde dela não contradiz nada. **Causa medida:** o fixture publica `inicio = "2026-12-10T…Z"` **fixo** (`:156`, escrito na rodada 054, quando 10/12 era hoje) e a tela filtra pelo dia do campo (`app/app.js:1252`,`:1060`) = hoje → `blocosDoDia(hoje)` = 0. **CONFIRMADO prova podre por data fixa, não o produto** e **CONSERTADO em `tests/`** (`import datetime` + `hoje = datetime.date.today().isoformat()`): a prova de verdade saiu de **3 falhas de 30** para **30 checagens ok** (a fita desenha "3 embarcações (…) · trechos de embarcações diferentes" e a do AHTS diz "AHTS Terceiro · costurados sem emenda") (`audit/A003-sonda-20261216.txt`) |
| A004 | `tests/e2e-hd-do-radar-cliente-pede-trecho.py` | *"a gravacao continua encheu o HD (0 bloco(s)) sem ninguem pedir"* — **é a frase de SUCESSO da prova** (correção do Muse, 16/12): ela exige **≥2 blocos em 90 s** (`:203`) e falhou com **0** | — **NÃO é P0 de consumo**: não há medição de consumo sem pedido (nem terra, nem tela) e o HD não encheu no harness. **Prova congelada provável:** `LECSOR_HD_CAMERA=radar-01` (`:185`/`:197`) e o glob na **raiz** do HD (`:203`), mas `pasta_dos_blocos()` (`ground/gravacao_continua.py:950-959`) grava plano só para a câmera `radar` (`CAMERA_PADRAO`, `:77`) — `radar-01` vai para `blocos/radar-01/`; o glob lê 0 para sempre. **Sonda antes do patch** (listar o `tmp` + ler o `hd.log`); se for defeito, o arquivo é `ground/gravacao_continua.py` | **MEDIDO 16/12/2026 (~15:26) — PROVA CONGELADA CONFIRMADA:** a prova rodou, o catálogo do cliente viu **16 blocos** e os arquivos nasceram em `hd/blocos/radar-01/bloco-*.mp4` (17 arquivos), com a **raiz do HD vazia** (`hd/` só tem `blocos/`, `gravador-radar-01.pid` e `log/`). O app está certo; **o conserto é no `tests/`**, não no produto — **CONSERTADO 16/12/2026**: o glob da raiz virou `hd.rglob("bloco-*.mp4")` e a prova saiu de **FALHA (0 bloco(s))** para **OK (2 bloco(s))**, com o resto verde (`audit/A004-sonda-20261216.txt`) |
| A005 | `tests/e2e-tela-cheia-e-pausa.py` | *"a CONTAGEM aparece no destaque; e ela ANDA (o destaque e' alcancado pelo tick, nao fica congelado)"* | P1 — **defeito real** (correção do Muse, 16/12: a regra é do dono, de 25/11 — **não** é regra congelada) | **REPETIU** na re-rodada (11 s) — **defeito real** |
| A006 | `tests/test-o-nome-da-camera-e-a-agulha.py` | falha de **NAVEGAÇÃO** do Playwright: *"navigating to \"http://127.0.0.1:49975/app/\", waiting until \"load\""* | — | **VERDE** na re-rodada (**23 s**): era **flake do driver**, NÃO defeito — fica como oscilação a vigiar |
| A007 | `tests/e2e-gravacoes-por-embarcacao.py` (seção T009b) | *"T009b. trocar a CAMERA nao perde a selecao marcada `[antes={'de': 504, 'ate': 792} depois=None]`"* e *"T009b. trocar o DIA nao perde a selecao marcada `[None]`"* | P0 — **revisão do Muse (16/12)**: trocar câmera/dia/zoom/embarcação **sem perder** a seleção e o player | **MEDIDO 16/12/2026 — DEFEITO REAL:** marcada a seleção `{de:504,ate:792}` e trocando, o **zoom** e a **embarcação** PRESERVAM; a **câmera** (`app/app.js:3568`: `S.cameraDoHd = seletorCamera.value; S.cursor = null; S.selecao = null;`) e o **dia** (`:1310`: `if (S.diaEscolhido !== dia) { … S.cursor = null; S.selecao = null; S.intervalo = null; … }`, mais `:3544` e `:3560`) **APAGAM** a seleção. Conserto exige `app/app.js` (**fora do `allowedPaths`**) — liberação do dono. Prova: **2 FALHA(S) de 45** (`audit/T009b-trocar-sem-perder-20261216.txt`) |
| A008 | `tests/e2e-gravacoes-por-embarcacao.py` (seção T009c) | — (achado novo, sem queixa de prova) | P1 — **revisão do Muse (16/12)**: dia/fuso e a virada do dia | **MEDIDO 16/12/2026:** o bloco que **cruza a meia-noite** (publicado 23:58 de ontem com `segundos: 300`, termina 00:03 de hoje) é desenhado no dia de ontem como **"23:58 → 23:59 · 1 bloco(s) de 1 min"** (**recortado às 23:59**) e no dia de hoje a fita **começa em 00:01** — os 4 minutos de 00:00 a 00:03 não aparecem em **nenhum** dos dias. Fuso: já verde em `test-o-fuso-do-bloco-e-do-dono.py`. Causa: `app/app.js:1060` (`blocosDoDia` filtra por `String(b.inicio).slice(0,10) === dia`). **Decisão do dono** (aceitar o recorte ou mostrar o rabo no dia seguinte); `app/app.js` fora do `allowedPaths`. Evidência: `audit/T009c-dia-fuso-meia-noite-20261216.txt` |

| A009 | `tests/e2e-gravacoes-por-embarcacao.py` (seção T009e) | — (achado novo, sem queixa de prova) | P2 — **revisão do Muse (16/12)**: download parcial e bloco ilegível | **MEDIDO 16/12/2026:** o **bloco ilegível** é recusado (estado `erro` + motivo, `baixar` 404, `tocar` 409) e o trecho que **ainda chega** não é baixável (404) — os dois certos. **Mas o `baixar` IGNORA o `Range`**: com `Range: bytes=0-15` devolveu **200 e o arquivo inteiro (36 B)** sem `Content-Range`, enquanto o `tocar` devolveu **206 e 16 B**. Causa: `/api/hd/baixar` usa `_enviar_arquivo` (`ground/api.py:4197`, lê tudo para a memória) e não `_enviar_video_parcial` (`:4210`). Efeito: download interrompido recomeça do zero (sem retomada). `ground/api.py` — decisão do dono. Evidência: `audit/T009e-download-parcial-e-bloco-ilegivel-20261216.txt` |

**Nota honesta (o que a Fase 1 NÃO mede):** o mapa acima diz **quais provas falham e com que queixa** — a **causa raiz** de cada uma (ex.: por que o clique não troca o bloco, `app/app.js` × o servidor) é da **Fase 2** e entra aqui só depois de medida no runtime. Até isso, toda frase de causa neste documento é **INFERÊNCIA** e está marcada.

**A leitura que os 2 vermelhos P0 sustentavam foi REFUTADA pela medição (15/12/2026):** a hipótese de que o defeito seria *"o clique na fita não faz o player trocar para o bloco clicado"* **caiu** — a sonda instrumentada do A001 mediu `cursor depois=1070.000` (= o minuto clicado) e `ainda tocando=bloco-20261215-175000.mp4` (= o bloco do minuto 1070). **O clique move a agulha E abre o bloco clicado**, que é exatamente a regra do dono (`app/app.js:1557`). O que as duas provas reprovam é a regra **inversa** — a do app **na 0.53.0** (03/12/2026), que dizia *"o player não troca"*; as provas congelaram-na. **É a lição da 065 repetida: causa de runtime afirmada sem medição é INFERÊNCIA — e aqui a inferência estava errada.**

## Fase 2 — a medição funcional dos cinco blocos da emenda

**Bloco "posição da agulha" (o 1º medido, 15/12/2026):** MEDIDO na rodada instrumentada do A001 — `pag.mouse.click(x_de(0.80))` sobre a fita devolveu `esperado=1070.000 \| cursor depois=1070.000` (a agulha no minuto clicado, ao segundo) e o player `tocando` o bloco daquele minuto (`bloco-20261215-175000.mp4`); o arraste seguinte marcou `selecao={"de":1060,"ate":1066}` com o `cursor` **dentro** dela (`1060.030`). **O bloco está CERTO na tela** — o que falha é só a prova antiga.

*(os demais blocos da emenda e a prova de código de cada um estão no `requirements.md`; o resultado entra aqui com a evidência de cada um.)*

## Fase 3 — os achados desta revisão e o cruzamento com a cobertura (T010 + T011)

**Rodada da medição: 16–17/12/2026 · papel CLIENTE (web, VPS:8085) · prova por embarcação
(`tests/e2e-gravacoes-por-embarcacao.py`).** Cada linha abaixo é leitura da saída da prova; as evidências
estão nos arquivos citados.

### 3.1 As provas desta revisão — o que cada uma MEDIU e o veredito

| ID | O que mediu (o número) | Veredito | Evidência |
|---|---|---|---|
| T004 | arrasto mirando 504 min + **31 s** e 505 min + **47 s** → `S.selecao` = **30.271 s** e **30.347 s**, cravado no SEGUNDO | VERDE, 5 checagens | `audit/T004-selecao-no-segundo-20261216.txt` |
| T005 | sem arquivo: link com `href` **vazio** + `aria-disabled` + *"aguardando o barco"* e a rota **404 "trecho nao esta' pronto em terra"**; com o bloco (36 B): o link sai com `href=/api/hd/baixar?id=bc32f78c2ae10c1c` e baixa **200/36 B** | VERDE, 7 | `audit/T005-download-so-com-arquivo-20261216.txt` |
| T006 | clique calculado para **17:39:24** → agulha em **1059.4000 min = 17:39:24**, `left=62%` (esperado 62,00%), balão "17:39:24", `agulhaDoUsuario=true`; o quadro do vídeo (`agulhaDoVideo`) **não mexeu** no cursor | VERDE, 6 | `audit/T006-agulha-onde-se-clica-20261216.txt` |
| T007 | 0 byte → `/api/hd/tocar` **409** e a tela **não monta** `<video>`; bordo mandando 3.000.044 B em pedaços de 1 MB → a tela leu **1 MB → 2 MB → 3 MB** (206 `bytes 0-15/…`); re-montagem: `…&t=1` e o app contou **2** tentativas | VERDE, 11 | `audit/T007-play-do-bloco-que-cresce-20261216.txt` |
| T008 | catálogo de teste com blocos DEPOIS do `até`; marcação **17:53:30 → 17:55:30 (3 min)** → pedido com **minutos=3** e **total=3** (não os ~17 até o agora); os de fora (17:58/17:59) **excluídos**; CONTROLE com minutos=7 → **total=5** | VERDE, 7 | `audit/T008-fim-do-trecho-o-ate-20261216.txt` |
| T009 | 1920×940 e 1024×768 → `estoura 0` e a fita dentro da janela; **9 s de tiques** → filhos diretos da fita = **0** e `#ldd-agora` = 8; player aberto + pedido vivo (7 s) → filhos **0**; **⛶ tela cheia** entra no `hd-janela-player` com a fita | VERDE, 7 | `audit/T009-varredura-visual-medida-20261217.txt` |
| T009b–T009h (revisão do Muse) | trocar sem perder (zoom/embarcação PRESERVAM; câmera/dia APAGAM), dia/fuso/meia-noite, os 3 estados do pedido, isolamento, download parcial e bloco ilegível, refresh no meio, custo real (= T003) | ver os achados A007/A008/A009 | `audit/T009b-…`, `T009c-…`, `T009d-…`, `T009e-…`, `T009f-…`, `T009g-…`, `T009h-…` |

**Prova inteira na rodada final: 108 checagens, 2 falhas** — as 2 falhas são as do **A007** (trocar câmera e
trocar dia apagam a seleção). Nenhuma outra prova desta revisão falhou.

### 3.2 Os achados, por severidade, e o estado de cada um

| ID | Severidade | O que é (medido) | Estado |
|---|---|---|---|
| **A005** | **P0** | o contador do destaque não anda com o tick (regra do dono, 25/11 — **não** é regra congelada) | **DEFEITO REAL, ABERTO** — conserto em `app/app.js` (T014c) |
| **A007** | **P0** | trocar a **câmera** (`app/app.js:3568`) e o **dia** (`:1310`, `:3544`, `:3560`) **apagam** `S.selecao`/`S.cursor`; zoom e embarcação preservam | **DEFEITO REAL, ABERTO** — `app/app.js` fora do `allowedPaths` (T014) |
| **A008** | P1 | o bloco que cruza a meia-noite (23:58 → 00:03) é recortado às 23:59 e o rabo (00:00–00:03) não aparece em dia nenhum | **DECISÃO DO DONO** (`app/app.js:1060`) |
| **A009** | P2 | `/api/hd/baixar` **ignora o `Range`** (200 com o arquivo inteiro) enquanto `/api/hd/tocar` devolve 206 — download interrompido recomeça do zero | **DECISÃO DO DONO** (`ground/api.py:4197` × `:4210`) |
| A003, A004, A001, A002 | — | **não eram defeito de produto**: prova podre por data fixa (A003), prova lendo a raiz do HD (A004), provas congeladas na regra da 0.53.0 (A001/A002) | **CONSERTADAS no `tests/`** (T014b, T014a-bis, T014d) |
| A006 | — | falha de navegação do Playwright | **flake do driver** — verde na re-rodada |

**Nenhum achado NOVO de produto saiu das provas T004–T009 desta rodada** (todas verdes, sem exceção). O que a
rodada produziu de novo foram **consertos de bancada**, listados em 3.3.

### 3.3 O cruzamento achado × cobertura (T011) — os verdes que não provavam

**A regra:** o verde que não podia ficar vermelho é **lacuna de prova**, não cobertura. Nesta revisão, o que
apareceu nessa classe foi **medido e consertado no `tests/`** (o produto não é tocado por isso):

| Onde | O verde não provava porque | Conserto (no `tests/`) |
|---|---|---|
| fixture do catálogo (`:156`) | publicava `inicio` de **data fixa** (`2026-12-10`) → `blocosDoDia(hoje)` = 0 e a fita desenhava vazia (**A003**) | `hoje = datetime.date.today().isoformat()` (T014b) |
| a checagem **G** da prova por embarcação | **não lê a fita** (lê `S.hd.catalogos` + nomes) — passava verde com a fita vazia | registrado na sonda A003; a fita passou a ser medida em C/D |
| glob do HD (`:203`) | lia a **raiz** do HD, e `pasta_dos_blocos()` grava em `blocos/<camera>/` (**A004**) | `hd.rglob("bloco-*.mp4")` (T014a-bis) |
| nome dos blocos da fixture | usava `cam-a-radar-0.mp4`, nome que a **rota de pedido recusa** (`ground/api.py:1239` exige `bloco-AAAAMMDD-HHMMSS.mp4`) — o pedido que a tela dispara sozinha voltava **422** e o caminho ficava sem prova | a fixture passou ao nome real do bordo (`bloco-20261216-160500.mp4`) — medido ao montar a T005 |
| catálogo da T008 | publicado numa câmera que **não era a em foco** (`S.cameraDoHd` é por TIPO) → a fita ficava sem bloco e a marcação dizia *"sem gravação neste trecho"* | o catálogo da prova passou a ser publicado na câmera EM FOCO — medido ao montar a T008 |
| métrica do "piscar" (T009) | observador com `subtree: true` contava o **texto do rótulo da agulha** (que o vídeo reescreve a cada quadro) como "redesenho da fita" (378 eventos num tique de 1 s) | dois observadores: os **filhos diretos** (o redesenho) e o que mexe **dentro** — medido ao montar a T009 |
| clique na fita (T006) | o ponto do meio da caixa caía num **rótulo** e o clique não pegava a trilha (o `agulhaDoUsuario` ficava `false`) | o clique tenta alguns pontos da altura e confere pelo ESTADO do app |
| invariante do **player** (T009b) | os blocos do catálogo daquela prova **não têm bytes em terra** → o player não é medível ali | **LACUNA REGISTRADA** — a medição do player com bytes existe na T005/T006/T007 (o trecho pronto) |

**O que isso quer dizer:** os quatro achados que sustentavam risco (A001–A004) caíram por medição, não por
argumento; os defeitos que ficam de pé são **A005** (o único de produto que a Fase 1 já apontava) e **A007**
(revisão do Muse); **A008** e **A009** são decisão do dono, com o número medido na mão.

