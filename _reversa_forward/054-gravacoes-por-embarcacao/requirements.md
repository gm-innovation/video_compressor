# 054 — requirements

## Pedido (dono, verbatim, 10/12/2026, com print da tela de Gravações do observador)

> *"a tela de gravações do observador está igual ao do cliente normal, como o observador vai selecionar qual
> dos radares de qual embarcação ele quer visualizar/gravar a linha do tempo?"*

## A solução que ELE propôs e aprovou (verbatim, mesma conversa)

> *"e se houvessem sublinks no sidebar? Gravações> Empresa1> Embarcação1 Embarcação2 Embarcação3 Empresa2>
> Embarcação1"* → **"aprovado"**

## O defeito, MEDIDO antes da correção (`scratch/mede-053b-gravacoes.py`, 3 embarcações / 9 blocos)

| # | medido |
|---|---|
| M1 | `#controles` oculto em Gravações → o seletor de embarcações **não aparecia** (`seletor_emb_visivel: false`) |
| M2 | o seletor de câmera oferecia só o **TIPO** ("Radar de óleo" / "Câmera FLIR") — não dizia de quem |
| M3 | a Linha do tempo desenhava **uma faixa só**: `16:05 → 16:11 · 9 bloco(s) · 667 kbps · **costurados sem emenda**` — 9 blocos de **3 embarcações diferentes** |
| M4 | nenhum nome de embarcação na fita; a rota devolvia certo (4 catálogos com `embarcacao_nome`) |

Causas no código: (1) o `#embarcacao` morava **dentro** de `#controles` e o `desenharTela()` escondia
`#controles` em toda tela que não fosse o Radar ao vivo; (2) `chaveDaCamera()` é `resumo.camera ||
resumo.rotulo` — a chave é o TIPO, então os radares de todos os barcos caíam no mesmo balde.

## Aceite

1. O observador tem, no menu, a **árvore** `Gravações > Empresa > Embarcação` (sublinks), com as empresas e as
   embarcações de todas as empresas — a ideia é dele.
2. A embarcação **sem nada publicado** aparece marcada como tal (não leva a uma tela em branco).
3. Escolhida a embarcação, a **linha do tempo é só a dela** (catálogo, faixa, nota e título).
4. Em "todas", a faixa **diz de quem é** e, com mais de uma embarcação, **não afirma "costurados sem emenda"**.
5. O limite do observador **não muda**: só radar de óleo e FLIR (053).
6. O observador **não** tem o seletor do cabeçalho em Gravações — a árvore é a fonte da escolha (uma regra só).
7. O **cliente com 2+ embarcações** tem o seletor no cabeçalho **na tela de Gravações**, e a linha do tempo
   obedece ao que está marcado (o mesmo defeito, a mesma correção).
8. Nada muda no que o bordo publica, no pedido de trecho nem no download; sem bump de versão.

## Fora de escopo

Uma fita por embarcação lado a lado (a Fase 2 do plano): com a escolha por sublink ela deixou de ser
necessária — fica registrada como possível melhoria. Teto por clique (descartado pelo dono).

## A CORREÇÃO DO DONO (verbatim, 10/12/2026, com print do sidebar)

> *"não é assim, são sublinks normais de sidebar, tem que colapsar, clica em Gravações, mostra os links de
> empresas, clica nos links das empresas, abre os links das embarcações daquela empresa"*

A árvore **sempre aberta** entregue na 1ª versão (`60a14bc`) **não é o pedido**. O que ele descreve é o
comportamento de **sublink de sidebar de verdade**, em dois tempos:

1. clicar em **Gravações** → aparece a lista de **links das empresas** (e nada mais);
2. clicar no **link da empresa** → abre **as embarcações daquela empresa** (e só as dela); clicar de novo fecha.

Regra derivada, explícita no pedido: **a árvore é da tela de Gravações** — no Radar ao vivo o menu não a
mostra, senão o item "Gravações" viraria uma árvore permanente.

## A CORREÇÃO 2 — as abas e a câmera comum (verbatim, 10/12/2026, com 3 prints)

> *"na transmissão ao vivo tem aba 'Linha do tempo' e 'Gravado do HD' que não funcionam, elas são apenas da
> tela 'Gravações'. o observador só pode ver radar de óleo e câmera flir, mas está dando a opção de câmera
> normal também, só porque a cam1 está gravando também, mas essa gravação só quem tem acesso é o cliente,
> não observador"*

Dois defeitos independentes, os dois MEDIDOS (blocos I e J do teste):

1. **As abas não pertencem ao Radar ao vivo.** `#grav-abas` só era *mostrada* na tela de Gravações e **nada a
   escondia ao sair** — depois da primeira visita, "Linha do tempo" / "Gravado do HD" ficavam no Radar ao
   vivo para sempre (as abas não fazem nada ali: a fita e as listas são da outra tela).
2. **A câmera comum vazava para o observador.** O limite de tipo do observador (radar/FLIR, 053) era
   aplicado à **transmissão** e à **grade**, mas **não ao catálogo do HD**: `/api/hd/catalogo` devolvia o
   catálogo de TODAS as câmeras da embarcação, então o seletor de câmera oferecia a "Câmera 1" e a faixa
   dela aparecia para quem não pode vê-la. A gravação da câmera comum é do **cliente**.

Regra derivada: **o limite do observador é o mesmo em toda a superfície** (grade, transmissão, catálogo do
HD, seletor de câmera, contagem da árvore) e a barreira é **o SERVIDOR** — a tela não filtra o que o
servidor mandou.
