# 045 — audit (a prova, vermelho→verde, e a regressão)

## 1. As provas novas

### A) `tests/test-a-uniao-das-embarcacoes-na-grade.py` (nova) — **25 checagens, 0 falhas**

`ground/api.py` de verdade (servidor + banco novos). Mede:

- **A** `embarcacoes_do_parametro`: sem o parâmetro (ou `*`) = `None` (todas as visíveis); `a,b,c` = a lista;
  tolera espaço e item vazio (`a,` → `["a"]`).
- **B** `/api/cameras`: uma embarcação → só as câmeras dela; `a,b` → a **união**; sem o parâmetro (e com `*`)
  → todas as visíveis.
- **C** a permissão **continua dentro da união**: quem só vê A pede `a,b` e recebe só as de A; pedindo só B,
  recebe vazio.
- **D** `/api/transmissao?embarcacao=a,b` → `embarcacoes` = as duas e as 2 sessões no ar; sem o parâmetro
  continua **422**; com `*` cobre as duas; com uma, só a dela.
- **E** transmissão de embarcação de outra empresa → **403** (não há como furar o escopo pela lista).

### B) `tests/test-o-endereco-do-terra-por-embarcacao-e-por-empresa.py` (nova) — **21 checagens, 0 falhas**

- **A** `endereco_do_terra`: sem o próprio, herda o da **empresa**; com o próprio, ele manda só ali; sem os
  dois → `""` (a instalação); sem embarcação → `""`.
- **B** a empresa: `POST /api/clientes` com `terra_url` (tira a barra final); `POST /api/clientes/<id>/editar`
  muda e o valor volta em `/api/clientes` **e** em `/api/empresas`; esvaziar faz a embarcação cair na
  instalação.
- **C** `terra_url` sem http(s) → **422** (na empresa ao criar e ao editar).
- **D** a **embarcação** tem o próprio endereço **editável depois de criada** (a queixa literal do dono) e
  esvaziá-lo volta ao padrão.
- **E** a **chave** (único caminho até o bordo) carrega o **efetivo**: a embarcação sem o próprio leva o da
  **empresa**; a que tem o próprio leva o dela.

### C) `tests/e2e-o-seletor-de-embarcacoes-do-cliente.py` (nova, navegador real) — **15 checagens, 0 falhas**

Playwright/Chromium, API de prova (demo + uma 2ª embarcação semeada). Mede:

- **A** o cliente de **uma** embarcação não tem seletor (`#embarcacao` é `DIV`, sem botão e sem caixas) e o
  nome aparece como texto.
- **B** o cliente de **várias** abre o seletor com as **2 caixas MARCADAS** (o padrão do dono), o rótulo diz
  "2 embarcações", a grade já abre com as câmeras **das duas** e cada quadro nomeia a própria embarcação.
- **C** desmarcar uma tira as câmeras dela da grade (a grade é a união do que ficou marcado).
- **D** "nenhuma" esvazia a grade; "todas" devolve as duas.
- **E** nenhum `pageerror`.

## 2. Vermelho → verde (a regra do Reversa)

`git stash push -- ground/api.py app/app.js app/index.html fronts/vms.css admin/admin.js db/schema-fase4.sql`
(o código de produção antigo; os testes novos ficam) e as 3 provas rodadas de novo:

| prova | VERMELHO (código antigo) | VERDE (com a 045) |
|---|---|---|
| união | **quebra**: `AttributeError: módulo 'api' não tem 'embarcacoes_do_parametro'` | 25 ok, 0 falhas |
| endereço | **quebra**: `OperationalError: a tabela clientes não tem a coluna terra_url` | 21 ok, 0 falhas |
| seletor (e2e) | **FALHA** "o controle é um texto (não `<select>`)", "há o botão do seletor", "abre com 2 embarcações na lista" e **quebra** procurando `#embarcacao-rotulo` | 15 ok, 0 falhas |

## 3. Regressão

Verde com a 045 no lugar:

