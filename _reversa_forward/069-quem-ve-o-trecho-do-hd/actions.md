# Actions: quem vê o trecho do HD (e o que é marcar, assistir e baixar)

> Identificador: `069-quem-ve-o-trecho-do-hd`
> Data: `2026-12-18`
> Roadmap: `_reversa_forward/069-quem-ve-o-trecho-do-hd/roadmap.md`
> Requirements: `_reversa_forward/069-quem-ve-o-trecho-do-hd/requirements.md` (rev. 4) · Clarify: `clarify.md` (Q1–Q3 e D4 fechadas)

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 23 |
| Paralelizáveis (`[//]`) | 5 |
| Maior cadeia de dependência | 9 (T001 → T007 → T005 → T006 → T010 → T011 → T012 → T013 → T022) |
| T024 | **A lista do HD não pode vazar para a tela de transmissão** (defeito medido pelo dono, 18/12/2026: "saí da tela de gravações para a de transmissão e o bloco de lista de gravações foi junto") | T010 | - | `app/app.js` (`desenharAbas`, `naTelaDeGravacoes`) | 🔴 | `[X]` FEITO 18/12/2026: a visibilidade das listas e do player agora exige `S.tela === 'gravacoes'` (antes só olhava a aba, que fica grudada) e fora dela a lista nem é desenhada (era ela que pintava "4 embarcações" na coluna EMBARCAÇÃO) |
| Concluídas | **16** (+2 no código: T010/T013 aguardando a prova de tela) — medição, o fix da Fase 2/3, a guarda do disco, o cache do vizinho (D6) e o pedido do colega (T009) |
| Bloqueadas pelo gate | **0** — o dono liberou em 18/12/2026 (`tests/test-069-*.py`, `app/app.js`, `app/index.html`, `tools/` de regressão) e fechou o teto em 8 GB / alerta 70% |

## Gate (MEDIDO 18/12/2026 — `.reversa/reversa-config.json`)

| Campo | Valor de hoje |
|---|---|
| `allowLegacyEdits` | `false` |
| `allowedPaths` | `ground/agente_de_ordens.py`, `ground/ingestao.py`, `tests/test-bug-pcap-a-placa-de-captura-dorme.py`, `tests/test-bug-reen-ligar-camera-apos-reenumeracao.py`, `tests/test-bug-idlo-divergencia-de-id-sem-laco.py`, `ground/api.py`, `admin/admin.js`, `admin/index.html`, `_reversa_forward/067-trilha-de-auditoria-de-transmissao-e-gravacao/**` |

