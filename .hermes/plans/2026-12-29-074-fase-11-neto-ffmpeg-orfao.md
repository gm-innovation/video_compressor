# Plano — 074 Fase 11: o neto órfão (ffmpeg do gravador) e a declaração do painel

**Rodada:** 074 (o disco que lota e o vivo que não sobe) · **Fase:** 11 · **Aberto:** 29/12/2026
**Aceite reprovado:** 0.91.0 na bancada, 29/12 08:44, medido por Muse instalando por cima com Cam1 e Radar gravando.
**Regras da ordem:** pelo **Reversa**; commit sozinho; push sozinho; release nova pelo GitHub **só validada**; aceite refeito na bancada por Muse. **Não mistura** com D15 nem com as dívidas D-074-*. A bancada fica **como está**, com os órfãos gravando, até a corrigida chegar.

---

## 1. O defeito (medido pelo dono/Muse na bancada, 29/12 08:44)

- **Antes:** **11 processos** da 0.90.0 registrados com pid e hora de criação.
- **Depois da instalação (0.91.0 por cima):** app, mediamtx e os pythons da versão anterior **encerrados** — mas os **DOIS ffmpeg gravadores** (`pids 40332` e `38332`, **criados em 28/12 16:58**, **pais já mortos**) **continuaram vivos**, segurando os dispositivos e gravando os blocos.
- **Consequência:** o gravador novo entrou em **FREIO** por erro de I/O no muxer; **nenhum path no mediamtx**; o painel mostra **1 gravando e Radar parado**, embora os blocos do radar estejam sendo gerados **pelo ffmpeg órfão**.
- **Painel (registro do dono):** o denominador "0 de 2 câmeras" é **Cam1 + Radar** (Cam2 fora da gravação configurada) — **a contagem está certa**; o **estado do radar está errado por causa do órfão**. Se o rótulo confundir, **nomear as fontes no card**.

## 2. Causa medida (nesta máquina, no python DO PACOTE — não a olho)

| # | medida | onde |
|---|---|---|
| 1 | O gravador sobe o ffmpeg **pelo NOME**, não pelo caminho: `comuns = ["ffmpeg", ...]` — o argv[0] medido é `'ffmpeg'` | `ground/gravacao_continua.py:2259` |
| 2 | A linha de comando do ffmpeg **NÃO carrega a pasta da instalação** (`carrega a pasta da INSTALACAO? False`) | medido com o `python.exe` do pacote chamando `comando_do_gravador()` |
| 3 | A pasta de blocos sai **escapada** no argv (`C\:/Users/.../hd/blocos/cam1/bloco-%Y%m%d-%H%M%S.ts`), então um `-like "*C:\...\hd*"` **também não casa** (`carrega a pasta de BLOCOS? False`) | idem |
| 4 | O `caminho_ffmpeg()` do pacote resolveu por **PATH da máquina** (`hermes\tools\ffmpeg-9.0.1\bin\ffmpeg.EXE`), não pela pasta da instalação — o sinal "executável dentro da pasta" **sozinho não basta** | `ground/ferramentas.py:34` + `onde_vem()` medido |
| 5 | O casamento atual do instalador é **por pasta+usuário na linha de comando** e o ffmpeg é **NETO** (pai já morto) | `desktop/build/encerrar-arvore.ps1` (F10.1) |

> A prova da F10 passou porque o órfão medido era o **processo do gravador** (que cita a pasta), não o **ffmpeg neto**. Reconhecido.

## 3. Correção pedida (ordem do dono, verbatim)

1. "O encerramento da árvore alcança os **netos**: ffmpeg filho de gravador encerrado **morre junto**, casando por **pai registrado**, **executável dentro da pasta da instalação** ou **dispositivo/pasta de blocos declarada** — sem matar ffmpeg de outra instalação ou outro usuário, **com prova negativa**."
2. "O app na subida **também identifica ffmpeg órfão** segurando dispositivo ou pasta de blocos desta instalação, **com identidade provada**, encerra e **declara no log/painel**. Sem identidade provada, **declara a dúvida** e **não entra em freio silencioso**."
3. "Prova real na bancada: instalar por cima com **Cam1 e Radar gravando** e medir **zero processo da versão anterior incluindo ffmpeg**, gravador no ar **sem freio**, **paths das duas câmeras ready** e **blocos novos gerados pelo app novo**. **Vermelho na 0.91.0 atual**, verde na corrigida."
4. Painel: se o rótulo confundir, **nomear as fontes** no card (Cam1 + Radar; Cam2 fora da gravação configurada).

