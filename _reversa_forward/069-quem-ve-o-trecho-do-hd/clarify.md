# 069 — Esclarecimentos (estágio `clarify`)

**Data:** 18/12/2026 · **Fonte:** achado do dono na tela de Gravações, papel `observador` ("não faço ideia do que sejam essas gravações")
**Estado:** **Q1, Q2, Q3 e D4 FECHADAS pelo dono em 18/12/2026** (texto verbatim abaixo, revisões 3 e 4).

### Sessão 18/12/2026 — respostas do dono (verbatim)

**Q1 — Quem vê: regra híbrida nomeada no servidor.**

> Cliente vê os pedidos da empresa dele; operador/admin veem tudo; observador só os próprios pedidos e só radar de óleo/FLIR. A regra vale em toda rota do trecho (lista, assistir/tocar, baixar, intervalo), não só na lista. Extrair a regra hoje inline em ground/api.py:5512-5515, 5554-5557 e 7810-7811 para uma função única e aplicar nos dois pontos que não a usam: catalogo_do_hd (1195-1205) e GET /api/hd/intervalo (5531). Aceite com teste negativo de acesso direto ao trecho de outro usuário e com dois clientes de empresas distintas.

**Contexto medido que sustenta a resposta:** a lista sai de `hd_pedidos` por **embarcação**, sem filtro de usuário (`ground/api.py:1195-1205`); a tela desenha `S.hd.pedidos` sem filtro (`app/app.js:2467-2505`); em 18/12/2026 a tela do `observador@demo.test` mostrava 3 trechos dele e 6 do `cliente@lecsor.test`. A regra híbrida **já existe inline, sem nome, em 3 cópias** (`ground/api.py:5512-5515`, `5554-5557`, `7810-7811`); a lista e o `GET /api/hd/intervalo` (`ground/api.py:5531`, hoje só `pode_ver_camera`) não a usam.

**Q2 — O que puxa: três estados separados.**

> Assistir usa cache transitório com expiração curta, sem pré-busca do vizinho — o pedirSeFalta(proximo) de app/app.js:2307 sai. Guardar/marcar é a ação deliberada que puxa para a guarda de 7 dias. Baixar puxa se faltar e registra quem baixou. Selecionar não é baixar, assistir não é guardar.

**Contexto medido que sustenta a resposta:** hoje sobe para o terra **ao abrir/tocar** o bloco (`app/app.js:1627`) **e pela pré-busca do vizinho** (`app/app.js:2305-2307`, `pedirSeFalta(proximo…)`) — bloco puxado sem ninguém tê-lo pedido (é a RF-01 da feature 005); foi assim que nasceram 2 dos 9 pedidos no mesmo segundo. O bloco de 1 min ≈ 11,1 MB do bordo (066/T003). A `preBuscar` (`app/app.js:1765-1768`) **não** puxa do bordo: só baixa do terra o bloco já `enviado`.

**Q3 — Guarda.**

> 7 dias corridos, expurgo real do arquivo, download NÃO apaga — só registra na auditoria. Auditoria nunca é apagada. Das quatro guardas conviventes, vale esta; rótulo da tela e docstring de _apagar_parcial_do_pedido passam a dizer a mesma coisa.

**Contexto medido que sustenta a resposta:** o rótulo é "7 dias ou até o download" (`app/index.html:134`) e o prazo na tela é `criado_em + 7 dias` (`app/app.js:2416-2422`); a guarda **não** é aplicada — 18/12/2026: **1050 arquivos / 11 GB** em `ground/gravacoes/hd` (+ `intervalos/`), blocos de **30/11 e 02-03/12** no disco. As quatro guardas conviventes: (i) o rótulo de 7 dias; (ii) o docstring de 03/12/2026 do `_apagar_parcial_do_pedido` (`ground/api.py:1272-1287`), que apaga o parcial ao o cliente sair da tela/desligar; (iii) `POST /api/hd/cancelar` (`ground/api.py:7779-7794`), que cancela o em voo e mantém o que chegou; (iv) `ground/api.py:1155-1161` (o terra só guarda o catálogo). O expurgo **não** se faz de uma vez: primeiro o dry-run de reconciliação e a aprovação da lista dos 11 GB.

### Lacunas

