**Status:** aprovado (10/12/2026)

# Rodada 048 — a tela "Empresas e configuração": os cartões em coluna, o formulário de editar no topo e a foto da embarcação

**Goal.** Nesta tela (`data-tela=empresas`), três coisas: (1) os cartões de **empresa** e de **embarcação** deixam
de ocupar a linha inteira e passam a uma **grade em colunas**; (2) os campos de "editar" abrem no **topo** do bloco
(hoje nascem no rodapé); (3) o admin pode **inserir a foto da embarcação**.

**Fluxo Reversa (regra de ouro: "tudo passa pelo reversa antes de qualquer coisa").** Os artefatos do forward são a
fonte: `_reversa_forward/048-os-cartoes-em-coluna-e-a-foto-da-embarcacao/{requirements.md, roadmap.md, actions.md}`.
Este plano é o **apontador**. Pipeline: `requirements → clarify → plan → to-do` fecham **antes da primeira linha de
código** (é este documento) → `coding` → `audit` → `sync`. Nada de código antes do "aprovado".

---

## 1. Pedidos do dono (verbatim, 10/12/2026)

> **1.** *"em admin>Empresas e configurações, preciso de cards das empresas, ao acessar a empresa, seleciono a
> embarcação. quando clico em editar embarcação, os campos de edição aparecem na parte inferior, mas devem
> aparecer no topo do bloco"*

> **2.** *"quero os cards em coluna, em linha ocupa muito espaço sem necessidade, e quero poder inserir a foto da
> embarcação"*

> **3.** *"okay, aprovado, mas quero inserir a logo da empresa no card da empresa e a foto da embarcação no card da embarcação"*

**Resposta do dono ao formulário (10/12/2026):** os cartões que estão "em linha" hoje são **os das empresas e os
das embarcações** (1188 px, um por linha). Os cartões de **câmera** (3 por linha) ele **não** citou — ficam fora.

## 2. Evidência (medida no navegador de verdade, antes de mexer)

### 2.1 Onde o formulário de edição nasce (o pedido 1) — `scratch/sonda-048-editar-no-topo.py`

| bloco | o `.form-edicao` é o filho… | ordem dos filhos | y do título | y do formulário |
|---|---|---|---|---|
| **A) cartão da EMBARCAÇÃO** (`.cartao-embarcacao`) | **12º de 12 — o último** | `H2, linha-form, nota, linha-form, linha-form, hd-painel, hd-acoes, nota, saude-emb, ficha-licenca, cartes-cameras, form-edicao` | 404 | **1020** |
| **B) cartão da EMPRESA** (`.cartao-empresa`) | **5º de 5 — o último** | `H2, nota, nota, linha-form, form-edicao` | 314 | **428** |
| **C) área da EMPRESA** (alvo = a tela inteira `t`) | último **por código** (`admin/admin.js:3013`) | — | — | abaixo de todas as embarcações |

⇒ no cartão da embarcação o formulário nasce **~620 px abaixo do título**, depois do painel de saúde, da licença
e de todas as câmeras. Defeito **de tela**, não de dado.

### 2.2 A geometria dos cartões (o pedido 2) — `scratch/sonda-048b-layout.py`

| o que | medido (janela 1440×900; a área útil da tela = **1224 px**) |
|---|---|
| **5 cartões de empresa** | **1188 px** de largura, x = 234 fixo, y = 301 / 443 / 585 / 727 / 869 → **1 por linha** |
| **3 cartões de embarcação** | **1188 px**, x = 234, y = 391 / 2225 / 2869 → **1 por linha** (o 1º com 1822 px de altura) |
| **5 cartões de câmera** | **377 px**, y = 1100 (três) e y = 1659 (dois) → **3 por linha** (`grid-template-columns: 377px 377px 377px`) |

⇒ o "em linha" do dono é o **cartão de largura cheia**: 1188 px de largura para um cartão de empresa que tem
130 px de altura e ~60 caracteres de conteúdo. Com 5 empresas a lista gasta ~728 px de altura; em 3 colunas, ~272 px.

### 2.3 Causa (arquivo:linha)

- `formularioDeEdicao()` (`admin/admin.js:2909`) entrega o bloco com **`caixa.appendChild(f)`** (`admin/admin.js:2929`)
  — `appendChild` = **fim do contêiner**. Os três chamadores passam o bloco inteiro: `:3270` (o cartão da
  embarcação), `:2979` (o cartão da empresa) e `:3013` (**a tela** inteira, em `areaDaEmpresa`).
- As duas listas são montadas com `t.appendChild(...)` **direto na tela, sem contêiner de grade**:
  `areaDasEmpresas` (`admin/admin.js:2942`, o laço em `:2990-3006`) e `areaDaEmpresa` (`:3064`). O único grid da
  tela é o `.cartes-cameras` (`fronts/admin.css:37`).
