# 066 — cross-check (o relatório da revisão)

**Rodada:** 15/12/2026 · **Estágio:** coding (Fase 1 fechada; Fase 2 em curso).
**Regra:** cada achado com ID, severidade e evidência; **causa de runtime afirmada sem medição de runtime** entra marcada como **INFERÊNCIA** (a lição da 065, em que o achado A001 foi refutado pela medição direta).

## Fase 1 — o mapa da suíte da tela (38 provas: 32 verdes, 6 vermelhos)

Artefatos brutos: `scratch/066/fase1-resumo.txt` (o mapa), `scratch/066/fase1-resultado.txt` (prova por prova, com o tempo de cada uma).

**A classificação é MEDIDA, não suposta:** `app/app.js`, `app/index.html` e `ground/api.py` — os três arquivos que as 6 provas vermelhas exercitam — têm **0 linhas de diff** entre `d3a1de5` (o pacote instalado nos dois lados) e o `HEAD` (`git diff d3a1de5..HEAD -- <arquivo> | wc -l` = 0 nos três). A única mudança da rodada anterior é `ground/ingestao.py` (o BUG-EXPA) + o `VERSION`/`package.json` do bump. **Logo: os 6 vermelhos são PRÉ-EXISTENTES** — nenhum deles foi introduzido pela 066 (que ainda não mexeu em código nenhum).

| ID | Prova | Sintoma MEDIDO (a própria saída da prova) | Severidade (leitura) | Veredito |
|---|---|---|---|---|
| A001 | `tests/e2e-a-agulha-onde-eu-clico.py` | **MEDIDO 15/12/2026 (rodada instrumentada):** `clique B esperado=1070.000 \| cursor depois=1070.000` (a agulha foi EXATAMENTE ao minuto clicado) e `ainda tocando=bloco-20261215-175000.mp4` — 17:50 = **o minuto 1070, o próprio bloco clicado**. O app faz o que o dono pediu (`app/app.js:1557`: *"clique = levar o cursor e assistir dali"*) | — **NÃO é defeito**: o clique move a agulha E abre o bloco clicado | **PROVA CONGELADA**: o teste exige a regra da 0.53.0 (*"o player NÃO troca"*), que o app já superou; a 2ª queixa (`cursor 1070.000, bloco do video 1070.000`) é só a consequência de o vídeo estar no MESMO bloco que a agulha |
| A002 | `tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py` | *"FALHARAM (2): o clique na fita NAO troca o trecho que esta' tocando por um bloco sem bytes \| o titulo do player continua o mesmo trecho"* — a MESMA regra congelada do A001 (*"o player não troca"*), agora na faixa | a confirmar com a mesma sonda (Fase 2) | **REPETIU** na re-rodada — **suspeita de prova congelada**, não de defeito (o gêmeo A001 foi medido e é o app que está certo) |
| A003 | `tests/e2e-gravacoes-por-embarcacao.py` | *"C. a nota do dia lista as embarcacoes somadas [nenhum minuto gravado neste dia · o HD do barco tem 9 bloco(s)]"* + *"D. a faixa diz o nome da embarcacao escolhida  [[]]"* | P1 — e **maior que rótulo** (correção do Muse, 16/12): `titulos: [[]]` = **nenhuma faixa renderizada** para a embarcação escolhida, com a nota dizendo "nenhum minuto neste dia" e 9 blocos no HD — **catálogo certo, fita vazia** (defeito entre o catálogo e o desenho da linha do tempo) | **REPETIU** na re-rodada (59 s) — **defeito real** |
| A004 | `tests/e2e-hd-do-radar-cliente-pede-trecho.py` | *"a gravacao continua encheu o HD (0 bloco(s)) sem ninguem pedir"* — **é a frase de SUCESSO da prova** (correção do Muse, 16/12): ela exige **≥2 blocos em 90 s** (`:203`) e falhou com **0** | — **NÃO é P0 de consumo**: não há medição de consumo sem pedido (nem terra, nem tela) e o HD não encheu no harness. **Prova congelada provável:** `LECSOR_HD_CAMERA=radar-01` (`:185`/`:197`) e o glob na **raiz** do HD (`:203`), mas `pasta_dos_blocos()` (`ground/gravacao_continua.py:950-959`) grava plano só para a câmera `radar` (`CAMERA_PADRAO`, `:77`) — `radar-01` vai para `blocos/radar-01/`; o glob lê 0 para sempre. **Sonda antes do patch** (listar o `tmp` + ler o `hd.log`); se for defeito, o arquivo é `ground/gravacao_continua.py` | **MEDIDO 16/12/2026 (~15:26) — PROVA CONGELADA CONFIRMADA:** a prova rodou, o catálogo do cliente viu **16 blocos** e os arquivos nasceram em `hd/blocos/radar-01/bloco-*.mp4` (17 arquivos), com a **raiz do HD vazia** (`hd/` só tem `blocos/`, `gravador-radar-01.pid` e `log/`). O app está certo; **o conserto é no `tests/`**, não no produto (`audit/A004-sonda-20261216.txt`) |
| A005 | `tests/e2e-tela-cheia-e-pausa.py` | *"a CONTAGEM aparece no destaque; e ela ANDA (o destaque e' alcancado pelo tick, nao fica congelado)"* | P1 — **defeito real** (correção do Muse, 16/12: a regra é do dono, de 25/11 — **não** é regra congelada) | **REPETIU** na re-rodada (11 s) — **defeito real** |
| A006 | `tests/test-o-nome-da-camera-e-a-agulha.py` | falha de **NAVEGAÇÃO** do Playwright: *"navigating to \"http://127.0.0.1:49975/app/\", waiting until \"load\""* | — | **VERDE** na re-rodada (**23 s**): era **flake do driver**, NÃO defeito — fica como oscilação a vigiar |

