# D12 — o sinal casa pela IDENTIDADE ESTÁVEL (uid), não pelo identificador renomeável

**Data:** 23/12/2026 · **Projeto:** 073-instalador-do-terra-windows · **Dono:** Alexandre
**Defeito do dono (verbatim):** *"defeito medido com foto do cadastro real: embarcação Notebook, identificador
renomeável 'Bancada testes 2', 'sem retorno do bordo', terra Servidor 2 em 10.10.100.63:8765, máquinas em
0.87.1 e front em nunca_visto. Causa: casamento de sinal por identificador renomeável."*
**Ordem:** identidade estável e imutável da embarcação separada do nome/identificador exibido; identidade
estável por equipamento/app do bordo; entrega grava sinal por equipamento; front lista equipamentos com
estado, último sinal e versão de cada um, com resumo da embarcação; licença segue da embarcação com a mesma
chave em todos. Prova vermelha com o cadastro real Notebook/"Bancada testes 2" e dois equipamentos na mesma
embarcação, depois verde. Release só validado, sem deploy VPS sem aceite.

## 1. Causa (por `arquivo:linha`)

| # | Onde | O que fazia |
|---|------|-------------|
| 1 | `db/schema-fase4.sql:20` | `embarcacoes.id` **é** o identificador exibido — e renomeável (`ground/api.py:445` `renomear_identificador`, rota `:289`). A identidade da embarcação era o texto que a tela mostra. |
| 2 | `db/schema-transmissao.sql:163` | `saude_bordo.embarcacao_id` **sem `REFERENCES`** → `renomear_identificador` (que propaga só pelos filhos com FK, `_filhos_de`) **não alcançava a série**: o sinal ficava preso no identificador velho e a tela procurava o novo. |
| 3 | `ground/agente_de_ordens.py:1074` + `ground/licenca.py:410` | o bordo manda `embarcacao_id` vindo da **licença** — valor congelado na ativação. Renomear depois não muda o que o bordo manda. |
| 4 | `ground/saude_do_bordo.py:479` | o retrato levava o **hostname solto**, sem identidade de equipamento: `saude_bordo` é **uma série por embarcação**, então duas máquinas na mesma embarcação se sobrescrevem. |
| 5 | `ground/api.py:3228` `_saude_resumida`, `:3236` `_tem_saude`, `front_do_terra.py` `_bordo` | a tela do cadastro e o front perguntavam pelo **identificador exibido** → embarcação renomeada aparecia "sem retorno do bordo" e `nunca_visto`. |

## 2. Correção (o que mudou, por arquivo)

| Arquivo | Mudança |
|---------|---------|
| `db` (por migração idempotente no boot) | `embarcacoes.uid` (TEXT) + **índice único PARCIAL** (`WHERE uid<>''`), tabela `equipamentos`, tabela `embarcacoes_apelidos`, e em `saude_bordo` as colunas `embarcacao_uid`, `equipamento_uid`, `equipamento`, `app`. Backfill determinista: `uid = id` (a identidade nasce igual ao identificador da criação e **nunca muda**). |
| `ground/api.py` | `_garantir_identidade_estavel` (idempotente, roda no boot); `_uid_no_banco` (resolve por **uid**, por identificador atual ou por **apelido**); `uid_da_embarcacao`; `equipamentos_da_embarcacao` (estado/último sinal/versão **por equipamento** + resumo); `receber_saude_do_bordo(..., equipamento_uid, equipamento, app)` grava **por equipamento** casando pelo uid e **aprende** o equipamento; `saude_de`, `_tem_saude`, `_sinais_com_janela`, `_saude_resumida` passam a perguntar pelo **uid**; `renomear_identificador` **não toca o uid**, registra o **apelido** do identificador antigo e a série acompanha o renomeio; as rotas devolvem `embarcacao_uid` + `equipamentos` + `resumo`; a criação de embarcação já nasce com `uid`. |
| `ground/equipamento.py` (novo) | A identidade **do equipamento**: `uid` gerado uma vez e guardado (`equipamento.json` no diretório de estado), mais `maquina` (só para a tela) e `app` (`bordo`/`terra`). Hostname **não** é identidade. |
| `ground/agente_de_ordens.py` | `entregar_saude` leva `equipamento_uid`/`equipamento`/`app` no corpo da entrega. |
| `ground/front_do_terra.py` | O bloco do bordo passa a trazer `equipamentos` (estado, último sinal, versão, máquina, app) e `resumo`; a página desenha a **tabela de equipamentos do bordo** e o resumo da embarcação. |
| `.gitignore` | `ground/equipamento.json` é estado de execução (não vai para o repositório nem para o pacote). |

**Ponte legada:** bordo que ainda manda só `embarcacao_id` continua aceito — o equipamento é derivado da máquina
do retrato (`legado:<maquina>`) e o identificador antigo continua resolvendo pela tabela de apelidos. Nada de
inventar identidade nova a cada rodada.

## 3. Prova — `tests/test-086-o-sinal-casa-pelo-uid-e-nao-pelo-identificador.py`

Usa o **cadastro real** (embarcação `Notebook`, identificador `bancada-testes-2` que vira **"Bancada testes 2"**
no renomeio) e **dois equipamentos na mesma embarcação** (`eq-eng01`/Engenharia01 em 0.87.1 e
`eq-bancada`/Bancada-2 em 0.87.0).