---

## 4. Fases (P0/P1 dentro de cada fase)

### F11.1 (P0) — Instalador alcança os NETOS (o ffmpeg filho do gravador encerrado)
- `desktop/build/encerrar-arvore.ps1`: hoje mata os processos casados e encerra. Passa a **descer a árvore**: para cada processo **encerrado**, coleta os filhos e netos (por `ParentProcessId`, até N níveis) **no instante do encerramento** e os encerra junto — **filho de processo que ESTE script encerrou**, nunca "todo filho de todo mundo".
- **Sinais de casamento adicionais** (o dono pediu os três, qualquer um basta **com a identidade do usuário**):
  - **pai registrado**: `ParentProcessId` de um processo que este script acabou de encerrar (`$encerrados` / `$arvoreEncerrada`);
  - **executável dentro da pasta da instalação**: `ExecutablePath -like "*<pasta>*"` (pega o ffmpeg embutido quando ele é de dentro do pacote);
  - **dispositivo/pasta de blocos declarada**: o argv do ffmpeg carrega `-i video=<dispositivo do cadastro>` e/ou o caminho da pasta de blocos **escapado** (`C\:`) — o casamento normaliza o escape do ffmpeg antes de comparar.
- **Nunca tocar** o que não se pode medir: dono ilegível → `foraDoUsuario` (como hoje); usuário diferente → declara e **não toca**.
- **Registro**: o json passa a nomear **quantos filhos/netos** foram alcançados e **por qual sinal** cada um foi casado (`casados[].sinal`).
- **P1** dentro da fase: declarar no log o caso em que **nenhum** sinal fecha (o órfão continua vivo, e o app tem de dizer isso — liga com F11.2).

### F11.2 (P0) — App identifica o ffmpeg órfão na subida (e não entra em freio silencioso)
- `ground/gravacao_continua.py` (bloco F10.2 já existente, hoje cego ao ffmpeg): passa a procurar **ffmpeg/ffprobe órfão** com **identidade provada** (qualquer uma das três, medida, não nome):
  1. **pid registrado**: o ppid do ffmpeg é um pid de `gravador*.pid` do acervo, ou o pid do ffmpeg está num registro de filhos (novo `ffmpeg-*.pid` escrito pelo gravador ao subir o ffmpeg — a registrar);
  2. **dispositivo declarado**: o argv do ffmpeg carrega `video=<dispositivo desta instalação>` (lido do cadastro/config local);
  3. **pasta de blocos desta instalação**: o argv carrega o caminho da pasta de blocos **normalizado** (escape `\:` desfeito).
- Sem **nenhum** dos três: **não encerra**, **declara a dúvida** no log e **não entra em freio por I/O** — o freio passa a ser por **motivo nomeado** (`orfaos-em-duvida`), não por erro de muxer.
- **RESSALVA DO DONO (29/12/2026) — a dúvida não basta**: órfão sem identidade provada **que segura o dispositivo** faz o gravador novo entrar em freio **do mesmo jeito**, então a declaração tem de vir com **alerta nomeado no painel** e o **estado da câmera marcado como INCERTO** (nunca como "parado"), para não repetir o **"1 gravando" mentiroso**. Vale para o log E para o card.
- Encerrando: declara **quantos** e **de que versão** no log e no `/api/bordo` (campo já existente `orfaos` ganha os ffmpeg).
- **P1**: o próprio gravador passa a **registrar os filhos que sobe** (`ffmpeg-<camera>.pid` com pid + hora de criação), para a identidade "pid registrado" existir de verdade na próxima atualização.