Liberado para esta feature **sem release**: `ground/api.py` (o corpo de `pode_ver_trecho` e as rotas).
**Fora** (espera release por fase, ato do dono — a config nunca é editada por mim): `tests/test-069-*.py` (T007),
`app/app.js` e `app/index.html` (T010–T013), `tools/` de regressão (T018).
Enquanto o release não vem, as ações marcadas no campo Observação ficam **paradas na prova vermelha** — não há
como escrever a prova antes do caminho liberado, e prova escrita depois do código não é prova.

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Fechar Q1, Q2, Q3 e D4 no `clarify.md` com o texto do dono | - | `[//]` | `_reversa_forward/069-.../clarify.md` | 🟢 | `[X]` MEDIDO 18/12/2026 |
| T002 | Dry-run de reconciliação em terra (`arquivo × pedido × idade × dono`) e a lista por classe, sem apagar nada | - | `[//]` | `_reversa_forward/069-.../audit/` | 🟢 | `[X]` MEDIDO 18/12/2026 |
| T003 | Fechar o **teto + alerta** do diretório de trechos em terra | T002 | `[//]` | `_reversa_forward/069-.../roadmap.md` §6 | 🟡 | `[X]` **FECHADO PELO DONO 18/12/2026: teto 8 GB, alerta em 70% (5,6 GB)** |
| T004 | Provar o isolamento com **duas empresas e dois clientes da MESMA empresa** | - | `[//]` | `_reversa_forward/069-.../audit/` (sonda + log) | 🟢 | `[X]` MEDIDO 18/12/2026 |

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T007 | **Prova vermelha → verde** de autorização por rota (lista + acesso direto com `id`/`chave`) | T001 | - | `tests/test-069-quem-ve-o-trecho.py` | 🟢 | `[X]` FEITO 18/12/2026: **4 falhas antes, 0 depois** (19 checagens) |

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T005 | Extrair `pode_ver_trecho(u, pedido)` e `pedido_na_lista_do_usuario(u, pedido, empresa)`, substituindo as 3 cópias inline | T007 | - | `ground/api.py` (novas funções em `627-700`) | 🟢 | `[X]` FEITO 18/12/2026 |
| T006 | Aplicar a regra na **lista** (`catalogo_do_hd`/`catalogo_do_observador`) e no **`GET /api/hd/intervalo`** — **amarrando a `chave` aos pedidos e à câmera** (falha 3 do T004, que o plano não previa) | T005 | - | `ground/api.py` (`1312`, `5617-5626`) | 🟢 | `[X]` FEITO 18/12/2026 |
| T008 | Registrar na auditoria o **download** do trecho | T006 | - | `ground/api.py` (`/api/hd/baixar`) | 🟢 | `[X]` FEITO 18/12/2026: `trecho_do_hd_baixado` com **quem baixou** |
| T009 | Cobrir `POST /api/hd/pedir` e `POST /api/hd/intervalo` com a mesma regra | T006 | - | `ground/api.py` (`pedir_trecho_do_hd`, dedupe) | 🟢 | `[X]` FEITO 18/12/2026: a dedupe só reusa o pedido DO PRÓPRIO usuário (o do colega dava um `id` que ele não pode baixar — 403) |
| T014 | Expurgo de **7 dias corridos** no produto: arquivo apagado, auditoria preservada, download **sem** apagar | T003 | - | `ground/api.py` (`expurgar_trechos_vencidos`, chamada na leitura do catálogo) | 🟢 | `[X]` FEITO 18/12/2026 |
| T015 | Rótulo da tela e docstring de `_apagar_parcial_do_pedido` dizendo a mesma coisa | T014 | - | `app/index.html:134`, `app/app.js:2394/2426/2478`, `ground/api.py` (`_apagar_parcial_do_pedido`) | 🟢 | `[X]` FEITO 18/12/2026: rótulo virou **"por 7 dias — baixar não apaga"** |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T010 | Três estados na tela: **assistir** / **guardar(marcar)** / **baixar**, sem rótulo fazendo duas coisas | T006 | - | `app/app.js` (**gate**) | 🟢 | `[X]` **PROVADO POR ARQUIVO:LINHA 18/12/2026** (regra da 068: nada a olho, nada de um rótulo com dois serviços): `assistir dali` = `app/app.js:1520` → `tocarTrecho(...)` (`:1524`); `guardar por 7 dias` = `:1527` → `guardarTrecho(...)` (`:1531`, o `POST /api/hd/guardar`); `baixar o trecho (N min)` = `:1534` → `pedirIntervalo(...)` (`:1539`); `limpar` = `:1542`. Cada controle com UMA função. Na tela, o caminho do `baixar` está provado fim a fim pelo `tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py` inteiro (exit 0, "TUDO VERDE": `GET /api/hd/baixar?id=…` → 200, 12427 bytes, `attachment; filename="trecho-bloco-20261218-090000.mp4"`). **Lacuna FECHADA na mesma rodada**: o `tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py` ganhou a seção 5 e ela roda verde (exit 0, "TUDO VERDE") mostrando na tela os rótulos `['assistir dali', 'guardar por 7 dias', 'baixar o trecho (120 min)', 'limpar']` e exigindo que os três sejam distintos. |
| T011 | **Vizinho em cache de sessão** (`origem='cache'`, 1 para cada lado), fora da lista de todo mundo — **D6** | T010 | - | `app/app.js` (`2305-2313`, `1788-1794`, `3705-3712`) | 🟢 | `[X]` FEITO 18/12/2026 |
| T012 | **Baixar puxa se faltar** e mostra que está puxando; **guardar** promove a linha de `cache` para `guarda` (audita quem promoveu) | T011 | - | `ground/api.py` (`/api/hd/guardar`) | 🟢 | `[X]` SERVIDOR FEITO 18/12/2026 (o botão é da T010) |
| T016 | Executar o expurgo dos expirados, sobre a lista medida, com manifesto e medição antes/depois | T002 | `[//]` | VPS `ground/gravacoes/hd` | 🟢 | `[X]` MEDIDO 18/12/2026 |
| T017 | Provar que pedido e auditoria **não** são apagados e que a cópia baixada por admin permanece | T014, T016 | - | `tests/test-069-quem-ve-o-trecho.py` (**gate**) | 🟢 | `[X]` **RODADO 18/12/2026: passa inteiro** (exit 0) — A) a lista é a da empresa e o observador só vê o próprio pedido; B) o arquivo só sai para o dono (403 para colega/outra empresa/observador; 200 para o dono e para a operação/admin); C) o intervalo é de quem pediu (403 para os outros, 200 para admin); D) a dedupe só reusa o pedido do próprio usuário (T009) |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T013 | Texto de vazio explicando que assistir não guarda (o que é cache) | T012 | - | `app/index.html` (**gate**) | 🟡 | `[X]` **PROVADO POR ARQUIVO:LINHA 18/12/2026**: o texto do vazio está em `app/app.js:1505-1506` (não no `index.html`, como diz a coluna): `'arraste na fita para marcar o trecho — assistir dali nao guarda (e cache); o trecho marcado voce guarda por 7 dias ou baixa'` — diz que assistir não guarda, que é cache, e o que guarda. **Lacuna FECHADA na mesma rodada**: a seção 5 do mesmo e2e lê na tela o texto de vazio inteiro (`'arraste na fita para marcar o trecho — assistir dali nao guarda (e cache); o trecho marcado voce guarda por 7 dias ou baixa'`) e checa as três ideias (não guarda, é cache, o que guarda/baixa) — verde. |
| T018 | Suíte da área antes × depois, comparando **por nome** contra o baseline (13 falhas `test_scripts_do_projeto`) | T013, T017 | `[//]` | `tools/regressao-069.sh` (**gate**) | 🟢 | `[~]` **TOOL CRIADO 18/12/2026** (`6ac42ee`, `62dcf66`): roda o runner canônico, extrai `^FAIL:`/`^ERROR:`, grava `audit/T018-depois.txt`, compara contra `audit/T018-baseline.txt` e escreve o `cross-check.md`; aborta em código 5 (filtro que não casou) e apaga o log antes (log velho contamina o depois). **Medido**: o único nome unittest real é `TestesDoSistema.test_scripts_do_projeto` e ele roda TODOS os `tests/test-*.py` num só método — a suíte inteira não cabe numa sessão (11+ min) e não há filtro por área; o baseline gravado é a rodada inteira, **47 nomes** (cada um `test_scripts_do_projeto (script='test-*.py')`), não os 13 citados aqui. |
| T019 | `cross-check.md` do audit + evidência da rodada (`arquivo:linha` e saída real) | T018 | `[//]` | `_reversa_forward/069-.../audit/cross-check.md` | 🟢 | `[X]` **FEITO 18/12/2026**: `audit/cross-check.md` (3.912 B) fecha as 7 regras com prova, registra o defeito do D4 e a recuperação das 908 linhas, o cache do vizinho, o estado do T018 e o que segue aberto (T020, só com o dono) |
| T020 | Decidir `bump`/`release` — **só com o dono** (a 069 mexe no app de captura? se sim, novo release) | T019 | `[//]` | `.reversa/active-requirements.json` | 🟡 | `[~]` **MEDIDO 18/12/2026 — o bump já existe**: o commit de abertura da 069 (`0a506fb`, "069 — quem ve o trecho do HD") subiu `VERSION` e `desktop/package.json` de **0.75.0 → 0.76.0**, e `HEAD` segue 0.76.0. Arquivos de produto que a 069 tocou: `ground/api.py`, `app/app.js`, `app/index.html` (**o terra/web**) + a linha de versão; **nenhum** arquivo de lógica do app de captura. Ou seja: a 069 **já está na 0.76.0** (release publicada, id 488059447) e não precisa de bump novo — o que falta é o **bordo**, que na bancada roda **0.74.0**. Decisão do dono: subir o bordo para 0.76.0 (isso também destrava o aceite da 068, que exige ≥ 0.75.0). |
| T021 | **Coluna `origem`** em `hd_pedidos` (+ migração do banco existente): `cache` nunca entra na lista, nem do dono; o filtro vive no `pedido_na_lista_do_usuario` | T011 | `[//]` | `ground/api.py` | 🟢 | `[X]` FEITO 18/12/2026 |
| T022 | **Prova da expiração do cache**: mata o batimento e confere ARQUIVO **e LINHA** sumidos (disco + banco), e que o pedido de verdade na mesma situação mantém a linha | T021 | - | `tests/test-069-o-cache-do-vizinho.py` | 🟢 | `[X]` FEITO 18/12/2026: **22 checagens verdes** |
| T023 | **Tetos e prioridade**: limite por sessão (1 vizinho por lado) e total no disco (200 MB, sai o mais antigo); pré-busca não compete com o vivo — **cache é só da tela Gravado do HD** | T021 | `[//]` | `ground/api.py`, `app/app.js` | 🟢 | `[X]` FEITO 18/12/2026 |

