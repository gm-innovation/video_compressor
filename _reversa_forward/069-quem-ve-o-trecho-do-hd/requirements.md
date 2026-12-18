# Requirements: Quem vê o trecho do HD — e o que é marcar, assistir e baixar

> Identificador: `069-quem-ve-o-trecho-do-hd`
> Data: `2026-12-18` · revisão 2: 18/12/2026 · **revisão 3: 18/12/2026 (Q1–Q3 do dono registradas verbatim)**
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O dono, olhando a tela de Gravações com o papel **observador**, encontrou trechos pedidos por **outro usuário** (`cliente@lecsor.test`, papel cliente) na lista "Gravado do HD" — e não reconheceu nenhum deles. A lista é montada **por embarcação**, não por quem pediu; e o produto trata como a mesma coisa **marcar/selecionar** um trecho e **baixar** um trecho. Esta feature separa as duas coisas — define **quem vê o quê** (regra híbrida nomeada, aplicada em **toda** rota do trecho) e **o que cada ação significa** (assistir em cache curto **sem pré-busca do vizinho**, guardar deliberado, baixar que puxa se faltar e registra) — e trata o disco em terra como risco imediato (teto, alerta e expurgo reconciliado). Não descreve implementação.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `docs/matriz-de-permissoes-0.8.0.md` | `pode_ver_embarcacao`: operador/admin veem tudo; **observador vê tudo e não opera**; cliente vê o que tem vínculo (ou todas da empresa). "A interface não decide permissão — o servidor decide, a tela só obedece." O observador vê "o radar de óleo de todas as embarcações, de todas as empresas — só leitura". | 🟢 |
| `_reversa_sdd/domain.md#Glossário` | "Observador (Petrobras): papel que vê o radar de óleo de todas as empresas, só leitura" | 🟢 |
| `_reversa_sdd/domain.md#Regras de negócio centrais (confirmadas no código)` | "Histórico/auditoria **nunca** é apagado; apaga-se o arquivo de vídeo" | 🟢 |
| `ground/api.py:1195-1205` (`catalogo_do_hd`) | A lista do HD vem de `SELECT … FROM hd_pedidos WHERE embarcacao_id=? ORDER BY criado_em DESC LIMIT 50` — **sem filtrar `usuario_email`** (o campo é devolvido no payload, mas não é critério). É a rota da lista de pedidos que a tela desenha. | 🟢 |
| `ground/api.py:5512-5515` (`GET /api/hd/baixar`) | **Já existe** a regra híbrida, inline e sem nome: `dono = (p["usuario_email"] or "") == (u["email"] or "") or u["papel"] in PAPEL_ADMIN or u["papel"] in ("operador","tecnico")` → senão `403 {"erro": "este trecho nao e' seu"}` | 🟢 |
| `ground/api.py:5554-5557` (`GET /api/hd/tocar`) | Mesma expressão de dono, repetida — 2ª cópia, também sem nome | 🟢 |
| `ground/api.py:7810-7811` (`POST /api/hd/pedido/<id>/batimento`) | `if p["usuario_email"] != u["email"] and not self._pode_operar(u)` → 403 — 3ª cópia da regra | 🟢 |
| `ground/api.py:5531-5532` (`GET /api/hd/intervalo`, o link **baixar** da lista) | Autoriza só por `pode_ver_camera(u, cam)` → 403 "esta camera nao e' da sua empresa". **Não** confere o dono do pedido: quem enxerga a câmera baixa o intervalo pela `chave` | 🟢 |
| `ground/api.py:7773-7774` (`POST /api/hd/pedir`) e `ground/api.py:7828-7829` (`POST /api/hd/intervalo`) | Autorizam por `pode_ver_camera` — o pedido em si não é conferido contra o dono | 🟢 |
| `app/app.js:2467-2505` (`desenharListaDoHd`) | Desenha `S.hd.pedidos` sem filtro de usuário; a linha pronta traz `assistir` (botão) e `baixar` (link `download`) | 🟢 |
| `app/app.js:2291` / `2305` / `2307` | `pedirSeFalta(t.camera_id, t.arquivo)` no trecho corrente e `pedirSeFalta(proximo.camera_id, proximo.arquivo)` no vizinho: **o bloco seguinte é pedido ao bordo sem ninguém tê-lo pedido** (é a RF-01 da feature 005: "o próximo bloco é pedido ao bordo no início do atual"). **Decisão Q2: o `pedirSeFalta(proximo…)` de `app/app.js:2307` sai.** | 🟢 |
| `app/app.js:1765-1768` (`preBuscar`) | Baixa o bloco **inteiro** para um blob, mas só quando o bloco já está `enviado` em terra — a pré-busca **não** puxa do bordo; quem puxa é o `pedirSeFalta` do vizinho | 🟢 |
| `app/app.js:2416-2422` (`prazoDeGuarda`) | "Guarda até" = `criado_em` + 7 dias — é **rótulo na tela** | 🟢 |
| `app/index.html:134` | "os trechos ficam no terra 7 dias ou até o download" | 🟢 |
| `app/app.js:2496` | O botão `baixar` da lista é um link para `/api/hd/intervalo?chave=<trecho>` | 🟢 |
| `ground/api.py:1272-1287` (`_apagar_parcial_do_pedido`) | Docstring de 03/12/2026: *"so' mantem na vps o que for gravado; ao final da gravacao … quando ele desligar o sistema ou sair da tela os arquivos serao apagados"* — **decidido Q3: este texto passa a dizer a mesma coisa que o rótulo da tela** (7 dias; download não apaga) | 🟢 |
| `ground/api.py:7779-7794` (`POST /api/hd/cancelar`) | Ao sair da tela, cancela os pedidos **em voo** (`pedido`/`pedindo`) do usuário; o trecho já recebido **não** é apagado | 🟢 |
| `ground/api.py:1239-1242` e `ground/api.py:5447-5452` | `catalogo_do_observador` corta do catálogo toda câmera que não seja radar/FLIR; `app/app.js:953-957` repete a barreira na tela (2ª barreira; a de verdade é o servidor) | 🟢 |
| Medição ao vivo (18/12/2026, VPS `/opt/pipeline/app/db/pipeline.db`) | `hd_pedidos`: 1086 linhas, **todas** `embarcacao_id='bancada'`; 6 pedidas por `cliente@lecsor.test` (16/12 21:18 UTC) e 3 por `observador@demo.test` (18/12 12:20/12:21 UTC) — e as 9 apareciam **juntas** na tela do observador; `auditoria_acesso.acao='trecho_do_hd_pedido'` confirma quem pediu | 🟢 |
| `usuarios` (mesma medição) | `cliente@lecsor.test` = id `cliente-lecsor`, papel `cliente`, `cliente_id='lecsor'`; `observador@demo.test` = id `teste-observador`, papel `observador`, `cliente_id=None` — **contas distintas, papéis distintos**; ambas na **mesma** `embarcacao_id='bancada'` | 🟢 |
| Medição ao vivo (18/12/2026, VPS `ground/gravacoes/hd`) | **1049 arquivos / 10,46 GiB** de trechos acumulados — inclusive os do print e blocos de **30/11 e 02-03/12** (mais de 15 dias); subdiretório `intervalos/` com 12 arquivos (128,6 MB); a guarda "7 dias ou até o download" **não** é aplicada pelo código. **Expurgo manual medido (T016, 18/12/2026):** 1029 arquivos / 10,29 GB apagados (manifesto em `audit/`), diretório **1049 → 20 arquivos**; `hd_pedidos` (1086) e a auditoria (1087 eventos) **intactos**; a guarda **no produto** continua sendo só rótulo até a Fase 4 | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Cliente (dono do vídeo) | rever um trecho do HD do barco da empresa dele | vê os pedidos **da empresa dele**, assiste e baixa — e não aceita que outro papel sem direito veja o que a operação pediu |
| Observador (Petrobras/IBAMA) | conferir o radar de óleo de todas as embarcações, só leitura | abre "Gravado do HD" e vê **só os pedidos dele**, e só radar de óleo/FLIR |
| Operação/Admin | apoiar o cliente e auditar | vê **tudo** e baixa para apoiar — e o download dele **não** pode apagar a cópia do cliente |
| Dono do produto | decidir a regra de custódia | decidiu: 7 dias corridos com expurgo real; download não apaga; auditoria intacta |

