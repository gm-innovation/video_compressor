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

## Fase 1b — P0 — o COLAPSO (a correção do dono, feita)

- `app/app.js`: `desenharArvoreDeGravacoes()` passou a desenhar a empresa como **botão-sublink** (seta ▸/▾,
  contador à direita, `aria-expanded`) com as embarcações **só quando aberta**; nasceu o estado
  `S.empresasAbertas` (um `Set`), zerado ao abrir o observador (a árvore abre FECHADA) e com a empresa da
  embarcação escolhida aberta quando se escolhe uma (`escolherEmbarcacaoDoHd`). A visibilidade passou a ser
  `papel observador + tela de Gravações + tem embarcação`.
- `fronts/vms.css`: `.arvore-empresa` virou botão (hover, seta, `.arvore-conta` com o número de embarcações,
  nome com reticências) e `.arvore-embarcacao` ganhou o recuo de 22 px (o sublink, sob a empresa).
- `tests/e2e-gravacoes-por-embarcacao.py`: os blocos A/B passaram a medir o **colapso** (a árvore fechada ao
  clicar Gravações; o clique na empresa abrindo SÓ as embarcações dela; o segundo clique fechando; a árvore
  ausente no Radar ao vivo). **24 checagens** (eram 18); a prova vermelha no código da 1ª versão dá **7
  falhas nomeadas**.

## Fase 1c — P0 — as abas e a câmera comum (a correção do dono, feita)

- `app/app.js`: `desenharTela()` esconde `#grav-abas` fora da tela de Gravações (uma linha, ao lado do
  `#hd-filtro`); `preencherSeletorDeCamera()` ganhou a **segunda barreira** (descarta o que não for
  radar/FLIR quando o papel é observador).
- `ground/api.py`: nova função `catalogo_do_observador(embarcacao_id)` — o catálogo do HD **sem** as câmeras
  que não são radar/FLIR (o TIPO do cadastro, a mesma `pode_o_observador_ver` da transmissão); o ramo do
  observador em `/api/hd/catalogo` passou a usá-la (catálogo, contagem da árvore, `tipos` e pedidos), com
  uma chamada por embarcação em vez de duas.
- `tests/e2e-gravacoes-por-embarcacao.py`: o seed ganhou a **câmera comum** (`cam-a-cam1`, tipo `camera`)
  publicando HD na emb-a; os blocos **I** (as abas no Radar ao vivo, medido DEPOIS de visitar Gravações) e
  **J** (o observador na embarcação que tem a câmera comum) provam os dois defeitos. **30 checagens**;
  prova vermelha no código anterior: **3 falhas nomeadas**.
