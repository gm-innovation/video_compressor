# 2026-12-22 — D8: o terra anuncia onde escuta, com token e com o servidor central certo

Pedido do dono (22/12/2026, defeito medido no PC do terra `DESKTOP-83326N1` — verbatim no Reversa D8).
Processo: Reversa primeiro; **este plano precisa de "aprovado" do dono antes de qualquer codigo**; prova
vermelha antes, verde depois; **release so' depois de validado**.

## Causa medida (codigo, nao presuncao)

| # | Sintoma medido | Causa no codigo |
|---|---|---|
| 1 | anuncia `10.10.100.63:8085`, nada escuta na 8085 | `api.py:9843` le a porta por ARGV (o app passa 8765) e `api.py:416` monta o anuncio com `LECSOR_PORTA_API or 8085` — argv nunca entra no ambiente |
| 2 | "falta token de ingestao" depois de ativar | token vem do `ambiente.json` do pacote (passo manual); a ativacao pela chave nao provisiona |
| 3 | "Servidor central" = IP local | `front_do_terra.py:341` imprime `identidade.endereco_do_lado_terra` (a propria `/api/licenca` local), nao o `diretorio` |
| 4 | bordo nunca visto | consequencia de 1+2: o bordo entregaria no endereco anunciado (que nao escuta) com o token (que nao existe) |

Prova vermelha MEDIDA: `tests/test-081-o-terra-anuncia-onde-escuta.py` -> **8 falhas** (anuncio
`...:8085` escutando em `59975`; `ConnectionRefusedError`; token vazio; `de_pe=false`; `servidor_central`
ausente; bordo HTTP 0; front `nunca_visto`).

## Fases

1. **P0 — Endereco anunciado = onde escuta**: `endereco_anunciavel()` recebe a porta efetiva do boot; bind
   no endereco anunciado quando o papel e' terra; auto-teste de escuta antes de anunciar (T069..T071).
2. **P0 — Token na ativacao**: ativacao pela chave provisiona o token; sem token a ativacao diz que esta'
   incompleta (T072/T073).
3. **P0 — Servidor central**: `identidade.servidor_central` = `diretorio` (VPS) na tela e no contrato (T074).
4. **P0 — Prova verde + aceite**: `test-081` verde + as 7 provas de 073 + `test-080-o-front-do-terra`;
   build; verificacao DENTRO do pacote; commit no `main`; **release so' depois**; aceite do dono (T075/T076).

## Fora de escopo

- HTTPS/dominio, 070/069/068, limpeza do app instalado, e qualquer coisa nao listada nas 4 correcoes do dono.

## Estado

Aguardando **aprovado** do dono para implementar. Nada de codigo de producao antes disso.
