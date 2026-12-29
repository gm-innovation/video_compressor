# 074 — roadmap (fases com prioridade dentro de cada fase)

Base: `main` = `e572a10` (0.87.3). Aceite **na máquina real** (PC de captura `DESKTOP-78DSH57`), sem "corrigido" por
deploy. Nada de código de produção antes do `aprovado` do dono (checkpoint em `actions.md` T000).

## Fase 1 — A régua é o TOTAL e o disco avisa antes de lotar (P0)

**P0** — Cota pelo total: `Σ bytes` de todas as câmeras sob a pasta escolhida contra a cota do admin; `manter_anel`
apaga pela régua total (C1, RN-01). Painel do bordo e admin mostram **total × cota** (o por-câmera vira detalhe).
**P0** — Alerta de disco por faixas (90% / 97%) nomeando o que ocupa — cota, acervo abandonado, fora da cota (C3,
RN-03). **P1** — O anel apaga no mesmo passo até o alvo caber (ritmo de escrita), nunca um bloco por chamada.
**P2** — Texto do painel explicando a régua em linguagem simples.

## Fase 2 — O acervo que fica para trás (P0)

**P0** — Toda pasta de gravação que a instalação já usou é conhecida e conferida no boot: migra (como já faz com a
pasta ≤0.34.0) **ou** registra e alerta com **tamanho + caminho** na tela do bordo e no admin, até o dono decidir
(C2, RN-02). **P1** — Expurgo só por decisão declarada (no bordo ou no admin), com registro (quem, quando, quanto).
**P2** — Histórico das pastas já usadas (o dono consegue ver de onde o acervo veio).

## Fase 3 — Freio, erro nomeado e o destino que falha (P0)

**P0** — Saída precoce do ffmpeg vira **falha declarada** com o motivo lido do erro (disco cheio, SRT recusando) e
backoff crescente entre tentativas, com contador visível (C4, RN-04). **P0** — O `tee` declara **por destino**; a
gravação local não morre por causa do relé. **P1** — Fragmento < limiar não conta como bloco no catálogo (o que
produziu 24.012 fragmentos não aparece como 24.012 blocos nas telas). **P2** — Botão/rota de "reerguer o gravador"
sem reiniciar o app.

## Fase 4 — `/api/bordo` em tempo de tela (P0)

**P0** — Uma varredura por requisição, compartilhada por `_processos_do_bordo` / `_gravacao_do_bordo` /
`_gravacoes_do_bordo` (hoje 3 `resumo()` = 12 `blocos()` com 2 câmeras) (C5, RN-05). **P0** — Uma varredura por
câmera no `resumo()` (hoje 4 `blocos()`), com o `indice()` reaproveitando a lista já lida. **P1** — Cache curto por
rodada (o painel do bordo consulta a cada segundo). **P2** — Medição no próprio painel ("esta resposta levou X s").

## Fase 5 — O IDLO: a grade só pede o que existe (P1)

**P0** — A grade do terra lê as **publicadas** da varredura do bordo e só pede câmera que existe e está publicada
(C7, RN-07). **P0** — Divergência de ID aparece **nomeada na tela do terra** antes do timer (o agente já a declara,
`agente_de_ordens.py:392-430`). **P1** — "conectando" só conta sessão com **vivo medido** no mediamtx (C8).
**P2** — Limpar do cadastro do terra as câmeras de outra máquina/identidades antigas (o dono viu a mistura).

## Fase 6 — Provas, aceite e release (P0)

**P0** — Prova **vermelha** de cada defeito (C1…C8) antes do fix e **verde** depois, com acervo grande simulado para
o C5 e disco cheio simulado para o C3/C4 (`tests/test-089-…` em diante). **P0** — Prova de que a **0.74.0** tinha o
"Sems medidas de saúde ainda" e o `main` não (evidência do git + prova do `test-088`). **P0** — Regressões da 073
(`test-083`…`test-088`) sem quebra. **P1** — Aceite na máquina real com as duas câmeras gravando, painel sem
"conferindo…" eterno, cota total conferindo com o disco e simulação de disco enchendo. **P2** — Release no GitHub só
depois do aceite, com o registro do id e dos tamanhos (nunca instalador solto).


## Fase 7 (P0, adendo aprovado 28/12/2026) — o QuickSync que caiu por timeout de sonda
- **T7.1** `_qsv_funciona()` com retry + backoff; timeout não decide; indisponível só com erro real repetido
  nomeado no log. **T7.2** `resondar_antes_de_recusar()` no `ao_vivo` **antes** do retorno de recusa por
  teto. **T7.3** `estado_do_encode()` no `/api/bordo` + linha no painel (`data-encoder`); a recusa declara
  encoder/motivo/teto. **T7.4** prova `test-092` (vermelho na base: timeout na 1ª tentativa derruba o teto
  para 2; verde: teto volta a 6 com o QuickSync). **Aceite** na bancada com as 3 fontes + gravação.

