# Revisao do Muse — REEN

- **Data:** 2026-12-16 (revisao recebida 15:47 -03)
- **Alvo:** planos do commit `2371d8b` (bug.md + `fix/CHG-001.diff`)
- **Veredito:** REVISADO — APROVADO COM AJUSTES


O Muse leu o `bug.md` e o `CHG-001.diff` em `origin/main`
(commit `2371d8b`) e aceitou a **causa raiz** e o diff enxuto (so confere a
lista quando o cadastro difere do seletor herdado, troca `disp` pelo cadastro e o
`ao_vivo` grava a nova ingestao com o seletor corrigido). Os ajustes foram
**incorporados no CHG-001 rev. 2**:

- **Nome amigavel nao prova existencia** — a prova passa a ser o SELETOR
(`@device_pnp_...`, unico por dispositivo); o nome so' vale quando o proprio herdado e' um
nome. Com duas placas iguais, o nome da outra faria o seletor morto parecer vivo (risco que o
proprio `_normalizar_dispositivo` documenta).
- **Timeout de 60 s dentro do ligar** — `_dispositivos_agora()` cacheia a
lista por **15 s** (`CACHE_DISP_S`): a rajada do mesmo pedido paga uma
listagem so' e a API local nao fica presa 60 s a cada tentativa.
- **Testes exigidos** — `&0 -> &1` depois da reenumeracao;
cadastro igual ao herdado (nao paga a listagem); cadastro ausente; `ffmpeg` fora do PATH
(nao troca no escuro).
- **Aceite de campo** — ligar depois da reenumeracao e provar o `ready`
com `YAVG` normal, sem editar o banco na mao. O `closure` e'
`production-service`: fecha com prova no bordo, nao com deploy.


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