## 4. Regras de negócio novas ou alteradas

1. **RN-01 (revisada — regra híbrida nomeada, decidida pelo dono em 18/12/2026):** a visão de um trecho do HD obedece a **`pode_ver_trecho`**, decidida **no servidor**, por papel: **cliente** vê os pedidos **da empresa dele** (`cliente_id`); **operador/admin** veem **tudo**; **observador** vê **somente os pedidos dele** e **somente radar de óleo/FLIR**. 🟢
   - **Correção do dono:** a redação anterior ("visão = `pode_ver_embarcacao`") fazia o observador ver tudo — **a própria regra produzia o vazamento**.
   - **A regra vale em toda rota do trecho** (lista, assistir/tocar, baixar, intervalo), **não só na lista**.
   - **Medido:** a regra **já existe inline, sem nome, em 3 cópias** (`ground/api.py:5512-5515`, `5554-5557`, `7810-7811`); a decisão é **extraí-la para uma função única** e aplicá-la nos **dois pontos que não a usam**: `catalogo_do_hd` (`ground/api.py:1195-1205`) e `GET /api/hd/intervalo` (`ground/api.py:5531`, hoje só `pode_ver_camera`).
   - Origem: dono, 18/12/2026 (texto da Q1, verbatim) + `docs/matriz-de-permissoes-0.8.0.md`
   - Tipo: alterada
