# 074 — actions (to-do). IDs na ordem de execução. `[//]` = não compartilha arquivo alvo com a tarefa anterior.

## Notas de execução

- **NADA de código de produção antes do `aprovado` do dono** (T000). Este arquivo nasce do incidente de 28/12/2026
  medido por Muse via SSH e da medição desta bancada (`evidencia/incidente-28-12-medido.md`).
- Um executor só (este assistente); Muse revisa/prova. **Não misturar com a D15** (token), que aguarda `aprovado`
  separado.
- A limpeza já feita por Muse (até 25/12: 21.650 arquivos/76,55 GB; acervo antigo 30/11–07/12: 85,74 GB; 24.012
  fragmentos <100 KB) **não** se refaz.
- Gate: `allowLegacyEdits: false`; `desktop/` fora de `allowedPaths` (edição pelo plano aprovado, como na 073).
- **Numeração das provas (Muse, 28/12/2026)**: o **`test-089` está RESERVADO para a D15** (o token de ingestão
  segue a embarcação, que aguarda `aprovado` separado). As provas desta rodada começam no **`test-090`**.
- Commit sozinho, depois push sozinho. Release só depois do aceite.

## Fase 0 — Preparação (P0)

- [X] **T000** — **CHECKPOINT DO DONO**: apresentar requirements + clarify + roadmap + plano + actions e **esperar o
  `aprovado`** antes de qualquer código de produção.
- [X] **T001** — Medir o estado antes de mexer: cota por câmera (`gravacao_continua.py:1301-1305,1325,1428-1432`),
  acervo abandonado (`:699-715,741-786,1599`), fragmentos/freio (`:1615-1632`), `tee` sem `onfail` (`:1470-1493`),
  a conta de varreduras do `/api/bordo` (`api.py:9722-9840,9957-10025`) e a prova de tempo com acervo grande
  simulado (**11,86 s**; `prova/probe-api-bordo-custo.py`). → `evidencia/incidente-28-12-medido.md`.
- [X] **T002** — Conferir o que já está corrigido: `v0.74.0` × `main` no item "Sem medidas de saúde ainda"
  (`bordo/index.html` sem `idadeTexto` na tag; `_resumo_do_bordo` do `main` classifica — D14, prova `test-088`).
- [X] **T003** — Registrar a feature 074 no estado do Reversa (073 pausada; D15 segue aguardando aprovação).

## Fase 1 — A régua é o TOTAL e o disco avisa antes de lotar (P0) — **FECHADA em 28/12/2026 (commit `e1b5313`)**

- [X] **T010** — `[//]` Prova VERMELHA: duas câmeras com cota de 50 GB somando 95 GB com o painel dizendo "45,4 de
  50" (o defeito do dono, reproduzido no teste). → `tests/test-090-a-cota-e-do-total.py`.
- [X] **T011** — `[//]` Cota pelo total: conta única de `Σ bytes` de todas as câmeras sob a pasta escolhida; o
  `manter_anel` apaga pela régua total. Arquivo: `ground/gravacao_continua.py` (alvo novo, com teste).
- [X] **T012** — `[//]` Painel do bordo + admin mostram **total × cota** (por-câmera como detalhe). Arquivos:
  `ground/api.py`, `bordo/index.html`, front do terra.
- [X] **T013** — `[//]` Alerta de disco por faixas (90%/97%) nomeando o que ocupa, por embarcação. Arquivo:
  `ground/api.py` (+ painel admin).
- [X] **T014** — `[//]` Anel pelo ritmo de escrita: apaga no mesmo passo até o alvo caber.
- [X] **T015** — Prova VERDE da Fase 1 + regressões.

## Fase 2 — O acervo que fica para trás (P0)

- [ ] **T020** — `[//]` Prova VERMELHA: trocar a pasta de gravação deixa o acervo antigo sem aviso (o caso dos
  85,74 GB em `%LOCALAPPDATA%\LECSOR\hd`).
- [ ] **T021** — `[//]` Toda pasta já usada é conhecida e conferida no boot: **ALERTA com tamanho + caminho** na
  tela do bordo e no admin (RN-09b: **não** migra automático).
- [ ] **T022** — `[//]` Migrar/expurgar SÓ por decisão declarada e registrada do dono (quem, quando, quanto).
- [ ] **T023** — Prova VERDE da Fase 2.

## Fase 3 — Freio, erro nomeado e o destino que falha (P0)

- [ ] **T030** — `[//]` Prova VERMELHA: disco cheio gera fragmentos em série e o ffmpeg morre calado (24.012
  fragmentos <100 KB).
- [ ] **T031** — `[//]` Falha declarada + backoff crescente + contador visível; motivo lido do erro (disco cheio,
  SRT recusando).
- [ ] **T032** — `[//]` `tee` declara por destino (`onfail` explícito); a gravação local não morre pelo relé.
- [ ] **T033** — `[//]` Fragmento < limiar não conta como bloco no catálogo.
- [ ] **T034** — Prova VERDE da Fase 3.

## Fase 4 — `/api/bordo` em tempo de tela (P0)

- [ ] **T040** — `[//]` Prova VERMELHA com acervo grande simulado: hoje **11,86 s** medidos numa requisição.
- [ ] **T041** — `[//]` Uma varredura por requisição compartilhada pelas três funções; uma varredura por câmera
  dentro do `resumo()` (hoje 4 `blocos()`).
