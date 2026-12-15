# 065 — Regras sob vigilância (`regression-watch.md`)

**Feature:** `065-o-bordo-que-nao-se-ouve`

| ID | Origem (arquivo, seção) | Regra esperada após mudança | Tipo de verificação | Sinal de violação |
|---|---|---|---|---|
| W001 | `ground/agente_de_ordens.py` (`base_local()`) | O agente fala com a API local na MESMA porta em que o servidor atende (8765 por default) | presença | `base_local()` voltar a terminar em `:8085` sem `LECSOR_PORTA_API`/`LECSOR_PORTA_LOCAL` |
| W002 | `ground/agente_de_ordens.py` (o log da rodada, `:1008`) | A mensagem da rodada nomeia o lado que falhou | redação | voltar a dizer só `falha na rodada` sem o lado |

## Histórico de re-extrações

(vazio — será preenchido pelo agente reverso quando rodar `/reversa` de novo)

## Arquivadas

(vazio)

## Observações

- A **morte** de um vivo que já estava aberto (a lacuna declarada da 064) **não** é desta feature — sem peso de
  regressão aqui.
- O `URLError 10060/10065` do log: a causa (janela de rede × chamada local) segue **não isolada** — observação,
  não watch (o T009 é condicional, P2).
