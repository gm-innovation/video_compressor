# 048 — requirements

## Pedido (dono, verbatim, 10/12/2026)

> 1. *"em admin>Empresas e configurações, preciso de cards das empresas, ao acessar a empresa, seleciono a embarcação. quando clico em editar embarcação, os campos de edição aparecem na parte inferior, mas devem aparecer no topo do bloco"*
> 2. *"quero os cards em coluna, em linha ocupa muito espaço sem necessidade, e quero poder inserir a foto da embarcação"*
> 3. *"okay, aprovado, mas quero inserir a logo da empresa no card da empresa e a foto da embarcação no card da embarcação"*

**Resposta do dono ao formulário (10/12/2026):** os cartões que estão "em linha" hoje são **os das empresas e os das
embarcações** (1188 px, um por linha). Os cartões de **câmera** (3 por linha) ele **não** citou.

## O que o dono quer

1. Os campos de "editar" abrem no **topo do bloco** (hoje o `.form-edicao` é o último filho — medido).
2. Os cartões de **empresa** e de **embarcação** em **grade (colunas)** — "em linha ocupa muito espaço sem necessidade".
3. Poder **inserir a foto da embarcação** (no card da embarcação) **e a logo da empresa** (no card da empresa).

## Medição (sondas descartáveis, antes de qualquer mudança)

### A posição do formulário — `scratch/sonda-048-editar-no-topo.py`

| bloco | o `.form-edicao` é o filho… | ordem dos filhos | y do título | y do formulário |
|---|---|---|---|---|
| **A) cartão da EMBARCAÇÃO** (`.cartao-embarcacao`) | **12º de 12 — o último** | `H2, linha-form, nota, linha-form, linha-form, hd-painel, hd-acoes, nota, saude-emb, ficha-licenca, cartes-cameras, form-edicao` | 404 | **1020** |
| **B) cartão da EMPRESA** (`.cartao-empresa`) | **5º de 5 — o último** | `H2, nota, nota, linha-form, form-edicao` | 314 | **428** |
| **C) área da EMPRESA** (alvo = a tela inteira `t`) | último **por código** (`admin/admin.js:3013`) | — | — | abaixo de todas as embarcações |

⇒ no cartão da embarcação o formulário nasce **~620 px abaixo do título**, depois do painel de saúde, da
licença e de todas as câmeras. Defeito **de tela**, não de dado.

### A geometria dos cartões — `scratch/sonda-048b-layout.py` e `scratch/tira-048.py` (retratos)

| o que | ANTES (janela 1440×900; a área útil da tela = **1224 px**) | DEPOIS |
|---|---|---|
| **cartões de empresa** | **1188 px**, x = 234 fixo, y = 301 / 443 / 585 / 727 / 869 → **1 por linha** | **388 px**, **3 por linha** (x = 234 / 634 / 1034, mesmo y) |
| **cartões de embarcação** | **1188 px**, x = 234, y = 391 / 2225 / 2869 → **1 por linha** | **588 px**, **2 por linha** (x = 234 / 834, mesmo y) |
| **cartões de câmera** | **377 px**, y = 1100 (três) e y = 1659 (dois) → **3 por linha** | **não mudou** (o dono não os citou) |

⇒ o "em linha" do dono é o **cartão de largura cheia**: 1188 px de largura para um cartão de empresa de 130 px
de altura — com os botões "Abrir/editar" esticados por meia tela cada.

## Causa (arquivo:linha)

- `formularioDeEdicao()` (`admin/admin.js:2909`) entregava o bloco com **`caixa.appendChild(f)`** (`:2929`) —
  `appendChild` = **fim do contêiner**. Os 3 chamadores passam o bloco inteiro: `:3345` (embarcação),
  `:3050` (cartão da empresa) e `:3088` (a **tela** inteira, `areaDaEmpresa`).
- As duas listas eram montadas com `t.appendChild(...)` direto na tela, **sem contêiner de grade**
  (`areaDasEmpresas` / `areaDaEmpresa`). O único grid da tela era o `.cartes-cameras` (`fronts/admin.css:37`).

## O que **não** existia hoje (a imagem)

| fato | como foi verificado |
|---|---|
| nenhuma menção a foto/upload de imagem no servidor | `grep -c "foto" ground/api.py` → **0** |
| nenhuma coluna de imagem em `embarcacoes`/`clientes` | `db/schema-fase4.sql` (não havia coluna de imagem) |
| o único caminho de arquivo cru que já existia | `ground/api.py:3573` — grava o corpo cru em disco ("envio de arquivo de vídeo, **sem multipart**") |

## Contrato (o que foi entregue)

- **Tela** (`admin/admin.js` + `fronts/admin.css`): as duas listas ganham contêiner de grade
  (`.cartes-empresas` 3 colunas / `.cartes-embarcacoes` 2 colunas); `formularioDeEdicao` insere o bloco **logo
  depois do título** (`titulo.insertAdjacentElement('afterend', f)`); o formulário da embarcação ganha o campo
  da **foto** e o da empresa o campo da **logo**; os cartões ganham a miniatura (`img.foto-embarcacao` /
  `img.logo-empresa`).
- **Servidor** (`ground/api.py` + `db/schema-fase4.sql`): colunas `embarcacoes.foto`/`foto_tipo`/`foto_em` **e**
  `clientes.logo`/`logo_tipo`/`logo_em` (BLOB); `POST/GET /api/embarcacoes/<id>/foto` e
  `POST/GET /api/clientes/<id>/logo` (escrita só admin, corpo cru, teto de 4 MB, tipo medido na assinatura
  JPEG/PNG/WebP; o `GET` devolve os bytes com o `Content-Type`, 404 sem imagem). Corpo **vazio** = tira a imagem.
- **Bordo**: **nenhuma** mudança — a imagem é do lado terra e não entra no fluxo de captura.
- **O BLOB nunca entra no JSON**: `sem_blob()` troca `foto`/`logo` pelo sinal `tem_foto`/`tem_logo` em toda rota
  que devolve a linha inteira (`SELECT *`).

## Não-objetivos

- os cartões de **câmera** (3 por linha) ficam como estão — o dono não os citou;
- a **tela do cliente** (o app) nesta rodada — a rodada é do admin (D5);
- redimensionar/recortar a imagem no servidor: guarda-se o que o admin mandou, dentro do teto;
- o comparativo por tipo de cliente, o teto, a grade e o painel de saúde (rodadas anteriores).
