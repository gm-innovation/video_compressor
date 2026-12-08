# Actions: o terra do cliente e o destino

> Identificador: `030-o-terra-do-cliente-e-o-destino`
> Data: `2026-12-07`
> Roadmap: `_reversa_forward/030-o-terra-do-cliente-e-o-destino/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 16 |
| Paralelizáveis (`[//]`) | 5 |
| Maior cadeia de dependência | 5 |

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Adicionar a coluna `terra_url` em `embarcacoes` no schema e criar a migração de adição (sem tocar no acervo). | - | `[//]` | `db/schema-transmissao.sql`, `db/migracao-embarcacao-terra-url.sql` | 🟢 | `[x]` |
| T002 | Fazer a chave de licença carregar o endereço do terra (payload assinado), aceitando a chave antiga sem endereço. | - | `[//]` | `ground/licenca.py` | 🟢 | `[x]` |
| T003 | Fazer o bordo resolver o destino pela chave (a chave vence o `LECSOR_LADO_TERRA_API`, que passa a ser só o padrão da instalação). | T002 | - | `ground/agente_de_ordens.py`, `ground/api.py` | 🟢 | `[x]` |
| T004 | Dar à embarcação o campo de endereço do terra na criação/edição e passar a gerar a chave com esse endereço. | T001 | - | `admin/admin.js` | 🟢 | `[x]` |
| T005 | Embutir o `mediamtx` dentro do pacote por sistema (fora do Docker), pelo binário certo. | - | `[//]` | `desktop/package.json`, `desktop/baixar-servidor.sh` | 🟢 | `[x]` |

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T006 | Prova: a chave carrega o endereço e o bordo o usa como destino (vermelha antes de T002/T003). | T002 | - | `tests/test-a-chave-carrega-o-endereco.py` | 🟢 | `[x]` |
| T007 | Prova: a embarcação guarda o endereço e o admin o leva para a chave. | T001, T004 | - | `tests/test-a-embarcacao-e-o-endereco.py` | 🟢 | `[x]` |
| T008 | Prova: chave antiga (sem endereço) continua válida e cai no padrão da instalação. | T002 | `[//]` | `tests/test-a-chave-antiga-continua-valida.py` | 🟢 | `[x]` | (coberto: §C de test-a-chave-carrega-o-endereco.py e §B de test-o-bordo-envia-para-o-endereco-da-chave.py)

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T009 | Instalador do terra para Linux: script + unidades `systemd` (API e `mediamtx`) + arquivos de configuração a partir do que o repo já embute. | T005 | - | `desktop/construir-instalador-terra.sh`, `desktop/servidor-linux/` | 🟢 | `[x]` |
| T010 | Instalador do terra para Windows: o serviço do Windows equivalente (sem console abrindo e fechando). | T005 | `[//]` | `desktop/servidor-windows/`, `desktop/construir-instalador-terra-windows.sh` | 🟢 | `[x]` |
| T011 | O instalador pergunta/grava o endereço e o domínio do terra e o modo de TLS (HTTPS embutido ou HTTP declarado). | T009 | - | `desktop/servidor-linux/` | 🟢 | `[x]` |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T012 | O terra do cliente publica o vínculo de administração no nosso (URL + identificação), sem abrir porta na rede dele. | T009 | - | `ground/api.py`, `ground/vinculo.py` | 🟢 | `[x]` |
| T013 | O vínculo leva o estado do terra **e o do bordo** (último-sinal-conhecido) para a nossa operação. | T012 | - | `ground/api.py`, `ground/vinculo.py` | 🟢 | `[x]` |
| T014 | Canal de atualização do terra: nós **enviamos** e o **app do cliente autoriza** antes de instalar. | T012 | - | `ground/api.py`, `ground/atualizacao.py` | 🟢 | `[x]` |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T015 | Registrar na trilha imutável quem pediu a atualização, a versão e a autorização do app do cliente. | T014 | - | `ground/api.py`, `ground/atualizacao.py`, `db/schema-atualizacao-terra.sql` | 🟢 | `[x]` |
| T016 | Curta documentação do instalador do terra (o passo a passo que o cliente executa). | T011 | `[//]` | `docs/instalacao-terra.md` | 🟢 | `[x]` |

## Notas de execução

- **T001–T009, T011, T016 — FEITOS E MEDIDOS (07/12/2026).** O endereço do lado terra sai da tela VIVA do
  admin, viaja dentro da chave (envelope assinado) e é lido por quem ENVIA do bordo (`repasse.py`,
  `agente_de_ordens.py`). Prova ponta a ponta: `test-a-embarcacao-e-o-endereco.py` (7/7),
  `test-o-bordo-envia-para-o-endereco-da-chave.py` (9/9), `test-o-instalador-do-terra.py` (21 provas).
- **T008** não ganhou arquivo próprio: o caso "chave antiga continua válida, caindo no endereço da
  instalação" já está provado em §C de `test-a-chave-carrega-o-endereco.py` e §B de
  `test-o-bordo-envia-para-o-endereco-da-chave.py` — arquivo dedicado seria duplicação.
- **T005 (mediamtx embutido por sistema):** o `desktop/construir-instalador-terra.sh` baixa e embute o
  binário Linux certo (amd64/arm64), fora do Docker; o Windows já tinha o `mediamtx.exe` por
  `tools/baixar-mediamtx.sh`. Instalador Linux provado no ensaio: `lecsor-mediamtx.service` executa o
  binário embutido em `<destino>/app/tools/mediamtx/mediamtx`.
- **T010 — FEITO E MEDIDO (08/12/2026).** Espelho Windows do instalador Linux, com o equivalente ao
  `systemd` do Windows: **Tarefas Agendadas no BOOT** (`desktop/servidor-windows/instalar-terra.ps1`), no
  nome do SISTEMA (`S-1-5-18`), com `HighestAvailable` e **sem janela** (`pythonw.exe` para a API e o
  `proxy-tls.py`, o `mediamtx.exe` direto). Grava o `ambiente.json` (endereço e TLS **fora do código**) e
  monta as TRÊS tarefas — API, `mediamtx` e o TLS **só** no modo `embutido`. O modo `-Ensaio` não registra
  nada (escreve as tarefas em `unidades/` e para). Prova: `test-o-instalador-do-terra-windows.py`
  (**14 provas**, o `.ps1` rodando de verdade, `-Ensaio`). Pacote: `construir-instalador-terra-windows.sh`
  (o `.zip` com o python embutido + o `mediamtx.exe`).
- **DEFEITO MEDIDO E CORRIGIDO (08/12/2026):** os dois builders do terra montavam `servidor/` com `cp -a`
  do diretório inteiro e levavam junto **1,2 GB** de artefato de runtime (`ground/medicoes-hd/` com 575 MB,
  `ground/envios/` com 591 MB) e — pior — o **banco local `db/pipeline.db`**, que carrega credencial de
  usuário de teste. Agora os dois excluem o runtime e o banco, e **medem o tamanho** (falha acima de
  400 MB): o pacote do Windows caiu de **1,26 GB para 61,6 MB**. Prova:
  `test-o-pacote-do-terra-nao-leva-o-runtime.py` (**26 provas**).
- **T012/T013 — FEITOS E MEDIDOS (07/12/2026).** A regra do bordo, do lado do terra: **o terra do cliente
  NÃO abre porta — ele PUBLICA.** `ground/vinculo.py` monta o retrato (`retrato()`) e o empurra
  (`empurrar()`) para a nossa operação na rota `POST /api/vinculo/terra`; a nossa operação guarda
  (`registrar()`) em `vinculos_terra` e a operação lê em `GET /api/vinculos` (`listar()`). O retrato leva o
  estado DELE (`estado_do_terra`) e o **último sinal conhecido do bordo** (`estado_do_bordo`, com a IDADE
  em `ha_segundos` — quando o bordo cala, o último sinal continua visível em vez de sumir). A rota é
  fechada por token (`LECSOR_VINCULO_TOKEN`, comparação em tempo constante): sem token do nosso lado nada
  publica. Prova: `test-o-vinculo-do-terra-do-cliente.py` (**14 provas**, servidor e navegador de verdade;
  vermelho confirmado ao desligar o portão de token). Tabela `vinculos_terra` (chave `terra_url +
  embarcacao`, publicação repetida ATUALIZA). Schema: `db/schema-vinculo-terra.sql` (aplicado no boot).
- **T014/T015 — FEITOS E MEDIDOS (07/12/2026).** O canal respeita a regra de nunca abrir porta: a operação
  **registra o pedido** (`atualizacao.pedir`, rota `POST /api/atualizacao/terra`, só admin); o terra do
  cliente o **recebe na resposta** da publicação do vínculo (T012) e o app do cliente **AUTORIZA**,
  devolvendo a decisão na publicação seguinte (`atualizacao.decidir`). A **trilha** `atualizacoes_terra` é
  append-only e **encadeada** (cada evento carrega o `sha` do anterior): `atualizacao.verificar()` confere a
  corrente e a leitura fica em `GET /api/atualizacoes`. Prova:
  `test-o-canal-de-atualizacao-do-terra.py` (**14 provas**; inclui o caso de mexer no banco direto e a
  corrente acusar). Schema: `db/schema-atualizacao-terra.sql` (aplicado no boot).

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-07 | Versão inicial gerada por `/reversa-to-do` | reversa |
| 2026-12-07 | T001–T009, T011, T016 marcados como feitos (T008 coberto por outras provas); T010/T012–T015 em aberto | reversa |
| 2026-12-07 | T012/T013 feitos e medidos (vínculo do terra do cliente: publica estado dele + último sinal do bordo; 14 provas) | reversa |
| 2026-12-07 | T014/T015 feitos e medidos (canal de atualização com autorização do app do cliente + trilha encadeada; 14 provas) | reversa |
| 2026-12-08 | T010 fechado (instalador do terra Windows: Tarefas Agendadas no boot, sem janela; 14 provas) — **as 16 ações da 030 estão fechadas** | reversa |
| 2026-12-08 | Defeito medido e corrigido: os builders do terra levavam 1,2 GB de runtime e o banco local; agora excluem e medem o tamanho (26 provas) | reversa |

