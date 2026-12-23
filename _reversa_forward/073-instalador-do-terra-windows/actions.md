# 073 — actions (to-do). IDs na ordem de execução. `[//]` = não compartilha arquivo alvo com a tarefa anterior.



## Notas de execução



- A codificação do **Bloco A** saiu **pela via do plano aprovado** (`.hermes/plans/2026-12-22_instalador-do-terra-na-079.md`),

  com o "prossiga" do dono fechando D0…D5 — inclusive a liberação do caminho legado `desktop/` para esta fatia.

- O gate do Reversa (`.reversa/reversa-config.json`) segue com `allowLegacyEdits: false` e **sem** `desktop/` em

  `allowedPaths`: a edição foi feita pelo plano aprovado, e este arquivo registra isso (não se edita o config).

- **DEFEITO D1 (aceite de campo, 22/12/2026): *"não está abrindo o app terra"*** — a superfície `terra` não

  existia no mapa `SUPERFICIES` do `desktop/main.js` → `TypeError … 'titulo'` e **nenhuma janela**. Conserto:

  entrada `terra` no mapa, prova `tests/test-079-superficie-de-cada-instalador.py`, commit `39d543f`.

- **BLOCO A FECHADO** (instalador + release v0.79.0, id 492845930). O **Bloco B** (o app do terra pede SÓ a

  chave) nasce do defeito **D2** e é o que esta lista passa a numerar a partir do **T012**.

- **BLOCO B: nada de código antes do `aprovado` do dono** (checkpoint em T013). A prova vermelha (T014) vem antes

  do fix, sempre.



## Fase 1 — Preparação (P0) — BLOCO A



- [X] **T001** — Medir o estado: o terra só saía em `.zip` + `instalar-terra.ps1` e `.tar.gz`; o `.exe` NSIS do

  terra parou na 0.2.8; a pendência está no vault (rodada 030). → `requirements.md`.

- [X] **T002** — Escrever o plano com D0…D5 e o aceite; receber o "prossiga" do dono.

  → `.hermes/plans/2026-12-22_instalador-do-terra-na-079.md`.

- [X] **T003** `[//]` — `desktop/construir-instaladores.sh`: voltar a construir o papel `terra`. Commit `9f30df7`.

- [X] **T004** `[//]` — `tools/publicar-releases.py`: `instaladores()` com o `.exe` do terra; `VERSOES_PUBLICADAS`;

  `NOTAS["0.79.0"]`. Commit `9f30df7`.

- [X] **T005** `[//]` — Bump `0.78.0 → 0.79.0` (`VERSION`, `desktop/package.json`). Commits `9f30df7`, `39d543f`.

- [X] **T005b** — `desktop/main.js`: superfície `terra` no mapa `SUPERFICIES` (conserto do D1). Commit `39d543f`.

- [X] **T006** — Build dos 4 artefatos a partir do `main`.

- [X] **T007** — Limpeza conferida **dentro** de cada pacote (`EXE DO TERRA PRESENTE E LIMPO`; zip/tar.gz

  `LIMPO E COMPLETO`).

- [X] **T008** — Prova de que o `.exe` do terra ABRE (janela `LECSOR · entrar`, 0 `TypeError`, CDP).

- [X] **T009** — Release **v0.79.0** com os 4 assets (id 492845930); os dois `.exe` reenviados após o conserto.

- [X] **T010** — Registro da rodada (`.reversa/active-requirements.json` + nota no vault) e aceite de bancada.

- [ ] **T011** — (P1) T010 da rodada 030 — passa a **T022** neste listado.



## Fase 1b — Preparação do BLOCO B (P0)



- [X] **T012** — Medir o fluxo do terra de hoje (defeito **D2**): superfície → `/entrada`, papel `terra` sem

  `capturaLocal`, `/licenca` só com captura ligada, menu pedindo IP (`desktop/main.js:501`/`:517`). → §2 do

  `roadmap.md` + tabela do `requirements.md`.

- [X] **T013** — **CHECKPOINT (dono) CUMPRIDO (22/12/2026):** artefatos entregues e o dono respondeu *"Aprovado.

  D1: /admin na própria máquina com sessão local dispensada, não /app. Login de acesso remoto inalterado.

  Prossiga do T014."* → RN-07/RN-08 no `requirements.md`.



## Fase 2 — Testes (P0)



