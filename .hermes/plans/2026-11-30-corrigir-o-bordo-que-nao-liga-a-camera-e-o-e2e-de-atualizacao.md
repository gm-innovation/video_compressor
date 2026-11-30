# Plano 0.31.0 — o bordo que não liga a câmera (migração + fila de ordens), o E2E de atualização e a instalação do framework Reversa (docs + planos SDD)

Data: 30/11/2026 · Autor: Hermes (Marina) · Estado: **AGUARDANDO APROVAÇÃO** (nada implementado)

Escopo: (a) o defeito de campo — o bordo não liga a câmera (Fases 1–3), (b) o E2E obrigatório de atualização (Fase 4), (c) a publicação da 0.31.0 com prova de campo (Fase 5) e (d) **a instalação do framework `sandeco/reversa` no projeto, com a documentação atualizada e os planos em SDD (Fase 6)**.

## 1. O que o dono relatou (verbatim)

> "deixei o sistema no pc de captura rodando por 2 dias, aparentemente está gravando e tem 3868 blocos no hd, porém, tento religar as câmeras no painel do cliente e a resposta que tenho é a seguinte: **'a máquina de captura não concluiu o pedido (sem resposta)'**"

> "e como isso passou nos testes?" · "mas precisa fazer os testes de ponta a ponta quando há uma nova versão, exatamente pra ver se nada falta ou quebra"

## 2. O que foi MEDIDO (não é hipótese)

| # | Medida | Onde | Evidência |
|---|---|---|---|
| M1 | **42.958 ×** `sqlite3.OperationalError: no such column: pid_criado_em` | `D:\logs\api-erro.log` | traceback: `api.py:4870` → `ing_ligar_camera` → `ingestao.ligar_camera` → `ao_vivo` → `_camera_em_uso` (`ground/ingestao.py:1291`) |
| M2 | **64 ×** `flag/config: NAO consegui ligar a camera … (nao alcancei a API local (RemoteDisconnected: Remote end closed connection without response))` | `D:\logs\agente-ordens.log` | de ~07:58 até 09:53, a cada ~15 s |
| M3 | **0 ×** `recebi N ordem(ns) do lado terra` | `D:\logs\agente-ordens.log` | a fila `/api/ordens` nunca é lida |
| M4 | **12 ordens `iniciar`** com `estado='pedido'` e `entregue_em` vazio; última atendida **27/11 16:21:32Z** | `ordens_do_bordo` (banco real da VPS) | consulta medida na VPS |
| M5 | **9 transmissões** de 30/11 morreram 32–35 s depois do clique, motivo literal *"a maquina de captura nao concluiu o pedido (sem resposta)"* | `transmissoes` (VPS) | `SEGUNDOS_SEM_RESPOSTA = 30` (`ground/api.py:574`) · motivo em `ground/api.py:2183` |
| M6 | O bordo **está vivo**: gravador de pé, bloco novo às 09:54, `gravador.log` com 53 MB | logs do PC de bordo | o `bordo_mudo` do reaper **não** disparou |
| M7 | `garantir_schema()` só é chamado em 3 lugares: `ground/ingestao.py:259` (`iniciar()`), `:732` (`listar()`), `ground/api.py:6319` (uma rota) | código | nenhum deles está no caminho `ligar_camera → ao_vivo` |
| M8 | `db/schema-ingestao.sql` **existe** no pacote instalado e **contém** `pid_criado_em` | `desktop/dist/unico/win-unpacked/resources/servidor/db/` | o furo não é arquivo faltando: é a migração que nunca roda |
| M9 | `uma_rodada` (`ground/agente_de_ordens.py:748`) lê a flag e **retorna** (`return 0`) **antes** de perguntar `/api/ordens` | código | o caminho das ordens só é alcançado quando `ler_flag()` devolve `None` (terra antigo) |
| M10 | A suíte de 58 provas roda na bancada com banco **novo**; `tests/test-identidade-de-processo.py:131` **chama** `garantir_schema()` antes de conferir a coluna | `tools/regressao-0130.py`, `tests/` | mede "a migração funciona quando chamada", nunca "a migração é chamada" |

## 3. As duas causas (independentes, as duas P0)