**Nota honesta (o que a Fase 1 NÃO mede):** o mapa acima diz **quais provas falham e com que queixa** — a **causa raiz** de cada uma (ex.: por que o clique não troca o bloco, `app/app.js` × o servidor) é da **Fase 2** e entra aqui só depois de medida no runtime. Até isso, toda frase de causa neste documento é **INFERÊNCIA** e está marcada.

**A leitura que os 2 vermelhos P0 sustentavam foi REFUTADA pela medição (15/12/2026):** a hipótese de que o defeito seria *"o clique na fita não faz o player trocar para o bloco clicado"* **caiu** — a sonda instrumentada do A001 mediu `cursor depois=1070.000` (= o minuto clicado) e `ainda tocando=bloco-20261215-175000.mp4` (= o bloco do minuto 1070). **O clique move a agulha E abre o bloco clicado**, que é exatamente a regra do dono (`app/app.js:1557`). O que as duas provas reprovam é a regra **inversa** — a do app **na 0.53.0** (03/12/2026), que dizia *"o player não troca"*; as provas congelaram-na. **É a lição da 065 repetida: causa de runtime afirmada sem medição é INFERÊNCIA — e aqui a inferência estava errada.**

## Fase 2 — a medição funcional dos cinco blocos da emenda

**Bloco "posição da agulha" (o 1º medido, 15/12/2026):** MEDIDO na rodada instrumentada do A001 — `pag.mouse.click(x_de(0.80))` sobre a fita devolveu `esperado=1070.000 \| cursor depois=1070.000` (a agulha no minuto clicado, ao segundo) e o player `tocando` o bloco daquele minuto (`bloco-20261215-175000.mp4`); o arraste seguinte marcou `selecao={"de":1060,"ate":1066}` com o `cursor` **dentro** dela (`1060.030`). **O bloco está CERTO na tela** — o que falha é só a prova antiga.

*(os demais blocos da emenda e a prova de código de cada um estão no `requirements.md`; o resultado entra aqui com a evidência de cada um.)*

## Fase 3 — os achados da Fase 2 e o cruzamento com a cobertura

*(a preencher)*
