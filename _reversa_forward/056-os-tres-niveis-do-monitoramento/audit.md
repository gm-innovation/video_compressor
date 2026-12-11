# 056 — os três níveis do monitoramento — auditoria

Escala: 🟢 CONFIRMED (medido por execução) · 🟡 INFERRED · 🔴 GAP.

## 🟢 CONFIRMED

- **O recorte é do servidor.** `?empresa=emp-alfa` devolve `kpis.embarcacoes == 2` (de 3 semeados da empresa
  -- na verdade 2 da empresa) e só os bordos `{A1, A2}`; `?embarcacao=emb-alfa-1` devolve 1 bordo e as 2
  câmeras. Medido pela prova HTTP 056 (28/28) com o `git stash` provando 23 falhas no HEAD.
- **A trilha tem os nomes.** `escopo.empresa_nome == "Alfa Navegação"` e `escopo.embarcacao_nome ==
  "Bordo Alfa 1"`; a prova visual lê `Monitoramento (frota) › Alfa Navegação › Bordo Alfa 1`.
- **A auto-correção por bordo é MEDIDA.** No recorte, `auto_correcoes.escopo == "envio"`, `caiu == 1`,
  `corrigidas == 1`, `pct == 100` — contado de `ingestoes` (uma câmera caiu e voltou ao ar).
- **A tela desce e sobe.** A prova visual clica no cartão da empresa (nível 2), no "abrir a embarcação →"
  (nível 3) e na trilha (volta ao nível 1) sem erro de console.
- **A 055 não regrediu.** `tests/test-monitoramento-da-frota-055.py` segue verde.

## 🟡 INFERRED

- O `?empresa=` de uma empresa inexistente devolve o nível 'empresa' com tudo vazio — inferido do filtro
  (`grupos = [...] if gid == empresa`), não medido por um caso dedicado.

## 🔴 GAP (declarado, NÃO escondido)

- **A telemetria de reinício do bordo NÃO sobe para o terra** (`board/agent.py:92` grava no banco do bordo;
  nenhuma rota a leva à VPS). Por isso a auto-correção no recorte mede a **queda de envio no terra**
  (`ingestoes`), não o reinício do encode a bordo. É a mesma história (a imagem caiu e o sistema reabriu),
  medida de outro lado — e a tela diz isso na nota. Levar a telemetria do bordo ao terra é melhoria NOMEADA,
  não feita aqui.
- **As câmeras do nível 3 não mostram vídeo ao vivo** — só o catálogo (rótulo/estado). O player ao vivo por
  câmera é a melhoria já nomeada na 050.

## Restrições respeitadas

- Sem release/bump (VERSION segue 0.66.0).
- Nenhum IP/senha de câmera no lado terra (o nível 3 mostra só o catálogo).
