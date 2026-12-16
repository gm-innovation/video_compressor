# Revisao do Muse — IDLO

- **Data:** 2026-12-16 (revisao recebida 15:47 -03)
- **Alvo:** planos do commit `2371d8b` (bug.md + `fix/CHG-001.diff`)
- **Veredito:** REVISADO — APROVADO COM AJUSTES


O Muse aprovou o essencial (declarar a divergencia uma vez por versao do desejo, parar de chamar a
API local em laco e expor `divergencia` no estado contado ao terra; a `ultima`
filtrada por camera esta correta). Os ajustes entraram no `CHG-001` rev. 2 e num
`CHG-002` novo:

- **Cache sem expiracao prendia a correcao** — a declaracao ganhou TTL
(`TTL_DIVERGENCIA_S = 600` s): o alvo e' reconferido quando a *versao do desejo*
muda **ou** quando o TTL vence (cobre versao sempre 0 e cadastro corrigido em terra),
sem depender de reiniciar.
- **Casamento por texto era fragil** — novo `CHG-002`: a API local
(`ground/ingestao.py`) devolve `codigo: "camera_nao_encontrada"`; o agente
prova a divergencia pelo **codigo** e o texto fica so' como rede.
- **Quem consome `divergencia` no terra** — o campo sobe no estado contado
ao terra, mas **nenhuma mudanca do lado terra** esta no plano; o alinhamento dos IDs das
duas pontas continua **sem dono** (tarefa de operacao). Pendencia para o dono decidir.
- **`ok:false`/`erro` a cada ciclo** — o `reais`
continua subindo (e' o estado do bordo), mas a divergencia e' declarada uma vez por versao/TTL e o
`divergencia: true` diz ao terra que a acao e' divergencia, nao falha nova.


## Como foi incorporada

- `fix/CHG-001.diff` — regenerado (rev. 2) com os ajustes acima; `git apply --check` OK e
  `py_compile` OK depois de aplicado.
- `bug.md` — `change_set` atualizado e a secao **Revisao do Muse (2026-12-16)** com o veredito e os
  ajustes (e as pendencias sem dono).
- `fix/plan.html` — secao 8 com a revisao.

## Pendencias que nao fecham aqui (dono)

- **Ordem:** IDLO e REEN primeiro (pequenos, sem dependencia, testaveis); SENS depois, com o
  `CHG-002` desenhado e numerado.
- **Severidades/prioridades** (REEN `high`/P1, SENS `high`/P0, IDLO `medium`/P1) foram assumidas na
  abertura e **aguardam a palavra do dono**.
- **Closure:** nos tres, `production-service` so' fecha com **prova no bordo**, nao com deploy.
- **Aplicacao:** os diffs seguem **nao aplicados** — o gate do Reversa ainda precisa autorizar os
  caminhos (`ground/ingestao.py`, `ground/gravacao_continua.py`, `ground/agente_de_ordens.py`,
  `tests/...`).