- 🟢 Q1, Q2 e Q3 fechadas em 18/12/2026 (acima) — o `roadmap.md` pode sair.
- 🟢 **D4 (fechada em 18/12/2026):** os **órfãos** do dry-run (arquivo sem pedido, pedido sem arquivo, parciais em `intervalos/`, os blocos de 30/11 e 02-03/12) **são apagados direto** — resposta do dono, verbatim: *"D4 pode apagar, é tudo teste, nada em produção ainda"*.

## D5 — a leitura da Q1 que a implementação precisou (18/12/2026)

A Q1 tem duas frases que apontam para lados diferentes quando se mede rota a rota: *"cliente vê os pedidos da
empresa dele"* (largo) e o aceite *"teste negativo de acesso direto ao trecho de outro usuário"* (estrito).
Resolvido assim, e implementado nesta ordem:

| Onde | Regra | Por quê |
|---|---|---|
| **LISTA** (`GET /api/hd/catalogo`, a tela "Gravado do HD") | dono **ou** a **empresa** dele, ou operação; **observador só os próprios** | é o texto literal do Q1 — e era a lista que o dono olhava quando abriu a 069 |
| **ARQUIVO** (`/api/hd/baixar`, `/api/hd/tocar`, `GET /api/hd/intervalo`, batimento) | **só o dono do pedido** (ou operador/admin/técnico) | é o aceite ("acesso direto ao trecho de outro usuário") e é a regra que já vivia inline em `baixar`/`tocar`; nada foi afrouxado |

**Gate:** liberado pelo dono em 18/12/2026 (`tests/test-069-*.py`, `app/app.js`, `app/index.html`, `tools/` de
regressão). **Teto do disco:** fechado em **8 GB** com alerta em **70% (5,6 GB)**.

**Achado novo da medição (não previsto no plano; entrou como T006):** a `chave` do intervalo **não** era amarrada
à câmera — um cliente de OUTRA empresa recebia o arquivo da câmera alheia passando o `camera_id` dele (medido:
`cli-b` + `camera_id=cam-beta` devolveu o intervalo da alfa, HTTP 200). Corrigido junto.

## D6 — O cache do vizinho (proposta do dono, 18/12/2026, com as TRÊS TRAVAS dele)

**Revisa a Q2/T011 (rev 3)**, que mandavam retirar a pré-busca do vizinho. O dono propôs manter a pré-busca
do vizinho anterior e posterior, mas em **arquivos temporários** — não 7 dias, só durante o uso, "para a
utilização ficar mais fluida" — e acrescentou três travas:

1. **Cache não vira guarda por acidente.** `hd_pedidos` ganha **`origem`** (`'pedido'` \| `'cache'` \|
   `'guarda'`). A linha de cache **nunca aparece na lista de ninguém, nem do dono** (filtro dentro do
   `pedido_na_lista_do_usuario`, que vale em toda rota do trecho). Promover para a guarda de 7 dias só pela
   ação **deliberada** de guardar/marcar: troca a origem para `'guarda'` e **audita quem promoveu**
   (`trecho_do_hd_guardado`). Coluna nova = **migração** (o caminho de migração do banco será verificado antes
   de codar).
2. **Expiração provada, não prometida.** O cache apaga o **ARQUIVO e a LINHA** (a guarda apaga só o arquivo —
   o pedido é que é imutável) ao sair da tela/sem batimento (`SEGUNDOS_SEM_BATIMENTO`, 60 s) e **na subida da
   API**. Prova própria, no mesmo método da Fase 4: `tests/test-069-o-cache-do-vizinho.py` mata o batimento e
   confere, **no disco e no banco**, arquivo e linha sumidos — e que o pedido de verdade na mesma situação
   continua com a linha.
3. **Teto por sessão **e** total, e a banda.** Por sessão: **1 vizinho para cada lado** (3 arquivos ≈ 33 MB —
   bloco de 1 min ≈ 11,1 MB, medido na 066/T003); teto **total** do cache no disco, porque várias sessões
   abertas multiplicam o cache (proposta: **200 MB**, saindo o mais antigo primeiro). E a pré-busca **cancela
   ao trocar de trecho/câmera** e **não compete com o vivo** — o cache é **só da tela "Gravado do HD"** (dono, 18/12/2026): a transmissão ao vivo **não tem vizinho nem cache** e não entra nesta conta (a forma como o lado terra conhece o "ao vivo"
   hoje será verificada antes de codar).

**A fechar com o dono:** o teto TOTAL do cache (proposta 200 MB) e a janela do vizinho (proposta: 1 para cada
lado). O resto acima é o desenho; sem o "aprovado" nada disto é codado.