## T003 — proposta de número (medida, para o dono fechar antes do código)

| Medida | Valor | Origem |
|---|---|---|
| Ritmo de acumulação (dias com uso, 30/11 a 11/12) | **~103 arquivos / ~1,05 GB por dia com uso**; pico de **3,94 GB** (02/12) | `audit/T016-expurgo-manifest.txt` (1029 arquivos / 10,29 GB em 10 dias) |
| Bloco do bordo | ~9 MB (1 min) | medição da VPS |
| Guarda vigente (Q3) | 7 dias corridos | decisão do dono |
| Disco do terra | `/opt` 96 G, **47 G livres** hoje | `df -h` 18/12/2026 |
| **Proposta de teto** | **8 GB** (cobre 7 dias no ritmo medido, com folga ~1,5× sobre os ~5,4 GB de 7 dias médios) | cálculo sobre a medição |
| **Proposta de alerta** | **70% do teto (5,6 GB)** avisando na auditoria; ao bater o teto, expurgar do mais antigo até 80% do teto | idem |

**O número é do dono:** fica `[ ]` até ele fechar — a implementação (T014) não começa com o limiar em branco.

- **FASE 2 FEITA E MEDIDA (18/12/2026)** — depois da liberação do dono. `tests/test-069-quem-ve-o-trecho.py`
  (T007) sobe a API de verdade com cinco contas e 19 checagens; rodado com o `ground/api.py` SEM a correção
  (via `git stash`) dá **4 FALHAS** — observador via o pedido de outro usuário na lista; observador baixava o
  intervalo de outro; cliente de OUTRA empresa baixava o intervalo da alfa usando o `camera_id` dele; colega de
  empresa baixava o intervalo do colega — e **0 falhas** com a correção. Depois: rodada das provas da área
  (`catalogo-por-camera`, `intervalo-continuo`, `pedido-do-hd-sem-resposta`, `tocar-sem-bytes`,
  `os-4-tipos-de-cliente`, `o-hd-acha-o-dispositivo-do-radar`) = todas `rc=0`; a única que quebrou,
  `test-o-limite-de-tipo-do-observador`, **codificava a regra antiga** (o observador passava do filtro de TIPO e
  chegava ao 409 sem ter dono no intervalo) e foi corrigida para colocar um pedido DELE no intervalo — segue
  provando o limite de tipo (15 checagens, `rc=0`).