2. **RN-02:** "Marcar/selecionar um trecho" e "baixar um trecho" são **ações distintas**: selecionar não é baixar, e baixar não é selecionar; e **assistir não é guardar**. 🟢
   - Origem: dono, 18/12/2026 (verbatim): *"marcar trecho não é baixar trecho, baixar é baixar, selecionar é selecionar"*
   - Tipo: nova
3. **RN-03:** a lista "Gravado do HD" mostra o que foi **deliberadamente trazido do HD do barco para o terra** (estado `enviado`) — **não** o acervo do HD (que vive na fita, `app/app.js:2464-2466`) e **não** o cache transitório do play. 🟢
   - Tipo: alterada
4. **RN-04 (revisada — a guarda que manda, decidida pelo dono em 18/12/2026):** **7 dias corridos com expurgo real do arquivo**; o **download NÃO apaga** — só **registra na auditoria quem baixou**; a **auditoria nunca é apagada**. Das quatro guardas conviventes, **vale esta**; o **rótulo da tela** (`app/index.html:134`, `app/app.js:2416-2422`) e o **docstring de `_apagar_parcial_do_pedido`** (`ground/api.py:1272-1287`) **passam a dizer a mesma coisa**. 🟢
   - As quatro regras hoje conviventes, medidas: (i) rótulo "7 dias ou até o download"; (ii) docstring de 03/12/2026 do `_apagar_parcial_do_pedido` (apaga o parcial ao o cliente sair da tela/desligar); (iii) `POST /api/hd/cancelar` (`ground/api.py:7779-7794`, cancela o em voo ao sair da tela, mantém o que chegou); (iv) `ground/api.py:1155-1161` (o terra só guarda o catálogo). Nenhuma é aplicada por idade no disco medido.
   - Origem no legado: `_reversa_sdd/domain.md#Regras de negócio centrais (confirmadas no código)`
   - Tipo: alterada
5. **RN-05 (nova — três estados):** **assistir** usa **cache transitório** com **expiração curta** e **sem pré-busca do vizinho** — o `pedirSeFalta(proximo…)` de `app/app.js:2307` **sai**; **guardar/marcar** é a ação deliberada que puxa para a guarda de 7 dias; **baixar** **puxa se faltar** e registra quem baixou. 🟢
   - Medido: `pedirSeFalta(proximo…)` (`app/app.js:2307`) puxa o bloco seguinte sem ninguém ter pedido — foi assim que nasceram 2 dos 9 pedidos no mesmo segundo; bloco de 1 min ≈ 11,1 MB do bordo (066/T003).
   - Origem: dono, 18/12/2026 (texto da Q2, verbatim)
   - Tipo: nova
