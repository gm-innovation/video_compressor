# 056 — os três níveis do monitoramento — roadmap

## Fase 1 — o recorte no servidor (P0)

- `resumo_da_frota(usuario, empresa="", embarcacao="")`: monta os grupos com o **id** da empresa e filtra
  pelo nível pedido; devolve `nivel` e `escopo` (id + nome, para a trilha).
- `empresas[]` montado SEMPRE (a partir da árvore cheia): id, nome, tem_logo, embarcações, câmeras, no_ar,
  ok/atenção/crítico, estado — ordenado pelo pior estado.
- `cameras[]` da embarcação quando `?embarcacao=` (a grade do nível 3).
- Rota `GET /api/frota-resumo` lê `?empresa=` / `?embarcacao=` (`parse_qs`).

## Fase 2 — a auto-correção por bordo/empresa (P0)

- `auto_correcoes(dias, embarcacao_id="", empresa_id="")`: sem recorte, a telemetria `medicoes` (como na 055);
  com recorte, a **queda de envio** medida no terra (`ingestoes` por `camera_id`) com `escopo: "envio"`.
- `caiu` = envio que terminou em `erro`; `corrigidas` = a câmera voltou ao ar (`no_ar`/`iniciando`) depois.
- Sem dado no escopo: `medido: False` → a tela escreve "não medido" (nunca zero inventado).

## Fase 3 — os três níveis na tela (P0)

- `A.frotaEscopo = { empresa, embarcacao }`; `urlFrota()` monta a query; `irParaFrota(empresa, embarcacao)`
  zera/monta o escopo e redesenha; o item do menu "Monitoramento (frota)" zera o escopo.
- A **trilha** (`.trilha`): o caminho `Monitoramento (frota) › Empresa › Embarcação`, com link para subir.
- O esqueleto da tela passa a montar os blocos por nível: nível 1 (barras + distribuição + disponibilidade +
  conexões + auto + Empresas + Alertas), nível 2 (barras + distribuição + auto + Embarcações + Alertas),
  nível 3 (Câmeras + auto + conexões + Alertas; KPIs do BORDO).
- Clicar no cartão da empresa abre a empresa; clicar em "abrir a embarcação →" abre o bordo.

## Fase 4 — a prova (P0)

- `tests/test-monitoramento-por-nivel-056.py` (por HTTP): `nivel`, o recorte por KPI/alertas, o `escopo`, as
  câmeras do bordo, a auto-correção por envio, o 401 sem sessão e a tela com os três níveis.
- Prova visual no navegador real (`scratch/prova-visual-056.py`): frota → clica → empresa → clica →
  embarcação → a trilha sobe de volta; três prints.