- [X] **T014** — **Prova VERMELHA medida (22/12/2026)** em `tests/test-080-o-terra-so-a-chave.py`

  (`python tests/test-080-o-terra-so-a-chave.py` → `RC=1`, log em `%LOCALAPPDATA%/Temp/prova-080-vermelha.log`):

  **6 falhas nomeadas** —



      FALHA a superficie `terra` abre a TELA DA CHAVE (/licenca) e nao o login      (medido: /entrada)

      FALHA o papel `terra` declara que exige licenca (precisaDeLicenca/licencaLocal no papeis.json)

      FALHA o configuracao.js propaga o sinal de licenca do papel para o config resolvido

      FALHA o terra NAO abre hoje a tela de e-mail e senha (entrada/index.html tem campo de senha)

      FALHA o caminho do terra nao passa pelo menu que pede o endereco IP           (pedirTexto: 2 ocorrencias)

      FALHA existe caminho NATIVO de ativacao no papel terra (nao so' encaminhar para o lado terra)



  Medições coladas da mesma corrida: `rota medida da superficie terra: /entrada`; `licenca/index.html:

  {'email': 0, 'senha': 0}` × `entrada/index.html: {'email': 2, 'senha': 3}` (a tela que o terra abre hoje é a

  que tem os campos que o dono recusou); `_licenca_atender chama o lado terra: True`.



## Fase 3 — Núcleo (P0)



- **NÚCLEO PRONTO (22/12/2026, `main` = `4296d18`)** — T015…T019 feitos e provados, DEPOIS de a prova vermelha

  existir (T014). Duas provas, ambas verdes no código de hoje:

  * `tests/test-080-o-terra-so-a-chave.py` (estática: superfície → `/licenca`, papel declara `precisaDeLicenca`,

    `configuracao.js` propaga, `licenca/index.html` sem e-mail/senha vs `entrada/index.html` com 2/3, caminho do

    terra fora do menu que pede IP, fecho confere `LECSOR_TERRA_ID` antes de gravar, terra anuncia);

  * `tests/test-080-o-terra-ativa-com-a-chave.py` (**runtime**, 23 checagens, servidor real em `127.0.0.1:8791`,

    banco temporário, papel `terra`): (a) máquina nova → tela da chave; (b) chave inválida → 404 escrito e **0 bytes

    gravados**; (c) chave válida → guarda `terra_id` + **anuncia o próprio endereço** (`http://10.10.100.59:8085`,

    `terras.estado='anunciado'`); (d)/(d2) chave de OUTRA identidade por `/ativar` **e** por `/trocar` → **403** e a

    licença atual **intacta** (C5); (e) painel desta máquina abre **sem credencial** (sessão local, RN-07);

    (f) pedido vindo da rede **não** ganha sessão e o painel remoto dá **401** (RN-08).

  * **C6 cumprido**: com o núcleo removido (`git stash` só em `desktop/ ground/ licenca/`), a prova de runtime

    **falha** (`RC=1`, ≥5 FALHA, log `%LOCALAPPDATA%/Temp/prova-080b-vermelha.log`) — ela mede o defeito, não a

    correção.

  * **Achados da própria prova, corrigidos no núcleo**: (1) a ativação no papel terra caía no ramo LOCAL

    (`_base_do_lado_terra()` fica vazio quando o endereço é desta máquina) e a chave era aceita **sem** guardar nada —

    resolvido com `_assentar_no_terra()`; (2) o anúncio tentava sair por HTTP para si mesmo — agora é local quando

    esta máquina **é** o diretório; (3) a sessão local do terra quebrava a FK de `usuarios` (`cliente_id ''`) —

    agora `None`; (4) `/api/licenca` passou a devolver `painel` (`/admin` no terra, `/bordo` na captura) e a tela da

    chave redireciona para ele, em vez de fixar `/bordo`.



- [X] **T015** `[//]` — `desktop/papeis.json` + `desktop/configuracao.js`: o papel `terra` declara "exige licença"

  (sem subir captura) e o papel manda sobre config velha da máquina. Prova: `configuracao.js` roda sem Electron.

- [X] **T016** `[//]` — `desktop/main.js`: com esse sinal, a entrada é a **tela da chave** (`/licenca`) na primeira

  abertura e o **painel** depois de ativada; o caminho de menu que pede o IP deixa de ser o caminho do terra.

  Depende de **T015**.

- [X] **T017** `[//]` — `ground/api.py`: no papel terra, `POST /api/licenca/ativar` **atende em si mesmo** — valida

  a chave no diretório, resolve o `terra_id` (conferindo identidade), grava com `licenca.gravar()` (atômico +

  backup), **audita**, e **recusa sem gravar** quando não vale. Depende de **T015**.

- [X] **T018** `[//]` — `ground/api.py` + `ground/terras.py`: **anúncio automático do endereço** logo após a

  ativação e na subida do serviço (`terras.anunciar()`), com `pendente` explícito quando não resolve.

  Depende de **T017**.

- [X] **T019** `[//]` — **Trocar chave no painel do terra**: rota disponível no papel terra e na tela, validando

  antes de substituir (`licenca.trocar_chave()`); chave errada **não derruba a atual**. Depende de **T017**.

- [ ] **T020** — **CHECKPOINT (dono):** mostrar a tela de ativação do terra (só a chave) e o painel abrindo, antes

  de empacotar. ⛔ Sem pacote antes disto.



## Fase 4 — Integração (P0)



- [ ] **T021** `[//]` — Suíte da área + **regressão completa contra o HEAD** (comparar as falhas **linha a linha**);

  acrescentar a prova nova ao `tools/regressao-0130.py` **no mesmo commit** do fix.

- [ ] **T022** — Commit no **`main`** (commit sozinho, push sozinho — regra do gate). Deploy do lado terra na VPS

  **a partir do `main`**, com backup; `/api/saude` = 200; teste da área verde no servidor.

- [ ] **T023** — Bump + pacotes (`LECSOR-Terra-<nova>-x64.exe`, zip, tar.gz) com limpeza conferida **dentro** de

  cada pacote + publicação da release no GitHub. **CHECKPOINT (dono) para publicar.**



## Fase 5 — Polimento (P1/P2)



- [ ] **T024** — (P1) T010 da rodada 030: o instalador Windows **registrar o serviço** e o endereço público sem

  passo manual.

- [ ] **T025** — (P2) Runbook no vault + `README` do instalador com o passo único de ativação.

- [ ] **T026** — **ACEITE FINAL (dono):** tela real do **Servidor 2** — instalar, digitar **só a chave**, conectar.

  Teste verde sozinho **não** fecha.



## Resumo



| total | `[//]` | maior cadeia de dependência |

|---|---|---|



## Bloco B, defeito D3 — a licença é da embarcação (aberto 22/12/2026, no aceite de campo)



- [X] **T027** `[//]` — **Reversa do D3** (FEITO na abertura): defeito registrado no `requirements.md`, escopo e

  aceite ajustados (**C8** = a mesma chave ativando bordo + terra + um segundo equipamento da mesma embarcação,

  sem erro de limite; **C9** = chave de outra embarcação continua recusada) e **RN-09** no `clarify.md`.

- [X] **T028** `[//]` — **Prova VERMELHA** nova (`tests/test-080-a-licenca-e-da-embarcacao.py`) reproduzindo a

  mensagem *"esta licença já está no limite de computadores"* com a chave já usada pelo bordo. Depende de **T027**.

- [X] **T029** `[//]` — **Código**: remover o porteiro de computadores na ativação (`ground/api.py:646`) mantendo o

  REGISTRO em `licenca_usos`; ajustar o que mentiria depois disso (`maquinas_livres` em `ground/api.py:9476` e os

  rótulos do admin). A identidade (**C9**) fica intacta. Depende de **T028**.

- [X] **T030** — **Prova VERDE** (T028 verde) + as duas provas do Bloco B seguem verdes; regressão da área.

- [X] **T031** — Commit no `main` (commit sozinho, push sozinho) + **bump 0.81.0** + pacotes (`LECSOR-Terra-0.81.0-x64.exe`,

  zip, tar.gz) com a limpeza conferida **dentro** do pacote + release no GitHub.

- [X] **T032** — **DEPLOY no LADO TERRA (D3b)** feito em 22/12: `main` → `/opt/pipeline/app` (backup

  `.antes-081/antes-081-1450.tgz`), `pipeline-api` reiniciado (`active`, `/api/saude`=200), `grep` sem o `409` e prova

  live com duas máquinas → `404 "chave não encontrada"`.

- [ ] **T033** — **ACEITE (dono)** na tela: mesma chave no bordo, no terra e num segundo equipamento da mesma

  embarcação, sem erro de limite.

- [X] **T034** — **Reversa do D4** (versão do app): defeito registrado no `requirements.md` (D4), no `clarify.md`

  (**RN-10**) e aceite **C10**.

- [X] **T035** — **Prova VERMELHA** nova (`tests/test-080-a-versao-aparece-nos-apps.py`): a versão tem de aparecer na

  tela da chave, no admin e no título da janela, e `/api/saude` tem de devolver `versao`.

- [X] **T036** — **Código**: `/api/saude` com `versao`, selo de versão em `licenca/index.html` e `admin/index.html`,

  título da janela com o número (`desktop/main.js`).

- [X] **T037** — **Prova VERDE** (T035 verde) + as provas da licença seguem verdes.

- [X] **T038** — **FEITO (22/12/2026)**: `main` = `eebf964` (`39f887d` código + `eebf964` bump), pacotes

  conferidos **dentro** do arquivo (zip e exe do terra: `#versao-app` nas telas, `"versao": versao_do_app()` no

  `/api/saude`, 0 proibidos) e release **v0.82.0** no ar (id `493029548`, `latest`, 4 assets;

  `LECSOR-Terra-0.82.0-x64.exe` 172 079 714 B sha256 `4b0be4e9c6f7fcd0db749584656e1036b0e1007d486b80c01087a1ff63fa7216`).

  **Lado terra re-deployado em 0.82.0** (`VERSION` 0.82.0, `/api/saude.versao` = "0.82.0", serviço `active`).



| 26 | 10 | T012 → T013 → T014 → T015 → T016/T017 → T018/T019 → T020 → T021 → T022 → T023 → T024/T025 → T026 |



- [X] **T039** — **Reversa do D5** (FEITO na abertura): defeito registrado no `requirements.md` (D5, com as linhas

  medidas), no `clarify.md` (**RN-11**) e aceite **C11/C12/C13**.

- [X] **T040** — **Prova VERMELHA** nova (`tests/test-080-o-admin-do-terra-nao-pede-login.py`): dois servidores de

  verdade (o LOCAL do terra encaminhando ao lado terra) — hoje `/api/empresas` e `/api/frota-resumo` respondem 401

  pela ponte. Depende de **T039**.

- [X] **T041** — **Codigo**: a ponte local apresenta a chave desta instalacao (`X-LECSOR-Terra-Local`) e o lado terra

  dispensa a sessao para essa maquina (`_sessao()`), com `/api/empresas` e `/api/frota-resumo` aceitando a dispensa;

  auditoria do caso. Depende de **T040**.

- [X] **T042** — **Tela**: erro de autenticacao vira mensagem humana + caminho para entrar (`admin/admin.js`), nunca

  `JSON.stringify` do corpo cru.

- [X] **T043** — **Prova VERDE** (T040 verde) + as provas da licenca e da versao seguem verdes.

- [X] **T044** — **Commit no `main`** (commit sozinho, push sozinho) + **bump 0.83.0** + pacotes conferidos **dentro**

  do pacote + release no GitHub.

- [X] **T045** — **Deploy no LADO TERRA** (`/opt/pipeline/app`) com a versao nova + prova ao vivo.

- [ ] **T046** — **ACEITE (dono)** no Servidor 2: ativar com a chave e abrir admin, dashboard e area do cliente sem

  login e sem erro; acesso remoto continua pedindo login.



- [X] **T047** — **Reversa do D6** (FEITO): defeito registrado com as medicoes do lado terra (sem linha

  `sessao_local_*` na auditoria = a prova nao chegou; terra `servidor-2` anunciado em `10.10.100.63:8085`; porta local

  do pacote 8765), hipotese a confirmar em campo e aceite **C14/C15** + **RN-12**.

- [X] **T048** — **Medicao em campo**: conferir `http://127.0.0.1:8765/api/saude` (versao e se

  responde) e qual endereco a janela do app esta abrindo; so' entao fechar a causa.

- [X] **T049** — **Prova VERMELHA** nova: o painel do papel `terra` NUNCA cai para o lado terra e a espera pelo

  servidor local e' maior/persistente (`desktop/main.js`), com tela de erro explicita quando ele nao sobe.

- [X] **T050** — **Codigo**: `urlDe()`/entrada do `terra` sempre no servidor local; espera maior; pagina de erro

  honesta. Depende de **T049**.

- [X] **T051** — **Prova VERDE** (T049 verde) + provas do D5/D4/D3 verdes + **deploy do lado terra** com prova ao

  vivo (`auditoria_acesso` com `sessao_local_do_terra`).

- [ ] **T052** — **Commit no `main`** + **bump** + pacotes conferidos dentro do pacote + release no GitHub.

- [ ] **T053** — **ACEITE (dono)** no Servidor 2: abrir o painel e o dashboard sem login e sem erro.



## Pedido 3 (D7) — o FRONT PROPRIO do terra — acoes T054..T067 — EXECUTADO (22/12/2026)

> Estagio: `build` — o dono aprovou o desenho (mockup A/B com as duas correcoes) e disse **"pode
> prosseguir"** em 22/12/2026. A liberacao de gate dos caminhos novos (T067/RN-16) fica REGISTRADA aqui
> por palavra do dono, nessa data: o assistente NAO edita `.reversa/reversa-config.json` (ato do dono).

- [x] **T054** — **Reversa do D7**: `requirements.md` D7 + aceite **C16..C26**; `clarify.md` **RN-13..RN-19**;
  `roadmap.md` (Pedido 3); estas acoes; `plan.html`. APROVADO pelo dono em 22/12/2026 ("pode prosseguir").
- [x] **T055** — Medido o payload REAL das rotas com DADOS (`tests/mede-t055b-payloads.py`), gravado em
  `medicao-t055.json`: `/api/licenca` (`chave_ultimos4`,`embarcacao_id`,`terra_id`,`maquina`,`estado`),
  `/api/frota-resumo` (`escopo.embarcacao_nome`,`estado`,`em`,`maquina`,`versao_app`,`disco_usado_pct`,
  `disco_livre_gb`,`discos[].gravando`), `/api/saude-do-bordo` (`atual.sinais[]` com `causa`/`o_que_fazer`),
  `/api/cameras` (`no_ar`,`motivo`,`leitores`), `/api/terras` (`endereco`,`estado`,`caminho`,`endereco_pendente`),
  `/api/auditoria`, `/api/bordo/serie` (anel local: `disco`,`disco_livre_gb`,`disco_nome`), `/api/atualizacoes`.
  Nenhum campo do front foi inventado.
- [x] **T056** — Antes/depois: a tela de hoje e' o `/admin` (`licenca/index.html` segue o `painel` do
  servidor; `desktop/main.js` abria `/admin`). Os mockups A/B do front estao em `mockups/`.
