# 074 / Fase 10 — órfãos da versão anterior + texto solto na grade (28/12/2026)

**Aceite da 0.90.0 na bancada (Muse, 16:56):** acervo **APROVADO** bloco a bloco com hash igual; **OPERAÇÃO REPROVADA** por dois P0.
Defeito **A**: os dois `gravacao_continua.py` da 0.89.0 (13:56) sobreviveram como **órfãos**; o ffmpeg antigo do radar seguiu com o dispositivo e o gravador novo entrou em **FREIO** (tentativa 93, espera 120 s, erro de I/O no muxer morrendo em 2 s).
Defeito **B**: "acervo preservado na atualização" (verde) e "gravador EM FREIO" (vermelho) **soltos** entre os cards, e o card do encoder partido ("QuickSync (hardware) ao vivo").

## Causa, por `arquivo:linha`
- O gravador sobe por `subprocess.Popen` **desacoplado**: `ground/gravacao_continua.py:2146` (`gravar()`), re-spawn `:413`; identidade em `gravador[-<camera>].pid` (`:345-390`) apoiada em `ground/processos.py` (`criado_em` / `vivo` / `mesmo_processo`). O instalador encerrava só o `LECSOR.exe`: os filhos que rodam script **de dentro da pasta antiga** ficavam vivos.
- Painel: `bordo/index.html:1154-1158` (`avPr`, acervo preservado) e `:1168-1171` (`gLinha`, freio) criavam `div.fraco` **fora** do padrão `tile(...)`, indo direto no `painel`; o encoder (`:1177-1186`) partia rótulo e valor.

## O que foi feito
**F10.1 — o instalador encerra a ÁRVORE daquela instalação (`desktop/build/encerrar-arvore.ps1` + `desktop/build/installer.nsh`).**
- `customInit` chama `EncerrarArvoreDoApp` **antes** de preservar/substituir, para as **duas** pastas que o instalador pode usar (`$INSTDIR` e `$INSTDIR\${APP_FILENAME}`).
- Casamento **pela pasta da instalação na linha de comando** E **pelo usuário da instalação** (dono da pasta, via `Get-Acl`); dono **ilegível** não se toca (declara e segue) — nunca "todo python"/"todo ffmpeg". Processo de outra pasta/usuário na mesma máquina não é tocado.
- O script **não encerra a si mesmo** nem o comando que o chamou: a linha de comando da própria chamada cita a pasta (`-Pasta`) — MEDIDO na primeira execução, em que o PowerShell morreu junto antes de gravar o JSON (stdout vazio, sem arquivo).
- A **versão anterior** fica registrada em `%LOCALAPPDATA%\LECSOR\versao-anterior.txt`; o que foi encerrado em `arvore-encerrada.json` (+ linha no `log-preservacao.txt`).
- **ASCII puro de propósito nos dois arquivos**: o Windows PowerShell 5.1 lê `.ps1` sem BOM como ANSI e um caractere acentuado **dentro de uma string** parte o parser — MEDIDO (o `—` em `"dono ilegivel — NAO toquei"` virou erro de sintaxe e o instalador não encerrou nada). E o `-f` do PowerShell formata só o **último** pedaço quando a string é concatenada: a frase saía com `{0}`/`{1}` literais na tela. Medido e corrigido.

**F10.2 — o app encerra o órfão de outra versão antes de gravar (`ground/gravacao_continua.py`).**
- `orfaos_de_outra_versao()` exige os **três sinais**: (1) pid **registrado** num `gravador*.pid`; (2) hora de criação **conferindo** (`processos.mesmo_processo` — pid reciclado não passa); (3) linha de comando apontando para a pasta **desta** instalação. Faltando qualquer um: **não encerra** e declara a **dúvida** no log.
- `encerrar_orfaos_de_outra_versao()` roda na subida **antes** do nosso pidfile (senão o registro do órfão já teria sido sobrescrito) e declara **quantos e de que versão** eram, no log e em `orfaos-da-atualizacao.json`.
- Com processo preso, o gravador **não abre** sobre o dispositivo: declara o **freio com motivo nomeado** e sai (código 3) — nada de freio em laço por erro de I/O.
- `/api/bordo` publica `orfaos` e o painel mostra o **card** "Órfãos da versão anterior" (quantos + de que versão).

**F10.5 — nada de texto solto na grade (`bordo/index.html`).**
- "acervo preservado", "gravador em freio", "alerta de disco" e "acervo abandonado" viram **CARD no padrão `tile`**, dentro da grade (os `data-*` de identificação continuam).
- O card do encoder escreve a **frase única**: valor = encoder vigente; pé = "encoder vigente: … — teto de N envio(s) ao vivo ao mesmo tempo".

