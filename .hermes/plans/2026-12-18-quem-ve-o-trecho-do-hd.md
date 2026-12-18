# Plano — 069 · Quem vê o trecho do HD (e o que é marcar, assistir e baixar)

**Data:** 18/12/2026 · revisão 2: 18/12/2026 · **revisão 3: 18/12/2026 (Q1–Q3 do dono aplicadas)** · **Autor:** Hermes (LECSOR)
**Pedido:** achado do dono na tela de Gravações (papel observador), 18/12/2026
**Feature Reversa:** `_reversa_forward/069-quem-ve-o-trecho-do-hd/` (requirements.md rev. 3 + clarify.md com Q1–Q3 fechadas)
**Regra desta rodada:** **nada de código** antes do `aprovado` do dono neste plano, e cada fase só abre com o
gate liberado (`allowLegacyEdits=false`, `allowedPaths` exatos por fase).

## O que foi medido (a base do plano)

- A lista "Gravado do HD" sai de `hd_pedidos` **por embarcação**, sem filtrar usuário — `ground/api.py:1195-1205` (`catalogo_do_hd`).
- A tela desenha `S.hd.pedidos` sem filtro e mostra `assistir` + `baixar` — `app/app.js:2467-2505`.
- O trecho sobe para o terra **ao abrir/tocar** o bloco na fita (`app/app.js:1627`) **e pela pré-busca do vizinho**
  (`app/app.js:2305-2307`, `pedirSeFalta(proximo…)`) — bloco puxado **sem ninguém tê-lo pedido**.
- **A barreira existe em parte, inline e sem nome:** `ground/api.py:5512-5515` (`/api/hd/baixar`), `5554-5557`
  (`/api/hd/tocar`), `7810-7811` (batimento). **Não a usam:** a **lista** e o `GET /api/hd/intervalo`
  (este último checando só `pode_ver_camera`, `ground/api.py:5531`).
- Na VPS, 9 trechos de **dois donos diferentes** (cliente `cliente-lecsor` e observador `teste-observador`) apareciam
  juntos na mesma tela; `auditoria_acesso.acao='trecho_do_hd_pedido'` confirma quem pediu cada um.
- "Guarda até" é `criado_em + 7 dias`, rótulo de tela (`app/app.js:2416-2422`, `app/index.html:134`). **MEDIDO
  (18/12/2026):** o terra **não** aplica a guarda — 1050 arquivos / 11 GB em `ground/gravacoes/hd` (+ `intervalos/`),
  blocos de 30/11 e 02-03/12 ainda no disco; quatro regras de guarda convivem e nenhuma vale por idade. **D4 fechada (18/12/2026):** os órfãos podem ser apagados direto — é tudo teste, nada em produção.
- **A prova é fraca em um ponto:** todas as 1086 linhas de `hd_pedidos` são `embarcacao_id='bancada'` e as contas são
  de teste — prova o **defeito**, não o **isolamento entre empresas reais**.

## Fases (cada uma com o que é P0/P1/P2 dentro dela)

### Fase 1 — Decidir e medir o risco (sem código) — **P0**
- P0: Q1, Q2 e Q3 **fechadas** (feito em 18/12/2026 — ver `clarify.md`); **D4** (órfãos) fechada em 18/12/2026 — os órfãos podem ser apagados direto (é tudo teste, nada em produção).
- P0: **disco como risco imediato** — **teto + alerta** do diretório de trechos em terra, e a decisão do acervo dos 11 GB.
- P0: **dry-run de reconciliação** — cruzar `arquivo × pedido × idade × dono`, separar **órfãos** (arquivo sem pedido,
  pedido sem arquivo, parciais em `intervalos/`), produzir a **lista dos 11 GB**. **FEITO (18/12/2026):** 1049 arquivos /
  10,46 GiB — 20 válidos (172 MB), **1029 expirados (10,29 GB)**, **0 parciais**, **0 órfãos**, 37 pedidos sem arquivo,
  `intervalos/` 12 (128,6 MB). Evidência em `_reversa_forward/069-…/audit/`.
- P1: prova do isolamento **entre empresas reais** — subir **dois clientes de empresas distintas** e repetir o cenário.
- P2: conferir se a feature 066 (revisão da tela de gravações) já tinha tratado parte disso, para não reabrir.
- **Prova da fase:** `clarify.md` sem `*(aguardando)*`; relatório do dry-run com a lista classificada e o número de órfãos.