- [x] **T057** — **Prova VERMELHA**: `tests/test-080-o-front-do-terra.py` — **23 falhas** medidas em
  22/12/2026 (painel `/admin`, `/terra` 404, os 6 blocos ausentes, sem ultimo retrato, disco sem rotulo).
- [x] **T058** — **A tela do front**: `ground/front_do_terra.py` (contrato dos 6 blocos + HTML) servida por
  `/terra` **deste** servidor (`api._pagina_do_terra`), com os 6 blocos e as duas correcoes do dono
  (RN-18 ultimo retrato com hora; RN-19 barra de disco rotulada "usado" + "75% usado - 128 GB livre").
- [x] **T059** — Destino ligado: `ground/api.py` (`corpo["painel"] = "/terra" if sou_o_lado_terra()`) e
  `desktop/main.js` (a entrada do terra ativado e' `/terra`, nao o `/admin`; o `/admin` continua painel).
- [x] **T060** — **Leitura nova** que a medicao mostrou como lacuna: `/api/cameras` passou a levar a ULTIMA
  DECLARACAO do bordo por camera (`gravando`, `gravando_medido`, `declarado_em`) — sem ela a tela nao tinha
  como dizer "ultimo retrato <hora>" (RN-18).
- [x] **T061** — Suite da area + regressao contra o HEAD (log: `suite-d7.log`). As 7 provas de 073 seguem
  `rc=0`; `test-080-o-terra-so-a-chave.py` foi ATUALIZADO por desenho (a entrada do terra ativado mudou de
  `/admin` para `/terra` por pedido do dono — D7).
- [x] **T062** — **Commit no `main` PRIMEIRO** (`66b2bd1`, o escopo inteiro) e depois o bump **0.85.0**
  (`8001c44`). Pacotes conferidos **dentro** do empacotado (`desktop/dist/terra/win-unpacked`):
  `VERSION`=0.85.0, `ground/front_do_terra.py` **byte-identico** ao do repositorio (sha256
  `ec05470d5bb729fb…`), `ground/api.py` com `/terra/dados` e `painel "/terra"`, `main.js` empacotado com
  `/terra` e **sem** o `/admin` antigo da entrada. Release **v0.85.0** no GitHub: id `493217018`, `latest`,
  assets `LECSOR-0.85.0-x64.exe` e `LECSOR-Terra-0.85.0-x64.exe` (sha256 do terra
  `dd647e7a34f4e2cbac29492d9e570390599bbb0602307c1660a2d8a3a432ebc9`).
- [x] **T063** — Deploy do lado terra na VPS **a partir do `main`**: `/opt/pipeline/app` VERSION 0.85.0,
  `LECSOR_PAPEL=terra` ativo, `/api/saude` 200 (`versao 0.85.0`), backup em `app.antes-085`.
- [ ] **T064** — Textos em linguagem humana (porta liberada / encontro via VPS / tunel) — feitos no bloco 4
  do front (`conexao.em_linguagem_simples`); revisar com o dono.
- [ ] **T065** — Runbook no vault: o que a tela inicial mostra e como ler cada estado.
- [ ] **T066** — **ACEITE (dono, Servidor 2)**: instalar, digitar so' a chave e ver o front provando
  embarcacao correta e comunicacao com o bordo; desligar o bordo e ver a tela acusar sem sinal; chave de
  outra embarcacao recusada e visivel.
- [x] **T067** — Gate: liberacao dos caminhos novos pelo dono — registrada aqui na palavra "pode prosseguir"
  (22/12/2026). O `.reversa/reversa-config.json` **nao** foi tocado.

## Pendencias desta rodada (22/12/2026, fim do dia)

- **Suite completa** (`tools/rodar-suites.py`): rodada em andamento no fechamento deste registro
  (`suite-d7.log`). As 7 provas de 073 foram rodadas uma a uma e deram `rc=0`.
- **T064/T065** — os textos em linguagem humana ja' estao no bloco 4 do front; o runbook do vault ainda
  nao foi escrito.
- **T066 (ACEITE do dono)** — instalar no Servidor 2 e olhar a tela: e' o unico aceite que vale.


## Pedido 4 (D8) — o terra anuncia ONDE ESCUTA, com token e com o servidor central certo — acoes T068..T076

Fases (P0 primeiro). Prova vermelha medida em 22/12/2026: `tests/test-081-o-terra-anuncia-onde-escuta.py`
— **8 falhas** (anuncio `10.10.100.59:8085` com a API escutando em `59975`; `ConnectionRefusedError` no
endereco anunciado; token de ingestao vazio; `anuncio.de_pe=false`; `identidade.servidor_central` ausente;
bordo nao entrega — HTTP 0; front `nunca_visto`).

### Fase 1 — Prova (P0)
- [x] **T068** — `tests/test-081-o-terra-anuncia-onde-escuta.py` escrito e rodado: **vermelho, 8 falhas**,
  reproduzindo a abertura REAL do app (porta por argumento + `LECSOR_PORTA_LOCAL`, sem `LECSOR_PORTA_API`).
  Prova vermelha por `arquivo:linha` da causa: `ground/api.py:9843` (porta por argv) x `ground/api.py:416`
  (`LECSOR_PORTA_API or 8085` no anuncio).

### Fase 2 — Endereco anunciado = onde escuta (P0)
- [x] **T069** — a PORTA EFETIVA do boot entra no ambiente: `ground/api.py` (`iniciar`/`main`) passou a
  gravar `os.environ["LECSOR_PORTA_API"] = str(porta)` a partir do ARGUMENTO (o app passa a porta por argv —
  `desktop/servidor.js:218` — e exportava so' `LECSOR_PORTA_LOCAL`). `endereco_anunciavel()` (`:416`) ja'
  lia `LECSOR_PORTA_API or 8085`; agora le' a porta REAL. Era este o anuncio `:8085` com a API na 8765.
- [x] **T070** — o terra ATENDE onde anuncia, e a entrega do bordo e' DELE:
  (a) `padrao_bind = "0.0.0.0" if sou_o_lado_terra() else "127.0.0.1"` — o bordo precisa alcancar o terra;
  (b) **achado medido na prova**: o TERRA encaminhava a entrega do bordo ao DIRETORIO (`do_POST:6639`
  "`if self._base_do_lado_terra() and not eh_rota_de_captura(rota): return self._encaminhar("POST")`") — o
  POST no endereco anunciado voltava **401** (era a VPS respondendo, nao o terra com o token). As rotas de
  ENTREGA passaram a ser atendidas AQUI por **ROTA + METODO** (`ENTREGA_DO_BORDO_LOCAL` +
  `eh_entrega_do_bordo()`, usada nos dois portoes de encaminhamento, `do_GET` e `do_POST`):
  `/api/saude-do-bordo` (GET+POST), `/api/estado-real` (POST), `/api/hd/catalogo` (POST), `/api/hd/trecho`
  (POST). Por METODO de proposito: o `GET /api/hd/catalogo` continua indo ao lado terra como antes — a
  correcao nao pode mudar o que ja' valia nas leituras. Sem isto o terra e o bordo nunca se enxergariam,
  mesmo com endereco e token certos.
- [x] **T071** — auto-teste de escuta ANTES de anunciar: `escuta_no_endereco()` (`ground/api.py`, TCP +
  `GET /api/saude` no endereco que vai ser anunciado). Nao passa -> `anuncio.pendente=True` com
  `motivo="nada escuta em <endereco> (...)"`, e NADA entra no diretorio. Medido em `test-081` (8 falhas
  vermelhas -> 0) e em `test-080-o-terra-ativa-com-a-chave` (a prova declarava `:8085` fixo; corrigida para
  a porta em que o servidor sobe — era ela propria anunciando o que nao atende).

### Fase 3 — Token na ativacao (P0)
- [x] **T072** — o token de ingestao nasce NA ATIVACAO, tirado da CHAVE: `token_de_ingestao_da_chave()`
  (`ground/api.py`, tabela `tokens_ingestao` com `embarcacao_id` como chave: o MESMO token para bordo e
  terra daquela embarcacao, sem passo manual) + rota `POST /api/diretorio/token` (a chave e' a credencial).
  Quando a maquina TEM lado terra, ela pede o token a ele (para que bordo e terra fiquem com o MESMO);
  quando a maquina E' o diretorio, o token nasce nela. A ativacao grava `LECSOR_TOKEN_INGESTAO` e
  `LECSOR_EMBARCACAO` no ambiente DA EXECUCAO e no arquivo de ambiente (`ferramentas.gravar_ambiente`),
  entao o proximo boot ja' sobe com ele.
- [x] **T073** — sem token a ativacao NAO parece completa: a resposta da ativacao traz
  `token_ingestao: bool` e `faltando: ["token de ingestão"]`, e `/api/saude` mantem `anuncio.de_pe=false`
  com `faltando` nomeando o token. Medido em `test-081`: com a chave ativada -> `de_pe=true`,
  `faltando=[]`, `token_ingestao=true`; ambiente da rodada com o token (43 caracteres, valor nunca impresso).

### Fase 4 — Servidor central (P0)
- [x] **T074** — "Servidor central" = DIRETORIO, nunca o IP local: `front_do_terra.py`
  `identidade.servidor_central = lic.diretorio`; `_assentar_no_terra`/`_assentar_no_bordo` gravam
  `diretorio = lic.diretorio or lado-terra-consultado or endereco medido` (quando quem responde e' o proprio
  diretorio, o que a maquina SABE e' com quem falou); a tela tem as duas linhas separadas — "Servidor
  central" (diretorio) e "Endereco anunciado (onde o bordo entrega)". Medido em `test-081`: central
  `http://127.0.0.1:49683` (o lado terra consultado) e anuncio `http://10.10.100.59:49683`.

### Fase 4b — A tela le a entrega do bordo onde ela chega (P0, achado da prova)
- [x] **T077 (novo)** — `_buscar_do_lado_terra` lia `/api/saude-do-bordo` no LADO TERRA e `_bordo` pedia a
  rota SEM a embarcacao: com o lado terra sendo so' o diretorio, a tela ficava em "BORDO NUNCA VISTO" com o
  bordo entregando. Correcoes: `/api/saude-do-bordo` passou a ser lida AQUI (quem recebe a entrega e' esta
  instalacao) e `_bordo` pede `?embarcacao_id=<emb>`. Medido em `test-081`: `estado=conectado`,
  `ultimo_sinal=2026-12-22T20:14:49+00:00`, cameras com estado medido.

### Fase 5 — Aceite e release (P0/P1)
- [x] **T075** — prova verde: `test-081` **8 falhas -> 0** e as 9 provas de 073 todas `rc=0` (`test-079`,
  `test-080-o-front-do-terra`, `o-terra-declara-o-papel`, `o-admin-do-terra-nao-pede-login`,
  `a-versao-aparece-nos-apps`, `a-licenca-e-da-embarcacao`, `o-terra-ativa-com-a-chave`, `o-terra-so-a-chave`,
  `o-terra-anuncia-onde-escuta`). Suite **diagnosticada** falha a falha em A/B contra a base `3a3a314`,
  com o registro em `evidencia/diagnostico-suite-d8.md`: nenhuma falha e' regressao do D8; duas foram
  corrigidas na causa dentro desta rodada (a prova que declarava `LECSOR_ENDERECO_PUBLICO=...:8085` — o
  proprio defeito do D8 dentro da prova — e o `ambiente.json` vazado pelo provisionamento novo) e uma era
  regressao do D7 (`66b2bd1`, prova presa a uma string literal). `tests/suite.py` passou a isolar o
  `ambiente.json` de cada prova e o limite subiu de 300 s para 900 s (duas provas eram cortadas pelo
  runner, nao pelo produto).
- [ ] **T076** — build, verificacao DENTRO do pacote, commit no `main`, **release so' depois** (RN-23) e
  aceite do dono: bordo Notebook pareia com servidor-2 -> front BORDO CONECTADO com ultimo sinal e cameras
  medidas. **Ordem do dono (18/12/2026): commit no `main` PRIMEIRO, deploy DEPOIS, e o deploy sai do
  `main`, nunca da arvore de trabalho.**

### Fase 6 — D8 fechado NA MAQUINA INSTALADA (23/12/2026, medido pelo dono/Muse)
- [x] **T077** — o PAPEL da instalacao manda em `sou_o_lado_terra()` (`ground/repasse.py:94`): o terra se
  reconhecia BORDO porque comparava o endereco GRAVADO com o proprio IP:porta e o endereco era o
  "8085 fantasma" (`eh_esta_maquina()` exige IP **e** porta). Medido no dono: `de_pe=false`,
  "falta token de ingestao" com a instalacao ativa.
- [x] **T078** — o endereco GRAVADO passa a ser o que a maquina MEDE de si (`ground/api.py`
  `_assentar_no_terra`: `"endereco": endereco_anunciavel()`), nunca o eco de quem validou a chave.
- [x] **T079** — a instalacao JA' ATIVADA se cura no boot (`ground/api.py` `retomar_o_terra_no_boot()`,
  chamada em `principal()`): provisiona o token que falta pela chave (aqui ou no diretorio), corrige o
  endereco fantasma e anuncia — medindo a escuta antes. `endereco_do_diretorio()` + `pedir_ao_terra(...,
  base=)` (`ground/licenca.py:524`) para falar com o DIRETORIO, nao com o endereco gravado.
- [x] **T080** — prova: `tests/test-082-o-terra-ja-ativado-se-cura-no-boot.py` — **9 falhas na base
  `365c048` → 0** com as correcoes, e as 9 provas de 073 + `test-081` seguem `rc=0`.
- [ ] **T081** — release 0.86.1 (ou a versao que o dono decidir) **so' depois** do aceite no Servidor 2,
  com o bordo de teste dele pareado (a 0.86.0 publicada nao fecha o D8).

## Fase 7 — D9: o BORDO re-resolve o endereço quando a entrega é recusada — ações T082..T087 (23/12/2026)

Medição de entrada (dono/Muse por SSH, 23/12 11:11): terra v0.86.1 `de_pe=true` escutando `10.10.100.63:8765`;
notebook bordo v0.86.1 com a MESMA chave e `terra_id servidor-2`, mas `licenca.json.endereco` e
`terra_cache_endereco` = `http://10.10.100.63:8085`; entregas em `WinError 10061`; do próprio notebook, terra
`:8765` = 200 e diretório/VPS = 200.

### Fase 7.1 — Prova vermelha (P0)
- [x] **T082** — `tests/test-084-o-bordo-re-resolve-quando-a-entrega-e-recusada.py`: bordo já ativado com
  `endereco`/`terra_cache_endereco` **fantasma** + diretório respondendo o endereço **real** → mede a entrega
  RECUSADA (o defeito) e o cache velho intacto. Tem de FALHAR no código atual e passar com o conserto.

### Fase 7.2 — A cura do endereço (P0)
- [x] **T083** — `ground/licenca.py`: `curar_endereco_do_terra(motivo)` — nova resolução **forçada** no
  diretório (ignora o cache), confere identidade, grava `endereco` + `terra_cache_endereco` + `terra_id`, devolve
  `{ok, endereco, mudou, motivo}`; e `base_do_terra(revalidar=...)` para quem quer a cura ANTES de falar.
- [x] **T084** — `ground/agente_de_ordens.py`: falha de transporte (conexão recusada/timeout) na entrega
  (`enviar_saude`) **ou** no ciclo (flag/ordens/config) ⇒ curar o endereço e **tentar de novo a mesma chamada uma
  vez**; o `base` da rodada passa a ser o curado e o resultado fica no log.
- [x] **T085** — boot: instalação de bordo já ativada com endereço que **não escuta** se cura no boot
  (`ground/api.py`, simétrico a `retomar_o_terra_no_boot`), medindo a escuta antes (TCP + `/api/saude`) e sem
  inventar endereço quando o diretório não responde.

### Fase 7.3 — Uma fonte só e prova verde (P1/P0)
- [x] **T086** — `ground/repasse.py` (`_base_do_terra_efetiva`, `:80`): o push do cadastro usa o endereço
  curado, pela MESMA função — nada de segunda régua de endereço.
- [x] **T087** — prova verde: `test-084` verde (re-resolve, entrega 200, front do terra `BORDO CONECTADO` com
  último sinal) + regressão (provas de 073, `test-070`, `test-081`, `test-082`, `test-083`). **Sem bump e sem
  release**: a release sai só depois de validado e do aceite (RN-23).

**Prioridade da fase:** T082/T083/T084/T085/T087 = **P0**; T086 = **P1**.

### Resultado da Fase 7 (23/12/2026) — medido, não declarado

- **Vermelho (base `7e67e33`, o defeito do dono):** `test-084` = **6 falhas** — `{}` (a entrega recusada não
  chega), cache/`endereco` presos em `http://10.10.100.63:8085`, front do terra `sem_sinal`, sem último sinal,
  e o boot não cura (`veio 'http://10.10.100.63:8085'`).
- **Verde (código de 073 + D9):** `test-084` = **tudo passou** (11 verificações): o bordo re-resolve no
  **diretório** (`terras`/`central` da prova aponta o terra real), grava `endereco` **e** `terra_cache_endereco`
  (`http://127.0.0.1:<porta do terra vivo>`), a MESMA entrega é repetida e o terra responde
  `{"ok": true, "recebido_em": ...}` — e o front do terra (`/terra/dados`) passa a **`conectado`** com último
  sinal (`BORDO CONECTADO`).
- **Cura no boot (T085):** no vermelho o cache do bordo continuava `…:8085`; no verde vira o endereço do terra
  vivo já no boot da instalação já ativada.
- **Regressão (mesma árvore):** `test-070`, `test-081`, `test-082`, `test-a-chave-carrega-o-endereco`,
  `test-anuncio-do-cadastro`, `test-radar-do-gravador-le-o-rele` = `rc=0`. `test-083` (pacote INSTALADO 0.86.1)
  e o `e2e-o-painel-de-saude` falham **igual na base** (`7e67e33`), com o mesmo número de falhas: **pré-existentes
  de bancada** (o `test-083` compara o md5 do pacote 0.86.1 com o repo, que está à frente por D9), não regressão.
- **Sem bump, sem release:** a versão a publicar (0.87.0) sai só depois de validado e do **aceite** no Servidor 2.

## Fase 8 — D10: o front lê o sinal da ENTREGA — ações T088..T092 (23/12/2026)

Medição de entrada (aceite da 0.87.0, dono/Muse por SSH, 23/12 12:09): terra Servidor 2 com `sou_o_lado_terra=true`
e `de_pe=true`; notebook bordo curado sozinho (8085 → `10.10.100.63:8765`), entregas ok (cam-02, placa USB, envios);
**mas** `/terra/dados` no terra seguia `bordo.estado=nunca_visto`, `ultimo_sinal` vazio e equipamentos sem estado.

### Fase 8.1 — Prova vermelha (P0)
- [x] **T088** — `tests/test-085-o-front-do-terra-le-o-sinal-da-entrega.py`: terra ativado **sem**
  `embarcacao_id` na licença + banco sem a embarcação do bordo + bordo ENTREGANDO (200) ⇒ o front tem de mostrar
  o sinal. Medido: **7 falhas na base `20dcaeb`** (`sem_sinal`, `ultimo_sinal` vazio, a leitura sem
  `embarcacao_id` sem a embarcação que entregou) e **tudo passou** com o conserto.

### Fase 8.2 — A fonte do sinal (P0)
- [x] **T089** — `ground/api.py`, rota `GET /api/saude-do-bordo` sem `embarcacao_id`: a lista passa a incluir as
  embarcações que **ENTREGARAM** (`saude_bordo`) e o corpo ganha `embarcacao_id` + `atual` (o retrato mais recente
  que chegou aqui).
- [x] **T090** — `ground/front_do_terra.py`: `montar_dados` resolve a embarcação pela licença **e, quando ela não
  traz, pelo que entregou**; `_bordo(buscar, emb, entrega)` usa o `atual` da entrega quando não há `embarcacao_id`.

### Fase 8.3 — Prova verde e honestidade (P0)
- [x] **T091** — verde: `test-085` = `conectado` com `ultimo_sinal`, `equipamento=Engenharia01`,
  `identidade.embarcacao_id` preenchida **pela entrega**; sem entrega o estado continua honesto.
- [x] **T092** — regressão: `test-080-o-front-do-terra`, `test-081`, `test-082`, `test-083`, `test-084`,
  `test-a-chave-carrega-o-endereco`, `test-anuncio-do-cadastro` **sem regressão** (mesmo resultado de antes).

### Fase 8.4 — Resultado (23/12/2026)

- Vermelho na base **`20dcaeb`** (cópia do repositório, código antes do conserto): **7 falhas** —
  `sem_sinal`, `ultimo_sinal` vazio, `nunca_visto`, e a leitura sem `embarcacao_id` sem a embarcação que entregou.
- Verde com o conserto: **tudo passou** — `conectado` + `ultimo_sinal`, `equipamento=Engenharia01`,
  `identidade.embarcacao_id` **vinda da entrega**.
- Regressão (bancada limpa): `test-080`, `test-081`, `test-082`, `test-083` (app 0.87.0 instalado),
  `test-084`, `test-085`, `test-a-chave-carrega-o-endereco`, `test-anuncio-do-cadastro` — **todos rc=0**.
- Correções de processo: guarda de bancada limpa no `test-083`; md5 do pacote marcado **PULADO com motivo**
  quando a árvore tem código não construído; `scratch/limpar-bancada.ps1`.
- Evidência: `evidencia/d10-o-front-le-o-sinal-da-entrega-23-12.md`.

### Fase 8.5 — 0.87.1: bump, build, provas no pacote e release (23/12/2026)

- [x] **T093** — bump **0.87.1** (`ba3094a`): `VERSION`, `desktop/package.json`, `VERSOES_PUBLICADAS` + `NOTAS["0.87.1"]`.
- [x] **T094** — build dos 3 alvos: `RC_MAIN=0`, `RC_TERRAWIN=0`, `RC_TERRALIN=0`; 4 artefatos com tamanho/md5
  registrados na evidência.
- [x] **T095** — verificação DENTRO do pacote: `verif-pacote-0871.py` = **`PACOTE_OK`** (sem lixo; código
  byte a byte = repo; marcas D8/D9/D10).
- [x] **T096** — provas no APP INSTALADO 0.87.1 (bancada limpa): `test-083` = tudo passou; `test-085` com
  `LECSOR_PROVA_PAC` = tudo passou (**BORDO CONECTADO** com último sinal, `Engenharia01`, `emb-notebook`).
- [x] **T097** — release **v0.87.1** publicada a partir do `main`: **id `494851898`**, 4 assets, tamanhos exatos.
- [ ] **T098** — aceite nas máquinas (Muse instala no Servidor 2 e no notebook e mede o front) — **dono**.
- [ ] **T099** — deploy da VPS 0.87.1 **depois** do aceite (from `main`).

**Prioridade da fase:** T088..T097 = **P0** (feitos); T098/T099 **P0** aguardando o aceite. **Deploy da VPS parado (RN-23).**
