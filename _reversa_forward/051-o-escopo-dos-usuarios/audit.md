# 051 — audit (o que foi medido, com que instrumento)

Escala: 🟢 CONFIRMED (medido nesta rodada, instrumento nomeado) · 🟡 INFERRED · 🔴 GAP.

## A. O cadastro guiado — 🟢

| contrato | instrumento | medido |
|---|---|---|
| papel é escolha, não texto | `tests/e2e-o-escopo-dos-usuarios.py` (A) | `#u-papel` = **SELECT**, **5** opções, nenhuma vazia |
| empresa é escolha com NOME | idem | `#u-empresa` = **SELECT** com `Petrobras`, `Shell Brasil` (antes: `INPUT[text]` pedindo o id) |
| os 5 papéis são cartões com efeito | idem | `.papeis .papel-card` = **5**, cada um com "enxerga: …" |
| a empresa só existe no papel cliente | idem | com `admin`: `offsetParent === null` (**desaparece**) |
| cliente sem empresa é recusado antes da API | idem (A2) | recado *"escolha a EMPRESA…"* e **0** usuários criados |

## B. A coluna "Onde enxerga" — 🟢

| linha | medido no DOM |
|---|---|
| `admin` | `Todas as empresas` + selo `total` |
| `observador` | `Todas as empresas` + selo `leitura` |
| `cliente@` (sem vínculo) | `Petrobras` + `todas as embarcações` |
| `operacao@` (2 concedidas) | `Petrobras` + **`2 de 4`** |
| `tecnico@` | `PC de captura (bordo)` + `bancada` |
| colunas da tabela | 7: E-mail · Nome · Papel · **Onde enxerga** · Ativo · Sessões · Ação — a coluna com o **id cru do cliente saiu** |

As duas linhas de cliente **deixaram de ser idênticas** (checagem nomeada no teste).

## C. O escopo dentro da linha — 🟢

| contrato | medido |
|---|---|
| sem painel no fim da página | `#escopo-de-acesso` → **0** elementos; botão "escopo de acesso" → **0** |
| detalhe entre a linha e a próxima | `y_det = 652`, `y_linha = 595`, `h_linha = 57` (652 = 595+57) e `y_det < y_prox = 846`; `data-uid` igual |
| caixa mestra governa as caixas | marcar "todas as embarcações" → **todas as 4 desabilitadas** |
| observador sem caixa | detalhe do observador: **0** checkboxes, texto com "somente leitura" + "FLIR" |
| salvar muda a linha | marcada **1** embarcação → a linha passa a `1 de 4`; no banco, `GET /api/usuarios/cli-2/embarcacoes` = **1** concedida (`emb-4`) |

## D. Carteira: números e filtros — 🟢

- os 3 `.num-card`: **Usuários 7** · **Enxergam tudo 3** · **Empresas com usuário 2** (Petrobras · Shell Brasil);
- filtro por empresa `shell` → **1** linha; filtro por papel `observador` → **1** linha.

## E. Regressão — 🟢

| teste | resultado |
|---|---|
| `tests/e2e-o-escopo-dos-usuarios.py` (novo) | **31 checagens, 0 falhas**; `run-051-verde.txt` |
| **prova vermelha** (`git stash` de `admin.js`+`api.py`+`admin.css`) | **4 FALHAs nomeadas** e a sonda mede 4 `INPUT[text]` + 9 colunas (`run-051-vermelho.txt`, `mede-051-antes.txt`) |
| `test-escopos-de-acesso` | **verde** (`POST`/`GET` do escopo seguem iguais, 401 sem login) |
| `test-cadastro-so-pelo-admin` | **verde** |
| `test-app-unico-por-papel` | **verde** — pegou uma regressão REAL nesta rodada: eu havia reescrito a frase *"Quem cadastra usuários é o administrador. Não existe cadastro pelo próprio usuário"*; a frase foi restaurada (é contrato desde 19/11/2026) |
| `test_captura_no_admin` | **verde** |
| `e2e-admin-unificado` | **verde** |
| `e2e-a-renovacao-da-tela-da-embarcacao` (050) | **verde** (a área de usuários não toca a tela da embarcação) |

## F. Riscos e limites — 🟡 / 🔴

- 🟡 A coluna **"Credencial"** só aparece quando alguma linha tem credencial medida (`?credencial=1`): antes ela
  ocupava espaço dizendo "não verificado" em 7/7 linhas. Quando aparece, mostra `ok` / `não entra`.
- 🟡 O papel `tecnico` continua **sem** tela própria no admin (é a conta do PC de captura): a linha dele agora
  diz isso, mas não há escopo a editar — é o comportamento do servidor, não uma falta desta rodada.
- 🔴 **Não medido**: a carteira real (30+ usuários em 9 áreas) na VPS — a prova usou carteira semeada. O
  comportamento é o mesmo e o teste cobre as cinco naturezas de escopo, mas o volume real não foi visto.
- 🟢 **Zero mudança de autorização**: nenhuma rota de escrita, nenhum papel, nenhuma regra — só leitura
  (`empresa_nome`/`escopo`/`concedidas`/`total_da_empresa`) e tela.
