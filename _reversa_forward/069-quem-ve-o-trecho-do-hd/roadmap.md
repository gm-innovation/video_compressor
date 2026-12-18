# 069 — Roadmap (quem vê o trecho do HD — e o que é marcar, assistir e baixar)

**Feature:** `_reversa_forward/069-quem-ve-o-trecho-do-hd/` · **Estágio:** `clarify` (Q1–Q3 e D4 fechadas) → `plan`
**Gate (MEDIDO 18/12/2026):** `allowLegacyEdits=false`. **Já liberados:** `ground/api.py`, `admin/admin.js`,
`admin/index.html` (+ 3 testes de bug e `ground/ingestao.py`, `ground/agente_de_ordens.py`, `_reversa_forward/067-…/**`).
**Faltam liberar:** `app/app.js`, `app/index.html`, `tests/…` novos e `_reversa_forward/069-…/**`.

## 1. Contexto

O dono, com o papel **observador**, abriu a tela de Gravações e viu trechos pedidos por **outro usuário**
(`cliente@lecsor.test`), sem reconhecer nenhum: *"não faço ideia do que sejam essas gravações"*, seguido de
*"marcar trecho não é baixar trecho, baixar é baixar, selecionar é selecionar"*. A feature separa **quem vê** o
trecho e **o que cada ação faz**, e trata o disco em terra como risco imediato.

## 2. Problema (medido)

| # | Fato | Prova |
|---|------|-------|
| P1 | A lista do HD é montada **por embarcação**, sem filtrar usuário — todo pedido da bancada aparece para quem enxerga a bancada | `ground/api.py:1195-1205` (`catalogo_do_hd`) |
| P2 | A tela desenha `S.hd.pedidos` sem filtro, com `assistir` e `baixar` na mesma linha | `app/app.js:2467-2505` |
| P3 | 9 trechos de **dois donos** (cliente `cliente-lecsor` e observador `teste-observador`, contas e papéis distintos) apareciam juntos na tela do observador | `hd_pedidos` + `auditoria_acesso.acao='trecho_do_hd_pedido'` na VPS, 18/12/2026 |
| P4 | A regra de dono **já existe**, inline e **sem nome**, em 3 cópias; a lista e o `GET /api/hd/intervalo` **não** a usam | `ground/api.py:5512-5515`, `5554-5557`, `7810-7811`; buracos em `1195-1205` e `5531` (`pode_ver_camera`) |
| P5 | O trecho sobe para o terra **ao abrir/tocar** e pela **pré-busca do vizinho**, sem ninguém pedir | `app/app.js:1627`, `2305-2307` (`pedirSeFalta(proximo…)`) |
| P6 | A guarda "7 dias ou até o download" é **rótulo de tela** e **não** é aplicada: 1049 arquivos / 10,46 GiB (depois do expurgo T016: 20 arquivos / 172 MB), blocos de 30/11 e 02-03/12 | `app/index.html:134`, `app/app.js:2416-2422`, `ground/gravacoes/hd` na VPS, 18/12/2026 |
| P7 | Quatro regras de guarda convivem e nenhuma vale por idade | rótulo; docstring `ground/api.py:1272-1287`; `POST /api/hd/cancelar` (`7779-7794`); catálogo-only (`1155-1161`) |

## 3. Objetivo

Uma só regra de visão, nomeada e no servidor, valendo em **toda** rota do trecho; três ações com nomes e efeitos
distintos (assistir / guardar-marcar / baixar); e o disco com teto, alerta e expurgo de 7 dias **medido**.

## 4. Escopo

**Dentro:** a função única `pode_ver_trecho` (3 papéis) e sua aplicação nas rotas; a separação das três ações;
o cache transitório do play e a **retirada da pré-busca do vizinho**; o teto/alerta de disco; o expurgo de 7 dias
com dry-run reconciliado; o alinhamento dos textos (rótulo e docstring).
**Fora:** push/streaming (o bordo não recebe conexão); o acervo do HD no bordo (a fita, `app/app.js:2464-2466`);
o motor da trilha da 067; a cadência da 068; `bump`/release (só com o dono).

## 5. Fases (P0/P1/P2 dentro de cada uma)

**Fase 1 — Decidir e medir o risco (sem código)**
- **P0** `T001` Q1–Q3 e D4 fechadas em `clarify.md`, com o texto do dono verbatim. **FEITO (18/12/2026).**
- **P0** `T002` **Dry-run de reconciliação** do diretório em terra: `arquivo × pedido × idade × dono`, órfãos
  separados, lista dos 11 GB para aprovação. Nada é apagado antes. **FEITO (18/12/2026)**: 1049 arquivos / 10,46 GiB; classes — 20 válidos (172 MB), **1029 expirados (10,29 GB)**, 0 parciais, **0 órfãos**; 37 pedidos sem arquivo (`bytes=0`); `intervalos/` 12 arquivos (128,6 MB); donos: `cliente@lecsor.test` 1038 × `observador@demo.test` 11; mais antigo 17,98 dias. Relatório em `audit/T002-dry-run-e-T016-expurgo.md`.