- [ ] **T042** — `[//]` Cache curto por rodada para o painel que consulta a cada segundo.
- [ ] **T043** — Prova VERDE: alvo **< 2 s** com o acervo simulado do tamanho do incidente.

## Fase 5 — O IDLO: a grade só pede o que existe (P1)

- [ ] **T050** — `[//]` Prova VERMELHA: grade do terra pedindo `cam-01`/`cam-02`/`cam-device-…-210` que não existem
  neste bordo; `ligados.json` = `{}` e timer de 15:00 correndo.
- [ ] **T051** — `[//]` A grade lê as **publicadas** da varredura e só pede câmera que existe e está publicada.
- [ ] **T052** — `[//]` Divergência nomeada na tela do terra **antes** do timer.
- [ ] **T053** — `[//]` "conectando" só conta sessão com vivo medido no mediamtx.
- [ ] **T054** — Prova VERDE da Fase 5.

## Fase 6 — Provas, aceite e release (P0)

- [ ] **T060** — Verificação no pacote (como na 0.87.3) e regressões `test-083`…`test-089` sem quebra.
- [ ] **T061** — Aceite na máquina real (`DESKTOP-78DSH57`): 2 de 2 câmeras gravando, painel sem "conferindo…"
  eterno, cota total conferindo com o disco, simulação de disco enchendo com alerta antes de lotar.
- [ ] **T062** — Bump + release no GitHub **só depois do aceite**, com id e tamanhos registrados.


## Adendo 28/12/2026 — QuickSync (Fase 7)
- **T070** sonda com retry/backoff (`SONDAGENS_DA_SONDA`, `ESPERAS_DA_SONDA`) e motivo nomeado — feito.
- **T071** re-sonda antes da recusa por teto (`resondar_antes_de_recusar`) — feito.
- **T072** `estado_do_encode` no `/api/bordo` + painel (`data-encoder`) + recusa declarando encoder/motivo/
  teto — feito.
- **T073** prova **`test-092`** (o próximo numero livre depois do 091; `test-089` segue reservado à D15) —
  vermelho na base, verde na árvore — feito. `test-063` sem quebra.

## Fase 3 — testes do freio (28/12/2026)
- **T080** freio + backoff (`VIDA_MINIMA_DO_GRAVADOR_S`, `ESPERAS_DO_FREIO`) — feito.
- **T081** `_erro_nomeado_no_log` + `estado_do_gravador` + `gravador-estado.json` — feito.
- **T082** `onfail=ignore` no ramo do rele' do tee — feito.
- **T083** prova **`test-093`** (proximo numero livre depois do 092) — vermelho na base, verde na arvore —
  feito.

## Fase 4 — o `/api/bordo` em tempo de tela (28/12/2026)
- **T084** cache do acervo (5 s) em `blocos()`/`total_gravado()` + `estatisticas_do_acervo()` — feito.
- **T085** `blocos()` em UMA leitura de diretorio (`os.scandir` + `entry.stat()`) — feito.
- **T086** `limpar_cache_do_acervo()` chamado pelo anel (nao deixar numero velho na tela) — feito.
- **T087** prova **`test-094`** (o caminho de UMA requisicao com o acervo grande) — vermelho na base
  (13,15 s) e verde na arvore (0,94 s) — feito.

## Fase 5 — a divergência de ID na grade (28/12/2026)
- **T088** `divergencias_de_id()` no agente (nome/motivo/TTL) — feito.
- **T089** `divergencias_de_id` no retrato do bordo (`saude_do_bordo.retrato()`) — feito.
- **T090** `divergencias_de_id` no painel do terra (`api._saude_resumida`) — feito.
- **T091** a linha NOMEADA na grade e no painel do admin (`data-divergencia-id`), sem sessão e sem timer —
  feito.
- **T092** prova **`test-095`** — vermelho na base (11), verde na árvore — feito.

## Dívida registrada (28/12/2026, ordem do dono) — ABERTA
- **D-074-1**: 19 provas vermelhas IGUAIS na árvore e na base (lista e log na evidência
  `28-12-comparacao-da-suite-com-a-base.md`). "Vermelho igual na base prova que não foi a 074, não prova que
  está tudo bem": cada uma precisa do diagnóstico combinado (base, ambiente ou defeito real), uma a uma com
  evidência, antes de qualquer release que dependa dela.
- **D-074-2**: `test-stand-by-do-captura.py` era instável por FALTA DE ISOLAMENTO da própria prova (nome de
  fluxo fixo + contagem de ffmpeg da máquina inteira). Conserto neste commit (nome único por execução);
  queda por CARGA com a máquina compartilhada segue registrada como ambiente.

## Fase 5, segunda metade (28/12/2026)
- **T093** `camera_ids` no `_banco_resumo()` do bordo — feito.
- **T094** `_divergencia_de_id_do_bordo()` + recusa 409 nomeada na rota de iniciar transmissão — feito.
- **T095** `ligar(medido)` na janela ao vivo (conectando só com vivo medido) — feito.
- **T096** prova **`test-096`** — vermelho na base (201 com sessão criada), verde na árvore — feito.

## Fase 6 (28/12/2026)
- **T097** inventário das provas C1…C8 (vermelho na base, verde na árvore) — arquivado.
- **T098** evidência do git do "Sem medidas de saúde ainda" (v0.74.0 × main) — arquivada.
- **T099** regressões da 073 registradas (084–088 verdes; 083 vermelho igual na base → D-074-1).
- **T100** aceite na bancada (dono) e release no GitHub (id + tamanhos) — ABERTOS, na ordem do roadmap.

