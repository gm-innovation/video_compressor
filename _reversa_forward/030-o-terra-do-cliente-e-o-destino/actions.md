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
| T010 | Instalador do terra para Windows: o serviço do Windows equivalente (sem console abrindo e fechando). | T005 | `[//]` | `desktop/construir-instaladores.sh` | 🟡 | `[ ]` |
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
- **T010 (Windows, serviço):** ainda NÃO feito nesta rodada. O terra no Windows usa hoje o instalador NSIS
  único (papel `terra` gravado no pacote) com o `ground/sem_janela.py` da 027 (sem console piscando); falta
  a variante que registra o serviço e grava o endereço, como o instalador Linux faz.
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