- O padrão `.cartoes` já existe na folha: `fronts/admin.css:10` (`grid-template-columns:repeat(auto-fill,minmax(190px,1fr))`).

### 2.4 O que **não** existe hoje (a foto da embarcação)

| fato | como foi verificado |
|---|---|
| nenhuma menção a foto/upload de imagem no servidor | `grep -c "foto" ground/api.py` → **0** |
| nenhuma coluna de imagem em `embarcacoes` | `db/schema-fase4.sql:13-33` (id, cliente_id, nome, imo, terra_url, estado, radar_*) |
| o único caminho de arquivo cru que já existe | `ground/api.py:3573` — grava o corpo cru em disco ("envio de arquivo de video, **sem multipart**") |
| nenhuma coluna de imagem em `clientes` | `grep -n "CREATE TABLE IF NOT EXISTS clientes" -A 12 db/*.sql ground/*.py` |

A **logo da empresa** é o mesmo caminho da foto (o pedido 3 do dono): uma imagem que o admin sobe e que aparece no
cartão — só muda a tabela dona (`clientes` em vez de `embarcacoes`) e o cartão onde ela aparece.

## 3. Fases

### Fase 1 — a lista de EMPRESAS vira grade (colunas)
- **P0** — `areaDasEmpresas` (`admin/admin.js:2942`): os cartões passam a ser filhos de um contêiner de grade
  (`div.cartoes` + a classe de grade), com `grid-template-columns: repeat(auto-fill, minmax(300px, 1fr))` →
  **3 por linha** nos 1188 px; `min-width:0` nos filhos para nada estourar.
- **P1** — o `h2` do cartão (nome + identificador) em 2 linhas na largura nova; o botão "Abrir" acompanha.
- **Critério de aceite (por medição):** a sonda mede **3 empresas no mesmo y** (y iguais, x distintos) e a altura
  da lista cai de **~728 px para ~272 px**.

### Fase 2 — a lista de EMBARCAÇÕES vira grade (colunas)
- **P0** — `areaDaEmpresa` (`admin/admin.js:3064`): os cartões vão para um contêiner com
  `grid-template-columns: repeat(auto-fill, minmax(560px, 1fr))` → **2 por linha**.
- **P1** — conferir o cartão da embarcação a **570 px**: a grade de câmeras cai para 1 por linha e o cartão fica
  mais alto; nada pode estourar na horizontal.
- **Critério de aceite:** a sonda mede **2 embarcações no mesmo y**; a altura da lista cai de ~3100 px para
  ~1700 px.

### Fase 3 — as imagens: a foto da embarcação e a logo da empresa
- **P0 (servidor)** — `db/schema-fase4.sql` + a migração no `ground/api.py` (o padrão `ALTER TABLE` da 046):
  `embarcacoes.foto` (BLOB) + `foto_tipo` + `foto_em` **e** `clientes.logo` (BLOB) + `logo_tipo` + `logo_em`.
- **P0 (servidor)** — as rotas gêmeas (**só admin**), uma para cada dono: `POST/DELETE /api/embarcacoes/<id>/foto`
  e `POST/DELETE /api/clientes/<id>/logo`. O corpo cru = os bytes (o padrão de `ground/api.py:3573`), teto de
  **4 MB**, assinatura conferida (JPEG `FF D8 FF`, PNG, WebP). O `GET` da mesma rota devolve os bytes com o
  `Content-Type` e `Cache-Control: max-age=60`; **404** quando não há imagem.
- **P0 (tela)** — no formulário de editar a **embarcação** entra o campo "foto da embarcação" e no de editar a
  **empresa** o campo "logo da empresa" (`<input type="file" accept="image/*">` com prévia e "tirar a foto").
- **P0 (tela)** — as **miniaturas**: a foto no cabeçalho do **cartão da embarcação** (`cartaoDaEmbarcacao`,
  `admin/admin.js:3254`) e a logo no **cartão da empresa** (`areaDasEmpresas`, `admin/admin.js:2990-3006`),
  `object-fit: cover` (a logo sem recortar o texto: `contain`).
- **P1** — "tirar a foto"/"tirar a logo" (`DELETE` nas mesmas rotas).
- **Critério de aceite:** o teste sobe um JPEG de prova nas duas rotas, cada uma devolve **os mesmos bytes** e o
  mesmo `Content-Type`, e os dois cartões mostram o `<img>`.

### Fase 4 — o formulário de editar no TOPO do bloco (o pedido 1)
- **P0** — `formularioDeEdicao` (`admin/admin.js:2909`) entrega com
  `caixa.insertBefore(f, titulo.nextSibling)` (título = `:scope > h2`), com o `appendChild` de hoje como
  fallback quando não há título. Vale para os **três** chamadores (`:3270`, `:2979`, `:3013`); o toggle que já
  existe (`:2910`) continua fechando.
