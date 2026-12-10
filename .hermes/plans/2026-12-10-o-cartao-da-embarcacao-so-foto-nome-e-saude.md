**Status:** aprovado (10/12/2026) — o dono respondeu *"prossiga"*

# O cartão da embarcação passa a ser só foto + nome + saúde (o resto vai para a tela)

## 1. O pedido (dono, verbatim, 10/12/2026)

> *"os cards das embarcações devem exibir apenas foto, nome da embarcação e dados de saúde, para acessar o
> restante tem que clicar nele e abrir a tela"*

Ou seja: o cartão de cada embarcação em **admin > Empresas e configurações** vira **compacto** — **foto**,
**nome** e **dados de saúde** — e todo o resto (o formulário de editar, o HD do radar, a licença, as câmeras,
a varredura, o teto, o endereço terra) passa a viver numa **tela da embarcação**, que abre ao **clicar no
cartão**.

## 2. O que mede hoje (sonda no navegador de verdade — `scratch/sonda-049-card.py`)

API de verdade + Chromium, janela 1440×900 (a área útil da tela é **1224 px**), 1 empresa com 3 embarcações
(a `emb-1` com **foto**, **retrato de saúde** e **7 câmeras**; as outras duas peladas):

| cartão | hoje (largura × altura) | o que ele carrega |
|---|---|---|
| **emb-1** (foto, saúde, 7 câmeras) | **588 × 4031 px** | foto 160 · nome 24 · "editar" 28+77+42 · nota 17 · **HD do radar 414+56** · nota 17 · **saúde 190** · **licença 95** · **câmeras 2809** |
| **emb-2 / emb-3** (sem foto/câmera) | **588 × 726 px** | nome 24 · "editar" 28+77+42 · nota 17 · HD 123+56 · nota 17 · saúde 96 · licença 95 · câmeras 59 |

O cartão da `emb-1` mede **quatro mil pixels de altura** — a grade de câmeras sozinha são **2809 px** (num
cartão de 588 px de largura os cartões de câmera empilham em **uma** coluna). Um cartão "só foto + nome +
saúde" mediria **~406 px** (corta **3625 px**), e o das embarcações sem câmera, **~144 px**.

*(O bloco `.saude-emb` é o painel da rodada 047 — o mesmo que o timer de 60 s atualiza.)*

## 3. O que eu proponho

### 3.1 O cartão compacto (o que fica)

- a **foto** (a da 048; sem foto, o cartão fica sem a faixa);
- o **nome** (o `H2`, com o selo de estado que ele já tem);
- o **painel de saúde** inteiro (`.saude-emb`): o semáforo, os sinais (CPU, memória, disco do radar, ffmpeg,
  agente, mediamtx, erros de 24 h), a idade do retrato e o botão **"ver o JSON do bordo"** (047).

O cartão **inteiro é clicável** (cursor de mão, `role=button` + `Enter`/`Espaço`) e abre a tela da embarcação.

### 3.2 A tela da embarcação (o que sai do cartão)

No **mesmo padrão da tela da empresa** (`A.empresaId`, `admin/admin.js:2991`): uma chave nova
`A.embarcacaoId` na tela `empresas`; quando ela casa, a tela mostra

- a barra **"← voltar para {empresa}"**,
- o **nome** e o estado,
- **tudo o que hoje está no cartão**: o "editar embarcação" (com a **foto**), o **HD do radar** e a gravação
  contínua, a **licença** (`ficha-licenca`), a **varredura**/"refazer", o **teto** e o endereço terra, o
  **resumo** de câmeras e a **grade de câmeras** (com ligar/desligar, ativar, qualidade).

O botão "← voltar" devolve à empresa (`A.embarcacaoId = null`).

### 3.3 O que NÃO muda

- o **bordo**: nada — é tela do terra (a regra "o bordo propõe, o admin decide" segue de pé);
- o **timer de 60 s** (047): ele troca só `.saude-emb[data-emb]`, que continua no cartão compacto;
- a **busca e o cadastro de embarcação** (a caixa "Nova embarcação") na tela da empresa;
- a **grade de 2 colunas** (`cartes-embarcacoes`) da 048 — o cartão é que fica baixo;
- o cartão da **empresa** (logo + nome + resumo) — o pedido é das **embarcações**.