6. **RN-06 (nova — teto de disco e alerta):** o diretório de trechos em terra tem **teto** e **alerta** (P0): antes de qualquer expurgo, um **dry-run de reconciliação** cruza `arquivo × pedido × idade × dono`, separa **órfãos** (arquivo sem pedido; pedido sem arquivo; parciais em `intervalos/` — apagados direto, D4) e a **lista dos 11 GB** vai à aprovação do dono. 🟢
   - Origem: dono, 18/12/2026 (ajuste do pacote 069); medição ao vivo de 18/12/2026
   - Tipo: nova

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | A lista "Gravado do HD" aplica `pode_ver_trecho` (RN-01): **cliente** vê os pedidos da **empresa dele**; **operador/admin** veem **tudo**; **observador** só os **próprios** (e só radar de óleo/FLIR) | Must | Cliente de uma empresa **não** vê o pedido de outra empresa; observador **não** vê o pedido do cliente; operador/admin veem os dois | 🟢 |
| RF-02 | Três estados na tela e no servidor: **assistir** (cache transitório curto, **sem pré-busca do vizinho**, não entra na lista), **guardar/marcar** (deliberado, puxa para o terra, entra na guarda de 7 dias), **baixar** (**puxa se faltar**, entrega e registra quem baixou) | Must | Cada ação tem nome, rota e efeito próprios; assistir não cria item na lista; baixar não apaga | 🟢 |
| RF-03 | `pode_ver_trecho` **em toda rota do trecho** — lista, assistir/tocar, baixar, intervalo, `POST /api/hd/pedir`, `POST …/batimento` — com **função única** extraída das 3 cópias inline (`ground/api.py:5512-5515`, `5554-5557`, `7810-7811`) e aplicada nos dois pontos que não a usam: `catalogo_do_hd` (`1195-1205`) e `GET /api/hd/intervalo` (`5531`) | Must | **Teste negativo de acesso direto** ao trecho de outro usuário devolve **403 medido por HTTP** em cada rota (não só pela lista) | 🟢 |
| RF-04 | O papel `observador` continua restrito a radar de óleo e FLIR, sem operar | Must | `catalogo_do_observador` corta as demais câmeras; rota de escrita do observador devolve 403 | 🟢 |
| RF-05 | O pedido registra **quem pediu** e o **download registra quem baixou** (`auditoria_acesso`); a auditoria **nunca** é apagada | Should | Dois eventos distintos e auditáveis: `trecho_do_hd_pedido` e o de download | 🟢 |
| RF-06 | O trecho deliberado sai do terra em **7 dias corridos** (RN-04); o download **não** encerra a guarda; **rótulo da tela e docstring de `_apagar_parcial_do_pedido` passam a dizer a mesma coisa** | Must | Depois do prazo o trecho não é mais servido; auditoria do pedido e do download permanecem; os três textos batem | 🟢 |
| RF-07 | **A pré-busca do vizinho sai** (`pedirSeFalta(proximo…)` em `app/app.js:2307`): assistir usa cache transitório curto e não puxa bloco não pedido | Must | Um play sem marcar não puxa o bloco seguinte do bordo nem cria item na lista | 🟢 |
| RF-08 | **Teto e alerta de disco** em terra + **expurgo reconciliado**: dry-run (`arquivo × pedido × idade × dono`), **órfãos apagados direto** (D4: é tudo teste, nada em produção), lista aprovada pelo dono, expurgo medido depois | Must (P0) | Relatório de dry-run com os 11 GB classificados; só depois, expurgo com número antes/depois | 🟢 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Segurança | Nenhuma tela decide visão; a barreira vale em **toda** rota, inclusive no acesso direto pelo `id`/`chave` | `docs/matriz-de-permissoes-0.8.0.md`; medido que `GET /api/hd/intervalo` (`ground/api.py:5531`) hoje só checa câmera | 🟢 |
| Privacidade | O que um usuário pediu não vaza para outro papel sem direito (o achado de 18/12/2026) | medição ao vivo: 9 trechos de dois donos na mesma tela | 🟢 |
| Isolamento entre empresas | A prova do defeito usou contas de teste na **mesma** embarcação (`bancada`); o aceite exige **dois clientes de empresas distintas** | `hd_pedidos`: 1086 linhas, todas `bancada`; `cliente@lecsor.test` (`cliente_id='lecsor'`) × `observador@demo.test` (`cliente_id=None`) | 🟢 |
| Auditoria | Pedido, envio e **download** ficam registrados e nunca são apagados | `auditoria_acesso`; `_reversa_sdd/domain.md#Regras…` | 🟢 |
| Custódia de disco | O vídeo em terra é o que custa espaço: só o deliberado fica 7 dias, o cache é curto | `ground/api.py:1155-1161`; 1050 arquivos / 11 GB medidos | 🟢 |
| Operação | Teto e alerta de disco são **P0** (risco imediato), não item de arrumação | medição de 18/12/2026 | 🟢 |

## 7. Critérios de Aceitação

