# 043 — roadmap (as fases e o que cada uma fecha)

Pipeline do Reversa: **requirements → clarify → plan → to-do → coding → audit → sync**.
O plano aprovado é `.hermes/plans/2026-12-09-botao-ligar-todas-as-cameras.md`.

## Fase 1 — o servidor que a ação precisa (P0)

- **T1.1** `GET /api/transmissao/minhas` (nova, em `do_GET`): as MINHAS sessões abertas (`pedida`/`no_ar`) que
  continuam visíveis (`pode_ver_camera`) — **em toda a carteira**. É o que o batimento de 60 s passa a
  percorrer e o que o "Desligar todas" sabe encerrar.
- **T1.2** Nada mais no servidor: o pedido por câmera (`/iniciar`) e a listagem por escopo
  (`GET /api/cameras`) já existiam.

## Fase 2 — a ação de grupo no cliente (P0)

- **T2.1** `app/index.html`: dois botões no `#controles`, ao lado do seletor — **"▶ Ligar todas"** e
  **"⏹ Desligar todas"**.
- **T2.2** `app/app.js`: `ligarTodasAsCameras()` busca **`GET /api/cameras` sem o parâmetro `embarcacao`** e
  abre **uma câmera por vez, em série** (não afoga o servidor nem o bordo), com progresso no rótulo
  ("ligando 2 de 3…") e um resumo curto no fim ("3 no ar · 0 já estavam").
- **T2.3** `desligarTodasAsCameras()` encerra **as minhas** sessões (`S.minhas`), uma por uma.
- **T2.4** `carregarTransmissao()` passa a preencher `S.minhas` com o resultado do `/api/transmissao/minhas`
  (a carteira inteira) — o batimento de 60 s cobre as sessões de todas as embarcações.
- **T2.5** O botão é do **CLIENTE**: `abrir()` o esconde para os outros papéis (o observador é de leitura; a
  operação não tem a carteira de uma empresa).

## Fase 3 — a prova (P0)

- **T3.1** `tests/e2e-ligam-todas-as-cameras.py` (Playwright, navegador de verdade): UM clique abre as 3
  câmeras de 2 embarcações, com 3 ordens `iniciar`; clicar de novo não repete; o "Desligar todas" encerra as
  3; a sessão de OUTRO cliente não é tocada; sem erro de JavaScript.
- **T3.2** `tests/test-o-botao-ligar-todas-a-carteira.py` (HTTP, sem navegador): a rota nova, o escopo, o
  batimento das três, o `minhas` por pessoa e o observador recusado.

## Fase 4 — fechar (P0)

- **T4.1** Commit + push (o gate Jev).
- **T4.2** Deploy na VPS (`ground/api.py`, `app/app.js`, `app/index.html`) com backup e verificação de hash.
- **T4.3** Nota no vault + `index.md`.
