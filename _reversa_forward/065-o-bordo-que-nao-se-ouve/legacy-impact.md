# 065 — Impacto no legado (`legacy-impact.md`)

**Feature:** `065-o-bordo-que-nao-se-ouve` · **Data:** 15/12/2026 · **Cenário:** legado
(`_reversa_sdd/` contém `architecture.md` e `domain.md`).
**Política de edição do legado:** não declarada no `.reversa/state.json` (sem `allowLegacyEdits`); as edições
desta feature ficaram no código do produto (`ground/agente_de_ordens.py`), como nas features anteriores.

## Tabela

| Arquivo afetado | Componente | Tipo | Severidade | Justificativa |
|---|---|---|---|---|
| `ground/agente_de_ordens.py` (`base_local()`, `:135`) | o agente de ordens do bordo (o elo com a API local) | `regra-alterada` | HIGH | A porta da API local passa de `8085` (o default do **lado terra**) para a fonte do servidor (`LECSOR_PORTA_API` → 8765) — era a causa de o agente não conseguir mandar `iniciar`/`desligar` para o próprio bordo |
| `ground/agente_de_ordens.py` (o log da rodada, `:1008`) | o agente de ordens (o log) | `regra-alterada` | LOW | A mensagem passa a nomear o LADO TERRA — o erro da API local já sai rotulado em `_chamar_local` |
| `tests/test-065-o-bordo-que-nao-se-ouve.py` | — (prova) | `componente-novo` | — | A prova de mesa: 7/7 verde, com a prova vermelha de 5 pontos |

## Diff conceitual por componente

**O agente de ordens (o elo com a API local).** Antes: o `base_local()` tinha uma segunda constante (`"8085"`)
— que é o default do LADO TERRA, não do bordo — e todo `iniciar`/`desligar` batia numa porta onde não há nada
(`curl 127.0.0.1:8085` → `000` no bordo), então o vivo nunca subia por ordem do agente e o painel do bordo não
conseguia perguntar. Depois: a porta vem da mesma fonte do servidor (`LECSOR_PORTA_LOCAL` → `LECSOR_PORTA_API`
→ **8765**), e o `aplicar_flag`/`_reconciliar` alcançam a API local.

## Preservadas

- A regra do "no ar" **medido** (`_no_ar_medido` no `mediamtx`, nunca a memória `LIGADOS`) — da 064, intacta.
- A reconciliação do vivo morto (`_reconciliar`, 064) — intacta (e agora com a porta certa).
- O retry do `_chamar_local` e do `_no_ar_medido` (064) — intactos.
- O teto de envios e a prioridade da gravação (063) — intactos.

## Modificadas

- A resolução da porta da API local (`base_local()`) — ver a tabela.
- O rótulo do erro da rodada (o log) — ver a tabela.