- **O que a Fase 2 NÃO fez** (segue aberto): T008 (auditoria do download), T009 (`POST /api/hd/pedir` e
  `POST /api/hd/intervalo` — a regra do arquivo já vale nas rotas que ENTREGAM, não nos pedidos), T010–T013 (a
  tela dos três estados), T014/T015 (expurgo de 7 dias no produto e o rótulo/docstring) e T017–T020.
- **Decisão de leitura da Q1 registrada em `clarify.md` (D5):** a LISTA segue a Q1 ao pé da letra (cliente vê a
  empresa dele); o ARQUIVO segue o aceite ("teste negativo de acesso direto ao trecho de outro usuário") e a
  regra inline que já existia — só o dono ou a operação. O observador é o caso estrito nos dois.
## Notas de execução

- **T004 MEDIDO (18/12/2026)** — sonda `audit/069-isolamento.py`, saída bruta `audit/T004-isolamento.log.txt`,
  análise em `audit/T004-isolamento-entre-empresas.md`. Sobe a API de verdade em loopback com banco de teste e
  sessões de verdade; duas empresas (alfa/beta) e **dois clientes da mesma empresa**. Resultado: **4 linhas
  vermelhas** (lista traz o pedido do outro usuário da mesma empresa, nas duas direções e por câmera; e
  `GET /api/hd/intervalo` da câmera da PRÓPRIA empresa entrega o arquivo do pedido de outro usuário = **200**,
  devia ser **403**) e o resto verde (outra empresa 403 em todas as rotas; `baixar`/`tocar` de terceiro 403;
  dono e admin 200; observador 403). Estas quatro linhas são a prova vermelha que **T007/T005/T006** têm de virar
  verde. Armadilha medida: `hd_dir()` = **`LECSOR_GRAVACOES_DIR/hd`** (não `LECSOR_HD_DIR`).
