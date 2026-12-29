# 074 Fase 13 — o freio e' HISTORICO, nao estado (29/12/2026)

**Prova:** vermelho na 0.93.0 → verde na corrigida. **Suite da area:** `test-100..105` **OK (102,4 s)**, `rc=0`.

## Causa MEDIDA (0.93.0) — arquivo:linha

| # | Fato | Onde |
|---|---|---|
| 1 | `no ar` so' era escrito na SUBIDA e somente se `falhas == 0` | `ground/gravacao_continua.py:2732-2733` |
| 2 | `falhas` so' voltava a zero quando o processo MORRIA depois de viver >= `VIDA_MINIMA_DO_GRAVADOR_S` | `:2712-2726` |
| 3 | Com o gravador VIVO e gravando (o caso do aceite), `falhas` nunca zerava ⇒ o freio da tentativa anterior ficava colado como estado atual | `:2718` + `:2732` |
| 4 | O `/api/bordo` servia UM estado (o da camera padrao/radar) como se fosse o de todas | `ground/api.py:10017` (`estado_do_gravador()` sem nome) + `:10129` (`"gravador": self._gravador_do_bordo()`) |
| 5 | **Vermelho medido** (sonda em `$LOCALAPPDATA/hermes/cache/scratch/f13-vermelho.py`): freio velho no estado + bloco NOVO e REGULAR (6,0 MB, `mtime` 0,2 s) ⇒ `estado_do_gravador("cam1")` devolvia `freio`/`True` com o texto `gravador EM FREIO (tentativa 2, espera 5.0s) — erro de I/O na gravacao (muxer)` | sonda da bancada |

## Correcao (arquivo:linha)

| # | O que muda | Onde |
|---|---|---|
| 1 | **A MEDIDA que faltava**: `blocos_regulares_desde(quando, nome)` — bloco NOVO (`mtime > quando`), nome do relogio (`NOME_BLOCO`) e tamanho >= 50% da mediana dos ultimos 5 blocos da camera; `tem_bloco_regular_desde()` decide | `gravacao_continua.py` (novo, acima de `anotar_estado_do_gravador`) |
| 2 | `limpar_freio_por_bloco(nome)`: medido bloco novo REGULAR, o estado volta a `no ar` preservando `ultima_falha` = {quando, motivo, tentativa, espera_s} **como historico**; a transicao vai para o log | `gravacao_continua.py` (novo) |
| 3 | `anotar_estado_do_gravador()` grava tambem `quando_s` (epoch) — a comparacao com o bloco e' por TEMPO MEDIDO | `gravacao_continua.py` |
| 4 | `estado_do_gravador(nome)`: o freio **limpa por MEDIDA** na LEITURA (o que o painel/API chamam) e o texto passa a dizer `gravador no ar (gravando bloco novo regular) — ultima falha HH:MM: motivo` | `gravacao_continua.py` |
| 5 | O laco do `rodar()` limpa o freio por MEDIDA na subida **e a cada ciclo** — o defeito era `falhas` nunca zerar com o gravador vivo | `gravacao_continua.py` |
| 6 | `_escrever_estado_do_gravador(cam, dados)`: a escrita e' **POR CAMERA** (ler a Cam1 nao escreve no radar) | `gravacao_continua.py` (novo) |
| 7 | `_gravador_do_bordo()` publica `por_camera` (estado de CADA camera, com o nome) e o texto do freio **NOMEIA** quem esta' em freio — nunca um freio global escondendo quem grava | `ground/api.py` |

## Provas (programaticas, por arquivo:linha — nada a olho)

- `tests/test-105-o-freio-e-historico-nao-estado.py` (**NOVO**): **VERMELHO na 0.93.0** — worktree `$LOCALAPPDATA/Temp/f13-red` (HEAD publico `78e7be6`), `rc=1`, 12 falhas (entre elas *"o estado LIMPO fica gravado no arquivo da camera"*, *"o texto declara 'no ar' com a ultima falha como historico"*, *"o /api/bordo publica o estado POR CAMERA"*); **VERDE na corrigida** — `rc=0`, **16 OK**.
- Casos provados com **arquivos de verdade** na bancada (processo novo por medida, sem cache de memoria):
  - (A) freio velho da subida + bloco **novo e regular** (6,0 MB) ⇒ estado `no ar`, `freio=False`, arquivo da camera com `estado="no ar"` e `ultima_falha` = {motivo `erro de I/O na gravacao (muxer)`, tentativa 2}; texto `gravador no ar (gravando bloco novo regular) — ultima falha 11:10:12: erro de I/O na gravacao (muxer)`.
  - (B1) **sem** bloco novo desde o freio ⇒ o freio **continua** sendo estado (`freio=True`) — a limpeza e' por MEDIDA, nunca por tempo.
  - (B2) bloco novo **IRREGULAR** (0,05 MB contra a mediana de 9,0 MB) ⇒ o freio **NAO** limpa (RN-30).
  - (C) **por camera e nomeado**: Cam1 em freio real (sem bloco novo) `freio=True` **e** Radar gravando `estado='no ar'` — o mesmo instante, dois estados diferentes; o `/api/bordo` publica `por_camera` e nomeia quem esta' em freio.
  - (D) o laco re-mede e limpa; a LEITURA do estado tambem limpa por MEDIDA (o painel nunca serve freio velho).
- Nota de bancada (a pasta de blocos do radar e' **PLANA** — `pasta_dos_blocos("radar")` = o proprio HD): a prova pergunta ao codigo sob prova onde ele le' (`caminhos()`), nunca supoe o caminho.
- Regressao da area: `LECSOR_SUITE_APENAS='test-100*.py,...,test-105*.py' python -m unittest discover -s tests -p 'suite.py' -t .` ⇒ **OK (102,4 s)**, `rc=0`.

## O que NAO mudou

- O card do bordo ja' exibia `grav.texto` e o card "Gravando agora" ja' nomeia as fontes; com (7) o texto do freio passa a nomear a camera — nenhuma mudanca de HTML/CSS foi necessaria nesta fase.
- Nao encosta em D15 nem nas dividas **D-074-1..5**.

## Release

**PUBLICADA**: `v0.94.0` id **`502513930`** — 4/4 assets `uploaded`, `digest_igual_local=True`
(`LECSOR-0.94.0-x64.exe` 172.136.814 B · `LECSOR-Terra-0.94.0-x64.exe` 172.136.617 B ·
`lecsor-terra-0.94.0-linux-amd64.tar.gz` 182.414.895 B · `lecsor-terra-0.94.0-windows.zip` 138.732.020 B),
conferido de fora pela API do GitHub (`draft: false`, `prerelease: false`). Commits: `4f7eb5b` (codigo),
`22f4cd9` (bump), `91b8d7b` (notas/publicador). Builds: `rc-instaladores=0`, `rc-terra-linux=0`,
`rc-terra-win=0`. Marcas conferidas DENTRO dos dois pacotes montados. **Falta o aceite na bancada por Muse**
(instalar POR CIMA com as duas gravando e o card declarando **no ar**).
