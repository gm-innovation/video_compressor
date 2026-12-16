# Revisao do Muse — SENS

- **Data:** 2026-12-16 (revisao recebida 15:47 -03)
- **Alvo:** planos do commit `2371d8b` (bug.md + `fix/CHG-001.diff`)
- **Veredito:** REVISADO — DIRECAO CERTA, NAO APROVADO PARA EXECUCAO AINDA


O Muse confirmou o achado de causa raiz (o vivo que le do gravador usa `copiar=True` e
o `blackdetect` so' entra com `not copiar`, `ingestao.py:341` —
por isso o lateral tinha 0 bytes com a tela preta) e aprovou o desenho (medir no
**gravador**, unico que sempre decodifica). **Nao aprovou a execucao**: o
plano estava incompleto. O que mudou:

- **Lateral unico para todas as cameras (defeito de desenho)** — corrigido no
`CHG-001` rev. 2: o lateral e' **por camera**
(`gravador-<camera>-<pid>.quadro-preto`), com leitor
(`lateral_do_quadro_de`) e limpeza na subida (`limpar_laterais_antigos`), para
lateral velho nao disparar nem se juntar.
- **CHG-002 com numeros** (a implementar): janela do lateral fresco
**<= 120 s**; preto **>= 30 s**; congelado **>= 20 s**;
degraus: reabrir o gravador **1x** com o freio que ja existe (5 em 10 min) e, se o preto
voltar, **declarar falha de dispositivo** no estado contado ao terra; o
`YAVG` antes/depois fica no motivo.
- **Limiar contra cena legitima** — teste de bancada exige **0 evento**
numa cena fixa e escura de 10 min (noite/lente tampada nao disparam com essas duracoes).
- **Custo no caminho quente** — gate com numero: medir o CPU do gravador antes e
depois do filtro (60 s, 1 camera), alvo **<= 5% relativo**; estourando, vale a
reversao `LECSOR_ENCODE=libx264`.
- **Crescimento do lateral — medido:** o `metadata=print` trunca o arquivo
ao abrir (15 s de preto = 4 linhas / 2 eventos); cada subida zera e a limpeza remove as sessoes
antigas.
- **Dependencia declarada:** o agente acha o lateral pelo `camera_id` do
bordo — sem o IDLO resolvido, o SENS nao mede (por isso IDLO antes).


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