**Causa A — a migração do banco nunca roda no caminho vivo (defeito da 0.30.0, regressão minha).**
A 0.30.0 passou a ler `pid_criado_em` em `_camera_em_uso()`. O banco do PC de bordo foi criado por uma versão antiga e **não tem a coluna**; `garantir_schema()` — que faz o `ALTER TABLE` — não é chamado no caminho `ligar_camera`. A primeira tentativa de ligar a câmera levanta `OperationalError`, o handler da API morre **sem responder** e o agente recebe `RemoteDisconnected`. A câmera nunca sobe.

**Causa B — a fila de ordens ficou órfã e o reaper julga por ela.**
Desde que a flag passou a funcionar (0.7.0), `uma_rodada` lê a flag e sai antes de perguntar as ordens: nenhuma ordem é entregue (`entregue_em` vazio, M4). O reaper do terra (`ground/api.py:2133-2139`) fecha a sessão do cliente quando existe ordem `estado='pedido'` com mais de 30 s — daí a mensagem exata que o dono viu. O sinal correto (a batida do bordo) existe e está saudável (M6): o `sem_resposta` está julgando pelo canal errado.

## 4. O que este plano NÃO cobre

- A **janela de terminal** que reabre no PC de bordo e a **cota do HD que não aparece com 1 disco** — já têm plano próprio, `.hermes/plans/2026-11-27-janela-de-terminal-no-pc-de-bordo-e-a-cota-do-hd-que-nao-aparece.md`, e passam a **0.32.0** (o defeito de campo é P0 e vem antes).
- J5 (apagar a gravação quando o cliente sai da tela), a pergunta "excluir câmera = desativar ou remover", analytics sem dado e os itens já listados como pendentes.

---

## FASE 1 — Reproduzir o defeito antes de tocar no código (P0)

- **P0 · Prova vermelha obrigatória (test-driven):** novo `tests/test-bordo-que-nao-liga-a-camera.py` que (a) monta um `pipeline.db` com o **schema antigo** — sem a coluna `pid_criado_em` —, (b) chama `ingestao.ligar_camera(...)` e (c) **falha** hoje com `no such column: pid_criado_em`. Sem essa prova vermelha registrada, nenhuma linha de correção entra.
- **P0 · Prova do caminho vivo:** o mesmo teste chama a rota `POST /api/cameras/ligar` no servidor de bancada com o banco antigo e exige **resposta HTTP** (não morte de conexão).
- **P0 · Congelar a evidência:** guardar o recorte do `api-erro.log` (as 42.958 linhas somadas) e do `agente-ordens.log` em `evidence/` para o veredito final.
- **P1 · Medir no banco real da VPS** quantas ordens `iniciar` ficaram órfãs **por dia** desde 0.7.0 (não só as 12) — número para o fechamento.
- **P2 ·** Repetir a prova com o banco do PC de bordo copiado (se o dono autorizar o `scp` do `%APPDATA%\LECSOR\pipeline.db`), que é a única amostra que prova o defeito no ambiente real.

## FASE 2 — Correção da causa A: a migração passa a rodar sempre (P0)

- **P0 · Migração no boot da API:** `garantir_schema()` chamado no start de `ground/api.py`, **antes** de qualquer rota subir. É a correção de causa: a migração deixa de depender de qual rota o cliente abriu.
- **P0 · Migração no caminho do bordo:** `garantir_schema()` no início de `ligar_camera()` e `desligar_camera()` (e em `ao_vivo()`), para que nenhuma origem de chamada possa escapar da migração.
- **P0 · A API não morre sem responder:** o handler de requisições passa a capturar exceção e devolver **500 com o erro em JSON** — o agente já trata corpo JSON de erro (`agente_de_ordens._http`); hoje ele recebe conexão fechada e o defeito aparece como `RemoteDisconnected`, sem causa legível. Teste mede o status 500 e o texto.
- **P0 · Prova verde:** a prova vermelha da Fase 1 passa a verde; o `_camera_em_uso` responde sem erro num banco migrado na hora.
- **P1 · Defesa em profundidade:** `_camera_em_uso()` deixa de derrubar o processo se a coluna não existir (leitura tolerante) — não substitui a migração, cobre o caso de um banco novo aparecer no meio da vida do processo.
- **P1 · A migração não engole falha:** o `except sqlite3.OperationalError: pass` do `ALTER TABLE` (que engole também "banco travado"/"sem permissão") passa a registrar a exceção; só o caso "coluna já existe" é silencioso, checando `PRAGMA table_info`.
- **P2 · Auditar as 5 colunas da migração** (`srt_host`, `declarado_em`, `declarado_por`, `recebido_em`, `pid_criado_em`) e conferir quais podem faltar em bancos antigos — o defeito é de uma, mas a classe é a mesma.