## Fase 3 (P0) — o gravador com freio (28/12/2026)
- **T3.1** freio com backoff no laco do gravador (morreu < 30 s = subida doente). **T3.2** motivo NOMEADO
  lido do log do ffmpeg. **T3.3** `estado_do_gravador()` no `/api/bordo` + painel (`data-gravador`).
  **T3.4** `onfail=ignore` no ramo do rele' do tee (falha do SRT nao mata a gravacao local). **T3.5** prova
  `test-093` (A/B: base 0,05 s entre subidas sem estado; arvore 0,46/0,85 s com freio). FECHADA.

## Fase 4 (P0) — o `/api/bordo` em tempo de tela (28/12/2026)
- **T4.1** cache do acervo por janela (`SEGUNDOS_DE_CACHE_DO_ACERVO=5,0`) em `blocos()`/`total_gravado()`.
  **T4.2** `blocos()` com UMA leitura de diretorio (`os.scandir`, nao dois `glob`). **T4.3**
  `limpar_cache_do_acervo()` no anel. **T4.4** prova `test-094` com o acervo GRANDE (24.012 fragmentos +
  2.400 blocos): base 13,15 s/22,39 s; arvore 0,94 s/0,02 s (< 2 s). FECHADA.

## Fase 5 (P0) — a divergência de ID NOMEADA na grade do terra (28/12/2026)
- **T5.1** `agente_de_ordens.divergencias_de_id()` (nome, motivo, vencimento por TTL). **T5.2** o bordo
  publica `divergencias_de_id` no retrato. **T5.3** o terra leva ao painel (`api._saude_resumida`).
  **T5.4** a grade e o painel do admin desenham a linha NOMEADA (`data-divergencia-id`), sem sessão e sem
  timer. **T5.5** prova `test-095` (base 11 falhas; árvore 12 verdes). FECHADA.

## Fase 5, segunda metade (P0) — a grade só pede o publicado e o "conectando" com vivo medido (28/12/2026)
- **T5.6** `camera_ids` no retrato do bordo. **T5.7** `api._divergencia_de_id_do_bordo()` + recusa 409
  NOMEADA em `POST /api/transmissao/iniciar` sem criar sessão. **T5.8** a janela ao vivo só escreve
  "conectando…" com a medida do mediamtx. **T5.9** prova `test-096` (base: 201 e sessão criada; árvore:
  409 nomeado e zero sessão). FECHADA.

## Fase 6 — provas, aceite e release (28/12/2026)
- **T6.1** inventário C1…C8 vermelho/verde por prova (arquivado em
  `evidencia/28-12-fase-6-provas-aceite-e-release.md`). **T6.2** evidência do git de que a 0.74.0 tinha o
  "Sem medidas de saúde ainda" e o `main` não (`git show v0.74.0:bordo/index.html:894`). **T6.3** regressões
  da 073 registradas (084–088 verdes; 083 vermelho igual na base, dívida D-074-1). **T6.4** P1 aceite na
  bancada e **T6.5** P2 release (id + tamanhos) — **dependem do aceite do dono na máquina**; a release não
  sai antes dele.

## Fase 6 — fechamento (28/12/2026)
- **T6.4 (P1 aceite)** — release **0.88.0** publicada (id **501035701**, 4 assets com sha256 conferido) e lado
  terra da VPS em 0.88.0 com prova no arquivo SERVIDO; a bancada instala pelo GitHub e o **aceite e' do dono**.
- **T6.5 (P2 release)** — FECHADA: id, tamanhos e digests em `evidencia/28-12-release-0.88.0-e-deploy.md`.
  Deploy feito **do `main`** (`f5637ea`), depois do commit.

## Fase 8 — o aceite da 0.88.0: o instalador que apaga gravacoes e o encoder solto (28/12/2026)

### P0
- **T8.1 — o acervo nunca dentro do app.** `definir_escolha()` recusa pasta dentro da instalacao com motivo
  NOMEADO (hoje `:636` cai no pacote); a escolha padrao segue `%LOCALAPPDATA%\LECSOR\hd`.
- **T8.2 — o instalador preserva.** Nenhum caminho do build/pacote apaga `ground/hd` nem a pasta escolhida; o
  `extraResources` deixa de levar `ground/hd` para dentro do pacote (`desktop/package.json:57-58`).
