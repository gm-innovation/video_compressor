# 049 — actions (o que foi feito, arquivo por arquivo)

## Telas (o que o dono vê)

- [x] **F1** `admin/admin.js` — `cartaoDaEmbarcacao(emb)` **reescrito** como o cartão compacto:
      `img.foto-embarcacao` (só se `emb.tem_foto`) + `H2` (nome + `seloDe`) + `painelDeSaude(emb, cfg)`;
      `div.cartao-embarcacao.cartao-embarcacao-compacto[data-emb]`, `role="button"`, `tabIndex=0`,
      `title="abrir a embarcação"`; o clique (`Enter`/`Espaço` também) faz `A.embarcacaoId = emb.id;
      desenhar(true)`; clique em `button/a/input/select/textarea/dialog` de dentro **não** navega.
- [x] **F2** `admin/admin.js` — `cartaoCompletoDaEmbarcacao(emb)`: o **corpo do cartão antigo, movido**
      (foto, `H2`, editar+foto, teto, varredura, gravação contínua, `hd-painel`/`hd-acoes`, nota, saúde,
      `fichaLicenca`, `cartes-cameras`) — nada reescrito.
- [x] **F2** `admin/admin.js` — `areaDaEmbarcacao(t, empresa, emb)`: barra **"← voltar para {empresa}"** +
      `cartaoCompletoDaEmbarcacao(emb)`.
- [x] **F3** `admin/admin.js` — `telaEmpresas`: despacho de **dois níveis** (`A.empresaId` → a lista ou a
      área da empresa; `A.embarcacaoId` daquela empresa → `areaDaEmbarcacao`).
- [x] **F3** `admin/admin.js` — `const A` ganhou `embarcacaoId: null`; zerado no **menu**, no
      **"← todas as empresas"**, no **"Abrir"** da empresa e no **cadastrar/editar empresa** (`r.corpo.id`).
- [x] **F3** `admin/admin.js` — `recarregarCartaoDaEmbarcacao(embId)`: redesenha o **completo** quando
      `A.embarcacaoId === embId` (a varredura/HD agem na tela), senão o **compacto**.
- [x] **F4** `fronts/admin.css` — `.cartao-embarcacao-compacto{cursor:pointer}` + realce no `:hover` e no
      `:focus-visible` + `.cartao-embarcacao-compacto .foto-embarcacao{height:120px}`.

## Prova

- [x] **novo** `tests/e2e-o-cartao-da-embarcacao-so-foto-nome-e-saude.py` — 6 blocos (A o compacto, B o
      clique abre a tela, C o voltar, D o JSON do bordo não navega, E o Enter, F sem erro de JS). **26/26**.
- [x] **vermelho provado**: com `git stash` de `admin/admin.js`+`fronts/admin.css`, o teste novo FALHA
      (cartão **3190 px**, 12 blocos, `role` nulo, o clique nunca abre a tela).
- [x] **regressão adaptada** (o conteúdo mudou de tela — a navegação ganhou um clique):
      - `tests/e2e-os-cartoes-em-coluna-e-a-foto-da-embarcacao.py` (048) — entra na embarcação antes do
        formulário; **26/26**;
      - `tests/e2e-admin-unificado.py` — clica no cartão antes do resumo/a chave/as câmeras; **verde**;
      - `tests/e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo.py` (047) — clica no cartão antes do campo
        de digitar; **verde** (e o timer de 60 s agora é provado **na tela** da embarcação);
      - `tests/test-a-embarcacao-e-o-endereco.py` — clica no cartão antes da nota do endereço; **verde**.
- [x] `tests/e2e-saude-e-desempenho-na-area.py` — **verde**.
- [x] servidor (8 testes): `test_captura_no_admin`, `test-alvo-do-bordo-chega-no-terra`,
      `test-dashboard-frota`, `test-escopos-de-acesso`, `test-fluxo-no-lado-terra`,
      `test-fluxo-sem-cadastro-na-tela`, `test-a-camera-que-o-admin-desativou-nao-volta` — **7 verdes** + o
      `test-a-embarcacao-e-o-endereco` adaptado (verde).

## Não tocado

- `ground/` (servidor), `db/` (banco), o app de captura (**bordo**), o timer de 60 s da 047, o cartão da
  empresa (048), o app do cliente.