## FASE 3 — Correção da causa B: a fila de ordens e o reaper (P0)

- **P0 · O agente consome a fila de ordens além da flag:** em `uma_rodada`, o caminho da flag não pode mais ser um `return` cego — a fila é perguntada (espera curta/zero, sem quebrar a cadência de 2 s da flag) e as ordens são atendidas.
- **P0 · A flag entrega a ordem pendente:** a rota `GET /api/estado-desejado` marca as ordens `iniciar`/`parar` pendentes daquela embarcação como entregues (`entregue_em`), porque a leitura da flag **é** a entrega — assim o registro de auditoria (o "nada é apagado") reflete a verdade e o reaper volta a ter dado confiável.
- **P0 · O `sem_resposta` deixa de fechar sessão com o bordo vivo:** o bloco `sem_resp` (`ground/api.py:2181-2184`) passa a exigir que o bordo esteja mudo (último sinal mais velho que `SEGUNDOS_SEM_BORDO`), reaproveitando o `bordo_mudo` que já existe e já está correto; a sessão do cliente só cai por: batida ausente na tela (60 s), fim do tempo, ou bordo mudo.
- **P0 · Prova:** novo `tests/test-fila-de-ordens-e-reaper.py` — (a) com a flag viva, a ordem é entregue e `entregue_em` é preenchido; (b) ordem não entregue **não** fecha a sessão de um bordo que está batendo ponto; (c) bordo mudo **fecha** com motivo `sem_sinal`.
- **P1 · Medir no banco real da VPS** que as 12 ordens órfãs passam a ser entregues após o deploy (elas ficam como histórico, nada é apagado).
- **P2 ·** Revisar se a rota `/api/ordens` (long poll) ainda é necessária como canal; se ficar só como auditoria, marcar como legado no código e no plano, sem removê-la.

## FASE 4 — O E2E obrigatório a cada versão (P0) — a causa de "como isso passou nos testes?"

- **P0 · Bloco de ATUALIZAÇÃO na suíte:** `tools/regressao-0130.py` ganha o bloco `RODADA 0.31.0 — ATUALIZAÇÃO`, que roda o caminho vivo contra um banco **criado pela versão anterior** (schema de `git show <tag-anterior>:db/schema-ingestao.sql`), não só contra banco novo. É o teste que faltava e que teria pegado este defeito.
- **P0 · E2E "o cliente clica ligar → o bordo sobe a câmera":** prova de ponta a ponta na bancada (cliente → terra → flag → agente → API local → ingestão `no_ar`), com câmera de teste. Hoje a prova de navegador existente mede só o lado do cliente: nenhum teste mede a câmera subindo no bordo.
- **P0 · E2E de INSTALAÇÃO sobre a versão anterior, no PC:** instalar a versão N sobre a N-1 num `%APPDATA%\LECSOR` que já existe (com banco e escolha de HD da versão velha) e medir o caminho real. É o smoke do PC de captura real que está **não iniciado** desde a 0.29.0.
- **P0 · Precondição de publicação:** o `tools/publicar-releases.py` (ou o script de deploy) passa a exigir o bloco de atualização verde. Regra: **versão sem E2E de atualização não é publicada.**
- **P1 · E2E no pacote:** rodar o mesmo E2E contra o `desktop/dist/unico/win-unpacked` (app empacotado), não só contra o clone, antes de gerar o instalador.
- **P1 · Registro da regra:** a lição entra na skill `pipeline-video-bordo-terra` ("toda versão publica com E2E de atualização; banco antigo é caso de teste obrigatório").
- **P2 ·** Estender o bloco de atualização para cobrir também `hd-escolha.json` e a licença (hoje só cobertos por teste unitário).

## FASE 5 — Publicar 0.31.0 e provar no campo (P0)

- **P0 ·** Fechar 0.31.0: bump, regressão completa (58/58 + os blocos novos), `unittest`, instalador, release, deploy na VPS, push.
- **P0 · Prova de campo no PC de bordo:** instalar a 0.31.0, abrir o painel do cliente, clicar em ligar e **ver o vídeo**. Critério: `agente-ordens.log` sem `RemoteDisconnected`; ingestão `no_ar`; `ordens_do_bordo` com `entregue_em` preenchido; nenhuma sessão fechada por `sem_resposta`.
- **P0 · Verificar a não-regressão da causa B:** o gravador (3.868 blocos) tem de continuar de pé e gravando depois da atualização — a correção não pode mexer no relé nem no supervisor.
- **P1 · Publicar de novo em caso de achado novo** — o mesmo E2E de atualização roda a cada publicação; achado que mude escopo volta para este plano.
- **P2 ·** O plano 0.32.0 (janela + cota do HD) assume a vez depois do veredito da 0.31.0.