- **T8.3 — a migracao declarada nao perde bloco.** Com `LECSOR_MIGRAR_ACERVO_ANTIGO=1`, mover TUDO o que o acervo
  antigo tem (blocos e subpastas por camera, nao so' `bloco-*.mp4` do nivel de cima, `:766-786`), com contagem
  antes/depois medida.
- **T8.4 — o encoder dentro de card.** `bordo/index.html:1123-1133` deixa de fazer `painel.appendChild` de texto
  solto: encoder vigente + teto vigente viram um TILE no mesmo padrao dos demais.

### P1
- **T8.5 — "atencao" nomeia o motivo** (`bordo/index.html:894-908`): motivo medido na mesma linha; sem motivo,
  "Estado nao medido" em vez de "Maquina em atencao".
- **T8.6 — prova de tela no pacote instalado** (RN-15), nao so' marca no HTML.

### P2
- **T8.7 — prova vermelha/verde por defeito**, com `arquivo:linha` e a medicao nos dois lados (antes/depois).
- **T8.8 — release nova publicada so' validada** (id + tamanhos + sha256 conferidos pela API) **e o aceite
  refeito na bancada instalando POR CIMA da 0.88.0 com blocos presentes**, medindo os mesmos blocos (datas e
  tamanhos) depois.

### Critério de pronto (§10)
1. Escolha de pasta dentro da instalacao recusada com motivo nomeado (prova verde de teste).
2. Instalacao por cima de uma instalacao com blocos: os MESMOS blocos continuam la' (datas e tamanhos medidos).
3. Migracao declarada move o acervo antigo sem perder um arquivo (contagem antes = depois).
4. Encoder/teto dentro de card, provado NA TELA DO PACOTE instalado.
5. "Maquina em atencao" com motivo nomeado, ou "Estado nao medido".
6. Release nova no GitHub id + tamanhos + sha256 conferidos; aceite refeito na bancada.

## Fase 9 — o aceite da 0.89.0: o instalador preserva o acervo (28/12/2026)

### P0
- **T9.1 — o instalador preserva ANTES de instalar.** `desktop/build/installer.nsh`
  (`!macro customInit`, que roda no `.onInit` — `installer.nsi:72-73`, antes da secao de instalacao,
  `installer.nsi:87`, com `$INSTDIR` ja' resolvido pelo `initMultiUser`): se
  `<app>/resources/servidor/ground/hd` tem arquivo, move TUDO com `robocopy /E /MOVE` para
  `%LOCALAPPDATA%\LECSOR\hd` (`Rename` como reserva se o robocopy nao conseguir), escreve o marcador
  `preservado-na-atualizacao.txt` (`de`, `para`, `arquivos_antes`, `arquivos_depois`) e o log
  `%LOCALAPPDATA%\LECSOR\log-preservacao.txt`. O nsh **nao tem uma remocao sequer** (`RMDir`/`Delete`):
  **nunca apaga bloco, em nenhuma versao de origem.** (Sem `.ps1`: o proprio NSIS resolve, e o
  `robocopy` e' o que move arvore inteira por `arquivo:linha` verificavel.)
- **T9.2 — o pacote carrega a regra.** `desktop/package.json`: `nsis.include = installer.nsh`.
- **T9.3 — o app aponta a escolha e declara.** `ground/gravacao_continua.py`: `preservado_na_atualizacao()`;
  a escolha passa a morar em `%LOCALAPPDATA%\LECSOR\hd-config.json` (RN-18); `diretorio()` nunca devolve
  caminho dentro da instalacao (RN-19); o boot aponta a escolha para o acervo preservado, loga e declara
  quantos blocos foram preservados; `/api/bordo` e o painel do bordo publicam a declaracao.

### P1
- **T9.4 — a declaracao na tela**: linha `data-acervo-preservado` no painel do bordo e campo no `/api/bordo`.

### P2
- **T9.5 — prova REAL de instalacao por cima** (`tests/test-099-o-instalador-preserva-o-acervo.py`): arvore de
  instalacao com blocos de verdade -> roda o instalador NSIS do pacote EM SILENCIO por cima -> mede os MESMOS
  blocos (nomes e tamanhos) no destino e a declaracao do app instalado; o mesmo roteiro com a 0.89.0 (sem o
  conserto) tem de mostrar o acervo **apagado** (o vermelho).
- **T9.6 — release nova so' validada** + aceite refeito na bancada por Muse instalando por cima com blocos.

### Critério de pronto (§11)
1. Instalar por cima de uma instalacao com blocos: os MESMOS blocos (nomes e tamanhos) continuam la'.
2. Vermelho medido na 0.89.0 (o instalador apaga) e verde na corrigida.
3. O app instalado aponta a escolha para o acervo preservado e declara quantos blocos preservou (log + painel).
4. Depois de instalar por cima: Cam1 e Radar gravando, sem freio.
5. Release nova publicada so' validada; aceite refeito na bancada com blocos presentes.

---

## Fase 12 (29/12/2026) — aceite da 0.92.0: a DÚVIDA falsa travou a gravação que os órfãos mantinham

O defeito da F11 (o neto órfão escapando do casamento) está **corrigido e medido**: o instalador encerrou **14
processos**, **0 ainda vivos**, os ffmpeg 40332/38332 **não existem mais** e o acervo (2.214 blocos) foi
preservado. O aceite de 29/12 09:49 **reprovou na camada seguinte**: o app **enxerga demais** — trata o
**irmão da mesma versão** como órfão da versão anterior (encerra o encoder da outra câmera), o
`segura_o_dispositivo` fica **True por processo já encerrado** (texto com **pid vazio**), e o **INCERTO é
terminal**: o gravador **não sobe** com zero processo segurando o dispositivo. No painel, os cards novos
**estouram a grade** (foto do dono, no pacote instalado).

### F12.1 (P0) — a dúvida só existe com processo MEDIDO
- **P0** — item em `duvidas` exige **pid > 0 + vivo + hora de criação medida** + o **sinal** que gerou a dúvida.
  Sem processo, **não há dúvida** e o gravador **sobe**.
- **P0** — dúvida nascida de **registro/marcador** da instalação anterior **expira** com a medição de zero processo,
  declarada no log, com o arquivo reescrito no mesmo passo.
- **P0** — texto e log com **pid medido**; sem pid, escreve `nenhum processo medido`.
- **P1** — `/api/bordo` publica pid, hora e sinal por dúvida.

### F12.2 (P0) — o irmão da mesma instalação nunca é órfão
- **P0** — fora do casamento: o gravador **irmão** registrado nesta instalação, a **árvore do app que está subindo**,
  e o sinal `pasta_de_blocos` **não** casa a pasta de **outra câmera** (o radar, de pasta plana, casava
  `blocos/cam1/`).
- **P0** — `segura_o_dispositivo` **só** por processo **vivo** (medido: hoje é True por processo já encerrado).
- **P1** — `presos` lista **todo** pid que sustenta a decisão.

### F12.3 (P0) — INCERTO não é terminal: re-medição em ciclo curto
- **P0** — a subida não sai: **re-mede em ciclo curto** e **sobe o gravador** quando a medição der zero processo,
  com a **transição declarada** (log + estado por câmera + painel). **Número a fechar pelo dono** (proposta: 60 s).
- **P2** — teto de tentativas com motivo nomeado e saída declarada.

### F12.4 (P1) — o painel não estoura a grade
- **P1** — `.dash-kpi{min-width:0}` + quebra do pé (`overflow-wrap:anywhere`) em `fronts/dashboard.css`, sem quebrar
  o dashboard do admin; pé longo do bordo em elemento próprio com quebra.
- **P0** — **foto do painel NO PACOTE INSTALADO** + medida no DOM (`scrollWidth <= clientWidth`).

### F12.5 (P0) — provas
- **P0** — `tests/test-104-...`: com **dois** gravadores de verdade — (a) ffmpeg do **irmão vivo** **não** é
  encerrado; (b) ffmpeg órfão **de verdade** (pai morto, outra instalação) **é** encerrado; (c) gravador irmão **não**
  é encerrado; (d) **sem** processo vivo, **nenhuma** dúvida nasce e o gravador **sobe**; (e) com o dispositivo livre
  depois da re-medição, `incerto → gravando` com transição declarada. **Vermelho na 0.92.0, verde na corrigida.**
- **P0** — negativos rodando (outra instalação / outro usuário / sem sinal seguem **intocados**).
- **P1** — regressão da área no runner do repo (`LECSOR_SUITE_APENAS`).

### F12.6 (P0) — release só validada + aceite
- **P0** — **0.93.0**, commit no `main` primeiro, build, verificação no pacote, release **só depois das provas
  verdes**; aceite refeito na bancada por **Muse** (zero órfão, gravador no ar sem freio nem incerteza, 2 paths
  ready, blocos novos regulares das duas câmeras pelo app novo) + **foto do painel no pacote instalado**.

### Critério de pronto (§12)
1. Instalar por cima com Cam1 e Radar gravando: **0** processo da versão anterior e **0** processo **desta**
   instalação encerrado pela subida.
2. Gravador **no ar** (`gravando`) nas **duas** câmeras, **sem freio** e **sem incerto** no fecho do aceite.
3. **2** paths **ready** no mediamtx; blocos novos **regulares** das **duas** câmeras, gerados pelo **app novo**.
4. `incerto` sem processo vivo: **0** ocorrências; quando ocorrer, sai em **≤ N s** (N = dono) com a transição
   declarada.
5. Nenhum texto do painel **fora** do card (`scrollWidth <= clientWidth` em **todos** os cards) + **foto** no pacote.
6. Release **v0.93.0** publicada **só validada**.

## Fase 13 (29/12/2026) — aceite da 0.93.0: o freio é HISTÓRICO, não estado

Operação **aprovada** na bancada (2 de 2 gravando, 2 paths ready, zero órfão, blocos regulares das duas) com um
resíduo: o card do gravador e o `/api/bordo` dizem **"EM FREIO (tentativa 2, espera 5.0s) — erro de I/O na
gravação (muxer)"** com as duas câmeras gravando. Estado velho da subida que não limpou ao entrar no ar — o mesmo
defeito de estado mentiroso, agora ao contrário.

### F13.1 (P0) — a limpeza do freio por MEDIDA
`blocos_regulares_desde(quando)`: bloco novo desta câmera (`mtime > quando` do freio, tamanho na faixa do perfil)
⇒ `estado="no ar"` preservando `ultima_falha` como histórico. Medido no laço (2 s) e na leitura.

### F13.2 (P0) — o freio é HISTÓRICO no texto
`estado_do_gravador()`: `freio` só é `True` sem bloco novo regular desde o freio; o `texto` declara **no ar +
última falha (hora e motivo)**.

### F13.3 (P0) — estado POR CÂMERA e nomeado
`resumo()`/`/api/bordo` publicam o estado de **cada** câmera com nome; o card de freio só aparece para a câmera em
freio **real** — nunca um freio global escondendo quem grava.

### F13.4 (P0) — provas
`tests/test-105-...` **vermelho na 0.93.0** (freio velho + bloco novo regular ⇒ o card/API dizem freio) → **verde**
na corrigida; negativos (sem bloco novo o freio continua estado; bloco irregular não limpa; estado misto por
câmera) + regressão `test-100..105`.

### F13.5 (P0) — release só validada + aceite
Bump, commit no `main` primeiro, build, verificação no pacote, **release só validada** e aceite por Muse
(instalar por cima com as duas gravando e o card declarando **no ar**).

## Fase 14 (29/12/2026) — o grafico responde ao dedo (hover/toque com tooltip do ponto medido)

Pedido do dono (12:07, com foto dos graficos de saude): passar o mouse sobre os graficos e ver as informacoes
daquele ponto. Hoje nao existe handler de hover nem tooltip (`bordo/index.html`); a curva e' o componente unico
`desenharCurva` usado pelos quatro cards, redesenhado a cada 30 s com `svg.innerHTML = ''`.

### F14.1 (P0) — a medida do ponto
`desenharCurva` guarda os pontos plotados (`x`, `y`, `t`, valor, unidade, rotulo) **na mesma passada** que desenha
a linha; `pontoMaisProximo()` converte o `clientX` no indice mais proximo (fonte unica).

### F14.2 (P0) — a tooltip e o destaque
Tooltip = `div` **fora** do `svg` (o redesenho nao a apaga) com horario + valor na unidade do card; **ponto
destacado** (`circle`) e **linha-guia vertical** (`line`) como elementos do `svg`. Um componente so' para os
quatro cards.

### F14.3 (P0) — o hover sobrevive ao redesenho e ao toque
Guardar o **instante ativo** e reaplicar apos o redesenho; se o ponto **saiu da janela**, a tooltip fecha
**declarando** `ponto saiu da janela`. Toque: Pointer Events (mouse e dedo no mesmo caminho), inclusive em modo TV.

### F14.4 (P0) — provas
`tests/test-106-o-grafico-responde-ao-hover.py` **vermelho na 0.94.0** (hover nao muda nada) e **verde** na
corrigida (tooltip com horario+valor conferindo com a serie medida, destaque e guia; redesenho com tooltip aberto;
toque/arrasto; os quatro cards pela mesma implementacao) + regressao `test-100..106`.

### F14.5 (P0) — release so' validada + aceite
Bump na proxima release (0.95.0), commit no `main` primeiro, build, marcas no pacote, **release so' validada** e
aceite com captura do tooltip num ponto antigo conferindo com a medida daquele minuto.
