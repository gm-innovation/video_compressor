# Plano — os três níveis do monitoramento (frota → empresa → embarcação) — 2026-12-11

## Pedido (dono, verbatim)

> "quero que crie a imagem antes para vermos se vai ficar bom, depois vamos ao código"
> "preciso do dashboard geral e de um para cada empresa e para cada embarcação"

## O que foi combinado

1. **Primeiro a imagem** (mockups em 3 níveis), e só depois o código. ✅ (mockup geral + empresa +
   embarcação apresentados; o dono respondeu `prossiga` = aprovado).
2. O monitoramento (055) passa a se desdobrar em **frota / empresa / embarcação**, com a **trilha** e o
   clique que desce e sobe de nível.

## Plano aprovado

- **Fase 1 (P0) — o recorte no servidor.** `resumo_da_frota(usuario, empresa, embarcacao)` + rota com
  `?empresa=` / `?embarcacao=`; `nivel`, `escopo`, `empresas[]` (sempre), `cameras[]` (nível 3).
- **Fase 2 (P0) — a auto-correção por bordo.** `auto_correcoes(dias, embarcacao_id, empresa_id)`: recorte
  pela queda de envio (`ingestoes`, `escopo: "envio"`); sem recorte, `medicoes` (055).
- **Fase 3 (P0) — os três níveis na tela.** `A.frotaEscopo`/`urlFrota`/`irParaFrota`/`linkTrilha`; o
  esqueleto e o `aplicarFrota` por nível; os cartões clicáveis; menu volta à frota.
- **Fase 4 (P0) — a prova.** `tests/test-monitoramento-por-nivel-056.py` (HTTP, vermelho→verde) + a prova
  visual no navegador real.

## Restrições

- Sem bump/release (VERSION segue 0.66.0) até o teste do dono.
- Sem IP/senha de câmera no lado terra.
- Regra de ouro: nada começa sem o Reversa.

## Estado

Aprovado e **implementado** em 11/12/2026. Prova HTTP 28/28 (23 falhas no HEAD com `git stash`); prova
visual OK; 055 sem regressão. Falta: o teste do dono na tela.
