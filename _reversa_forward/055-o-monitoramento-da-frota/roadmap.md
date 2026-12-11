# 055 — o monitoramento (frota) — roadmap

## Fase 1 — a porta de entrada (P0)

- O `Monitoramento (frota)` vira o PRIMEIRO item do menu e nasce ativo; `Empresas e configuração` desce.
- `A.tela` nasce `'frota'`: o admin abre no monitoramento.
- O monitoramento sai do caminho do `desenhar()`: `atualizar()` e `atualizarDoRelogio()` desviam para
  `atualizarFrota()` quando `A.tela === 'frota'`.

## Fase 2 — o dashboard completo e de bater o olho (P0)

- A faixa de CAUSAS: Sistema / Equipamento / Internet do cliente, com a contagem de alertas por causa.
- Cada alerta carrega a `causa` e o `o_que_fazer` (nasce no servidor, em `CAUSA_DE_SAUDE`).
- O cartão de AUTO-CORREÇÕES ("tela preta"): `caiu` / `corrigidas` / `hoje` / `%`, MEDIDOS da telemetria
  (`medicoes`); sem telemetria sai `medido: False` (a tela escreve "não medido", não inventa zero).

## Fase 3 — o monitor dedicado e a atualização que não remonta (P0)

- Colapsar o menu (`#btn-recolher`, estado lembrado em `localStorage`).
- Tela cheia (`#btn-tela-cheia` + o botão do topo + `Escape` para sair).
- O topo ESTÁVEL (altura mínima, `quando` numa linha só) e a atualização INCREMENTAL: `_bloco(container,
  assinatura, montar)` só redesenha o bloco cujo dado mudou; o `#tela` e o `.dash-topo` nunca são recriados.
- Auto-refresh de 5 s (só o que mudou).

## Fase 4 — a prova (P0)

- `tests/test-monitoramento-da-frota-055.py` (por HTTP): ordem do menu, causa de cada alerta, a
  auto-correção medida e o "não medido".
- Prova visual no navegador real: a tela inicial, o colapsar, a tela cheia e o MESMO nó `.dash-topo` depois
  de um ciclo de refresh (nenhuma remontagem).
