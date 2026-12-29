# 074 — o disco que lota e o vivo que não sobe (cota, acervo, freio, /api/bordo, IDLO)

**Pedido (dono, 28/12/2026, verbatim):** *"incidente real no PC de captura/bancada (DESKTOP-78DSH57, app de bordo
v0.74.0) em 28/12/2026. Entra pelo Reversa antes de codar, um executor só (você), Muse revisa/prova. Não mistura
com a D15, que segue aguardando aprovado separado do Alexandre."*
**Regras da casa (verbatim):** *"Reversa primeiro: requirements, clarify, plano, actions e checkpoint do Alexandre
antes de código de produção. Prova vermelha reproduzindo cada defeito antes da correção, verde depois, regressões
da 073 sem quebra. Release só depois de validado nos testes, no GitHub, nunca instalador solto. Commit sozinho,
depois push sozinho. Escopo aprovado não se fatia sem palavra do Alexandre."*
**Evidência medida (toda por arquivo:linha):** `evidencia/incidente-28-12-medido.md`.
**Plano:** `plano-disco-e-vivo.md` (+ `.html`) · **Actions:** `actions.md` · **Roadmap:** `roadmap.md`.
**Rodada:** 074 · base `main` = `e572a10` (0.87.3 publicada; a bancada do incidente está na **0.74.0**).

## Estado atual, MEDIDO (antes desta rodada — nada aqui é relato)

| Fato | Medição (ferramenta) |
|---|---|
| A cota de 50 GB é aplicada **por câmera**, não pelo total | `gravacao_continua.resumo()` soma só a câmera (`blocos(nome)`) e calcula `cota_usada_pct` sobre a cota única do admin — `ground/gravacao_continua.py:1301-1305,1325`; `manter_anel()` compara `sum(b["bytes"] for b in blocos())` (câmera corrente) com `cota_bytes()` — `:1428-1432`; a pasta plana do radar e `blocos/<cam>` são pastas DIFERENTES — `pasta_dos_blocos()` `:950-960` |
| Na máquina do incidente a cota "respeitada" somou 95,82 GB com 2 câmeras de 50 GB | medido por Muse via SSH (não é relato): plano do radar 45,3 GB + `blocos/cam-…37f` 50,54 GB; painel admin mostrava 45,4 GB de 50 GB |
| Trocar a pasta de gravação abandona o acervo antigo **em silêncio** | `PASTA_ANTIGA_DO_ACERVO = RAIZ/"ground"/"hd"` (`:715`) é a ÚNICA pasta migrada (`migrar_acervo_antigo()` `:741-786`, chamada em `:1599`); a pasta padrão de 0.34.0 em diante é `%LOCALAPPDATA%\LECSOR\hd` (`_pasta_do_acervo()` `:699-712`) e **não** tem migração, expurgo nem aviso quando o admin aponta para outra pasta — 85,74 GB / 8.974 arquivos (30/11–07/12) ficaram fora da cota, fora do painel e sem alerta |
| Disco cheio **não** faz o anel reagir enquanto a cota por câmera "está ok" | `manter_anel()` só apaga quando `uso.free < reserva_bytes()` (512 MB, `:1585-1589`) ou acima da cota — e a cota é da câmera; com `reserva` respeitada e cota não estourada ele **retorna sem apagar** (`:1426-1432`) |
| Gravador morrendo calado + fragmentos: o laço reergue o ffmpeg **sem freio** | laço `:1615-1623` (`if proc is None or proc.poll() is not None: manter_anel(); proc = gravar()`), espera fixa de 2 s (`:1632`), sem backoff, sem contador de falhas e sem erro nomeado na tela; 24.012 fragmentos < 100 KB medidos entre 26 e 28/12 |
| Falha de UM destino do `tee` não é declarada | `especificacao_do_tee()` põe o bloco do HD como PRIMEIRO destino e o relé SRT como segundo, sem `onfail` — `:1470-1493` |
| Uma requisição `/api/bordo` varre o HD **3× com 2 câmeras** | `_processos_do_bordo()` (`api.py:9722-9786`) chama `_gravacoes_do_bordo()` (1× por câmera, `:9792-9821`), `_gravacao_do_bordo()` (`:9835-9840`) chama `resumo()` do radar, e `_resumo_do_bordo()` (`:9957-10025`) chama `_gravacoes_do_bordo()` **de novo** (`:10020`) |
| Cada `resumo()` varre o HD **4×** | medido com contador no `blocos()`: `resumo('radar')` → 4 chamadas (direta + dentro de `indice()` `:778-798` + as de `bloco_ilegivel()`/`trechos_do_acervo()`) |
| `/api/bordo` com acervo do tamanho do incidente: **11,86 s medidos** | probe com acervo simulado 24.012 + 1.200 blocos (o tamanho real da máquina), 2 câmeras ligadas: `blocos('radar')` 1,97 s · `resumo('radar')` **4,41 s** · `resumo('cam-37f')` 2,20 s · as três chamadas de UMA requisição **11,86 s** (mínimo de 3 execuções, disco local rápido e sem o I/O error da máquina real) — `prova/probe-api-bordo-custo.py` |
| "Sem medidas de saúde ainda" **já está corrigido no `main`** e a bancada está velha | `git show v0.74.0:bordo/index.html | grep -c idadeTexto` = **0** e o `_resumo_do_bordo` de v0.74.0 **não** usa `classificar_saude`; no `main` o `_resumo_do_bordo` classifica (`api.py:9970-9985`) e o front usa `idadeTexto()` (`bordo/index.html`) — provado em teste pela D14 (`tests/test-088-…`, verde) |
| A divergência de ID (IDLO) já é declarada **no bordo**, mas ninguém filtra a grade do terra | `agente_de_ordens.py:392-430` (`_declarar_divergencia`, `TTL_DIVERGENCIA_S=600` `:401`), `:538-560` (pula e declara), `:613-614` (o estado contado ao terra carrega `divergencia`); a lista `publicadas` nasce na varredura (`varredura_do_bordo.py:194,213`) e aparece **no front do bordo** (`bordo/index.html:464-465,514`) — grep por `publicadas` não acha **nenhum** consumidor no lado terra |