- **P1** — `fronts/admin.css:53` (`.form-edicao{margin:10px 0 4px}`): a margem grande era de quem vivia no rodapé;
  vira `4px 0 10px` **se a medição mostrar que ficou colado** no título.
- **Critério de aceite:** a sonda mede o `.form-edicao` como **filho de índice 1** (o 2º, logo após o `H2`) e com
  o topo **acima de todos os outros irmãos**.

### Fase 5 — a prova versionada
- **P0** — `tests/e2e-os-cartoes-em-coluna-e-a-foto-da-embarcacao.py` (novo; API real + Chromium + banco próprio):
  **(A)** 3 empresas no mesmo y e 2 embarcações no mesmo y; **(B)** o `.form-edicao` é o 2º filho do bloco, nos 3
  formulários; **(C)** a foto sobe, volta idêntica e o cartão mostra a miniatura; **(D)** sem erro de JavaScript.
  Tem de ficar **VERMELHO** no código de hoje (rodar antes com `git stash push -- admin/admin.js fronts/admin.css`)
  e **verde** depois.
- **P0** — regressão (tem de continuar verde): `tests/e2e-admin-unificado.py`,
  `tests/e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo.py`,
  `tests/e2e-o-seletor-de-embarcacoes-do-cliente.py`, `tests/test-a-camera-que-o-admin-desativou-nao-volta.py`.

### Fase 6 — publicar
- **P1** — commit (sem `git add -A`) + push; deploy na VPS de `admin/admin.js`, `fronts/admin.css` e `ground/api.py`
  **com a migração das colunas** (backups `*.antes-048`, `node --check`, `/api/saude` 200) e conferência **de fora**
  (`187.127.60.250:8085`); nota no vault; Reversa `sync`. **Sem bump/release** (regra do dono).

## 4. Riscos e limites (declarados)

- O cartão da embarcação tem 1822 px de altura: em **2 colunas** ele fica com ~570 px de largura e **mais alto**;
  a lista encurta (2 por linha), mas a leitura do cartão individual aperta — se piorar, volta o D2 (colapsar detalhes).
- A grade de câmeras dentro do cartão cai para **1 por linha** na largura nova.
- As imagens ficam **no banco**: 100 embarcações + as empresas × 4 MB = até algumas centenas de MB; o teto é por
  imagem e está declarado.
- A **logo** é do cliente e a **foto** é da embarcação — as duas vivem no lado terra e nenhuma vai para o bordo.
- A foto **não** vai para o bordo (fora do fluxo de captura) e **não** entra no `grep` de segredos — é imagem do
  lado terra.
- Nesta rodada **não** se mede: a tela do cliente (o app), o celular/tablet (só a janela de 1440 px foi medida) e o
  comportamento com 50+ empresas (a grade foi medida com 5).
- Os **cartões de câmera** (3 por linha) ficam como estão — o dono não os citou na resposta do formulário.

## 5. Decisões (a recomendação está marcada; é para o "aprovado" cobrir todas)

- **D1 — quantas colunas.** **Recomendo 3 nas empresas** (`minmax(300px,1fr)`) **e 2 nas embarcações**
  (`minmax(560px,1fr)`). Alternativa: 4 e 2; ou 2 e 2.
- **D2 — a embarcação em 2 colunas.** **Recomendo o cartão inteiro refluindo** (o painel de saúde, a licença e a
  grade de câmeras se reacomodam), sem esconder nada atrás de botão. Alternativa: colapsar os detalhes num
  "mostrar detalhes" (mais simples de ler, mais clique).
- **D3 — como as imagens entram.** **Recomendo por arquivo** (o admin escolhe a imagem do computador).
  Alternativa: um campo com a **URL** de um site externo (mais simples de guardar, mas depende de fora e mistura
  conteúdo).
- **D4 — onde as imagens ficam.** **Recomendo no banco** (`embarcacoes.foto` e `clientes.logo`, BLOB, teto de
  **4 MB**, JPEG/PNG/WebP) — o backup da VPS já cobre e não nasce caminho novo em disco. Alternativa: arquivo em
  disco (`dados/fotos/<id>.jpg`) + a coluna com o caminho.
- **D5 — onde as imagens aparecem.** **Recomendo no próprio cartão do dono** (a foto no cartão da **embarcação**, a
  logo no cartão da **empresa**) nesta rodada. Alternativa: mostrar também na **tela do cliente** (é a mesma rota
  da imagem; muda é o `app/app.js`) — se for isso, entra como fase 3-B.
- **D6 — o formulário no topo e o escopo.** **Recomendo logo abaixo do título do bloco** (o título identifica o
  bloco) **e valendo para os três formulários** (embarcação, cartão da empresa, área da empresa). Alternativas:
  acima do título; e só o da embarcação.