### Fase 2 — Servidor manda (a barreira de verdade) — **P0**
- P0: **nomear e extrair a regra única** `pode_ver_trecho` das **3 cópias inline** (`ground/api.py:5512-5515`,
  `5554-5557`, `7810-7811`) e aplicá-la nos **dois buracos**: a **lista** (`catalogo_do_hd`, `1195-1205`) e o
  **`GET /api/hd/intervalo`** (`5531`, hoje só `pode_ver_camera`).
- P0: a regra **por papel**: **cliente** → pedidos **da empresa dele** (`cliente_id`); **operador/admin** → **tudo**;
  **observador** → **só os próprios** e **só radar de óleo/FLIR**.
- P0: **teste negativo de acesso direto** — com a `chave`/`id` do trecho de outro usuário, `GET /api/hd/baixar`,
  `GET /api/hd/intervalo?chave=` e `GET /api/hd/tocar` devolvem **403 medido por HTTP** (não basta provar pela lista).
- P1: registrar na auditoria o que o **download** fez (hoje só o pedido é auditado).
- P1: **cliente de empresa distinta** no aceite — o cliente B não vê nem acessa o pedido do cliente A.
- P2: cobrir `POST /api/hd/pedir` e `POST /api/hd/intervalo` com a regra.
- **Prova da fase:** teste HTTP real (`tests/…`) com **cliente × cliente de empresas distintas**, **cliente × observador**
  e **operador × admin**; **arquivo:linha** no relatório.

### Fase 3 — A tela diz a verdade — **P1**
- P0: separar visual e semanticamente **assistir / guardar(marcar) / baixar** — três estados, nenhum rótulo faz duas coisas.
- P0: **a pré-busca do vizinho sai** — `pedirSeFalta(proximo…)` em `app/app.js:2307`; assistir usa **cache transitório
  curto** e não puxa bloco não pedido.
- P0: **assistir não entra na lista**; só o deliberado/persistente aparece, com o prazo real.
- P1: **baixar puxa se faltar** e mostra que está puxando (hoje a lista só oferece o que já chegou).
- P2: texto de vazio explicando que assistir não guarda.
- **Prova da fase:** prova de tela no navegador real (DOM, não olho) + captura.

### Fase 4 — Expurgo reconciliado e textos alinhados — **P0**
- P0: implementar o **expurgo de 7 dias corridos** (Q3), **arquivo** apagado, **auditoria preservada**, download **sem** apagar.
- P0: **rótulo da tela e docstring passam a dizer a mesma coisa** (`app/index.html:134`, `app/app.js:2416-2422`,
  docstring de `_apagar_parcial_do_pedido` em `ground/api.py:1272-1287`).
- P0: rodar o expurgo **sobre a lista aprovada** na Fase 1 (órfãos apagados direto, D4) e **medir depois** com número antes/depois.
- P1: prova de que o pedido/auditoria **não** é apagado e de que a cópia baixada por admin não desaparece.
- P2: provar que o **teto/alerta** dispara.
- **Prova da fase:** teste que envelhece um pedido (arquivo apagado + auditoria viva) e o número do disco pós-expurgo.

### Fase 5 — Regressão e fechamento — **P0**
- P0: suíte da área (os testes de Gravações/HD) sem regressão nova — comparar **por nome** contra o baseline
  já medido (13 falhas pré-existentes, `%TEMP%\rodar-suites.log`).
- P1: atualizar addenda do Reversa (`/reversa-sync`) e `closed-features` ao fechar.
- P2: decidir bump/release (só com o dono) — a 069 mexe no app de captura? se sim, novo release.
- **Prova da fase:** log da suíte com os nomes das falhas + veredito.

## Gate (o que precisa ser liberado pelo dono, por fase)

`allowLegacyEdits` está `false` e os `allowedPaths` de hoje são: `ground/agente_de_ordens.py`, `ground/ingestao.py`,
3 testes de bug, `ground/api.py`, `admin/admin.js`, `admin/index.html`, `_reversa_forward/067-…/**`.
**Não estão liberados** (e são necessários): `app/app.js`, `app/index.html`, `tests/…` novos e o próprio
`_reversa_forward/069-…/**`. Cada fase pede o release dos caminhos exatos dela.

## Critério de pronto

`pode_ver_trecho` com **um só corpo de função** aplicado nas **três regras por papel** e prova HTTP negativa em
**toda** rota, inclusive acesso direto por `id`/`chave` e com **cliente de empresa distinta**; os três estados
separados na tela e no servidor, **sem pré-busca do vizinho** e com **baixar puxando se faltar**; o disco com
**teto/alerta**; o expurgo feito só depois do dry-run aprovado e **medido**, com **rótulo e docstring alinhados**;
auditoria intacta; e a suíte sem regressão nova — tudo com prova por `arquivo:linha` e veredito final.