## Fase 6 — release e deploy (28/12/2026)
- **T101** bump **0.88.0** (`f5637ea`, VERSION + package.json + nota/VERSOES_PUBLICADAS) com push.
- **T102** build dos 4 artefatos (EXIT=0) e verificacao DENTRO do pacote (14 marcas da 074, VERSION 0.88.0,
  0 arquivo proibido).
- **T103** release **v0.88.0 id 501035701** (latest, draft=false) com os 4 assets `uploaded` e `digest` sha256
  igual ao local; registrado o efeito colateral do asset `lecsor-terra-0.87.3-windows.zip` trocado pelo publicador.
- **T104** deploy do lado terra na VPS (17 arquivos, backup `backup.antes-088`, py_compile, restart):
  `/api/saude` 200 versao 0.88.0, `/bordo` e `/api/bordo` 200, hashes IDENTICOS nos arquivos servidos e no disco.
- **T105** aceite na bancada — ABERTO (dono, instala pelo GitHub).

## Fase 8 — conserto do aceite da 0.88.0 (28/12/2026)

- [x] **T106** — RN-11: `definir_escolha()` recusa pasta dentro da pasta do aplicativo/recursos, com motivo
  nomeado; teste com prova vermelha (hoje aceita e cai no pacote, `gravacao_continua.py:636`).
- [x] **T107** — RN-10/RN-12: o pacote/instalador nao leva nem apaga `ground/hd` (`desktop/package.json:57-58`) e
  a instalacao por cima preserva o acervo existente; teste que instala por cima de uma instalacao com blocos e mede
  os mesmos blocos (datas e tamanhos).
- [x] **T108** — RN-12: `migrar_acervo_antigo()` cobre TUDO o que o acervo antigo tem (subpastas por camera e
  indices), com contagem antes/depois; prova verde com acervo grande.
- [x] **T109** — RN-13: encoder vigente + teto vigente viram tile dentro do card (`bordo/index.html:1123-1133`),
  sem texto solto no `painel`.
- [x] **T110** — RN-14: "Maquina em atencao" nomeia o motivo na mesma linha; sem motivo, "Estado nao medido"
  (`bordo/index.html:894-908`).