## FASE 6 — Instalar o framework `sandeco/reversa` no projeto: documentação atualizada e planos em SDD

**Por que (medido):** a documentação do produto está defasada — `docs/matriz-de-permissoes-0.8.0.md` está **parada na 0.8.0** (última alteração 18/11/2026) enquanto o produto está na 0.30.0, `docs/instalacao-transmissao-a-pedido.md` é de 18/11, e o `README.md` (37 KB) de 26/11; a área "Projeto" do admin lê `db/fases-seed.json` parado em 09/11/2026. Nada disso é regenerado a partir do código, então envelhece a cada versão. O framework foi feito exatamente para isso: extrair do código existente as especificações rastreáveis e mantê-las operacionais para o agente.

**Onde instalar (decisão de infraestrutura que esta fase executa):** o Reversa precisa de Node 18+ e de um agente de código presente no repositório; na LECSOR esse ambiente é a VPS (Claude Code alimentado pela OpenRouter, com Node 24.22.2 portátil em `/opt/data/tools/node24`). Hoje o repositório do produto **não** está lá — em `/work` só existem Dock-Check, arrow e arrow-bolt —, então a fase começa clonando-o.

### P0 — Infraestrutura e instalação
- **P0 · Clone do produto no ambiente do agente:** clonar `gm-innovation/video_compressor` em `/work/lecsor-pipeline-video` (ou o caminho canônico de `/work`), com o token já existente na VPS (`~/.hermes/vps-deploy/gh-token.txt.norm`), e **nunca** deixar o token no remoto, no `.git/config` versionado ou impresso. Confirmar `git log -1` = `b2db628`.
- **P0 · Pré-requisitos medidos antes de instalar:** `node --version` ≥ 18 (esperado 24.22.2), `npx --version`, e alcance do registry (`npm ping`). Node fora do range é a primeira armadilha medida — checar antes, não depois.
- **P0 · Instalação não destrutiva:** `npx reversa install` na raiz do clone, com **todos os agentes**, sem mexer no legado (a regra do instalador é só criar: `CLAUDE.md`/`AGENTS.md`, `.agents/skills/`, `.claude/skills/`, `.reversa/`). **Armadilha medida nesta casa:** o npm do runtime bloqueia `install-scripts` (`allowScripts`) — se o pacote não materializar, aprovar explicitamente e reexecutar, e **verificar o que foi criado** (contagem de arquivos + `state.json`) em vez de confiar no "done" do instalador.
- **P0 · Higiene de segredo:** a varredura do framework é read-only sobre o código, mas o clone na VPS passa a ter `ground/.env.local` e afins — conferir `.gitignore` e rodar a checagem de segredo antes de qualquer commit gerado pelo agente.
- **P0 · Prova de instalação:** `npx reversa doctor` (ou equivalente) com saída colada no fechamento, mais a lista dos arquivos criados.

### P0 — Documentação atualizada a partir do código (o motivo principal)
- **P0 · Rodar o pipeline de descoberta** no clone (`/reversa` no agente) para gerar `_reversa_sdd/`: arquitetura, dicionário de dados (as tabelas `ingestoes`, `transmissoes`, `ordens_do_bordo`, `saude_bordo`, `desejo_camera`…), máquinas de estado (transmissão, ingestão, gravador), contratos de rota (`/api/estado-desejado`, `/api/ordens`, `/api/cameras/ligar`…), matriz de permissões e as decisões de arquitetura retroativas.
- **P0 · Atualizar a documentação defasada** com o material extraído: `docs/matriz-de-permissoes-0.8.0.md` → versão atual, `docs/instalacao-transmissao-a-pedido.md`, `INSTALAR-PC-DE-CAPTURA.md` e o `README.md`, cada afirmação com a marca de confiança 🟢 CONFIRMED (arquivo:linha) / 🟡 INFERRED / 🔴 GAP — é o que permite separar "documentação velha" de "não medido".
- **P0 · Aceite com número:** a matriz de permissões tem de bater com o código medido (o papel `tecnico` e a lista real de rotas), e todo 🔴 GAP vira item de plano, não texto solto.
- **P1 · Publicar a documentação** (o mini-site HTML que o framework gera) num endereço interno, para o dono e os clientes lerem o que existe hoje.

