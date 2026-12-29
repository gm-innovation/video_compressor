# 074 / Fase 11 — o encerramento alcança os NETOS: o ffmpeg gravador da versão anterior (29/12/2026)

**Aceite da 0.91.0 na bancada (Muse, 29/12 08:44):** acervo **APROVADO**; **OPERAÇÃO REPROVADA** por **um P0**.
Antes: **11 processos** da 0.90.0 registrados com pid e hora de criação. Depois da instalação: app, mediamtx e
pythons da versão anterior encerrados — mas os **DOIS `ffmpeg` gravadores** (pids **40332** e **38332**, criados
em 28/12 16:58, **pais já mortos**) continuaram vivos, **segurando os dispositivos** e **gerando os blocos**. O
gravador novo entrou em **FREIO** por erro de I/O no muxer, **nenhum path no mediamtx**, e o painel mostrava
**1 gravando e Radar parado** — embora os blocos do radar estivessem sendo gerados pelo ffmpeg **órfão**.

É o **mesmo defeito da fase 10 em camada nova**: a fase 10 encerrou os **filhos** (os pythons do gravador); o
**neto** (`ffmpeg`, filho do gravador encerrado) ficou de fora.

## Causa, por `arquivo:linha`

- O gravador sobe o ffmpeg **PELO NOME**: `ground/gravacao_continua.py` (`comuns = ["ffmpeg", ...]`, `argv[0] = 'ffmpeg'`).
  A **linha de comando não carrega a pasta da instalação** — MEDIDO na prova: `...\ffmpeg.EXE -hide_banner -nostdin -loglevel warning -f lavfi -i testsrc=...`
  e `caminho_ffmpeg()` resolve pelo **PATH**.
- A pasta de blocos **sai escapada** no argv (`C\:/Users/.../hd/blocos/cam1/bloco-%Y%m%d-%H%M%S.ts`), então
  `-like "*C:\...\hd*"` = **False**: o único sinal que a fase 10 tinha disponível para o neto **nunca casa**.
- E o ffmpeg é **NETO**: o pai (gravador) já foi encerrado, então nem a cadeia de pais do script alcançava.
- `gravador-estado.json` era **um arquivo só**: com dois gravadores (Cam1 e Radar), quem escrevia por último
  sobrescrevia a medida do outro — o painel lia a errada.

## O que foi feito

**F11.1 — o instalador alcança os NETOS (`desktop/build/encerrar-arvore.ps1` + `desktop/build/installer.nsh`).**
- Quatro sinais de casamento, todos dentro do **usuário da instalação**: `pasta-na-linha-de-comando`,
  `executavel-na-pasta`, **`pasta-de-blocos-declarada`** (com o **escape do ffmpeg desfeito** — `Normalizar`:
  `C\:/...` → `C:\...`) e **`pai-registrado`** (filho/neto até **4 níveis** de quem o script encerrou).
- O `installer.nsh` passa `-Blocos "$LOCALAPPDATA\LECSOR\hd"` na chamada do `customInit` — sem isso o neto
  **não casava por nenhum sinal** (medido: argv sem a pasta e pasta escapada).
- O registro `%LOCALAPPDATA%\LECSOR\arvore-encerrada.json` nomeia **por que** cada processo foi casado
  (`casados[].sinal`) e o log conta **por sinal**; o que cita a pasta de blocos e **não** se pode provar fica em
  `duvidas` (declarado, **não** encerrado). Nada de ffmpeg de **outra instalação** ou **outro usuário**.

**F11.2 — o app identifica o órfão e nunca entra em freio silencioso (`ground/gravacao_continua.py`).**
- `orfaos_de_ffmpeg()` mede `ffmpeg`/`ffprobe` por **nome de processo** e classifica por **pai registrado**
  (pids dos `gravador*.pid`, que sobrevivem à queda do pai no Windows), **pasta de blocos** (escape desfeito),
  **dispositivo declarado** e **pasta desta instalação**. **Identidade provada** (dono conferido pelo **último
  componente**, o que cobre `AZUREAD\usr` × `usr`) → **encerra e declara**; **sem prova** → `duvidas`, **não se
  toca**. `_encerrar_processo()` é agora o **único** caminho de encerramento.
- `encerrar_orfaos_de_outra_versao()` declara `ffmpeg_encerrados`, `ffmpeg_duvidas`, `segura_o_dispositivo`,
  `presos` e `motivo_nomeado`.

**F11.2 + ressalva do dono (29/12) — a dúvida vira ALERTA NOMEADO, não freio silencioso.**
- Órfão **sem** identidade provada **que segura o dispositivo**: o gravador novo **não sobe sobre ele** e o
  estado da câmera vai para **`incerto`** com motivo **`orfaos-em-duvida`** (+ pids) — nunca "parado" (o
  "1 gravando" mentiroso não se repete) e **nunca freio por erro de I/O**.
