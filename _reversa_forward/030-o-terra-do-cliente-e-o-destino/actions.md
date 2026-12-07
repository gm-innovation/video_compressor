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
| T001 | Adicionar a coluna `terra_url` em `embarcacoes` no schema e criar a migração de adição (sem tocar no acervo). | - | `[//]` | `db/schema-transmissao.sql`, `db/migracao-embarcacao-terra-url.sql` | 🟢 | `[ ]` |
| T002 | Fazer a chave de licença carregar o endereço do terra (payload assinado), aceitando a chave antiga sem endereço. | - | `[//]` | `ground/licenca.py` | 🟢 | `[ ]` |
| T003 | Fazer o bordo resolver o destino pela chave (a chave vence o `LECSOR_LADO_TERRA_API`, que passa a ser só o padrão da instalação). | T002 | - | `ground/agente_de_ordens.py`, `ground/api.py` | 🟢 | `[ ]` |
| T004 | Dar à embarcação o campo de endereço do terra na criação/edição e passar a gerar a chave com esse endereço. | T001 | - | `admin/admin.js` | 🟡 | `[ ]` |
| T005 | Embutir o `mediamtx` dentro do pacote por sistema (fora do Docker), pelo binário certo. | - | `[//]` | `desktop/package.json`, `desktop/baixar-servidor.sh` | 🟡 | `[ ]` |

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T006 | Prova: a chave carrega o endereço e o bordo o usa como destino (vermelha antes de T002/T003). | T002 | - | `tests/test-a-chave-carrega-o-endereco.py` | 🟢 | `[ ]` |
| T007 | Prova: a embarcação guarda o endereço e o admin o leva para a chave. | T001, T004 | - | `tests/test-a-embarcacao-e-o-endereco.py` | 🟢 | `[ ]` |
| T008 | Prova: chave antiga (sem endereço) continua válida e cai no padrão da instalação. | T002 | `[//]` | `tests/test-a-chave-antiga-continua-valida.py` | 🟢 | `[ ]` |

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T009 | Instalador do terra para Linux: script + unidades `systemd` (API e `mediamtx`) + arquivos de configuração a partir do que o repo já embute. | T005 | - | `desktop/construir-instalador-terra.sh`, `desktop/servidor-linux/` | 🟡 | `[ ]` |
| T010 | Instalador do terra para Windows: o serviço do Windows equivalente (sem console abrindo e fechando). | T005 | `[//]` | `desktop/construir-instaladores.sh` | 🟡 | `[ ]` |
| T011 | O instalador pergunta/grava o endereço e o domínio do terra e o modo de TLS (HTTPS embutido ou HTTP declarado). | T009 | - | `desktop/servidor-linux/` | 🟡 | `[ ]` |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T012 | O terra do cliente publica o vínculo de administração no nosso (URL + identificação), sem abrir porta na rede dele. | T009 | - | `ground/api.py` | 🟡 | `[ ]` |
| T013 | O vínculo leva o estado do terra **e o do bordo** (último-sinal-conhecido) para a nossa operação. | T012 | - | `ground/api.py` | 🟡 | `[ ]` |
| T014 | Canal de atualização do terra: nós **enviamos** e o **app do cliente autoriza** antes de instalar. | T012 | - | `ground/api.py`, `admin/admin.js` | 🟢 | `[ ]` |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T015 | Registrar na trilha imutável quem pediu a atualização, a versão e a autorização do app do cliente. | T014 | - | `ground/api.py` | 🟢 | `[ ]` |
| T016 | Curta documentação do instalador do terra (o passo a passo que o cliente executa). | T011 | `[//]` | `docs/instalacao-terra.md` | 🟢 | `[ ]` |

## Notas de execução

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-07 | Versão inicial gerada por `/reversa-to-do` | reversa |