```gherkin
Cenário: o pedido de um usuário não aparece para outro
  Dado um cliente e um observador com direito à mesma embarcação
  Quando o cliente pede um trecho do HD
  Então o trecho aparece na lista do cliente e NÃO aparece na lista do observador

Cenário: o acesso direto ao trecho de outro é barrado (não só a lista)
  Dado um observador que conhece o id/chave de um trecho pedido pelo cliente
  Quando ele acessa /api/hd/baixar?id= ou /api/hd/intervalo?chave= ou /api/hd/tocar?id=
  Então o servidor devolve 403 (medido por HTTP)

Cenário: cliente vê a empresa dele, e não a do vizinho
  Dado dois clientes de empresas distintas, cada um com sua embarcação
  Quando o cliente A pede um trecho da embarcação dele
  Então o cliente B não vê o pedido nem consegue acessá-lo por rota direta

Cenário: o operador vê tudo, e baixar não apaga
  Dado um operador/admin sobre a mesma embarcação
  Quando ele baixa o intervalo de um trecho pedido pelo cliente
  Então ele recebe o arquivo, o download fica auditado e a cópia do cliente continua lá

Cenário: assistir não é guardar e não puxa o vizinho
  Dado um trecho do HD que ninguém marcou
  Quando o usuário apenas assiste (play)
  Então nada entra na lista "Gravado do HD", o bloco seguinte NÃO é pedido ao bordo e o que existe vive só no cache curto

Cenário: baixar puxa se faltar e registra
  Dado um trecho que ainda não está em terra
  Quando o usuário clica em baixar
  Então o trecho é puxado, o arquivo é entregue, o evento de download é registrado e a guarda de 7 dias segue correndo

Cenário: o expurgo só acontece depois da reconciliação aprovada
  Dado o diretório com 1050 arquivos / 11 GB
  Quando roda o dry-run
  Então sai o cruzamento arquivo × pedido × idade × dono, com órfãos separados, e nada é apagado antes da aprovação do dono
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-03 (barreira em toda rota, função única) | Must | o vazamento é de autorização, não de tela: a lista e o `intervalo` GET ignoram o dono |
| RF-01 (quem vê na lista, por papel) | Must | achado em dado real, com papéis distintos |
| RF-08 / RNF de disco (teto, alerta, expurgo) | Must (P0) | 11 GB acumulados; disco é o risco imediato |
| RF-02 / RF-07 (três estados; pré-busca do vizinho sai) | Must | é o pedido literal do dono e a origem do desperdício de banda |
| RF-04 (observador só radar/FLIR) | Must | mantém a regra que já vale |
| RF-06 (7 dias, textos alinhados) | Must | custo de disco e coerência do rótulo |
| RF-05 (registrar quem pediu e quem baixou) | Should | auditoria já existe; falta o evento de download |

## 9. Esclarecimentos

> Q1, Q2 e Q3 **respondidas pelo dono em 18/12/2026**, com o texto integral em `clarify.md`; **D4** (órfãos do expurgo) fechada em 18/12/2026.

## 10. Lacunas

- 🟢 **D1 (fechada em 18/12/2026):** regra híbrida nomeada, no servidor — cliente vê a empresa dele; operador/admin tudo; observador só os próprios e só radar/FLIR; valendo em **toda rota**.
- 🟢 **D2 (fechada em 18/12/2026):** três estados — assistir (cache transitório curto, **sem pré-busca do vizinho**), guardar/marcar (deliberado, 7 dias), baixar (puxa se faltar e registra).
- 🟢 **D3 (fechada em 18/12/2026):** 7 dias corridos com expurgo real do arquivo; download **não** apaga, só registra; auditoria nunca é apagada; rótulo da tela e docstring alinhados. Falta o **dry-run** (RN-06) e a aprovação do dono sobre a lista dos 11 GB.
- 🟢 **D4 (fechada em 18/12/2026):** os **órfãos** do dry-run (arquivo sem pedido, pedido sem arquivo, parciais em `intervalos/`, os blocos de 30/11 e 02-03/12) **são apagados direto** — decisão do dono (18/12/2026, verbatim): *"pode apagar, é tudo teste, nada em produção ainda"*.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-18 | Versão inicial gerada por `/reversa-requirements` (aberta a partir do achado do dono na tela do observador) | reversa |
| 2026-12-18 | **Revisão 2** (correção apontada pelo dono): RN-01 reescrita com nome próprio (a versão anterior produzia o vazamento); RF-03 com barreira em toda rota e teste negativo; Q2 vira três estados com cache transitório; Q3 fixa 7 dias com expurgo real e download sem apagar; RN-06/RF-08 (teto, alerta, dry-run); aceite com dois clientes de empresas distintas | reversa |
| 2026-12-18 | **Revisão 3:** registradas as respostas **verbatim** do dono às Q1–Q3: RN-01 passa a ser por papel (cliente → empresa dele; operador/admin → tudo; observador → só os próprios e só radar/FLIR); RF-07 vira Must (**a pré-busca do vizinho sai**, `app/app.js:2307`); baixar **puxa se faltar**; RF-06/RNF alinham rótulo da tela e docstring de `_apagar_parcial_do_pedido` | reversa |
| 2026-12-18 | **Revisão 4:** **D4 fechada** — os órfãos do expurgo podem ser apagados direto (decisão do dono: *"é tudo teste, nada em produção ainda"*), com a lista aprovada antes | reversa |
