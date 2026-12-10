# 049 — requirements

## Pedido (dono, verbatim, 10/12/2026)

> *"os cards das embarcações devem exibir apenas foto, nome da embarcação e dados de saúde, para acessar o
> restante tem que clicar nele e abrir a tela"*

Aprovação do plano: *"prossiga"* (10/12/2026) — vale para o plano
`.hermes/plans/2026-12-10-o-cartao-da-embarcacao-so-foto-nome-e-saude.md`.

## O que o dono quer

1. O **cartão da embarcação** (na tela **empresas**, dentro de uma empresa) passa a exibir **só**:
   **foto**, **nome** e **dados de saúde**.
2. **Todo o resto sai do cartão** e vai para uma **tela da embarcação**, que abre ao **clicar no cartão**.

## Medição (sonda no navegador de verdade — `scratch/sonda-049-card.py`)

API de verdade + Chromium, janela 1440×900 (a área útil da tela é **1224 px**), 1 empresa, 3 embarcações —
a `emb-1` com **foto**, **retrato de saúde** e **7 câmeras**:

| cartão | hoje (largura × altura) | o que carrega |
|---|---|---|
| `emb-1` (foto + saúde + 7 câmeras) | **588 × 4031 px** | foto 160 · nome 24 · editar 28+77+42 · nota 17 · **HD 414+56** · nota 17 · **saúde 190** · **licença 95** · **câmeras 2809** |
| `emb-2`/`emb-3` (sem foto/câmera) | **588 × 726 px** | nome 24 · editar 28+77+42 · nota 17 · HD 123+56 · nota 17 · saúde 96 · licença 95 · câmeras 59 |

⇒ um cartão "só foto + nome + saúde" mede **~406 px** (o maior) e **~144 px** (sem foto). Corda de
**3625 px** num cartão de 588 px de largura, onde a grade de câmeras empilha numa coluna.

## Causa (arquivo:linha)

`cartaoDaEmbarcacao()` (`admin/admin.js:3338` no HEAD) montava **tudo** num único cartão, em sequência:
foto, `H2`, "editar embarcação"+foto, a nota do teto, a varredura, a gravação contínua, o painel do HD
(`hd-painel`/`hd-acoes`), a nota do resumo, o painel de saúde (`painelDeSaude`, `:3652`), a
`fichaLicenca` (`:3653`) e a grade `cartes-cameras` (`:3654`) — nessa ordem, no mesmo nó.

A navegação da tela `empresas` tinha **um** nível: `A.empresaId` (`telaEmpresas`, `:2991`) → a lista de
empresas ou a área da empresa. **Não existia** tela nenhuma por embarcação.

## Contrato (o que foi entregue)

- **O cartão compacto** (`cartaoDaEmbarcacao`): **foto** (se houver) + **`H2`** (nome + selo de estado) +
  **`painelDeSaude`** — e mais nada. O nó leva `cartao-embarcacao-compacto`, `role="button"`, `tabIndex=0`
  e o `cursor:pointer`; o **clique** (e `Enter`/`Espaço`) faz `A.embarcacaoId = emb.id; desenhar(true)`.
  Clique em controle de dentro do painel (`button/a/input/select/textarea/dialog`) **não** navega.
- **A tela da embarcação** (`areaDaEmbarcacao(t, empresa, emb)`): a barra **"← voltar para {empresa}"** +
  o **conteúdo completo** (`cartaoCompletoDaEmbarcacao` — o corpo do cartão antigo, movido).
- **O despacho de dois níveis** (`telaEmpresas`): `A.empresaId` escolhido → `areaDaEmbarcacao` quando
  `A.embarcacaoId` casa uma embarcação **daquela** empresa; senão `areaDaEmpresa` (a lista).
- **`A.embarcacaoId`** entra no estado (`A`), é zerado ao clicar no **menu**, no **"← todas as empresas"**,
  no **"Abrir"** de uma empresa, ao **cadastrar/editar** empresa (cujo `id` pode mudar) — e o
  `recarregarCartaoDaEmbarcacao` redesenha o **completo** quando `A.embarcacaoId` é o da embarcação.
- **O bordo não muda** (é tela do terra) e **o servidor/banco também não**.

## Não-objetivos

- o **cartão da empresa** (logo + nome + resumo) — o pedido é das **embarcações**;
- a **tela do cliente** (o app);
- mexer no **timer de 60 s** (047): ele continua trocando só `.saude-emb[data-emb]`, que segue no cartão
  compacto (medido no teste da 049);
- encurtar o painel de saúde: o dono pediu "dados de saúde" — o painel **inteiro** é o dado (decisão no
  plano, seção 5).
