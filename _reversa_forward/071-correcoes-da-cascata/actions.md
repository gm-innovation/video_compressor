# 071 — actions (to-do)

> Cada T tem fase e prioridade do `roadmap.md`. "MEDIR antes de mexer" é regra: nenhum T começa sem a
> linha do defeito no arquivo (arquivo:linha ou medição).

- **T001** *(Fase 1, P0)* — Semear/servir um **observador** no `tests/e2e-a-cascata-da-linha-do-tempo.py` (senha por env) e medir: empresa escolhida → `S.embarcacaoDoHd` preenchido e fita desenhando sem clique na lateral.
- **T002** *(Fase 1, P0)* — Registrar no teste qual papel mediu (observador x cliente) e a via de cada um (`S.embarcacaoDoHd` / `S.embarcacoesSel`).
- **T003** *(Fase 2, P0)* — Medir no código o caminho do texto "pedindo o trecho ao computador de captura…" (`app/app.js`): quais campos do pedido a tela já tem (`estado`, `criado_em`) e quais faltam para mostrar tempo/limite.
- **T004** *(Fase 2, P0)* — Implementar tempo decorrido + limite + desfecho (chegou / falhou / passou do limite) nesse texto; `node --check` e diff mostrado.
- **T005** *(Fase 2, P0)* — Prova do T004 contra um pedido real do VPS (o `hd_pedidos` dos últimos 4: `criado_em → pronto_em` de 3 s a 11 s), com o antes x depois do texto.
- **T006** *(Fase 3, P0)* — Atualizar `tests/e2e-a-tela-de-gravacoes-como-o-dono-pediu.py` (checagens 1 e 2) à regra de 18/12/2026 (uma câmera = sem seletor), citando as palavras do dono e a data da superação; rodar e declarar falhas antes x depois.
- **T007** *(Fase 4, P1)* — Abrir o item do bordo: bancada não acha câmera (`ffmpeg nao encontrou camera nesta maquina`, `/var/log/pipeline-api.log`), com dono e aceite no bordo.
- **T008** *(Fase 4, P1)* — Ponteiros: C5 na 070 (forward antes do código) e C6 no `PLANO.md` do gate (D1/D2) — sem mexer no plugin.

## Fechados nesta rodada (declarados)
- **T006 (Fase 3, P0)** — **fechado em 18/12/2026**: `tests/e2e-a-tela-de-gravacoes-como-o-dono-pediu.py` atualizado à regra de 18/12/2026 (com UMA câmera o seletor **não** aparece e ela já vale) e, ao rodar, apareceu **a causa medida** de a prova parar na fita: `embarcacoesDaConsulta()` devolve `''` ("todas") quando a marcação cobre a lista inteira e, com **uma** embarcação, o escopo ficava vazio — `nota: "escolha a embarcacao (e a camera/radar) para ver a linha do tempo"`, `zoom20: false`. Corrigido em `app/app.js` (`embarcacoesDoHd()` cai para a única embarcação quando o escopo é "todas" e só há uma; `embarcacaoEscolhida()` usa o mesmo escopo) — **antes**: morria na seção 7 (`TimeoutError` em `#ldd-zoom button[data-janela="20"]`); **depois**: **26 OK** e *"a tela de Gravações está como o dono pediu (014)"*, com `escopo: 'bancada'` e `zoom20: true` no diagnóstico.
- **T-C1** — `d831917`: a empresa de UMA embarcação acende `S.embarcacoesSel` **e** `S.embarcacaoDoHd`; `main` + VPS (app.js 231.034 B). Falta a prova (T001/T002).
- **T003–T005 (Fase 2, P0)** — **fechados em 18/12/2026** com prova: `app/app.js` ganhou `S.pedidoEm` (a marca do pedido feito), o teto de 10 min do servidor (`TETO_DO_PEDIDO_S`) e `estaEsperandoOTrecho()` (o pedido que o terra ainda não devolveu na lista mantém a tela buscando em vez de ficar "pedindo" para sempre); a espera mostra **tempo decorrido + teto** e, passado o teto, vira *"não respondeu em 10 min — peça de novo"* com o botão. Prova: bloco **7** de `tests/e2e-a-cascata-da-linha-do-tempo.py` (chama a função de verdade: `pintaEstadoDoTrecho` com `S.pedidoEm` de 12 s → "pedindo… há 12 s … vence em 10 min"; de 700 s → "não respondeu em 10 min" + "pedir de novo") — 15 checagens verdes.
- **A causa medida do "pedindo" eterno** (18/12/2026): às 18:32:37 UTC o servidor já dava os 3 últimos pedidos como `enviado` (4, 5 e 6 s) e a tela seguia em "pedindo" — o poll só rodava com `estado === 'pedido'` na lista, e a chave do trecho não estava lá.
