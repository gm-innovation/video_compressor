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
- **T-C1** — `d831917`: a empresa de UMA embarcação acende `S.embarcacoesSel` **e** `S.embarcacaoDoHd`; `main` + VPS (app.js 231.034 B). Falta a prova (T001/T002).
