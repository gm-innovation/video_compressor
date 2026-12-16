# 066 — clarify

**Dono, 15/12/2026 (verbatim):** *"primeiro cliente"*.

## D1 — Escopo por papel → **RESPONDIDA pelo dono: o CLIENTE primeiro**

A revisão cobre a tela de Gravações **no papel cliente** (`/app`) nesta rodada. O papel **observador**
(a árvore por embarcação) fica **fora** desta rodada — entra depois, por rodada própria, se o dono pedir.

MEDIDO (por que os dois caminhos são diferentes): `desenharArvoreDeGravacoes()` existe **só** para o papel 4
(observador); todos os outros papéis usam o seletor de câmera (`app/index.html:34-36` — o comentário do próprio
arquivo diz que a árvore "só existe para este papel").

## D2 — Ambiente da prova → resolução proposta (fechada na Fase 1, com número na mão)

A prova funcional roda contra a **instalação real** (`/app` na VPS `:8085`) — é ela que o cliente usa, e um
dublê não mede o que o dono pediu ("não é só abrir a tela e ver se está rodando"). As ações que **ESCREVEM**
— o pedido de trecho do HD cria um `pedido` no bordo e puxa o trecho de lá — entram **limitadas**: uma
câmera/embarcação por vez, cada pedido medido no servidor (`/api/hd/pedido/<id>`) antes de disparar o próximo,
e o `batimento` da tela é o que a mantém viva. Se a Fase 1 mostrar efeito colateral no ambiente real (consumo no
bordo, fila de pedidos), a D2 **volta como dúvida ao dono** com o número medido — não se decide por suposição.