- **P0** `T003` **Teto + alerta** do diretório de trechos — **FECHADO PELO DONO em 18/12/2026: teto 8 GB, alerta em 70% (5,6 GB)**.
- **P1** `T004` Provar o isolamento com **dois clientes de empresas distintas** (a prova atual é tudo `bancada`).

**Fase 2 — Servidor manda (a barreira de verdade)**
- **P0** `T005` Extrair `pode_ver_trecho(u, pedido)` para **um só corpo**, com as três regras por papel
  (cliente → `cliente_id` da empresa dele; operador/admin → tudo; observador → só os próprios + radar óleo/FLIR),
  substituindo as 3 cópias (`ground/api.py:5512-5515`, `5554-5557`, `7810-7811`).
- **P0** `T006` Aplicar na **lista** (`catalogo_do_hd` `1195-1205`) e no **`GET /api/hd/intervalo`** (`5531`).
- **P0** `T007` Prova vermelha antes do código: **teste negativo de acesso direto** (com `id`/`chave` do trecho de
  outro usuário) devolve **403 medido por HTTP** em cada rota.
- **P1** `T008` Registrar na auditoria o **download** (hoje só o pedido é auditado).
- **P2** `T009` Cobrir `POST /api/hd/pedir` e `POST /api/hd/intervalo` com a regra.

**Fase 3 — A tela diz a verdade**
- **P0** `T010` Três estados na tela: **assistir** / **guardar(marcar)** / **baixar** — nenhum rótulo faz duas coisas.
- **P0** `T011` **A pré-busca do vizinho sai** (`pedirSeFalta(proximo…)`, `app/app.js:2307`); assistir vive no
  cache transitório curto e **não** entra na lista.
- **P1** `T012` **Baixar puxa se faltar** e mostra que está puxando.
- **P2** `T013` Texto de vazio explicando que assistir não guarda.

**Fase 4 — Expurgo reconciliado e textos alinhados**
- **P0** `T014` Expurgo de **7 dias corridos** do arquivo deliberado, auditoria preservada, download **sem** apagar.
- **P0** `T015` Rótulo da tela e docstring de `_apagar_parcial_do_pedido` dizendo a mesma coisa
  (`app/index.html:134`, `app/app.js:2416-2422`, `ground/api.py:1272-1287`).
- **P0** `T016` Executar o expurgo **sobre a lista medida** (órfãos podem ser apagados direto — D4) e **medir
  antes/depois** com número. **FEITO (18/12/2026):** 1029 arquivos / 10,29 GB apagados (manifesto `audit/T016-expurgo-manifest.txt`); diretório 1049 → 20 arquivos (11G → 301M); `hd_pedidos` 1086 e os 1087 eventos de auditoria intactos; 0 falhas.
- **P1** `T017` Provar que pedido/auditoria **não** são apagados e que a cópia baixada por admin permanece.

**Fase 5 — Regressão e fechamento**
- **P0** `T018` Suíte da área antes/depois, com o vermelho classificado (§9).
- **P1** `T019` `audit/cross-check.md` + evidência da rodada.
- **P2** `T020` Decidir `bump`/release **só com o dono** (a 069 mexe no app de captura? se sim, novo release).

## 6. Números fechados (antes da primeira linha de código)

| Alvo | Número | Onde | Origem |
|---|---|---|---|
| Guarda do arquivo deliberado | **7 dias corridos**, expurgo real do arquivo | `app/index.html:134`, `ground/gravacoes/hd` | decisão do dono (Q3, 18/12/2026) |
| Download e a guarda | **não apaga** — só registra quem baixou | `auditoria_acesso` | decisão do dono (Q3) |
| Cache do play | expiração **curta**, sem pré-busca do vizinho | `app/app.js:2307` | decisão do dono (Q2) |
| Disco medido em terra (baseline) | **1049 arquivos / 10,46 GiB** (+ `intervalos/` 128,6 MB); **depois do expurgo: 20 arquivos / 172 MB** | `ground/gravacoes/hd` | medido 18/12/2026 (T002/T016) |
| Bloco de 1 min do bordo | **≈ 11,1 MB** | 066/T003 | medido na 066 |
| Teto + alerta de disco | **8 GB de teto, alerta em 70% (5,6 GB)** — fechado pelo dono em 18/12/2026 sobre a medição (~1,05 GB por dia com uso; pico 3,94 GB) | `ground/gravacoes/hd` | medido 18/12/2026 |
| Órfãos do expurgo | **apagados direto** (é tudo teste, nada em produção) | D4, `clarify.md` | decisão do dono |