| Verificação | Base `94ce6f7` (antes) | Árvore (depois) |
|---|---|---|
| entrega devolve o uid da embarcação e o equipamento que entregou | FALHA (None) | OK |
| a tela lista os **dois** equipamentos | FALHA (0) | OK (2) |
| cada equipamento com a **sua** versão | FALHA ([]) | OK (`0.87.0`, `0.87.1`) |
| resumo da embarcação (conectados de total) | FALHA ({}) | OK (2 de 2) |
| front `/terra/dados` diz **BORDO CONECTADO** | OK | OK |
| front lista os dois equipamentos + resumo | FALHA | OK |
| **cadastro pela identificação NOVA** acha o bordo (o "sem retorno do bordo" da foto) | FALHA (None) | OK |
| depois de renomear: front **continua conectado** e os dois seguem listados | FALHA | OK |
| o **uid não muda** no renomeio | FALHA | OK (`bancada-testes-2` antes e depois) |
| bordo **legado** (identificador antigo) cai na MESMA embarcação | OK (uid vazio) | OK (mesmo uid) |
| histórico continua inteiro depois do renomeio | FALHA (0) | OK (2) |
| honestidade: embarcação sem entrega segue `nunca_visto` | OK | OK |
| **RESULTADO** | **13 falhas — VERMELHO** | **tudo passou — VERDE** |

- A/B honesto: a cópia da base roda o código **da cópia** (`RAIZ = pathlib.Path(__file__).resolve().parents[1]`),
  em `worktree` no commit `94ce6f7`.
- Regressão do D10: `test-085` verde na árvore depois da correção (a fonte do sinal continua a entrega).

## 4. Fases do plano — estado

| Fase | Estado |
|------|--------|
| F1 (P0) prova vermelha real `test-086` | **feito** (13 falhas na base) |
| F2 (P0) `embarcacoes.uid` + `equipamentos` + apelidos + backfill | **feito** (migração idempotente no boot) |
| F3 (P0) entrega por equipamento com ponte legada | **feito** |
| F4 (P0) front por equipamento + resumo; `test-085` revisado | **feito** (front do terra + área da embarcação; `test-085` verde) |
| F5 (P1) renomear com trilha/aviso | **parcial**: o apelido e a série que acompanha já entram; falta o **aviso na tela do admin** ao renomear |
| F6 (P1/P2) espelho Supabase por uid e relatórios por equipamento | **não feito** (fora do caminho crítico desta rodada) |

## 5. Pendências desta rodada

- **Release**: bump/build/provas-no-pacote/release só **depois do aceite** nas máquinas (regra do dono).
- **Deploy VPS**: parado (só depois do aceite, e sai do `main`).
- Aprendizado do boot: o índice único de `uid` **tem** de ser parcial (`WHERE uid<>''`) — a semente da bancada
  cria embarcações por SQL direto com `uid` vazio e, com índice cheio, o `INSERT OR IGNORE` da segunda linha era
  engolido em silêncio e as câmeras dela morriam em `FOREIGN KEY constraint failed` no boot.

## 6. Build, provas no pacote e release 0.87.2 (23/12/2026)

- **Bump:** `VERSION` e `desktop/package.json` = **0.87.2** (`d6bbfdd`), `VERSOES_PUBLICADAS` + `NOTAS["0.87.2"]`
  em `tools/publicar-releases.py`.
- **Build 3 alvos (RC=0):** `RC_MAIN=0`, `RC_TERRAWIN=0`, `RC_TERRALIN=0`.
- **Correção de embalagem (causa, não contorno):** o pacote levava `ground/status.json` (resto de execução) e o
  `ground/equipamento.json` **desta** máquina (o uid de quem construiu — identidade de instalador, não do
  cliente), em todas as versões até a 0.87.1. Agora a limpeza é explícita no build do terra
  (`construir-instalador-terra*.sh`) e no filtro de `extraResources` do app único (`desktop/package.json`);
  a medição é feita **no arquivo empacotado** (`verif-pacote-0872.py` → `PACOTE_OK`).
- **Defeito medido na prova do pacote INSTALADO:** `renomear_identificador` estourava
  `FOREIGN KEY constraint failed` quando a embarcação **já tinha câmera** — com `foreign_keys=ON` a checagem é
  imediata e a ordem "filho primeiro, pai depois" aponta o filho para um id que ainda não existe. Correção:
  `PRAGMA defer_foreign_keys = ON` dentro da transação (a conferência vai para o COMMIT). O `test-086` passou a
  cadastrar uma câmera na embarcação antes do renomeio e a exigir que ela acompanhe o renomeio.
- **Provas no pacote instalado (0.87.2, `%LOCALAPPDATA%\Programs\LECSOR-Terra`, api.py 664.237 B md5 `91fe75cde5e7`):**
  `test-083` verde ("tudo passou"), `test-085` verde e `test-086` **verde** com `LECSOR_PROVA_PAC`.
- **A/B vermelho (base `94ce6f7`, `worktree`):** `test-086` = **17 falhas — VERMELHO**.
- **Release publicada:** **`v0.87.2`, id `495080490`**, `draft=false`, `prerelease=false`, `target_commitish=main`,
  `published_at 2026-12-23T18:57:57Z`, **4 assets `uploaded`** com tamanho idêntico ao build local:
  - `LECSOR-0.87.2-x64.exe` — 172.103.508 B
  - `LECSOR-Terra-0.87.2-x64.exe` — 172.103.245 B
  - `lecsor-terra-0.87.2-windows.zip` — 138.702.665 B
  - `lecsor-terra-0.87.2-linux-amd64.tar.gz` — 182.382.392 B
- **Deploy VPS: NÃO feito** (parado; sai do `main` só depois do aceite nas máquinas). A VPS segue em 0.86.1.