## 4. Fases (com a prioridade marcada dentro de cada uma)

**Fase 1 — o cartão compacto (P0)**
1. `cartaoDaEmbarcacao` deixa de montar tudo: devolve **foto + `H2` + `saude-emb`** e marca o cartão como
   clicável (`data-emb`, `.cartao-embarcacao.clicavel`).
2. O clique/`Enter`/`Espaço` faz `A.embarcacaoId = emb.id; desenhar(true)`.
3. **Guarda (P0):** o clique não pode disparar quando o alvo é um **botão/link dentro do painel** (o "ver o
   JSON do bordo" tem de continuar abrindo o `<dialog>`, não navegar).

**Fase 2 — a tela da embarcação (P0)**
4. `areaDaEmbarcacao(t, empresa, emb)` com a barra "← voltar", o nome e o **conteúdo atual do cartão**
   (movido, não reescrito: a mesma função, o mesmo DOM, para não perder a 047/048).
5. `telaEmpresas` passa a decidir em **dois níveis**: empresa escolhida → `areaDaEmpresa`; embarcação
   escolhida (e da empresa) → `areaDaEmbarcacao`; senão, a lista.
6. `refazerCartaoDaEmbarcacao`/`atualizarPainelDeSaude` (047) apontam para o cartão **dentro da tela** —
   a varredura e o timer continuam achando o nó (os marcadores `[data-emb]`/`.saude-emb` não mudam).

**Fase 3 — provas (P0)**
7. **`tests/e2e-o-cartao-da-embarcacao-so-foto-nome-e-saude.py`** (novo): mede no Chromium que o cartão tem
   **só** foto+nome+saúde (a grade de câmeras, o formulário, o HD e a licença **não** estão no cartão) e que
   **clicar abre a tela** com tudo (e o "voltar" volta). **Vermelho** no código de hoje — hoje o cartão mostra
   tudo e não é clicável.
8. Regressão: `e2e-os-cartoes-em-coluna-e-a-foto-da-embarcacao` (048), `e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo`
   (047), `test-a-camera-que-o-admin-desativou-nao-volta` (046), `e2e-admin-unificado` + os testes de servidor.

**Fase 4 — fecho (P1)**
9. Commitar, empurrar, deploy na VPS e conferir **de fora**; publicar no vault; fechar a rodada no Reversa.
   **Sem bump/release** (a regra do dono: ele testa antes).

## 5. Decisão que eu tomei sozinho (corrija se for outra)

- **"Dados de saúde" = o painel `.saude-emb` inteiro** (semáforo + sinais + idade + JSON), não só a bolinha de
  estado. Ele é *o* bloco de saúde da embarcação — deixar só a bolinha obrigaria a abrir a tela para saber o
  que está errado, que é justamente o que o dono não quer perder de vista na frota.
- **Sem foto, o cartão não reserva a faixa** (senão metade dos cartões ficaria com um retângulo vazio).
- O **"editar"** sai do cartão e vai para a tela — é o que o dono pediu ("o restante... ao clicar nele").

## 6. Critério de pronto

- [ ] o cartão da embarcação mostra **foto + nome + saúde** e **mais nada** (medido: as classes
      `ficha-licenca`, `hd-painel`, `cartes-cameras` e `.form-edicao` **não** estão dentro de
      `.cartao-embarcacao`, e o cartão cai de ~4031 px para ~406 px).
- [ ] **clicar** no cartão abre a tela da embarcação com tudo (inclusive a grade de câmeras e o "editar"), e o
      "← voltar" volta para a empresa.
- [ ] o "ver o JSON do bordo" (clique no painel) **não** navega — abre o `<dialog>`.
- [ ] o timer de 60 s continua trocando o painel sem repintar a tela.
- [ ] **vermelho antes do verde**; a regressão da 046/047/048 verde.

## 7. Onde mexe

`admin/admin.js` (o cartão, a tela nova, o despacho da tela `empresas`) · `fronts/admin.css` (o cartão
clicável) · `tests/e2e-o-cartao-da-embarcacao-so-foto-nome-e-saude.py` (novo) · os `.md` do Reversa
(`_reversa_forward/049-.../`). **Servidor, banco e bordo: não.**