## 7. Arquitetura da mudança

| Componente (`_reversa_sdd/`) | Arquivo de origem no legado | Tipo de mudança | Resumo |
|---|---|---|---|
| `perm` — Permissao de visao | `_reversa_sdd/c4-components.md#perm` | contrato-novo | `pode_ver_trecho` nasce como função única e é usada pelas rotas do trecho |
| `hd` — HD do radar | `_reversa_sdd/c4-components.md#hd` | regra-alterada | `catalogo_do_hd` passa a filtrar por papel/dono; o `GET /api/hd/intervalo` deixa de autorizar só por câmera |
| `aud` — Auditoria | `_reversa_sdd/c4-components.md#aud` | contrato-alterado | ganha o evento de **download** do trecho |
| Tela de Gravações (`app/`) | `app/app.js:2467-2505` | regra-alterada | três ações distintas; assistir não lista nem puxa o vizinho |
| Custódia em terra | `ground/gravacoes/hd` | componente-novo | teto, alerta e expurgo reconciliado (hoje só `_apagar_parcial_do_pedido`) |

**Delta no modelo de dados:** nenhum obrigatório — `hd_pedidos.usuario_email` e `auditoria_acesso` já existem; o
detalhe (índice para o filtro por dono/idade, se necessário) fica para `data-delta.md` na fase de código.

**Delta de contratos externos:** nenhum novo — as rotas do trecho já existem (`/api/hd/catalogo`, `/baixar`,
`/tocar`, `/intervalo`, `/pedir`, `…/batimento`); o que muda é a **autorização** delas.

## 8. Riscos e mitigações (medidos)

| Risco | Impacto | Probabilidade | Mitigação |
|---|---|---|---|
| Disco em terra sem teto (11 GB e subindo) | alto | alto | `T002`/`T003` — dry-run e teto/alerta antes de qualquer código de tela |
| Apagar arquivo de pedido ainda útil (admin baixando para apoiar) | alto | médio | download **não** apaga (Q3); expurgo só por idade e sobre a lista aprovada |
| Filtrar só a lista e achar que resolveu | alto | alto | `T007` prova negativa por rota (acesso direto com `id`/`chave`) |
| Quebrar o play ao retirar a pré-busca do vizinho | médio | médio | `T011` com prova de tela (DOM) e suíte da área (§9) |
| Prova fraca (tudo `bancada`, contas de teste) | alto | alto | `T004` — dois clientes de empresas distintas |
| Suíte da área com vermelho pré-existente | médio | alto | comparar **por nome** contra o baseline (13 falhas `test_scripts_do_projeto`, `%TEMP%\rodar-suites.log`) |

## 9. Mapa de prova (a suíte da área)

`tests/e2e-hd-do-radar-cliente-pede-trecho.py`, `tests/e2e-o-baixar-do-trecho-e-o-hd-que-nao-para.py`,
`tests/e2e-gravacao-baixar-e-sair.py`, `tests/e2e-gravacoes-por-embarcacao.py`,
`tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py`, `tests/e2e-tela-do-radar-hd-do-cliente.py`,
`tests/e2e-o-painel-do-hd-e-das-cameras.py`, `tests/e2e-a-banda-e-o-ninguem-acompanhando-no-hd.py`,
`tests/e2e-observador-do-radar.py`, `tests/e2e-gravacao-no-cliente.py`, `tests/e2e-operacao-cancela.py`,
mais a prova nova (`tests/test-069-*`) no harness da área. Roda SERIAL.
Aceite: HTTP real (403/200) + prova de tela no navegador real (DOM, não olho).

## 10. Critério de pronto

1. `pode_ver_trecho`: **um só corpo de função**, com as três regras por papel, aplicado nas rotas do trecho
   (lista, assistir/tocar, baixar, intervalo, pedir, batimento).
2. **Teste negativo de acesso direto** devolvendo **403 medido por HTTP**, por rota, com **dois clientes de
   empresas distintas** e com observador × cliente.
3. Três ações separadas na tela e no servidor; **pré-busca do vizinho retirada**; assistir não entra na lista.
4. Guarda: **7 dias** com expurgo real do arquivo, **auditoria intacta** e download **sem** apagar.
5. Rótulo da tela e docstring de `_apagar_parcial_do_pedido` dizendo a mesma coisa.
6. Disco: teto e alerta ativos; expurgo executado sobre a lista aprovada com **número antes/depois**.
7. Suíte da área: mesmos vermelhos do `HEAD` (por nome), nenhum teste que passa no `HEAD` e falha aqui.
8. **Sem `bump`/release** neste fecho, salvo palavra do dono.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-18 | Versão inicial gerada a partir do `requirements.md` rev. 4 e do `clarify.md` com Q1–Q3 e D4 fechadas | reversa |