## Requisitos

- **C1** — A cota vale para o **TOTAL gravado na pasta escolhida**, somando **todas** as câmeras; o painel mostra o
  total contra a cota. Duas câmeras com cota de 50 GB nunca podem somar 95 GB.
- **C2** — Trocar a pasta de gravação **não abandona acervo antigo em silêncio**: ou migra, ou expurga com registro,
  ou alerta no painel/admin com tamanho e caminho até o dono decidir.
- **C3** — Acervo fora da cota **nunca** lota o disco sem aviso: alerta de disco antes de lotar (painel do bordo +
  admin, por embarcação) e o anel de retenção acompanha o **ritmo de escrita** (apagar um bloco por chamada não
  basta se a escrita é mais rápida).
- **C4** — Gravador com disco cheio ou SRT recusando **não** gera milhares de fragmentos nem morre calado: freio
  com backoff, erro nomeado na tela e no log, e falha de **um** destino do `tee` não pode matar a gravação local
  sem declarar.
- **C5** — `/api/bordo` responde em **tempo de tela** (meta: < 2 s nesta máquina com o acervo atual), **sem**
  varredura repetida por câmera a cada chamada; prova com acervo grande simulado, não só com pasta vazia.
- **C6** — "Sem medidas de saúde ainda" com gravador operando: ou a medida existe e a tela mostra, ou o motivo
  aparece **nomeado**. (Conferir primeiro a D14 — declarar com evidência o que já está corrigido.)
- **C7** — Alinhamento de IDs terra×bordo (**IDLO**): a grade pede só câmera que **existe e está publicada**; a
  divergência aparece **nomeada na tela do terra** antes do timer.
- **C8** — "conectando" **nunca** conta sessão sem **vivo medido** no mediamtx.
- **C9** — Prova **vermelha** de cada defeito antes da correção e **verde** depois; as provas da 073 seguem sem
  quebra; aceite na máquina real (PC de captura com as duas câmeras gravando, painel abrindo sem "conferindo…"
  eterno, cota total conferindo com o disco e simulação de disco enchendo gerando alerta antes de lotar).


## C10–C12 (adendo aprovado em 28/12/2026 — QuickSync)
- **C10** — Timeout da sonda **não** é "QuickSync indisponível": a sonda faz **retry com backoff** e só
  declara o hardware fora com **erro real e repetido**, nomeado no log.
- **C11** — Antes de **recusar envio por teto**, o bordo **re-sonda** o hardware; o teto do software só vale
  com o hardware realmente fora.
