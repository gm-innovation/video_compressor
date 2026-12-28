# 074 Fase 9 — o instalador que apagava o acervo (provas de codigo, vermelho → verde)

Data: 28/12/2026. Ordem do dono (verbatim, 28/12/2026): *"O INSTALADOR preserva o acervo: antes de substituir
a pasta do app, se existir resources/servidor/ground/hd com blocos, ele move/preserva esse acervo para fora da
pasta do app (%LOCALAPPDATA%/LECSOR/hd ou a pasta escolhida registrada) e só então instala. Nunca apagar bloco
em atualização, em nenhuma versão de origem. O app, na subida, encontra o acervo preservado, aponta a escolha
para ele e declara no painel/log quantos blocos foram preservados na atualização."*

## Por que a Fase 8 não bastou (a camada errada)

`test-097` provou a **migração do Python**, que roda na **subida do app** (`ground/gravacao_continua.py`,
`garantir()`). O instalador NSIS substitui `$INSTDIR` **antes** de qualquer código Python rodar
(`installer.nsi:87`, seção de instalação, contra `installer.nsi:72-73`, `customInit` no `.onInit`). Medido pelo
Muse na bancada em 28/12/2026 13:55: **138 blocos / 1,01 GB** em `resources/servidor/ground/hd` **antes** de
instalar a 0.89.0 por cima; **zero blocos** na pasta antiga, pasta nova fora do app **vazia**,
`gravacao_total` **zerado** e o gravador da **Cam1 em freio por erro de I/O** depois.

## O que foi escrito

| arquivo | o que faz |
|---|---|
| `desktop/build/installer.nsh` (novo) | `!macro customInit` → `PreservarAcervo`: `$INSTDIR\resources\servidor\ground\hd` (e `$INSTDIR\${APP_FILENAME}\resources\...`) movido com `robocopy /E /MOVE` para `%LOCALAPPDATA%\LECSOR\hd`; `Rename` como reserva; marcador `preservado-na-atualizacao.txt` (`de`, `para`, `arquivos_antes`, `arquivos_depois`); log `%LOCALAPPDATA%\LECSOR\log-preservacao.txt`. **Sem nenhuma remoção** (`RMDir`/`Delete` não existem no arquivo). |
| `desktop/package.json` | `nsis.include = "installer.nsh"` — o electron-builder compila o nsh no instalador (`packager.getResource(this.options.include, "installer.nsh")`). |
| `ground/gravacao_continua.py` | `preservado_na_atualizacao()` (lê o marcador, conta blocos/arquivos/bytes e devolve o texto declarado); `assumir_acervo_preservado()` (aponta a escolha para o acervo preservado, loga); `_config_do_hd()` passa a gravar a escolha em `%LOCALAPPDATA%\LECSOR\hd-config.json` (era `RAIZ/ground/hd/config.json`, **dentro** do pacote); `_ler_escolha()` resgata o `config.json` do acervo preservado; `diretorio()` nunca devolve caminho dentro da instalação (RN-19); `garantir()` chama o assumir na subida. |
| `ground/api.py:10030` | `/api/bordo` publica `acervo_preservado` junto do total gravado. |
| `bordo/index.html:1154` | linha `data-acervo-preservado` no painel: *"acervo preservado na atualização — N bloco(s) / M arquivo(s) (X GB) em <pasta> — nada foi apagado na atualização"*. |
| `tests/test-099-o-instalador-preserva-o-acervo.py` (novo, 27 provas) | mede o instalador **e** a subida do app, por `arquivo:linha` e com arquivos de verdade. |

## Prova vermelho → verde (código)

- **VERMELHO na 0.89.0** (código de `2de0921`, sem o conserto): `test-099` **14 falhas** + `AttributeError:
  module 'gravacao_continua' has no attribute 'preservado_na_atualizacao'` → `EXIT 1`. Log:
  `$LOCALAPPDATA/Temp/f9-vermelho-099.log`.
- **VERDE na corrigida**: `test-099` **27/27 OK, `EXIT 0`** — entre as provas: `customInit` (linha 73) antes da
  seção de instalação (linha 87); o nsh sem remoção; `CONFIG_DO_HD` fora do pacote; `preservado_na_atualizacao()`
  com **3 blocos / 5 arquivos / 6291686 bytes** (os mesmos nomes e tamanhos que estavam no acervo);
  `assumir_acervo_preservado()` apontando a escolha para o preservado com `origem=preservado-na-atualizacao` e a
  **cota 50 GB preservada**; `diretorio()` nunca dentro da instalação; sem marcador → `existe=False` e a escolha
  do admin intacta.

