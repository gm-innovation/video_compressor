# D14 — a entrega de saúde tem de nascer no bordo — 073

Plano pendente de "aprovado". Ler primeiro:

- `_reversa_forward/073-instalador-do-terra-windows/plano-entrega-da-saude-do-bordo.md` (+ `.html`)
- Medição: `_reversa_forward/073-instalador-do-terra-windows/evidencia/d14-a-entrega-de-saude-nao-nasce-23-12.md`

Medido (não lido): o retrato de saúde **mede** nesta instalação (cpu 21,1 % · mem 98,0 % · 1 disco · `nao_medido {}`,
psutil 7.2.2 no pacote), mas o `/api/bordo` manda `retrato()` — que **não tem** `estado` nem `resumo` — e a página lê
`estado`/`resumo.estado` → "Sem medidas de saúde ainda" sempre. A entrega nunca nasce porque `enviar_saude` está
dentro do ramo da flag/ordens (`agente_de_ordens.py:1202`, `:1210-1212`) e a rodada estoura antes com a conexão
recusada (`ler_flag` → `WinError 10061`); medido: `enviar_saude chamado? False`, `ULTIMA_SAUDE = 0.0`. O carimbo
"há 1798054491 s" é unidade trocada: servidor manda **idade** (`api.py:9625`) e a página subtrai como **epoch**
(`bordo/index.html:376-380`) — com idade ~0 s o número vira o próprio epoch de 23/12/2026.

Fases: F1 entrega nasce sem depender da flag (P0) · F2 `/api/bordo` manda `estado`/`resumo` (P0) · F3 carimbo na
unidade certa (P0) · F4 card de conexão mede a entrega (P1) · F5 prova vermelha de instalação migrada sem medidas →
verde com medida gerada, entregue e front do terra com BORDO CONECTADO (P0). F2–F5 da D13 seguem; **aceite só com
entrega real chegando ao Servidor 2**; sem deploy na VPS.