- **C12** — A **tela do bordo** e a **recusa por teto** declaram **encoder vigente** (QuickSync ou software),
  **motivo da queda** (se houver) e **teto vigente** — "teto de 2" nunca aparece sem explicação.

## Defeitos medidos no ACEITE da 0.88.0 (Muse, 28/12/2026 12:41) — conserto DESTA rodada

| # | defeito | medição que o sustenta | estado |
|---|---|---|---|
| 1 | **A instalacao apagou as gravacoes** (P0): a pasta escolhida fica dentro da pasta do aplicativo e o instalador substitui a pasta inteira | medido na bancada: `resources/servidor/ground/hd` foi substituido, os ~19 GB de blocos de 26-28/12 sumiram e o acervo recomecou as 12:41 ("75,2 MB desde 28/12 12:41:46"); no codigo — `definir_escolha()` grava `pasta = RAIZ / "ground" / "hd"` quando a escolha vem **sem disco** (`ground/gravacao_continua.py:636`), `PASTA_ANTIGA_DO_ACERVO = RAIZ/"ground"/"hd"` (`:715-718`), `migrar_acervo_antigo()` so' move `bloco-*.mp4` e so' com `LECSOR_MIGRAR_ACERVO_ANTIGO=1` (`:741-786`), e `extraResources` copia `../ground` para `servidor/ground` (`desktop/package.json:57-58`) — o NSIS substitui `$INSTDIR` | **aberto** |
| 2 | **O texto do encoder esta' no lugar errado** (P0): *"encoder vigente: QuickSync (hardware) — teto de 6 envio(s)…"* aparece solto em verde entre os cards, quebrando a grade | foto do dono 28/12 12:48; no codigo — a linha nasce em `painel.appendChild(encLinha)` com `className='fraco'` e `style.color=#7ee2a8`, FORA de qualquer card (`bordo/index.html:1123-1133`) | **aberto** |
| 3 | **"Maquina em atencao" sem motivo nomeado** (registro, nao P0): ponto verde e nada transmitindo, sem dizer o por que^ | `bordo/index.html:894-908` — o titulo do card sai de `estado` (`atencao`/`alerta` -> "Maquina em atencao") e **nenhum motivo** e' escrito na mesma linha; o tom do ponto vem de `TOM_DO_ESTADO` (`:847`) | **aberto** |

## Requisitos do aceite (RN-10 a RN-15)

- **RN-10** — O acervo nasce e permanece **FORA da pasta do aplicativo** por padrao. A pasta padrao e'
  `%LOCALAPPDATA%\LECSOR\hd` (`_pasta_do_acervo()`, `:702-712`) e a escolha do admin **nunca** aponta para dentro
  da instalacao.
- **RN-11** — `definir_escolha()` **recusa com motivo nomeado** qualquer pasta que caia dentro da pasta do
  aplicativo ou da pasta de recursos do pacote (hoje cai no `else: pasta = RAIZ/"ground"/"hd"`, `:636`).
- **RN-12** — O **instalador preserva acervo existente**: nenhum caminho do instalador/pacote pode apagar
  `ground/hd` nem a pasta escolhida; se houver acervo dentro da pasta do app, o boot **alerta** (074/RN-02) e a
  **migracao declarada** (`LECSOR_MIGRAR_ACERVO_ANTIGO=1`) move bloco a bloco **sem perder nenhum** — a lista de
  arquivos migrados e' hoje so' `bloco-*.mp4` (`:766-786`) e passa a cobrir tudo o que o acervo tem (indice,
  subpastas por camera, `config.json` fora do pacote).
- **RN-13** — O **encoder vigente e o teto vigente** ficam **dentro de um card** (card proprio ou o card de
  transmissao), no mesmo padrao visual dos demais tiles; nao ha' texto solto no `painel`.
