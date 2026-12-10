# 049 — roadmap

## 1. Objetivo

Na tela **empresas** (`data-tela=empresas`), o cartão da embarcação vira **compacto** (foto + nome +
saúde) e **clicá-lo abre a tela da embarcação**, onde vive todo o resto.

## 2. Contrato (interfaces — como ficou)

- `cartaoDaEmbarcacao(emb)` (`admin/admin.js:3347`) — o **compacto**: `div.cartao-embarcacao.cartao-embarcacao-compacto[data-emb]`,
  `role=button`, `tabIndex=0`, `img.foto-embarcacao` (se `emb.tem_foto`) + `H2` (nome + `seloDe`) +
  `painelDeSaude(emb, cfg)`. Abre por clique/`Enter`/`Espaço`: `A.embarcacaoId = emb.id; desenhar(true)`.
- `cartaoCompletoDaEmbarcacao(emb)` — o **corpo do cartão antigo, movido** (foto, `H2`, editar+foto,
  teto (nota), varredura, gravação contínua, `hd-painel`/`hd-acoes`, nota do resumo, `painelDeSaude`,
  `fichaLicenca`, `cartes-cameras`). Montado na tela da embarcação.
- `areaDaEmbarcacao(t, empresa, emb)` — barra `"← voltar para {empresa}"` (`A.embarcacaoId = null;
  desenhar(true)`) + `cartaoCompletoDaEmbarcacao(emb)`.
- `telaEmpresas(t)` (`:2991`) — despacho de **dois níveis**: `A.empresaId` → `A.embarcacaoId` (daquela
  empresa) → `areaDaEmbarcacao`; senão `areaDaEmpresa`; senão `areaDasEmpresas`.
- `A.embarcacaoId` (novo no estado `A`, `admin.js:3`) — zerado no **menu**, no **"← todas as empresas"**,
  no **"Abrir"** da empresa, e no **cadastrar/editar empresa** (o `id` pode mudar).
- `recarregarCartaoDaEmbarcacao(embId)` (`:4003`) — redesenha `cartaoCompletoDaEmbarcacao` quando
  `A.embarcacaoId === embId` (a varredura e o HD agem na tela da embarcação), senão o compacto.
- `fronts/admin.css` — `.cartao-embarcacao-compacto{cursor:pointer}` + realce no `:hover`/`:focus-visible`
  e `.cartao-embarcacao-compacto .foto-embarcacao{height:120px}`.

## 3. Decisões

- **D1** — "dados de saúde" = o **painel `.saude-emb` inteiro** (semáforo + sinais + idade do retrato + o
  botão "ver o JSON do bordo"): deixar só a bolinha obrigaria a abrir a tela justamente para ver o que está
  errado.
- **D2** — o cartão **inteiro** é clicável (`role=button`, `tabIndex=0`, `cursor:pointer`, `Enter`/`Espaço`)
  — sem um botão "abrir" a mais, que o dono não pediu.
- **D3** — o **conteúdo completo é o MESMO nó/função** (`cartaoCompletoDaEmbarcacao`), movido, não reescrito:
  é o que garante que a 046 (marca do admin), a 047 (painel ao vivo) e a 048 (foto, formulário no topo) não
  tenham de ser refeitas.
- **D4** — o clique num **controle de dentro do painel** não navega (`closest('button, a, input, select,
  textarea, dialog')`) — o "ver o JSON do bordo" (047) abre o `<dialog>`.
- **D5** — o **cartão da empresa** fica como está (o pedido é das embarcações).

## 4. Fases

- **F1 (P0)** — o cartão compacto (foto + nome + saúde), clicável/teclável, com a guarda do clique.
- **F2 (P0)** — `cartaoCompletoDaEmbarcacao` (o corpo movido) e `areaDaEmbarcacao` com o "← voltar".
- **F3 (P0)** — o despacho de dois níveis em `telaEmpresas` + o `A.embarcacaoId` zerado nos 5 pontos.
- **F3 (P1)** — `recarregarCartaoDaEmbarcacao` escolhe o cartão certo (completo na tela, compacto na lista).
- **F4 (P0)** — a prova versionada `tests/e2e-o-cartao-da-embarcacao-so-foto-nome-e-saude.py` (**vermelho**
  no código antigo) + a regressão (046/047/048 + servidor).
- **F5 (P0)** — a 048 adaptada: o teste da 048 agora **entra** na embarcação antes de procurar o formulário
  (a garantia dele — o formulário no topo, a foto no topo — continua a mesma).
- **F6 (P1)** — publicar: commit, push, deploy na VPS, vault, Reversa `sync`. **Sem bump/release.** ⏳

## 5. Riscos

| Risco | Mitigação | Resultado |
|---|---|---|
| o clique do cartão engolir o clique do "ver o JSON do bordo" | a guarda `closest('button, a, input, select, textarea, dialog')` | ✅ o `<dialog>` abre e a lista fica na tela (checagem D do teste) |
| o timer de 60 s (047) perder o painel com o cartão novo | o `.saude-emb[data-emb]` continua no compacto | ✅ checagem A do teste + o `atualizarPainelDeSaude` não mudou |
| a varredura/HD ("refazer", "aplicar") redesenharem o cartão errado | `recarregarCartaoDaEmbarcacao` escolhe pelo `A.embarcacaoId` | ✅ (as ações só existem na tela; lá o `A.embarcacaoId` casa) |
| voltar para a lista deixando o `A.embarcacaoId` preso | zerado no "← voltar", no "← todas as empresas" e no menu | ✅ checagem C do teste (2 compactos de novo, sem `ficha-licenca` na tela) |
| a 048 (formulário no topo + foto) regredir | a 048 virou regressão da 049, adaptada ao clique | ✅ 26/26 verde |
| o leitor de tela não enxergar um cartão clicável | `role=button` + `tabIndex=0` + `Enter`/`Espaço` + `:focus-visible` | ✅ checagens A e E do teste |

## 6. Critério de pronto

- [x] o cartão da lista mostra **só** foto + nome + saúde (a sonda mediu **386 px** contra **4031 px**);
- [x] o clique (e o `Enter`) **abre a tela** com o editar, o HD, a licença e as câmeras;
- [x] o "← voltar" devolve à empresa, sem deixar o conteúdo completo na tela;
- [x] o "ver o JSON do bordo" **não** navega;
- [x] **vermelho antes do verde**; regressão 046/047/048 + servidor verdes.
