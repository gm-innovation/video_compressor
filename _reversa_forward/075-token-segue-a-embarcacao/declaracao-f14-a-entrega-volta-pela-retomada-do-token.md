# Declaração — Fase 14 (075): a entrega volta pela retomada do token na troca

**Data:** 30/12/2026 · **Ordem do dono:** a medição de 11:23–11:30 (*"pareamento fechou, entrega não"*) e o
`aprovado` dado em seguida.

## O que foi medido (antes de código)

1. **O pareamento está fechado.** Terra do Servidor 2 em **v0.103.0**: licença `lic-be16a59b23eb`, embarcação
   `Bancada testes 2`/"Notebook", chave `…7UBN`, `terra_id_da_chave = servidor-2`, endereço anunciado
   `http://10.10.100.25:8765` (anúncio **14:22:28**; o anúncio espúrio do `vps-principal` foi **recusado** às
   14:22:19 — RN-60).
2. **A entrega não existe.** O `/api/bordo` do Servidor 2 (retrato com `maquina = DESKTOP-83326N1`,
   `versao_app 0.103.0`) diz: `token.presente=true`, `embarcacao="bancada"`, `embarcacao_da_licenca="Bancada
   testes 2"`, `descasa=true`, motivo *"o token em uso é da embarcação 'bancada' e a licença é da 'Bancada
   testes 2' — descartado, retomando o token pela chave"*; `entrega_saude.medido=false`; `agente.rodadas=null`
   (*"o agente de ordens ainda não deu sinal nesta máquina"*); `no_ar=[]`; `varredura` — *"o ffmpeg não
   encontrou câmera nesta máquina"*; `gravacao.ligada=false` — *"nenhuma câmera está marcada como 'radar de
   óleo' no app do admin"*.
3. **O mecanismo (arquivo:linha).** O processo do terra estava **de pé desde antes da troca** e guardava o
   token da embarcação **ANTIGA** — antes da troca ele era o **certo**. Depois da troca, `_token_do_bordo`
   (`ground/api.py:5807-5820`) montava o `esperado` com esse token velho; o token **correto** do bordo (o da
   embarcação nova, retomado pela chave) era recusado **para sempre**: 401 → o bordo retoma pela chave
   (`agente_de_ordens.enviar_saude`, D15/RN-34) → recebe o MESMO token certo → 401 de novo. A troca aceita
   (`_trocar_licenca`, `ground/api.py:11013`) **não retomava** o token da embarcação nova, e a regra do
   descarte (`ferramentas.token_pode_valer_aqui`/`descartar_token_de_outra_embarcacao`, D15/RN-33) só rodava
   na **leitura do ambiente** (boot).
4. **A bancada é OUTRA causa no ponto de falha, mesma raiz.** A auditoria do central tem **7 019
   `entrega_recusada`** de **29/12 18:53:29** a 30/12 14:33:25 (~357/hora, uma a cada ~10 s) e a última
   `saude_do_bordo_recebida` em **29/12 18:53:17** — o mesmo segundo do registro `tokens_ingestao[bancada]`
   (29/12 18:53:28). O bordo da bancada é **0.95.0** e **não retoma** o token (`token_de_ingestao_retomado`:
   **0** registros no central) → 401 permanente **até instalar o app novo**. **Não é regressão do deploy
   0.103.0** (a recusa é de 29/12 18:53, antes de qualquer deploy de hoje).

## O conserto (Reversa — F14)

- **RN-61** — `_trocar_licenca`, no ramo **aceito**, retoma o token da embarcação **NOVA na hora** pela chave
  (`retomar_token_da_licenca`), grava o ambiente, audita (`token_de_ingestao_retomado`) e declara a `fonte` na
  resposta. Best-effort: nada derruba a troca.
- **RN-63** — `_token_do_bordo` aplica a **cada entrega** a regra do descarte: token de **outra** embarcação
  **nunca** é o `esperado`; sem token desta embarcação ele é retomado **na própria entrega** (não espera boot).
- **RN-62** — sem token desta embarcação, a recusa **nomeia** a causa (campo `causa` do 401 e
  `registrar_recusa_de_entrega`) em vez do genérico *"token de ingestão inválido nesta instalação"*.
- **Nunca** valor de token em tela, log, auditoria ou memória — só o nome da embarcação e a origem.

## Prova (`tests/test-097-a-troca-retoma-o-token-na-hora.py`)

Estado montado = o **real**: o terra de pé com o token da embarcação antiga, a chave antiga na licença, a troca
sendo pedida na tela, e o bordo entregando com o token da embarcação nova.

- **Vermelho** em `8b962c7` (worktree `scratch/wt-f14-pre`): **11 falhas** — a troca aceita **não** retoma o
  token (o ambiente segue com o da `bancada`), a entrega do bordo com o token **certo** é **recusada**
  (`_token_do_bordo` = False) e **nenhuma entrega é medida**. É a foto do dono reproduzida.
- **Verde** na árvore do conserto: a troca aceita retoma o token (auditoria 1 linha, ambiente gravado), o
  token **certo** do bordo é **aceito** e a saúde **entra no terra** (`saude_bordo`), a entrega é **MEDIDA**, e
  o token da embarcação antiga é recusado com a causa nomeando **as duas** embarcações.

## O que NÃO está fechado

- **Aceite do dono (§3.8)** — sinal contínuo ≥ 5 min, último sinal fresco, entrega aceita sem recusa nova,
  **foto das duas telas com a versão no cabeçalho** nos **dois** pareamentos. Só depois de instalar a release
  no Servidor 2 e no **bordo da bancada** (o 0.95.0 não retoma o token).
- **Bump/release** e **deploy** — só com `aprovado` do dono.
