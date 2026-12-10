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