### P1 — Planos em SDD
- **P1 · Adotar o formato SDD nos planos novos:** `requirements → clarify → plan → to-do → actions`, com as specs do `_reversa_sdd/` como fonte — o plano passa a citar a spec em vez de redescobrir o sistema. O arquivo em `.hermes/plans/` continua sendo o destino (regra do dono: plano em arquivo antes de implementar).
- **P1 · Primeiro uso real:** reescrever **este** plano (0.31.0) no formato SDD quando as specs existirem, para o dono comparar os dois formatos lado a lado antes de virar padrão.
- **P1 · Registrar os defeitos no Bug Agent** (memória `SPEC ↔ CODE ↔ TEST ↔ BUG`): as duas causas desta correção (migração que não roda; fila de ordens órfã) entram como as primeiras fichas, com o teste que faltava em cada uma — a resposta estrutural ao "como isso passou nos testes?".

### P2 — Guarda-corpo e escopo
- **P2 · Gate:** nada que o agente escrever em `.reversa/` ou `_reversa_*` entra em produção sem revisão humana; a publicação continua sob o gate Jev e o deploy da VPS.
- **P2 · O que não fazer:** não dar ao framework acesso de escrita no código de produção nesta fase (ele é read-only por desenho); não substituir o E2E da Fase 4 por spec — spec não roda teste.
- **P2 · Manutenção:** uma rotina (mensal ou por versão) roda o `update` do framework e regenera a documentação; a documentação velha volta a envelhecer se ninguém marcar a data no cabeçalho.

### P2 — Governança
- **P2 · Contrato de terceiros:** registrar no vault e no repo a versão instalada, a licença (MIT; Impeccable Apache 2.0) e o commit de origem, como já é regra para o JAR do jadx na skill `rea-engenharia-reversa-vps`.
- **P2 ·** A decisão de instalar (e o que foi adotado como método) entra na skill `pipeline-video-bordo-terra` — método de bug e escala de confiança valem em toda sessão, não só nesta.

---

## Anexo I — Estudo do repositório `sandeco/reversa`

**O que é (medido no README do repo, 21/10/2026, 2,1k estrelas, licença MIT, paper arXiv 2605.18684):** um framework de *engenharia reversa de especificação*. Instalado dentro do projeto legado (`npx reversa install`, Node 18+), ele orquestra um time de agentes de IA que analisa o código existente e gera **especificações executáveis e rastreáveis** para outro agente de código usar. Não é framework de teste nem de runtime: é a ponte entre o legado e o agente.

**Como funciona:** pipeline `Reconnaissance → Excavation → Interpretation → Generation → Review` (Scout, Archaeologist, Detective, Architect, Writer), mais times independentes: Forward (spec → código), Migration, Pricing, Front-end (Impeccable), Docs, **Bug Agents** e Code Quality. Escrita restrita a `.reversa/`, `_reversa_sdd/`, `_reversa_bugs/`, `_reversa_forward/`; o legado **nunca** é modificado sem gate de diff aprovado. Toda afirmação nas specs carrega a marca de confiança 🟢 CONFIRMED (com arquivo:linha) / 🟡 INFERRED / 🔴 GAP.

**O que interessa diretamente para o nosso caso:**

1. **Bug Agents — memória causal de defeito:** cada defeito nasce com front matter YAML rastreável por `SPEC ↔ CODE ↔ TEST ↔ BUG`, plano de correção visual aprovado **antes** de qualquer mudança, e `DONE.md` no fechamento. Registrar e corrigir são atos separados. É exatamente a resposta estrutural ao "e como isso passou nos testes?" — o defeito fica preso ao teste que faltou.
2. **Bug Fix — a ordem que já seguimos por instinto:** cápsula de reprodução, causa-raiz com evidência, **teste que falha antes** da correção (primeiro gate), depois o conjunto de mudanças (segundo gate), e veredito de spec. Dois portões de aprovação.
3. **Depth Inspection:** varredura profunda de uma funcionalidade por lentes (conformidade à spec, fluxo de dados, contratos, estados de erro, cobertura de teste, concorrência) — o instrumento certo para varrer o caminho ao vivo do bordo depois deste defeito.
4. **Bug Graph / matriz de rastreabilidade:** views geradas (índice, catálogo, matriz de impacto, grafo) que ligam BUG ↔ SPEC — serve de molde para o nosso registro de auditoria (a regra do dono: "nada é apagado").
5. **Escala de confiança 🟢🟡🔴:** a nossa regra de "sem medida, a jornada é NÃO MEDIDA" em formato de marca em cada afirmação. Adotável já.
6. **Safety net dos Code Quality Agents:** para mexer em código que funciona, rede de testes de caracterização + prova de preservação de comportamento antes do diff. Vale para o gravador/relé, que **não** pode ser tocado por acidente nesta correção.