- **RN-14** — "Maquina em atencao" **nomeia o motivo na mesma linha** (o que esta' em atencao e por que^); sem
  motivo medido, o estado nao e' "atencao" e a tela diz `Estado nao medido`.
- **RN-15** — Prova de tela **no pacote instalado** (nao so' marca no HTML): encoder/teto dentro do card e o
  motivo da atencao escritos, medidos no pacote da release, com print/anexo da bancada.

## Aceite desta correcao (dono, verbatim)
*"release nova pelo GitHub so' validada, e o aceite refeito na bancada instalando por cima da 0.88.0 com blocos
presentes"* — ou seja: instalar a release nova **por cima** de uma bancada que TEM blocos e medir que os MESMOS
blocos (datas e tamanhos) continuam la'.

## Defeito medido no ACEITE da 0.89.0 (Muse, 28/12/2026 13:55) — conserto DESTA rodada (Fase 9)

| # | defeito | medição que a sustenta | estado |
|---|---|---|---|
| 4 | **O instalador apaga o acervo ANTES de o app subir** (P0): a migracao da Fase 8 roda na subida do app, e o instalador substitui a pasta do aplicativo antes disso | bancada: **138 blocos / 1,01 GB** em `resources/servidor/ground/hd` antes; **zero blocos** na pasta antiga, pasta nova vazia, `gravacao_total` zerado e gravador da Cam1 **em freio por erro de I/O** depois de instalar a 0.89.0 por cima. No codigo: `migrar_acervo_antigo()` e' chamada pelo APP (`ground/gravacao_continua.py:787`) e o instalador NSIS substitui `$INSTDIR` antes de qualquer codigo Python rodar; a escolha mora DENTRO do pacote por padrao (`_config_do_hd()` -> `RAIZ/ground/hd/config.json`, `:537-542`) | **aberto** |

## Requisitos do aceite da 0.89.0 (RN-16 a RN-20)

- **RN-16** — O **instalador** preserva: antes de substituir a pasta do aplicativo, se existir
  `<app>/resources/servidor/ground/hd` com blocos, ele MOVE esse acervo para fora da pasta do app
  (`%LOCALAPPDATA%\LECSOR\hd`) e **so' entao** instala. **Nunca apaga bloco em atualizacao, em nenhuma
  versao de origem.**
- **RN-17** — O **app**, na subida, encontra o acervo preservado, **aponta a escolha para ele** e **declara no
  painel e no log quantos blocos foram preservados na atualizacao**.
- **RN-18** — A escolha (`config.json`) deixa de morar dentro do pacote: passa para a pasta do usuario
  (`%LOCALAPPDATA%\LECSOR\hd-config.json`), com o caminho antigo lido como resgate.
- **RN-19** — `diretorio()` **nunca** aponta para dentro da instalacao: se a escolha cair la' (ou nao existir
  mais), o app usa o acervo preservado / a pasta do usuario — e' o que evita o **freio por erro de I/O** depois
  da atualizacao.
- **RN-20** — **Prova de verdade, nao simulada**: instalar a versao nova **POR CIMA** de uma instalacao com
  blocos presentes e medir os **mesmos blocos** (nomes e tamanhos) depois. **Vermelho na 0.89.0 atual, verde na
  corrigida.** Prova de migracao em processo separado **nao** fecha o item. Depois de instalar por cima: **Cam1
  e Radar gravando, sem freio**.

## Defeito medido no ACEITE da 0.92.0 (Muse, 29/12/2026 09:49) — conserto DESTA rodada (Fase 12)

**O que passou:** o instalador encerrou **14 processos** da arvore, **0 ainda vivos**; os ffmpeg orfaos (pids
**40332** e **38332**) **nao existem mais**; **acervo preservado, 2.214 blocos**.

| # | defeito | medicao que o sustenta | estado |
|---|---|---|---|
| 1 | **Duvida sem processo nenhum** — estado GRAVACAO INCERTA, `orfaos-em-duvida`, com **pid VAZIO no texto**, e o gravador novo **nao subiu**: *"a duvida falsa travou a gravacao que os orfaos mantinham"* | bancada 29/12 09:49 (Muse + fotos do dono); causa medida nesta maquina: `segura_o_dispositivo` fica True por processo **ja' encerrado** (`gravacao_continua.py:1218-1219`) e `presos` **nao** lista os provados (`:1220-1222`) | aberto |
| 2 | **O irmao da MESMA versao e' tratado como orfao da versao anterior** — o gravador de uma camera encerra o **encoder da outra** | sonda `f12-diagnostico.py` (29/12 09:56): `provados: [(62568, 62516, {pai_registrado: True, pasta_de_blocos: True})]` → log `1 ffmpeg neto(s) da versao anterior encerrado(s) (pid 62568)`; `pasta_de_blocos` do radar (`diretorio()`) e' prefixo de `diretorio()/blocos/cam1` (`:1090`, `:1440-1459`); nao existe verificacao de VERSAO em nenhum ponto | aberto |
| 3 | **INCERTO e' terminal** — nao ha re-medicao nem recuperacao; o gravador fica fora ate' reiniciar | `gravacao_continua.py:2505-2514` (estado + `return 3`, sem laco de re-medida) | aberto |
| 4 | **Cam1 e Radar parados na API, so' um path no mediamtx, blocos novos pequenos e irregulares so' da Cam1, radar sem bloco novo** | bancada 29/12 09:49 | aberto |
| 5 | **Cards novos estouram a grade** (acervo preservado, gravacao incerta, orfaos): texto **cortado e sobreposto ao card vizinho** | fotos do dono **no pacote instalado**; causa: `.painel` `minmax(190px,1fr)` (`bordo/index.html:79`) + `.dash-kpi` flex **sem `min-width:0`** (`fronts/dashboard.css:35-36`) + pe' com caminho longo sem espaco e lista de pids (`bordo/index.html:1168-1172`, `:1194-1195`, `:1212-1216`) | aberto |

## Requisitos do aceite da 0.92.0 (RN-21 a RN-26)

- **RN-21** — **Duvida so' com processo MEDIDO**: item em `duvidas` exige **pid > 0 + processo vivo + hora de
  criacao medida** + o **sinal que gerou a duvida** nomeado. **Sem processo, nao ha' duvida e o gravador sobe.**
- **RN-22** — Duvida nascida de **registro/marcador** da instalacao anterior (pidfile, `arvore-encerrada.json`,
  `orfaos-da-atualizacao.json` antigo) e **nao** de processo vivo **expira** com a medicao de zero processo, e isso
  fica **declarado no log** — com o arquivo da duvida reescrito no mesmo passo.
- **RN-23** — **O irmao da mesma instalacao nunca e' orfao**: ficam fora do casamento o gravador irmao registrado
  nesta instalacao, a arvore do app que esta' subindo, e o sinal `pasta_de_blocos` **nao** casa a pasta de outra
  camera (o radar, de pasta plana, nao pode casar `blocos/<outra camera>/`).
- **RN-24** — `segura_o_dispositivo` so' e' **True** por processo **vivo**; processo que a propria subida ja'
  encerrou **nao** segura nada. Texto e log citam **pid medido** (nunca pid vazio).
- **RN-25** — **INCERTO nao e' terminal**: re-medição em **ciclo curto** e o gravador **sobe assim que o
  dispositivo estiver livre**, com a **transicao declarada** (log + estado por camera + painel).
- **RN-26** — **Cards sem estouro de texto na grade**, com **foto do painel NO PACOTE INSTALADO** como prova (nao
  marca no HTML).

## Defeito medido no ACEITE da 0.93.0 (Muse, 29/12/2026 10:40-10:42) — conserto da Fase 13

Operacao **APROVADA** (2 de 2 gravando com Cam1 e Radar nomeados, 2 paths ready, 2 ffmpeg novos do app novo, zero
orfao, blocos regulares das duas a cada minuto — radar ~9,0 MB, Cam1 ~6,0 MB —, acervo preservado com 2.318
blocos, cards sem estouro). **Residuo:** o card do gravador e o `/api/bordo` seguem dizendo **"gravador EM FREIO
(tentativa 2, espera 5.0s) — erro de I/O na gravacao (muxer)"** com as duas cameras gravando — o MESMO defeito de
estado mentiroso das rodadas anteriores, agora ao contrario (freio declarado como estado ATUAL quando e'
HISTORICO).

**Causa MEDIDA no codigo (0.93.0):** `ground/gravacao_continua.py:2732-2733` so' escreve `no ar` na **subida** e
**somente se `falhas == 0`**; `falhas` so' volta a zero quando o processo **MORRE** depois de viver >=
`VIDA_MINIMA_DO_GRAVADOR_S` (`:2712-2726`); com o gravador **VIVO e gravando** (o caso do aceite), `falhas`
**nunca** zera e o freio da tentativa anterior (`:2718`) fica colado como estado atual. Faltava a medida de "estou
gravando agora": o **bloco novo regular** da camera.

## Requisitos do aceite da 0.93.0 (RN-27 a RN-31)

- **RN-27** — O estado de **freio limpa por MEDIDA**: medido **bloco novo regular** da camera (nome casando
  `NOME_BLOCO`, `mtime > quando` do freio, tamanho na faixa do perfil vigente), o estado passa a **`no ar`** —
  sem depender de o processo ter morrido.
- **RN-28** — O freio e' **HISTORICO**, nunca estado atual: o texto declara **`no ar`** com a **hora da ultima
  falha** (e o motivo) como historico; a flag `freio` so' e' verdadeira quando **nao ha** bloco novo regular
  desde o freio.
- **RN-29** — **Estado POR CAMERA e nomeado**: `/api/bordo` e o painel mostram o estado de **cada** camera com o
  nome; **nunca** um freio global escondendo quem grava. Uma camera em freio **real** aparece em freio **nomeada**
  e a outra **gravando**.
- **RN-30** — **Bloco irregular NAO limpa** o freio (tamanho fora da faixa = ainda em freio; a medida exige
  REGULARIDADE, nao a existencia de qualquer arquivo).
- **RN-31** — Prova **vermelho->verde** (0.93.0 x corrigida) com **processos/blocos reais** na bancada, sem
  regressao em `test-100..105`, e release **so' validada** — entrando na **proxima** release (a bancada **segue
  gravando**, a ordem do dono diz que nao e' urgente a ponto de parar a bancada).

## Pedido do dono (29/12/2026 12:07, com foto dos graficos de saude do bordo) — Fase 14

Verbatim: *"passar o mouse sobre os gráficos e ver as informações daquele ponto"* — hover em qualquer ponto da
serie mostra **tooltip com horario do ponto e valor medido, na unidade do card** (CPU %, memoria %, disco %, rede
Mbps); **ponto destacado** no hover e **linha-guia vertical**; **funciona nos quatro cards e em qualquer grafico de
serie do painel que use o mesmo componente** (sem duplicar implementacao por card); **nao quebra a atualizacao
automatica** da tela (a tooltip nao some nem pula quando a serie atualiza; se o ponto sair da janela, a tooltip
fecha declarando isso ou acompanha o ponto); **toque em tela sensivel** (tocar e arrastar mostra o mesmo tooltip,
para tablet/TV). Prova no **pacote instalado**: foto/captura do tooltip aberto num ponto ANTIGO da serie, com
horario e valor conferindo com a medida daquele minuto; **vermelho antes, verde depois**.

**Medido no codigo hoje (o vermelho):** nao existe handler de hover/toque em nenhum grafico
(`grep mousemove|pointermove|touchstart|mouseenter` = 0 linhas) nem elemento de tooltip para os graficos
(`bordo/index.html`); a curva e' um componente unico `desenharCurva` (`bordo/index.html:1602`) alimentado por
`CURVAS` (cpu/mem/disco/rede_mbps, `:1572-1577`) e o redesenho faz `svg.innerHTML = ''` (`:1637`) a cada
`setInterval(carregarCurvas, 30000)` (`:1697`) — e' exatamente ai que uma tooltip ingenua sumiria. Cada ponto da
serie ja' traz `t` (ISO), `cpu`, `mem`, `disco`, `rede_mbps` (`ground/saude_do_bordo.py:570-578`).

## Requisitos do pedido (RN-32 a RN-37)

- **RN-32** — Hover em **qualquer ponto** da serie: tooltip com **horario do ponto** e **valor medido**, na
  **unidade do card** (CPU %, memoria %, disco %, rede Mbps).
- **RN-33** — **Ponto destacado** visualmente no hover **e linha-guia vertical** no grafico.
- **RN-34** — **Um componente so'**: os quatro cards e **qualquer grafico de serie do painel** que use o mesmo
  componente ganham o comportamento, **sem duplicar implementacao por card**.
- **RN-35** — **Nao quebra a atualizacao automatica**: a tooltip **nao some nem pula** quando a serie e'
  redesenhada; se o **ponto sair da janela**, a tooltip **fecha declarando isso** ou **acompanha o ponto** (nunca
  um valor que nao corresponde mais ao que esta' sob o cursor).
- **RN-36** — **Toque** (tablet/TV): **tocar e arrastar** mostra o **mesmo** tooltip, pelo **mesmo** caminho de
  codigo do mouse (Pointer Events), sem um segundo conjunto de handlers.
- **RN-37** — Prova no **pacote instalado**: captura do tooltip num **ponto antigo** da serie, com **horario e
  valor conferindo com a medida daquele minuto**; **vermelho antes, verde depois**.