### F11.3 (P0) — Prova real: vermelho na 0.91.0, verde na corrigida
- `prova/prova-neto-ffmpeg-orfao.py` (escrita nesta rodada): instala a anterior em silêncio, sobe um **gravador** cuja linha de comando cita a pasta da instalação, que sobe um **ffmpeg REAL pelo nome** escrevendo blocos na pasta declarada, instala a corrigida por cima e mede: **gravador morto**, **ffmpeg morto**, acervo de antes intacto (sha256).
- Mede também os fatos do desenho: a linha de comando do ffmpeg **não** carrega a pasta da instalação (medido) e o **pai é o gravador** (medido).
- Verde **na bancada** (o aceite do dono) com Cam1 e Radar gravando: zero processo da versão anterior **incluindo ffmpeg**, sem freio, **paths das duas câmeras ready**, blocos novos gerados pelo app novo.

### F11.4 (P1) — Prova NEGATIVA: ffmpeg de outra instalação / outro usuário não se toca
- `tests/test-103-o-neto-ffmpeg-e-encerrado.py`: o ffmpeg filho do gravador **encerrado** morre; o ffmpeg de **outra pasta**, com o **mesmo nome** e **sem** os sinais, **fica vivo**; o ffmpeg **de outro usuário** fica vivo; o ffmpeg **sem identidade provada** cai em **dúvida** (declarado) e **não** é encerrado.
- O caso negativo roda **de verdade** (processos reais), não a olho.

### F11.5 (P1) — Painel: nomear as fontes no card
- `bordo/index.html`: o card de gravação nomeia as fontes do denominador (**Cam1 + Radar**) e marca cada fonte com o **estado medido** — **gravando**, **parada (com motivo)** ou **INCERTA** (órfão segurando o dispositivo ou dúvida declarada), nunca "parada" quando o dispositivo pode estar preso por órfão. Nada de "1 gravando" com o radar gerando bloco por órfão. Rótulo/estado confuso = defeito (ordem do dono).
- Prova: `tests/test-102` estendido (DOM renderizado) — o card nomeia as fontes e o estado do radar bate com o medido.

### F11.6 (P0, fecha) — Release e aceite
- `VERSION`/`desktop/package.json` = **0.92.0**; nota `NOTAS["0.92.0"]` com o defeito medido e o que muda.
- Ordem: código → provas verdes → **commit no `main`** → build → **verificação no pacote** → **release validada** (4 assets `uploaded`, `digest` = hash local) → **aceite na bancada por Muse** (por cima, Cam1 + Radar gravando).
- A bancada **não é mexida** por nós: os órfãos seguem gravando até a corrigida chegar.

---

## 5. Provas da fase (o que fecha cada uma)

| prova | o que mede | fase |
|---|---|---|
| `prova/prova-neto-ffmpeg-orfao.py` | vermelho na 0.91.0 (ffmpeg neto vivo depois da instalação) e verde na corrigida; pai = gravador medido; argv sem a pasta da instalação medido; acervo por sha256 | F11.1/F11.3 |
| `tests/test-103-...` (nova) | neto encerrado por pai registrado/executável/pasta de blocos; **negativos** rodando (outra pasta, outro usuário, sem identidade → dúvida) | F11.1/F11.4 |
| `tests/test-101-...` (estender) | o app identifica ffmpeg órfão com identidade provada; sem os sinais → dúvida + **sem freio por I/O** | F11.2 |
| `tests/test-102-...` (estender) | card nomeia as fontes (Cam1 + Radar) e o estado do radar bate com o medido; **órfão em dúvida com dispositivo preso → estado INCERTO + alerta nomeado** (não "parado") | F11.2/F11.5 |
| regressões | `test-099`, `test-100`, `test-090/091/093`, escolha-do-disco, gravação-contínua-do-radar — sem quebra | F11.6 |

## 6. Fora do escopo (não misturar)
- **D15** (401 na instalação migrada) e as dívidas **D-074-1** (19 vermelhos), **D-074-3**, **D-074-4** (colisão do robocopy), **D-074-5** (`ERRO 32` na reserva).
- O **denominador "0 de 2"** não é defeito de contagem: só o **rótulo/estado** (F11.5).
- Não se mexe na bancada: o aceite é com os órfãos que lá estão.

## 7. Status
- **Aguardando `aprovado` do dono** para começar pela **F11.1 (P0)**. Nada de código de produção antes disso (regra Reversa).