## O que falta para fechar (T117 restante e T118)

A prova que o dono exige — **instalar por cima, de verdade, com blocos presentes** e medir os mesmos blocos
(nomes e tamanhos) — e o aceite na bancada com Cam1 e Radar gravando sem freio.

## O que o `robocopy /MOVE` esconde — medido nesta máquina (28/12/2026, 15:45)

Sandbox em `%LOCALAPPDATA%\Temp\f9-rc-*`: origem é `<app>\resources\servidor\ground\hd` com blocos de
verdade, destino é `%LOCALAPPDATA%\LECSOR\hd`; depois de cada medição a pasta do app foi **apagada** (o que o
instalador faz) e o que sobrou foi contado por nome e tamanho.

| # | caso medido | resultado |
|---|---|---|
| 1 | **Código de saída do `robocopy /MOVE`** | **1 = sucesso** (não é 0!). Com 1 arquivo travado o código continua **1** — o código, sozinho, **não distingue** sucesso de falha parcial. Só erro fatal de destino dá ≥8 (destino impossível → **16**, `ERRO 3`). Por isso o nsh **não confia no código**: ele olha se a origem esvaziou (`IfFileExists "$R1\*.*"`) e renomeia o que sobrou como reserva. |
| 2 | **Colisão de nome no destino** | Mesmo nome, tamanhos diferentes → o bloco da **origem vence** e substitui o do destino (destino tinha 9 MB, ficou 1 MB = o da origem; nenhum duplicado, nenhuma cópia órfã). Mesmo nome **e mesmo tamanho** com o destino mais novo → o robocopy classifica "same", **não copia** e ainda assim remove o da origem: sobram os do destino (iguais) — **nada se perde**. |
| 3 | **Arquivo travado com o app aberto** | `ERRO 32 (0x00000020) ... O arquivo já está sendo usado por outro processo` na exclusão da origem, mas **exit = 1** e o arquivo **já foi copiado** para o destino (3 MB e 4 MB chegaram inteiros). A reserva do nsh (`move`/`Rename` da pasta que sobrou) **falha** com o arquivo travado (`0 dir(s) movido(s)`, exit 1) e só funciona depois que o handle fecha — o que sobra na origem é então a **segunda** cópia (a do destino é a que vale). |
| 4 | **Cena completa** (21 arquivos / 115.343.368 bytes, 1 colisão de nome, 1 travado) | Depois de o instalador apagar a pasta do app: **21 arquivos / 115.343.368 bytes no destino** — "blocos de ANTES que não chegaram com o MESMO nome e tamanho: **NENHUM**". |

**Resposta à pergunta do dono:** os blocos de antes aparecem depois com os **mesmos nomes e tamanhos** — inclusive
com colisão de nome no destino e com um bloco travado pelo app aberto; o que o `robocopy /MOVE` esconde é que o
**código de saída não serve como prova** (1 = sucesso *e* 1 = falha parcial), e é por isso que a prova do
instalador tem de medir a **contagem dos blocos no destino**, não o `exit code`.

## Suíte da área (12 provas, uma a uma, máquina ociosa, 28/12/2026)

`rc=0` em: `test-094` (`/api/bordo` em tempo de tela), `test-095` (id divergente na grade), `test-096` (a grade só
pede o publicado), `test-097` (instalador não apaga), `test-098` (encoder/atenção), `test-099` (esta rodada),
`test-062` (transmissão que cai), `test-acervo-continuo-anexa`, `test-acervo-fora-do-app`,
`test-catalogo-do-hd-guarda-o-acervo`, `test-091`/`test-092`/`test-093` (rodadas na primeira leva).

Dois vermelhos, os dois diagnosticados:

- `test-acervo-continuo-no-bordo.py` — **2 falhas IGUAIS na base `2de0921` e na árvore corrigida**
  ("com `apagar=False` o appender anexou o bloco que fechou (bloco-20261201-100004.ts)" e "e o indice cresceu"):
  **vermelho pré-existente, não é da F9** (registrado como D-074-3).
