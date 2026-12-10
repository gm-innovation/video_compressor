# 053 — audit

## Prova vermelha (o defeito medido, não deduzido)

`git stash push -- app/app.js ground/api.py`:

- `tests/e2e-ligar-todas-no-observador.py` → **rc=1**, 4 falhas nomeadas:
  - os dois botões existem mas `visivel: false` (o `abrirObservador()` os escondia);
  - o título era o genérico *"Ligar todas as câmeras da sua carteira"*;
  - o subtítulo era *"Monitoramento em tempo real das câmeras selecionadas."*;
  - o chip era *"Observador (Petrobras/IBAMA) · todas as empresas"* (sem dizer o que ele vê).
- `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` → **rc=1**, 4 falhas nomeadas: o observador
  recebia **403** (`"quem inicia a transmissao e' o cliente — ou a operacao (admin…)"`), nenhuma sessão nascia,
  o desejo ficava `parar` e a auditoria registrava o pedido do **admin**.

## Prova verde

- `tests/e2e-ligar-todas-no-observador.py` → **rc=0**, 13 checagens. Medido: os dois botões visíveis com o
  título *"Ligar o radar de óleo e a câmera FLIR das embarcações marcadas"*; subtítulo *"Você vê o radar de óleo
  e a câmera FLIR de todas as embarcações — e nada mais."*; chip *"Observador (Petrobras/IBAMA) · radar de óleo
  e FLIR de todas as empresas"*; **3** janelas na grade (radar+FLIR das duas marcadas, a câmera comum do convés
  ausente); "Ligar todas" → as sessões `cam-a-flir, cam-a-radar, cam-b-radar` **no nome dele**, e `cam-a-comum`
  fora; resumo *"3 no ar · 0 já estavam"*; "Desligar todas" → **0** sessões; com só a `emb-a` marcada →
  `cam-a-flir, cam-a-radar`; com **nada** marcado → aviso *"marque pelo menos uma embarcação no seletor para
  ligar o radar de óleo e a FLIR"* e **0** sessões; **0** erro de JS.
- `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` → **rc=0**, **31** checagens.

## Escala

🟢 **CONFIRMED** — os dois lados provados com o servidor de verdade: a tela (13 checagens) e a regra (31).

## GAP honesto

- **Um clique do observador pode pedir muitas transmissões** (no teste, 3; na frota dele, tantas quantas as
  embarcações marcadas tiverem radar/FLIR). O freio por clique é a Fase 3 (P2) do plano — **não implementado**
  até o dono querer.
- O limite de TIPO é do **tipo gravado no cadastro** (`tipo`); uma câmera cadastrada como `radar` que na
  verdade é comum passaria — é o mesmo critério que o observador já usa para **ver** (0.19.0).
- A regra "o observador é só leitura" (19/11/2026) **mudou**: ele agora opera (pede transmissão). Está dito no
  plano e a emenda do dono deixou claro o limite.