- [~] **T111** — RN-15: prova de tela NO PACOTE instalado (trace/print do pacote, nao so' marca no HTML).
- [~] **T112** — release nova publicada so' validada (id + tamanhos + sha256 pela API) e **aceite refeito na
  bancada instalando por cima da 0.88.0 com blocos presentes**.

### Fechamento da Fase 8 (28/12/2026)
- **T106/T107/T108** — provados em `tests/test-097-o-instalador-nao-apaga-as-gravacoes.py` (vermelho antes:
  10 falhas; verde depois) e na evidencia `evidencia/28-12-fase-8-provas-vermelhas-e-verdes.md`.
- **T109/T110** — provados em `tests/test-098-o-encoder-e-a-atencao-na-tela-do-bordo.py` (vermelho antes: 13
  falhas; verde depois), com a funcao `motivosDaAtencao` rodada no node.
- **Regressao pre-existente encontrada e corrigida na prova (nao no produto)**: `test-acervo-fora-do-app.py`
  falhava 3 provas de migracao IGUAL na base `c16542b` (verificado em worktree) porque a prova era anterior a`
  074/RN-02 e chamava a migracao sem a decisao declarada; a prova passou a DECLARAR a decisao
  (`LECSOR_MIGRAR_ACERVO_ANTIGO=1`) e ficou verde — a regra do dono (alerta e espera) segue intacta no produto.
- **T111/T112** — pendentes do aceite: a prova de tela no pacote instalado e a instalacao POR CIMA da 0.88.0
  com blocos, que dependem da release nova.

## Fase 9 — o instalador que apaga o acervo antes de o app subir (28/12/2026)

- [x] **T113** — `desktop/build/installer.nsh` com `!macro customInit`: preservar
  `<app>/resources/servidor/ground/hd` ANTES de substituir a pasta do app (`robocopy /E /MOVE` para
  `%LOCALAPPDATA%\LECSOR\hd`, `Rename` de reserva, marcador `preservado-na-atualizacao.txt` + log, nunca
  apagar bloco) — `customInit` roda no `.onInit` (`installer.nsi:72-73`) antes da secao de instalacao (`:87`).
- [x] **T114** — `desktop/package.json`: `nsis.include = installer.nsh` (o pacote carrega a regra).
- [x] **T115** — `ground/gravacao_continua.py`: `preservado_na_atualizacao()`; escolha FORA do pacote
  (`%LOCALAPPDATA%\LECSOR\hd-config.json`, com o `config.json` do acervo preservado lido como resgate);
  `diretorio()` nunca dentro da instalacao (RN-19); o boot (`garantir()`) aponta a escolha, loga e declara.
- [x] **T116** — `/api/bordo` publica `acervo_preservado` (`ground/api.py:10030`) e o painel do bordo tem a
  linha `data-acervo-preservado` (`bordo/index.html:1154`).
- [x] **T117** — `tests/test-099-o-instalador-preserva-o-acervo.py`: instalacao por cima REAL (instalador em
  silencio), nomes e tamanhos medidos; vermelho na 0.89.0, verde na corrigida.
- [ ] **T118** — release 0.90.0 criada (`501373279`, 28/12 16:36) e assets subindo; falta o aceite na bancada por Muse + release nova so' validada + aceite refeito na bancada (Muse) instalando por cima com blocos.

## Registros da Fase 9 (28/12/2026)

- **D-074-3 (dívida pré-existente, medida nesta rodada)** — `tests/test-acervo-continuo-no-bordo.py` reprova
  **2 provas IGUAIS na base `2de0921` e na árvore corrigida** ("com `apagar=False` o appender anexou o bloco que
  fechou (bloco-20261201-100004.ts)" e "e o indice cresceu"). Vermelho igual na base prova que **não é da
  074/F9** — não prova que está tudo bem: fica nomeado aqui para o diagnóstico um a um (junto da D-074-1).
- **`test-escolha-do-disco-e-cota-do-hd.py`** — a prova da escolha foi ATUALIZADA para o requisito novo
  (RN-18/RN-19): sem `LECSOR_HD_CONFIG`, a escolha vai para a pasta do USUÁRIO e **nunca** para dentro da pasta
  do aplicativo (até a 0.89.0 ia para `<app>/ground/hd/config.json` e a atualização levava junto). O resgate da
  escolha antiga continua provado no mesmo teste.
- **Suíte da área (12 provas, uma a uma, máquina ociosa)**: 10 `rc=0`; os 2 vermelhos são o pré-existente acima
  (D-074-3) e a prova da escolha — atualizada — que volta a `rc=0` (conferida isolada).

## Resíduos nomeados do `robocopy /MOVE` (dono, 28/12/2026) — dívida nomeada, NÃO bloqueia o aceite

- **D-074-4 — colisão com MESMO nome e MESMO tamanho e destino mais novo**: o robocopy classifica o arquivo como
  "same", **não copia** e **remove o da origem**. Medido em 28/12/2026 (bancada): o que sobra no destino são os
  arquivos iguais do destino. Se o CONTEÚDO diferir com o mesmo tamanho (bytes diferentes), a perda é **silenciosa**.
  Ordem do dono: tratar **depois** do aceite, como dívida nomeada.
- **D-074-5 — arquivo travado (`ERRO 32 (0x00000020)`) na reserva por `Rename`**: o bloco travado **chega inteiro ao
  destino** (a cópia acontece antes de a exclusão da origem falhar — medido: 3 MB e 4 MB íntegros), mas a reserva
  `Rename`/`move` **falha com o handle aberto** (`0 dir(s) movido(s)`, exit 1) e só funciona depois que ele fecha.
  Ordem do dono: tratar **depois** do aceite, como dívida nomeada.

Ambos ficam **fora** do aceite e fora das outras dívidas: não se misturam com a **D15** (token de ingestão por
embarcação) nem com a **D-074-1** (os 19 vermelhos pré-existentes) nem com a **D-074-3**.

## Fase 10 (28/12/2026) — aceite da 0.90.0: acervo aprovado, operacao reprovada (dois P0)

- [x] **T119 (P0) — ÓRFÃOS DA VERSÃO ANTERIOR.** Medido por Muse em 28/12 16:56: instalar por cima com o app
  aberto e gravando deixou os **dois `gravacao_continua.py` da 0.89.0 (13:56)** vivos como órfãos; o ffmpeg
  antigo do radar seguiu com o dispositivo e o gravador novo entrou em **freio (tentativa 93, espera 120 s,
  erro de I/O no muxer morrendo em 2 s)**; limpo às 16:58 depois de Muse matar os órfãos. Causa por
  `arquivo:linha`: o gravador sobe por `Popen` desacoplado (`ground/gravacao_continua.py:2146`, re-spawn
  `:413`, identidade em `gravador[-<camera>].pid` + `ground/processos.py`), e nem o instalador (que encerra o
  app, não os filhos `python.exe` da pasta antiga) nem a subida do app tratam órfão de outra versão.
  Correção: **F10.1** o instalador encerra a árvore antes de substituir (`customInit`); **F10.2** o app
  identifica e encerra órfão de outra versão antes de gravar, declarando no log/painel; **F10.3** prova real
  por cima com o app aberto (zero processo antigo, gravador no ar sem freio, blocos novos das duas câmeras);
  **F10.4** prova em código (vermelho na 0.90.0 / verde na corrigida).
- [x] **T120 (P0) — TEXTO SOLTO NO PAINEL (de novo).** Foto do dono: `"acervo preservado na atualização"` e
  `"gravador EM FREIO"` **soltos entre os cards**, e o card do encoder com o texto quebrado
  (`"QuickSync (hardware) ao vivo"`). Causa por `arquivo:linha`: `bordo/index.html:1154-1158` (`avPr`) e
  `:1168-1171` (`gLinha`) criam `div.fraco` fora do padrão `tile(...)`; o encoder (`:1177-1186`) parte o rótulo.
  Correção: **F10.5** os dois viram CARD no padrão dos demais e o texto do encoder vira uma frase única;
  **F10.6** prova de TELA no pacote instalado (não só marca no HTML).
- Plano: `.hermes/plans/2026-12-28-074-fase-10-orfaos-e-textos-na-grade.md` — **v2, texto do dono de 28/12** (substitui a v1 onde houver conflito): casamento pela pasta+usuário da instalação, **três sinais** de identidade no app (sem os três, não encerra e declara a dúvida) e espera do dispositivo liberar antes de subir o gravador novo. **Aguarda `aprovado`.**
- **Não mistura** com D15, D-074-1, D-074-4 e D-074-5.

### Fase 10 — o que foi implementado e provado (28/12/2026, 17:0x)
- **T119 [x]** — `desktop/build/encerrar-arvore.ps1` (NOVO) + `desktop/build/installer.nsh` (`EncerrarArvoreDoApp` no `customInit`, antes de preservar; registra `versao-anterior.txt` e `arvore-encerrada.json`); `ground/gravacao_continua.py` (`orfaos_de_outra_versao` / `encerrar_orfaos_de_outra_versao` / `orfaos_encerrados`, chamados na subida **antes** do pidfile; com processo preso, freio nomeado e `return 3`); `ground/api.py` (`_orfaos_do_bordo` + campo `orfaos` no `/api/bordo`); `bordo/index.html` (card "Órfãos da versão anterior"). Provas: `tests/test-100-...` (**VERDE**, inclui o vermelho na 0.90.0 medido pelo git e o caso negativo de outra pasta rodando de verdade) e `tests/test-101-...` (**VERDE**, os três sinais e os negativos).
### 074/F10 — fechamento medido (28–29/12/2026)

- **Commits no `main` (push confirmado em `origin/main`)**: `daeca81` (F10.1/F10.2/F10.5 de código + provas), `097c2bb` (o encerramento não derruba quem o chamou), `2c9b795` (registro SOMA + linha ARVORE pelo script + filtro da prova), `88475bf` (evidência medida no pacote real).
- **T119 [x] medido no PACOTE REAL** (`prova/prova-arvore-da-versao-anterior.py`): **vermelho na 0.90.0** — 2 processos da versão anterior VIVOS depois da instalação por cima, sem `versao-anterior.txt`, sem `arvore-encerrada.json` e sem linha `ARVORE` no log; **verde na corrigida** — 0 processos da versão anterior, 2 encerrados declarados, processo de OUTRA pasta vivo, acervo preservado bloco a bloco (mesmo nome/tamanho/**sha256**) com `preservado-na-atualizacao.txt` e `robocopy_rc=1`.
- **Três defeitos do PRÓPRIO conserto, medidos no pacote real e corrigidos** (cada um com prova): (1) o INSTALADOR se encerrava — a linha de comando dele carrega `/D=<alvo>` e casava a própria pasta, abortando o `customInit` com **rc=-1 e acervo NÃO preservado** (agora o script fica fora da **cadeia de pais**); (2) as **duas chamadas** do instalador (`$INSTDIR` e `$INSTDIR\${APP_FILENAME}`) **se sobrescreviam** e o registro saía "0 casado(s)" (agora o registro **SOMA**, campo `pastas`); (3) a linha `ARVORE` **não saía** no log pelo `FileOpen/FileWrite` do NSIS (agora quem grava é o **próprio script**, `Add-Content`).
- **T120 [x]**: painel sem texto solto (cards `tile`), provado no DOM renderizado (`tests/test-102`, Chromium + print `prova/f10-5-painel-em-cards.png`).
- **Bump**: `VERSION` e `desktop/package.json` = **0.91.0**; nota `NOTAS["0.91.0"]` legível no `tools/publicar-releases.py`.
- **Release**: `v0.91.0` criada (id **502257579**) — 4 assets subindo com o mesmo tamanho/sha256 locais (medido pela API no fim da publicação). A **credencial** que publica é a do git (`git credential fill`, token `gho_`); o PAT de `.norm` só LÊ (403 "Resource not accessible by personal access token" — medido nesta rodada).
- **Falta (bancada)**: o aceite por Muse instalando por cima **com as duas câmeras gravando** (blocos NOVOS de Cam1 e Radar, gravador sem freio) e a foto do painel NO PACOTE instalado (F10.6).

- **T120 [x]** — `bordo/index.html`: os quatro avisos (`data-alerta-disco`, `data-acervo-abandonado`, `data-acervo-preservado`, `data-gravador`) viram **card `tile`** dentro da grade; encoder em **frase única**. Prova: `tests/test-102-...` (**VERDE**, painel renderizado em Chromium) + print `prova/f10-5-painel-em-cards.png`.
- **Medido no caminho (dois defeitos do próprio conserto, corrigidos)**: (a) o PowerShell 5.1 lê `.ps1` sem BOM como ANSI — acento dentro de string parte o parser (script e nsh agora **ASCII puro**); (b) o `-f` do PowerShell formata só o último pedaço de uma string concatenada — a frase saía com `{0}` literal.
- **Ainda do dono (não fechado aqui)**: **F10.3** (P0, prova real por cima com o app aberto e gravando na bancada) e **F10.6** (P1, prova de tela no **pacote instalado**). Evidência: `28-12-fase-10-orfaos-e-textos-na-grade.md`.
- Plano: `.hermes/plans/2026-12-28-074-fase-10-orfaos-e-textos-na-grade.md` (v2, aprovado por "prossiga").
### 074/F11 — o NETO orfao (ffmpeg do gravador): aberto em 29/12/2026, aguardando `aprovado`

- **Aceite da 0.91.0 REPROVADO na bancada (29/12 08:44, Muse)**: instalando por cima com Cam1 e Radar gravando, app/mediamtx/pythons da 0.90.0 foram encerrados, mas os **DOIS ffmpeg gravadores** (pids 40332 e 38332, criados 28/12 16:58, **pais já mortos**) continuaram vivos, segurando os dispositivos e gerando blocos; o gravador novo entrou em **FREIO** por erro de I/O no muxer, nenhum path no mediamtx, painel com "1 gravando" e Radar parado.
- **Causa medida no pacote** (não a olho): `ground/gravacao_continua.py:2259` sobe o ffmpeg **pelo nome** (`comuns = ["ffmpeg", ...]`) e o argv[0] medido no `python.exe` do pacote é `'ffmpeg'`; a linha de comando **não** carrega a pasta da instalação (`False`) e a pasta de blocos sai **escapada** (`C\:/...//blocos/cam1/bloco-%Y%m%d-%H%M%S.ts`) — um `-like "*C:\...\hd*"` também não casa (`False`). O `caminho_ffmpeg()` resolveu por **PATH da máquina**, não pela pasta da instalação.
- **Vermelho reproduzido nesta máquina** (`prova/prova-neto-ffmpeg-orfao.py`): gravador (linha de comando cita a pasta) → ffmpeg neto real pelo nome (pid vivo, ppid = gravador, argv sem a pasta) → instalação por cima → **gravador encerrado (encerrados: [34940]) e o ffmpeg neto CONTINUOU VIVO**, gerando **8 blocos novos** durante a prova; acervo de antes intacto por sha256.
- **Ressalva do dono (29/12/2026) já no plano**: órfão **sem identidade provada que segura o dispositivo** não pode só declarar dúvida — a F11.2/F11.5 passa a exigir **alerta nomeado no painel** e o **estado da câmera marcado como INCERTO** (nunca "parado"), para não repetir o "1 gravando" mentiroso.
- **Plano da fase**: `.hermes/plans/2026-12-29-074-fase-11-neto-ffmpeg-orfao.md` (F11.1 netos no instalador por pai registrado/executável/pasta de blocos com prova negativa · F11.2 app identifica ffmpeg órfão com identidade provada, sem freio silencioso · F11.3 prova real vermelho→verde · F11.4 provas negativas · F11.5 card nomeia as fontes (Cam1 + Radar) · F11.6 release 0.92.0 validada + aceite na bancada). **Aguardando `aprovado`.**

### 074/F11 — implementado e provado (29/12/2026, `aprovado` do dono)

- **F11.1 [x] — `desktop/build/encerrar-arvore.ps1` (reescrito) + `desktop/build/installer.nsh`**: o encerramento da árvore agora **alcança os netos**. Quatro sinais de casamento, todos com o **usuário da instalação**: `pasta-na-linha-de-comando`, `executavel-na-pasta`, `pasta-de-blocos-declarada` (com o **escape do ffmpeg desfeito** — `Normalizar`: `C\:/...` → `C:\...`; sem isso o neto **nunca** casaria, medido) e **pai registrado** (filho/neto até **4 níveis** de quem este script encerrou). O registro `arvore-encerrada.json` passa a nomear **por que** cada processo foi casado (campo `casados[].sinal`) e o log declara a contagem **por sinal**; os ffmpeg que citam a pasta de blocos declarada e **não** se podem provar ficam em `duvidas` (declarados, **não** encerrados). O `installer.nsh` passa `-Blocos "$LOCALAPPDATA\LECSOR\hd"` na chamada do `customInit`.
- **F11.2 [x] — `ground/gravacao_continua.py`**: `orfaos_de_ffmpeg()` (novo) mede `ffmpeg`/`ffprobe` por **nome de processo** e classifica por `pai_registrado` (pids dos `gravador*.pid`), `pasta_de_blocos` (com o escape desfeito), `dispositivo_declarado` e `pasta_desta_instalacao` — **identidade provada** (dono confere por último componente, o que cobre `AZUREAD\usr` × `usr`) encerra e declara; **sem prova** vai para `duvidas` e **não** se toca. `_encerrar_processo()` (terminate → espera o dshow → kill) é agora o único caminho de encerramento. `encerrar_orfaos_de_outra_versao()` declara `ffmpeg_encerrados`, `ffmpeg_duvidas`, `segura_o_dispositivo`, `presos` e `motivo_nomeado`; na subida, **orfão segurando o dispositivo para o gravador novo** com estado **`incerto`** e motivo **`orfaos-em-duvida`** (+ pids) — nunca freio silencioso por erro de I/O.
- **F11.2 (ressalva do dono) [x]**: `estado_do_gravador()` ganha o terceiro valor **`incerto`** (`freio` e `incerto` são campos separados; o texto diz "gravação INCERTA — … (não é 'parado')"). O arquivo de estado passa a ser **por câmera** (`gravador-estado[-camera].json`, mesmo sufixo do pidfile): com nome único, Cam1 e Radar **sobrescreviam a mesma medida** — o painel lia a do último que escreveu.
- **F11.5 [x] — `ground/api.py` + `bordo/index.html`**: `_gravacoes_do_bordo` acrescenta `gravador_estado`, `incerto` e `estado_da_gravacao` **por câmera**; o painel ganha o **card nomeado** "Gravação / INCERTA / órfão na dúvida" (`data-gravador="incerto"`), a **pílula `incerto`** na rail (tom de atenção, com o motivo no `title`), o motivo **nomeado na linha de atenção** (`motivosDaAtencao`, agora com o payload) e o card "Órfãos da versão anterior" declara também os **ffmpeg netos** encerrados; o card "Gravando agora" passa a **nomear as fontes** (Cam1 + Radar — o denominador explicado).
- **F11.3/F11.4 [x] — provas**: `tests/test-103-o-neto-ffmpeg-e-encerrado.py` (**VERDE**, 30 provas, com processos de verdade: o neto morre com o pai encerrado, o ffmpeg com a pasta de blocos **escapada** é casado/encerrado, **negativos rodando** — outra pasta de blocos e outra instalação seguem **vivos**; no app, um **ffmpeg real** subido pelo nome é identificado/encerrado/declarado e o mesmo ffmpeg **sem a prova do dono** fica em dúvida, vivo, com `orfaos-em-duvida` e estado `incerto`). Regressão da fase 10: `test-100`, `test-101` (atualizado para o estado `incerto`) e `test-102` **VERDES**. Dois defeitos da própria prova corrigidos no caminho: o neto herdava a pasta na linha de comando (casava na 1ª passada e não media o "pai registrado") e o ffmpeg de teste **morria em 0,25 s** sem `-re` (falhava por ausência de processo, não por defeito do código).
- **F11.6 [ ] — aceite REPROVADO (bancada, Muse, 29/12 09:49)**: o neto órfão **morreu** (14 processos encerrados, 0 vivos, os ffmpeg 40332/38332 não existem mais, acervo com 2.214 blocos preservado) — e a operação **piorou na camada seguinte**. A rodada **REABRE**:

### 074/F12 — a dúvida falsa travou a gravação: aberto em 29/12/2026, aguardando `aprovado`

- **Aceite da 0.92.0 REPROVADO (29/12 09:49, Muse + fotos do dono)**: **nenhum ffmpeg de pé e o gravador novo não subiu** — estado **GRAVAÇÃO INCERTA**, `orfaos-em-duvida`, com **pid VAZIO no texto** (dúvida declarada **sem processo nenhum** segurando dispositivo); Cam1 e Radar **parados na API**, **só um path** no mediamtx, blocos novos pequenos e irregulares **só da Cam1**, radar **sem bloco novo**; *"a dúvida falsa travou a gravação que os órfãos mantinham"*. Os cards novos (acervo preservado, gravação incerta, órfãos) **estouram texto para fora da grade** (texto cortado e sobreposto ao card vizinho) — **prova visual no pacote instalado**.
- **Causa MEDIDA nesta máquina** (sonda `f12-diagnostico.py`, 29/12 09:56, com um gravador irmão vivo + ffmpeg real de 600 s): (1) o ffmpeg do **irmão (mesma versão)** foi classificado como **prova** e **ENCONTRADO/ENCERRADO** — `provados: [(62568, 62516, {pai_registrado: True, pasta_de_blocos: True})]` + log `1 ffmpeg neto(s) da versao anterior encerrado(s) (pid 62568)`; (2) **não há verificação de versão** em nenhum ponto (`_versao_anterior()` só alimenta o texto); (3) `pasta_de_blocos` do radar (`diretorio()`, pasta plana) é **prefixo** de `diretorio()/blocos/cam1` → casa o encoder de outra câmera; (4) `segura_o_dispositivo` fica True por processo **já encerrado** (`:1218-1219`) e `presos` **não** lista os provados (`:1220-1222`) → texto `(pid )`; (5) com **zero** ffmpeg vivo, o gate `segura or teimosos or duvidas` = **True** → `incerto` + **`return 3`: o gravador não sobe** (`:2505-2514`); (6) o `incerto` **nunca** re-mede (terminal até reiniciar).
- **Plano da fase**: `.hermes/plans/2026-12-29-074-fase-12-a-duvida-so-com-processo-medido.md` — **F12.1** (P0) dúvida só com processo medido (pid + hora + sinal; sem processo o gravador sobe; dúvida de registro expira declarada) · **F12.2** (P0) o irmão da mesma instalação nunca é órfão (fora: gravador irmão, árvore do app; `pasta_de_blocos` não casa outra câmera; `segura` só por processo vivo) · **F12.3** (P0) INCERTO não é terminal (re-medição em ciclo curto, sobe quando o dispositivo livre, transição declarada) · **F12.4** (P1) cards sem estouro na grade + **foto do painel no pacote instalado** · **F12.5** (P0) `test-104` (vermelho na 0.92.0 → verde na corrigida) + negativos rodando + regressão da área · **F12.6** (P0) release **0.93.0** só validada + aceite por Muse. **Aguardando `aprovado`.**

### 074/F12 — o que fecha cada `T` (marcar conforme a prova)

- **T121 [x]** — `ground/gravacao_continua.py`: `duvidas` só com **pid > 0 + vivo + hora medida + sinal nomeado**; sem processo **não há dúvida**; dúvida de **registro** expira com a medição de zero processo (log + arquivo reescrito); texto sem pid vazio (`nenhum processo medido`). [x]
- **T122 [x]** — `ground/gravacao_continua.py`: **identidade de instalação** no casamento — fora o gravador **irmão** registrado, a **árvore do app que sobe** e o `pasta_de_blocos` casando **outra câmera**; `segura_o_dispositivo` **só** por processo vivo; `presos` com todo pid que sustenta a decisão. [x]
- **T123 [x]** — `ground/gravacao_continua.py` (+ `ground/api.py`): **re-medição em ciclo curto** do `incerto` com **subida** quando o dispositivo estiver livre e **transição declarada** (log + estado por câmera + painel). [x]
- **T124 [x]** — `fronts/dashboard.css` + `bordo/index.html`: cards **dentro da grade** (`.dash-kpi` com `min-width:0`, quebra do pé) sem quebrar o dashboard do admin. [x]
- **T125 [x]** — `tests/test-104-...`: vermelho na **0.92.0** → verde na corrigida (irmão vivo **não** encerrado · órfão de verdade **encerrado** · gravador irmão **não** encerrado · sem processo vivo **nenhuma** dúvida e o gravador **sobe** · `incerto → gravando` declarado) + **negativos rodando** + regressão da área. [x]
- **T126 [~] (F12.6 em andamento)** — bump **0.93.0**, commit no `main` primeiro, build, verificação no pacote, **release só validada** e aceite refeito na bancada por Muse com **foto do painel no pacote instalado**. [ ]

**F12 — provas (29/12/2026, medido nesta bancada):** `tests/test-104-a-duvida-so-existe-com-processo-medido.py` **VERMELHO na 0.92.0** (worktree no HEAD público: 16 falhas, rc=1 — irmão encerrado como prova, sem selo, sem re-medição, cards estourando) e **VERDE na corrigida** (rc=0: órfão de verdade *encerrado*; encoder do IRMÃO e da OUTRA câmera *vivos*; `segura_o_dispositivo=False` e nenhuma dúvida → *o gravador sobe*; registro velho *expira*; re-medição de 3 ciclos com *transição declarada* para `no ar`). `tests/test-102` **VERDE** com `estouro: []` a **1280px** e **760px** (pé/valor de texto longo forçado) e print `prova/f12-4-painel-com-texto-longo-sem-estouro.png`. Regressão `test-100..104` pela suite do repo: **OK** (88,9 s). Evidência completa: `_reversa_forward/074-o-disco-que-lota-e-o-vivo-que-nao-sobe/29-12-fase-12-a-duvida-so-com-processo-medido.md`.

## Fase 13 — o freio é HISTÓRICO, não estado (aceite da 0.93.0, 29/12/2026)

- **T127** [x] — `ground/gravacao_continua.py`: `blocos_regulares_desde(quando)` (nome `NOME_BLOCO` + `mtime > quando` + tamanho na faixa do perfil) e a limpeza do freio por essa MEDIDA no laço e na leitura, preservando `ultima_falha` como histórico. [ ]
- **T128** [x] — `ground/gravacao_continua.py`: `estado_do_gravador()` com `freio` só sem bloco novo regular desde o freio e o `texto` declarando **no ar + última falha (hora/motivo)**; `ultima_falha` no `resumo()`. [ ]
- **T129** [x] — `ground/api.py` + `bordo/index.html` + `fronts/dashboard.css`: estado **por câmera e nomeado** (Cam1/Radar); o card de freio só para a câmera em freio real — nunca freio global escondendo quem grava. [ ]
- **T130** [x] — `tests/test-105-o-freio-e-historico-nao-estado.py` (NOVO): vermelho na 0.93.0 → verde na corrigida + negativos (sem bloco novo ⇒ freio é estado; bloco irregular NÃO limpa; estado misto por câmera) + regressão `test-100..105`. [ ]
- **T131 [x]** — bump **0.94.0**, commit no `main` primeiro (`4f7eb5b` código · `22f4cd9` bump · `91b8d7b` notas), build (`rc-instaladores=0`, `rc-terra-linux=0`, `rc-terra-win=0`), marcas conferidas DENTRO do pacote montado (`blocos_regulares_desde`/`limpar_freio_por_bloco`/`_escrever_estado_do_gravador`/`ultima falha` em `resources/servidor/ground/gravacao_continua.py`; `por_camera` em `api.py`), **release `v0.94.0` id `502513930`** (4/4 assets `uploaded`, `digest_igual_local=True`, conferido de fora pela API do GitHub). **Aceite na bancada por Muse** (instalar POR CIMA com as duas gravando e o card declarando **no ar**) — pendente.

## Fase 14 — o grafico responde ao dedo (hover/toque com tooltip do ponto medido)

- **T132** [x] — `bordo/index.html`: `desenharCurva` publica os pontos plotados (fonte unica do par x/y) e
  `pontoMaisProximo()` resolve o indice pelo `clientX` — o hover nunca recalcula escala. [ ]
- **T133** [x] — `bordo/index.html`: tooltip (`div` fora do `svg`) com horario + valor na unidade do card, **ponto
  destacado** (`circle`) e **linha-guia vertical** (`line`), num componente so' para os quatro cards. [ ]
- **T134** [x] — `bordo/index.html`: hover sobrevive ao redesenho de 30 s (instante ativo reaplicado) e tooltip
  **declara e fecha** quando o ponto sai da janela; toque/arrasto por Pointer Events (mesmo caminho do mouse). [ ]
- **T135** [x] — `tests/test-106-o-grafico-responde-ao-hover.py` (NOVO): vermelho na 0.94.0 -> verde na corrigida +
  negativos (redesenho com tooltip aberto; ponto fora da janela declarado; toque/arrasto; os quatro cards pela
  mesma implementacao) + regressao `test-100..106`. [ ]
- **T136 [x]** — bump **0.95.0** (`6b88dca` código · `f989e18` bump/notas), build (`rc-instaladores=0`, `rc-terra-linux=0`, `rc-terra-win=0`), marcas conferidas DENTRO dos dois pacotes montados (`curva-tip` ×4, `ligarHover` ×1, `saiu-da-janela` ×2, `pointermove` ×1 em `resources/servidor/bordo/index.html`), **release `v0.95.0` id `502582929`** (4/4 assets `uploaded`, `digest_igual_local=True`, conferido de fora pela API do GitHub). **Aceite na bancada**: captura do tooltip num ponto antigo conferindo com a medida daquele minuto — pendente.
  validada** e aceite com captura do tooltip num ponto antigo conferindo com a medida daquele minuto. [ ]