- `test-escolha-do-disco-e-cota-do-hd.py` — falhava porque provava o comportamento ANTIGO ("sem a variável, a
  escolha volta para a pasta do código"). A prova foi **atualizada para o requisito novo** (RN-18/RN-19) e volta a
  `rc=0`, provando que a escolha vai para a pasta do usuário e **nunca** para dentro do aplicativo.

## PROVA REAL (não simulada) — instalação POR CIMA, nesta máquina, com o instalador PUBLICADO (28/12/2026 16:05)

Artefato: **`LECSOR-0.89.0-x64.exe`** baixado do release **v0.89.0** (id `501134948`, asset `959511693`),
sha256 `a5723adb182fa4fe28cf64bf9974ad551cfb22432edcb2bf78d2d812d8622750` — o MESMO que o Muse instalou na
bancada. Alvo: `%LOCALAPPDATA%\Temp\f9real\app` (instalação real, `resources/servidor/VERSION` = `0.89.0`);
a pasta de acervo do usuário (`%LOCALAPPDATA%\LECSOR`) foi esvaziada ANTES, para a medida ser inequívoca.

### VERMELHO — a 0.89.0 por cima, com blocos presentes

| arquivo (dentro de `app\resources\servidor\ground\hd`) | bytes | sha256[:12] |
|---|---|---|
| `indice.json` | 126 | `4cb03970c84b` |
| `cam1/bloco-20261228-2000.mp4` | 5242878 | `11aa0675b7ff` |
| `cam1/bloco-20261228-2010.mp4` | 7340028 | `e8c2cf65ef3a` |
| `cam1/bloco-20261228-2040.mp4` | 13631484 | `5e800b41e6b1` |
| `radar/bloco-20261228-2020.mp4` | 9437184 | `c5199c3c200e` |
| `radar/bloco-20261228-2030.mp4` | 11534334 | `6c36367091ef` |

- ANTES: **6 arquivos / 47.186.034 bytes** dentro da pasta do aplicativo; `%LOCALAPPDATA%\LECSOR` **vazia**.
- Instalar a 0.89.0 **por cima** (`/S`): **exit 0**.
- DEPOIS: **0 arquivos** na pasta do aplicativo e **0 arquivos** na pasta do usuário → **6 de 6 blocos
  PERDIDOS**, `VERSION` = `0.89.0`, marcador `preservado-na-atualizacao.txt` **não existe**.
- É exatamente o que o Muse mediu na bancada (138 blocos / 1,01 GB → zero), reproduzido aqui com o pacote
  publicado: **o vermelho está medido na máquina, não simulado**.

O verde (a 0.90.0 corrigida por cima, com blocos presentes) entra abaixo quando o build estiver feito.

## 28/12/2026 — PROVA VERDE real (0.90.0) e a armadilha que ela pegou

Instalador `desktop/dist/LECSOR-0.90.0-x64.exe` (16:19, sha256 `45804e216066bde1a7e5cd004064c8bebbcf76387154026469ac489554c8e645`) rodado **POR CIMA** de uma
instalacao com acervo, com o alvo/cena do `prova/prova-instalacao-por-cima.py`:

| medicao | antes | depois |
|---|---|---|
| blocos em `<app>\resources\servidor\ground\hd` | 6 arquivos / 47.185.921 bytes | pasta do app ZERADA (o instalador substituiu, como sempre) |
| blocos em `%LOCALAPPDATA%\LECSOR\hd` | (nao existia) | **6 arquivos / 47.185.921 bytes** (`indice.json`, 2 da cam1, 2 do radar, + o `.mp4` de 13 MB) |
| marcador `preservado-na-atualizacao.txt` | — | **presente** — `na_atualizacao=1`, `de=<app>\...\hd`, `para=%LOCALAPPDATA%\LECSOR\hd`, `robocopy_rc=1` |
| `VERSION` instalada | 0.90.0 (por cima de 0.90.0) | 0.90.0 |

`[5] blocos de ANTES que NAO reapareceram (nome/tamanho/sha256): **0 de 6**` → `PROVA: VERDE — o acervo de antes aparece depois, com os mesmos nomes e tamanhos`.
Vermelho equivalente, medido com o instalador PUBLICADO da 0.89.0 (asset `959511693`, sha256 `a5723adb…`): **6 de 6 blocos perdidos**. Mesma cena, um reprova, o outro preserva.

### A armadilha que SO' a prova real pegou (e por que o nsh mudou)

A primeira tentativa da prova verde **TRAVOU o instalador**: ele ficou parado minutos dentro do `customInit`, com o acervo intacto na origem e
`%LOCALAPPDATA%\LECSOR\hd` ja' criada e VAZIA. Causa medida (`arquivo:linha`): o `customInit` contava arquivos com
`nsExec::ExecToStack 'cmd /c dir /b /s /a-d "$R1" | find /c /v ""'` e o **`find.exe` desta maquina pendura esperando o fim da entrada** —
medido direto na bancada: `cmd /c echo. | find /c /v ""` **nao retorna em 20 s**. O `nsExec` fica esperando o processo que nunca termina e o
instalador nao anda; a prova em codigo (`test-099`) passava, porque o `find` estava certo no papel.

Conserto (`desktop/build/installer.nsh`, provado no `test-099`):
- **nada de `dir`/`find` no instalador** — o codigo do nsh nao conta arquivo com eles (prova (6b) do `test-099`);
- o MOVE usa `"$SYSDIR\robocopy.exe"` (o binario do proprio Windows), nao `cmd /c robocopy`;
- **quem CONTA** os blocos preservados e' o APP, na subida, medindo a pasta de destino (`preservado_na_atualizacao()`), que e' exatamente o que o
  dono pediu ("o app, na subida, ... declara quantos blocos foram preservados na atualizacao");
- o marcador guarda o que o instalador sabe: `de`, `para`, `robocopy_rc`.

Observacao honesta da bancada: a **primeira** instalacao (alvo limpo, `/S /D=`) saiu com codigo `3221225477` (`0xC0000005`) e **sem `VERSION`** — a
instalacao por cima na mesma cena saiu `0` com `VERSION 0.90.0`. Fica registrado como esta' medido.

### Testes da area depois do conserto

`test-099-o-instalador-preserva-o-acervo.py` — **31 provas, VERDE** (inclui as 4 medicoes reais do `robocopy /MOVE` e a regra do `find`).
`test-escolha-do-disco-e-cota-do-hd.py` — verde (`_pasta_do_usuario()/"hd-config.json"`, `not _dentro_da_instalacao`).

## 28/12/2026 — build da release 0.90.0 e a prova verde no artefato CANÔNICO

Os 4 artefatos saíram do build com o `installer.nsh` corrigido (o build completo anterior, de 15:56, carregava o
nsh com `dir|find` e foi **superado**):

| artefato | tamanho | hora |
|---|---|---|
| `desktop/dist/unico/LECSOR-0.90.0-x64.exe` | 172.121.240 B | 16:31 |
| `desktop/dist/terra/LECSOR-Terra-0.90.0-x64.exe` | 172.121.047 B | 16:31 |
| `dist/terra-linux-amd64/lecsor-terra-0.90.0-linux-amd64.tar.gz` | 182.397.725 B | 16:32 |
| `dist/terra-windows/lecsor-terra-0.90.0-windows.zip` | 138.721.014 B | 16:33 |

`INSTALADORES_EXIT=0`, `TERRA_LINUX_EXIT=0`, `TERRA_WIN_EXIT=0` no `090-build2.log`.

**A prova por cima, rodada no exe CANÔNICO** (o que vai para o cliente): `desktop/dist/unico/LECSOR-0.90.0-x64.exe`,
172.121.240 bytes, sha256 `b9198a0adb61a5ae1d0bc1ea18508c2b7677e9e7f67eb8b5eaf66ac1011347c3` —
`[1] instalacao limpa: exit=0 | VERSION 0.90.0`; 6 blocos / 47.185.921 bytes antes na pasta do app; instalação por
cima `exit=0` com `VERSION 0.90.0`; **os 6 blocos em `%LOCALAPPDATA%\LECSOR\hd`**, marcador presente
(`na_atualizacao=1`, `de`/`para`/`robocopy_rc=1`); `blocos de ANTES que NAO reapareceram: 0 de 6` →
`PROVA: VERDE`. (O `exit=3221225477` da primeira tentativa de instalação limpa **não** se repetiu: agora `exit=0`.)

Nota honesta: `%LOCALAPPDATA%` (e a pasta `desktop/`) são os DESTA bancada de engenharia — a prova mede o
comportamento do instalador, não o acervo de cliente. O freio por I/O depois da atualização (Cam1 e Radar gravando,
sem freio) é do **aceite na bancada** (`DESKTOP-78DSH57`), com as câmeras de verdade.