- O estado do gravador passa a ser **por câmera** (`gravador-estado[-camera].json`, mesmo sufixo do pidfile):
  Cam1 e Radar **sobrescreviam a mesma medida** no arquivo único.

**F11.5 — o painel diz o que sabe (`ground/api.py` + `bordo/index.html`).**
- `/api/bordo` publica `gravador_estado`, `incerto`, `estado_da_gravacao` (`incerto`/`gravando`/`parada`) e
  `motivo` **por câmera**.
- Card nomeado **"Gravação / INCERTA / órfão na dúvida"** (`data-gravador="incerto"`), **pílula `incerto`** na
  rail (tom de atenção, motivo no `title`), motivo na **linha de atenção** (`motivosDaAtencao`, agora com o
  payload dos órfãos), os **ffmpeg netos** no card de órfãos e as **fontes nomeadas** no card "Gravando agora"
  (**Cam1 + Radar** — o denominador "0 de 2 câmeras" explicado; Cam2 fora da gravação configurada).

## Provas

| prova | o que mede | estado |
|---|---|---|
| `tests/test-103-o-neto-ffmpeg-e-encerrado.py` | processos de verdade: o neto morre com o pai encerrado · ffmpeg com a **pasta de blocos ESCAPADA** casado e encerrado · **negativos rodando** (outra pasta de blocos e outra instalação **seguem vivos**) · no app, ffmpeg real subido **pelo nome** identificado/encerrado/declarado · o mesmo ffmpeg **sem a prova do dono** fica em **dúvida**, **vivo**, com `orfaos-em-duvida` e estado **`incerto`** | **VERDE** (30 provas) |
| `tests/test-100-o-instalador-encerra-a-arvore.py` (regressão F10 + F11.1) | o script não encerra a si mesmo nem a cadeia que o chamou; o casamento alcança netos e a pasta de blocos declarada | **VERDE** |
| `tests/test-101-o-orfao-da-versao-anterior-e-encerrado.py` (regressão F10.2) | órfão da versão anterior → **`incerto`** + `orfaos-em-duvida` + `return 3` (não mais `freio`) | **VERDE** |
| `tests/test-102-o-texto-solto-vira-card.py` (regressão F10.5) | card `incerto` + alerta nomeado na grade | **VERDE** |
| `LECSOR_SUITE_APENAS='test-100*.py,test-101*.py,test-102*.py,test-103*.py' python -m unittest discover -s tests -p 'suite.py'` | rodada da área alterada pelo **runner do repo** | **OK** (44,5 s) |

**F11.3 — prova real no PACOTE, vermelho → verde** (`prova/prova-neto-ffmpeg-orfao.py`):

| | versão ANTERIOR instalada | versão CORRIGIDA por cima | medida |
|---|---|---|---|
| vermelho | `LECSOR-0.91.0-x64.exe` (172.127.962 B) | — | o ffmpeg neto (pid vivo antes) **sobrevive** — o casamento por pasta não o pega |
| verde | `LECSOR-0.91.0-x64.exe` | **`LECSOR-0.92.0-x64.exe` (172.132.379 B)** | `arvore-encerrada.json`: **`encerrados: [57728, 57636]`** (o **gravador** e o **ffmpeg neto**), `ainda_vivos: []`, `fora_do_usuario: []` |
| verde | | | `ZERO ffmpeg da versão anterior depois da instalação` (pid 57636 **morreu**); `ffmpeg que ainda citam a pasta de blocos: []` |
| verde | | | acervo **intacto**: o bloco de antes continua com o **mesmo sha256**; **3 blocos antes | 3 novos** durante a prova (o ffmpeg estava gravando de verdade) |

MEDIDO no passo (2) da prova, com o ffmpeg vivo antes da instalação: **a linha de comando do ffmpeg NÃO carrega
a pasta da instalação** e o **pai do ffmpeg é o gravador** (ppid 57728) — é exatamente o caso da bancada.

**Verificação no pacote (0.92.0):** `resources/servidor/ground/gravacao_continua.py` traz `_pids_registrados` e
`orfaos-em-duvida` (4 marcas); `ground/api.py` traz `incerto` (4); `bordo/index.html` traz o card `grav.incerto`
(2). O `encerrar-arvore.ps1` vai **dentro do exe** (`$PLUGINSDIR`, comprimido) — a verificação dele no pacote é a
própria prova F11.3 acima: só o script novo casa/encerra o ffmpeg com a pasta escapada e por pai registrado.

## O que fica para o aceite (Muse, na bancada)

Instalar a **0.92.0 por cima** com **Cam1 e Radar gravando** e medir: **zero processo da versão anterior
incluindo ffmpeg**, gravador **no ar sem freio**, **paths das duas câmeras ready** e **blocos novos gerados pelo
app novo**. Os órfãos da bancada (pids 40332/38332) seguem gravando até a corrigida chegar — a bancada fica
como está.