**O que não serve / limites honestos (verificados no README):** Reversa **não** roda teste, não gera prova de campo e não substitui o nosso E2E — ele é documentação/spec. Ele é feito para viver dentro do repositório com um agente de código presente; na nossa topologia isso significa o repo do produto no ambiente do Claude Code (hoje o repo do produto **não** está na VPS: em `/work` só existem Dock-Check, arrow e arrow-bolt). O framework também é opinativo quanto a pastas (`_reversa_*`) e traz 11 times — adotar tudo seria over-engineering para o nosso tamanho; o valor está no método dos Bug Agents e da escala de confiança.

**Decisão do dono (30/11/2026):** instalar o framework **no projeto**, não só adotar o método — "ele é importante em vários aspectos, inclusive na nossa documentação que está defasada e na criação dos planos com sdd". O método (prova vermelha antes da correção; defeito preso a SPEC↔CODE↔TEST; escala 🟢🟡🔴; rede de caracterização antes de mexer no que funciona; dois portões de aprovação) continua sendo adotado como regra do projeto na skill `pipeline-video-bordo-terra`, **junto** com a instalação: a execução está na **Fase 6** deste plano (infraestrutura na VPS → clone do produto → `npx reversa install` → descoberta → documentação atualizada → planos em SDD), e a dependência declarada é o repo do produto dentro do ambiente do agente de código (hoje ausente de `/work` na VPS).

## Anexo II — Rastreabilidade

| Defeito | Spec/ponto do sistema | Código | Teste que faltava |
|---|---|---|---|
| Migração não roda no caminho vivo | ingestão/declaração de câmera | `ground/ingestao.py:1291`, `:38-51` | `tests/test-bordo-que-nao-liga-a-camera.py` (novo) |
| Fila de ordens órfã | comando terra → bordo | `ground/agente_de_ordens.py:748` | `tests/test-fila-de-ordens-e-reaper.py` (novo) |
| Reaper julga pelo canal errado | sessão do cliente | `ground/api.py:2133-2184` | idem |
| Suíte não cobre atualização | publicação de versão | `tools/regressao-0130.py` | bloco `RODADA 0.31.0 — ATUALIZAÇÃO` |

## STATUS DA EXECUÇÃO (30/11/2026)

| Fase | O que é | Estado (medido) |
|---|---|---|
| 1 | Prova VERMELHA do defeito de campo | ✅ `tests/test-bordo-que-nao-liga-a-camera.py` (banco no schema antigo → a primeira leitura do caminho vivo passa a migrar) |
| 2 | Migração no caminho vivo + nenhum pedido sem resposta | ✅ `_migrar_uma_vez()` em 6 funções de `ground/ingestao.py`; `garantir_schema()` no boot de `ground/api.py`; `handle_one_request` → 500 com motivo |
| 3 | A leitura da flag é a entrega (fila deixa de ficar órfã) | ✅ `marcar_ordens_entregues_pela_flag()` + chamada na rota `/api/estado-desejado`; `tests/test-fila-de-ordens-e-reaper.py` verde (8/8) |
| 4 | E2E de atualização obrigatório | ✅ as duas provas novas entraram na suíte; o E2E ao vivo da flag **deixou de poder passar sem medir** (sem dispositivo → FALHA, era "NÃO MEDIDO" e OK) |
| 5 | Publicar 0.31.0 com prova de campo | ⏳ bump + commit + release + deploy VPS; a prova de campo no PC de captura depende do dono instalar o `LECSOR-0.31.0-x64.exe` e clicar ligar no painel |
| 6 | Instalar o framework Reversa no projeto | ✅ `npx reversa install` v1.3.6 **no repo** (engines: Claude Code, Opencode, Hermes; idioma pt-br; `_reversa_sdd`; artefatos commitados): `.reversa/` + `.agents/skills/reversa-*` (679 arquivos), `AGENTS.md`, `CLAUDE.md` |