| prova | rodada |
|---|---|
| `test-teto-por-camera-e-sem-limite` (042) | ✅ tudo passou |
| `test-o-botao-ligar-todas-a-carteira` (043) | ✅ tudo passou |
| `e2e-ligam-todas-as-cameras` (043) | ✅ TUDO OK |
| `e2e-grade-no-icone-e-cabecalho-limpo` (044) | ✅ 22/22 |
| `e2e-observador-do-radar` (**adaptada**: o `<select>` → a lista de caixas de marcar) | ✅ tudo passou |
| `test-escopos-de-acesso` · `test-os-4-tipos-de-cliente` · `test-observador-por-tipo` | ✅ |
| `test-a-troca-de-camera-avisa` · `test-app-unico-por-papel` | ✅ |
| `e2e-recarga-nao-derruba` · `e2e-qualidade-e-teto-em-empresas` | ✅ |

Vermelho **pré-existente** (o mesmo no HEAD, com o código antigo — `tail` **idêntico**):

| prova | falha | no HEAD |
|---|---|---|
| `e2e-transmissao-na-tela` | espera `#palco table` (a tela "Tempo de transmissão", do tema 042) | **idêntico** |
| `e2e-dois-clientes-um-sai` | "o tempo da sessão é fixado pelo admin … nasceu com 1800s (teto do produto)" — a dívida do teto (042) | **idêntico** |

## 4. Lacuna declarada (🔴 GAP, honesta)

O **bordo** não descobre o endereço novo sozinho (o dono já foi respondido): trocar o endereço no admin exige
**reemitir a chave e refazer o vínculo** (`licenca.py:210-216`; o `gravar()` só aplica quando o vínculo ainda
não tem endereço). A 045 faz a chave levar o **efetivo**, mas a instalação já vinculada continua no endereço
antigo até o vínculo ser refeito — é comportamento conhecido, não defeito desta rodada.

## 5. Escala do veredito

- 🟢 **CONFIRMED** — o seletor por tipo de cliente, a união na grade/transmissão, o endereço por embarcação →
  por empresa → instalação, a edição depois de criado, e a chave levando o efetivo (as 3 provas novas, todas
  com vermelho antes e verde depois).
- 🟢 **CONFIRMED** — a regressão da §3.
- 🔴 **GAP** — nenhum defeito novo; ficam as duas dívidas pré-existentes da §3 e a limitação do bordo da §4.

## 6. Fecho (sync)

- **Commit** `fcff3be` no `main` (`ffe` empurrado: `619e548..fcff3be`). **Sem bump/release** — a regra do dono é
  não empacotar antes do teste dele (ver a §REGRA DE VERSÃO da skill `reversa-framework`).
- **Deploy na VPS** — `app/app.js`, `app/index.html`, `fronts/vms.css`, `admin/admin.js`, `ground/api.py`,
  `db/schema-fase4.sql` → `/opt/pipeline/app/`, com backups `*.antes-045`; sha256 lado a lado idênticos;
  `py_compile`/`node --check` OK; `pipeline-api` **active**; `/api/saude` = **200**; migração aplicada
  (`PRAGMA table_info(clientes)` → `terra_url` PRESENTE). Conferido **de fora** em `187.127.60.250:8085`
  (`/app/` 200; o servidor entrega `seletor-emb`/`desenharSeletorDeEmbarcacoes`/`terra_url`; `/api/cameras` e
  `/api/embarcacoes` sem login = 401). O `443` deste VPS é o Traefik do ARROW.
- **Vault** — `20-runbooks/2026-12-10-o-seletor-de-embarcacoes-e-o-endereco-do-terra-045.md` + o bullet no
  `index.md`; push `vault-publicar` `d0eb1e0`.
- **Ainda em aberto (não é desta rodada):** o **teste do dono** nas telas (045 e 041–044) e a limitação do bordo
  da §4 (reemitir a chave para trocar o endereço no vínculo).