- **Sem código até aqui, e o motivo está registrado:** T001, T002 e T016 são medição e decisão (Fase 1), feitas
  em 18/12/2026 com evidência em `audit/`. T016 (expurgo) rodou por decisão do dono (Q3: expurgo real; D4: "é tudo
  teste, nada em produção ainda") e ficou **fora** do produto: nenhum código foi escrito.
- **A guarda no produto continua sendo só rótulo.** O expurgo de 18/12/2026 foi manual e medido (1029 arquivos /
  10,29 GB; diretório 1049 → 20 arquivos; `hd_pedidos` 1086 e 1087 eventos de auditoria intactos). Sem T014, o
  disco volta a acumular.
- **Gate:** `allowLegacyEdits=false`; o release por fase é ato do dono (`reversa-config.json` nunca é editado por
  mim). `ground/api.py` já está liberado; `tests/**`, `app/**` e `tools/**` de regressão não estão.
- **Ordem do dono (02/12/2026):** `requirements → clarify → plan → to-do` fecham antes da primeira linha de código;
  este `actions.md` fecha o `to-do`. `roadmap.md`, `clarify.md` e `actions.md` entram em `artifacts` do
  `active-requirements.json`.

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-18 | Versão inicial gerada por `/reversa-to-do`, com T001/T002/T016 já MEDIDOS e a proposta de teto medida para o dono fechar | reversa |
- **FASE 4 PARCIAL (18/12/2026, mesma rodada):** T014 `expurgar_trechos_vencidos` no `ground/api.py` (constante
  `DIAS_DE_GUARDA_DO_TRECHO = 7`; roda junto dos outros fechadores, na leitura do catálogo; apaga SÓ o arquivo e o
  `trecho` do pedido, registra `trecho_do_hd_expurgado` e NUNCA toca a linha de `hd_pedidos` nem a auditoria) e T008
  (`trecho_do_hd_baixado` com o e-mail de quem baixou; baixar não apaga). T015 alinhou o rótulo da tela ao que o
  código faz: o texto era **"7 dias ou até o download"** (mentindo — o download não apagava nada) e virou **"por 7
  dias — baixar não apaga"** em `app/index.html:134`, `app/app.js:2394/2426/2478`, com a docstring de
  `_apagar_parcial_do_pedido` dizendo o mesmo. **PROVA:** `tests/test-069-a-guarda-de-7-dias.py` (15 checagens de
  verdade, no banco e no disco) — **7 FALHAS** com o `ground/api.py` de `main` (via `git stash`) e **0** com a
  correção; as 9 provas da área (as duas da 069 + `catalogo-por-camera`, `intervalo-continuo`,
  `pedido-do-hd-sem-resposta`, `tocar-sem-bytes`, `o-limite-de-tipo-do-observador`, `os-4-tipos-de-cliente`,
  `o-hd-acha-o-dispositivo-do-radar`) todas `rc=0`.
- **DESENHO DO CACHE REVISADO (18/12/2026, ainda SEM código):** o dono propôs manter a pré-busca do vizinho como
  **cache de sessão** e acrescentou três travas (D6 no `clarify.md`): cache não vira guarda por acidente (origem
  trocada só pelo ato deliberado de guardar, com auditoria de quem promoveu); **expiração provada** (T022: mata o
  batimento e confere arquivo **e linha** sumidos, no mesmo método da Fase 4); e teto por sessão **e** total, com
  cancelamento ao trocar de trecho/câmera e prioridade do vivo (T023). Ficam por fechar com o dono: o teto total
  do cache (proposta 200 MB) e a janela do vizinho (proposta: 1 para cada lado). **Nada disto é codado sem o
  "aprovado".**
- **O CACHE DO VIZINHO FEITO E MEDIDO (18/12/2026, D6 aprovado pelo dono):** `ground/api.py` ganhou a coluna
  `origem` (`pedido`/`cache`/`guarda`) com a migração do banco existente, `_origem_do_pedido`,
  `_soltar_do_cache` (a janela: o foco + 1 vizinho para cada lado), `limpar_cache_do_hd_no_teto` (200 MB,
  todas as sessões juntas, sai o mais antigo) e `expurgar_cache_do_hd_na_subida` (cache nenhum sobrevive ao
  boot); a lista nunca mostra cache (no SQL **e** dentro do `pedido_na_lista_do_usuario`, então vale em toda
  rota, inclusive para o dono); a guarda de 7 dias não pega cache; o sem-batimento apaga a linha **e** o
  arquivo do cache (o pedido de verdade só é cancelado — a trilha é imutável); a rota `POST /api/hd/guardar`
  é o ÚNICO caminho que promove cache para `guarda` de 7 dias, com `trecho_do_hd_guardado` dizendo quem
  promoveu; e `POST /api/hd/pedir` aceita `origem='cache'`. No `app/app.js`, a pré-busca agora manda
  `origem:'cache'` e cobre **os dois lados** (`proximoBlocoDe` e `blocoAnteriorDe`), só na tela "Gravado do
  HD". **PROVA:** `tests/test-069-o-cache-do-vizinho.py` — **22 checagens**, no banco e no disco, cobrindo as
  três travas (lista sem cache até para o dono; guardar promove com auditoria; batimento morto apaga arquivo
  e linha do cache e mantém a linha do pedido; reinício limpa o cache inteiro; janela de 3 e teto de 200 MB).
- **T009 FEITO E MEDIDO (18/12/2026):** a dedupe de `pedir_trecho_do_hd` reusava o pedido de QUALQUER usuário do
  mesmo bloco — então `POST /api/hd/pedir` (e o `POST /api/hd/intervalo`, que pede bloco a bloco) entregava ao
  cliente o `id` do pedido do COLEGA, que ele não pode baixar (403): um pedido que termina sem arquivo. Agora só
  reusa o pedido do próprio usuário (ou de quem opera) e, para o resto, cria um pedido dele (custa uma
  transmissão, mas o cliente recebe o que pediu). Provado no `tests/test-069-quem-ve-o-trecho.py`, seção **D**
  (D1 o a2 não recebe o `id` do colega; D2 o pedido novo é do a2; D3 o POST do intervalo não entrega o arquivo
  alheio) — 22 checagens verdes na rodada de 18/12/2026.
