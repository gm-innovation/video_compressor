# 054 — roadmap

## Fase 1 — P0 — a árvore e o escopo (feito)

- `app/index.html`: o seletor `#embarcacao` **saiu de dentro de `#controles`** (é o que o escondia em
  Gravações) e nasceu o container `#arvore-grav` sob o item "Gravações".
- `app/app.js`: `desenharArvoreDeGravacoes()` (empresa > embarcação, com "sem HD publicado"), o estado
  `S.embarcacaoDoHd`, `embarcacoesDoHd()` e o `carregarHd()` mandando `?embarcacao=`.
- `ground/api.py`: `/api/hd/catalogo` do observador passa a devolver a **empresa** de cada embarcação, o que
  cada uma **tem publicado** (`catalogos`/`tipos`) e a **honrar `?embarcacao=`** (a mesma regra de escopo do
  Radar ao vivo).
- `fronts/vms.css`: a árvore no menu (nome na linha, aviso abaixo em letra menor).

## Fase 2 — P1 — o cliente com 2+ embarcações (feito)

- `desenharTela()` decide o seletor por tela: Radar ao vivo (sempre) e **Gravações só para o cliente com 2+
  embarcações** (o observador usa a árvore).
- `recarregarPelaSelecao()` recarrega o HD quando a marcação muda na tela de Gravações.
- A rota do cliente também honra `?embarcacao=`.

## Fase 3 — P2 — a fita por embarcação (NÃO feita, registrada)

Uma linha por embarcação lado a lado. Com o sublink ela deixou de ser necessária; fica para quando o dono
quiser a visão geral sem sair da embarcação escolhida.