## Provas
| prova | o que mede | estado |
|---|---|---|
| `tests/test-100-o-instalador-encerra-a-arvore.py` | vermelho na 0.90.0 (fonte lida do git), verde na corrigida, ordem no `customInit`, casamento pasta+usuário, **caso negativo rodando**: pasta alvo morre, outra pasta com o mesmo nome fica viva | **VERDE** |
| `tests/test-101-o-orfao-da-versao-anterior-e-encerrado.py` | órfão provado é encerrado e declarado; **negativos**: hora que não confere e script de outra pasta ficam **vivos** em dúvida; processo sem pidfile nem é olhado; `rodar()` confere antes do pidfile e não grava sobre dispositivo preso | **VERDE** |
| `tests/test-102-o-texto-solto-vira-card.py` | painel **renderizado** (Chromium): **todo** filho direto do `#painel` é card, `div.fraco` = 0, os quatro avisos são card, encoder em frase única; print do painel | **VERDE** |
| `prova/prova-arvore-da-versao-anterior.py` (instalador REAL) | vermelho na 0.90.0 (2 processos vivos, sem `versao-anterior.txt`/`arvore-encerrada.json`/linha no log) e verde na corrigida (0 processos, 2 encerrados declarados, acervo por sha256) | **VERDE** |
| `tests/test-100` (caso 4b) | o processo que CHAMOU o script (o instalador com `/D=<alvo>`) não é encerrado; o órfão da mesma pasta é | **VERDE** |

Print da prova visual: `prova/f10-5-painel-em-cards.png` (17:0x, cards vestidos pelo `fronts/dashboard.css` medido — raio 11px, fundo rgb(17,26,46)).

## MEDIDO no PACOTE REAL — a atualização por cima, com a versão anterior VIVA (28–29/12/2026)
Ferramenta: `prova/prova-arvore-da-versao-anterior.py` (instala a versão anterior em silêncio num alvo limpo, semeia o acervo DENTRO da instalação, sobe DOIS processos cuja linha de comando aponta para a pasta daquela instalação + um de OUTRA pasta, instala a corrigida por cima e mede).

| medida | na 0.90.0 (vermelho) | na corrigida (verde) |
|---|---|---|
| processos da versão anterior depois da instalação | **2 vivos** (reproduz o defeito de 16:56) | **0** |
| processo de OUTRA pasta | vivo | vivo (não tocado) |
| `versao-anterior.txt` | **ausente** | `0.90.0` |
| `arvore-encerrada.json` | **ausente** | 2 pids encerrados, 0 fora do usuário |
| linha `ARVORE` no `log-preservacao.txt` | **ausente** | "…2 encerrado(s), 0 de outro usuario (nao tocado)" |
| acervo (2 blocos, nome/tamanho/sha256) | preservado | preservado, mesmo sha256 + `preservado-na-atualizacao.txt` (`robocopy_rc=1`) |

Três defeitos do PRÓPRIO conserto, medidos no pacote real e corrigidos (todos com prova):
1. **O instalador se encerrava**: a linha de comando dele carrega `/D=<alvo>` e casava a própria pasta — a instalação abortava no `customInit` (**rc=-1, acervo NÃO preservado**). O script agora fica fora da **cadeia de pais** (`$meusPids`), não só fora de si mesmo.
2. **As duas chamadas do instalador se sobrescreviam** (`$INSTDIR` e `$INSTDIR\${APP_FILENAME}`): o registro saía "0 casado(s)" com a árvore já encerrada. Agora o registro **SOMA** (campo `pastas`).
3. **A linha `ARVORE` não saía no log** pelo `FileOpen/FileWrite` do NSIS. Agora quem grava é o **próprio script** (`Add-Content`, parâmetro `-Log`).

## Pendente (do dono / da bancada)
- **F10.3 (P0)** — a parte de **máquina** está provada no pacote real (zero processo da versão anterior, acervo por sha256, declarações escritas). Falta o que só a bancada dá: **o app gravando as duas câmeras** (Cam1 + Radar) no momento da atualização por cima, o gravador no ar **sem freio** e os blocos NOVOS das duas câmeras — aceite por Muse.
- **F10.6 (P1)** — prova de tela **no pacote instalado** (foto/print do painel depois da atualização por cima), conferida pelo dono ou por Muse. O print acima é do painel do repositório, não do pacote instalado.
