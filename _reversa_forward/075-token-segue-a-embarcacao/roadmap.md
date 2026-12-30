# 075 — roadmap (fases e prioridade; P0 dentro de cada fase)

**Regra de início:** `requirements` → `clarify` → `plan` → `to-do` fecham **antes** da primeira linha de código;
`aprovado` do dono por frente. Escopo aprovado **não se fatia**. Uma frente de cada vez; a bancada segue gravando
na 0.95.0 e **nada aqui pode quebrar a operação dela**. Commit sozinho, push sozinho, release só validada.

**Caminhos do produto que as fases precisam liberados no `allowedPaths` (ato do dono — o config não é meu):**
`ground/ferramentas.py` (F1) · `ground/api.py` (F1, F4, F6) · `ground/agente_de_ordens.py` (F2) ·
`desktop/construir-instaladores.sh` (F3) · `bordo/index.html` (F4) · `tests/test-089-*.py` (F5) ·
`admin/admin.js`, `admin/index.html` (F6) · **`ground/front_do_terra.py`** (F4, achado medido nesta rodada) ·
**`tools/portao-do-ambiente.py`** (F3, o portão do build). **Hoje liberados:** só `ground/api.py`,
`ground/agente_de_ordens.py` e `admin/*` — os demais **não estão** (medido: `.reversa/reversa-config.json`,
`allowLegacyEdits: false`).

> **Achado medido em 29/12 (entrou na F4 como P0):** o front do terra montava a query com o nome da
> embarcação **sem codificar** e o nome do Servidor 2 tem **espaço** (`Bancada testes 2`) — o card ficava
> **BORDO NUNCA VISTO com a entrega JÁ ACEITA (200)**. Arquivo: `ground/front_do_terra.py` (`:98,108,175,279`).

---

## Fase 1 — o token do arquivo (e do env herdado) só vale para a embarcação dele (P0)

*Onde:* `ground/ferramentas.py` (`carregar_ambiente`, `:129-155`) · `ground/api.py` (provisão do boot, `:788-812`).

- **P0** — ao ler o `ambiente.json`, o `LECSOR_TOKEN_INGESTAO` **não é adotado** quando a embarcação do arquivo
  (`LECSOR_EMBARCACAO`) ≠ a embarcação da **licença desta máquina** (`licenca.embarcacao()`, `licenca.py:410-419`):
  trata-se como **ausente** (não preenche o env) e registra-se o motivo.
- **P0** — o **env herdado do pacote não vale mais**: processo já de pé com token de outra embarcação é
  descartado na mesma régua (não é só o arquivo).
- **P0** — com o token ausente/descartado, o boot **retoma o token pela chave** (`api.py:788-812` passa a cobrir
  "ausente **ou** descasado") e grava `LECSOR_EMBARCACAO` da licença junto.
- **P0 — o lado TERRA entra na mesma régua** (achado §2.2 do `requirements.md`): a máquina que **recebe** a entrega
  também descarta token de embarcação alheia e retoma o **da própria licença** pela chave. Sem isto o terra segue
  aceitando o token do pacote e recusando o do bordo — o conserto do bordo sozinho **não fecha a D15**.
- **P1** — o descarte é **auditado** (`auditar(...)`, sem valor de token) e o motivo entra no estado da tela
  (consumido pela Fase 4).
- **Sinal na tela (o que foi descartado e por quê):** *"o token em uso é da embarcação `bancada` e a licença é da
  `Bancada testes 2` — retomando o token pela chave"*.

## Fase 2 — 401 na entrega retoma o TOKEN e tenta de novo, uma vez (P0)

*Onde:* `ground/agente_de_ordens.py` (`enviar_saude`, `:1147-1207`).

- **P0** — o **401** deixa de curar só o endereço (`curar_o_endereco_do_terra`): dispara **retomar o token pela
  chave** (diretório, ou local quando esta máquina É o diretório) e **uma** nova tentativa da **MESMA** entrega.
- **P0** — a retomada **não** troca a embarcação da licença nem adota o terra de outro: só o token **daquela**
  licença.
- **P0** — sem retomada possível, o log **nomeia** o endereço **e** o motivo (como já faz com o endereço), sem
  valor de token.
- **P1** — a tentativa extra é **única** (sem laço): 401 → retoma → tenta de novo → entrega ou log.

## Fase 3 — o pacote não distribui token de embarcação, com portão no build (P0)

*Onde:* `desktop/construir-instaladores.sh` (`:31-45`, `:64`).

- **P0** — o `ambiente.json` que entra no **instalador do PC de captura** sai **sem** `LECSOR_TOKEN_INGESTAO` e
  **sem** `LECSOR_EMBARCACAO` (o pacote continua levando o lado terra/Supabase, que não é credencial de bordo); o
  token nasce na **ativação pela chave**.
- **P0** — **portão no build**: o build **falha** (rc≠0, com o motivo escrito) se o `ambiente.json` empacotado
  levar token de ingestão.
- **P0** — `desktop/ambiente.json` continua **fora do git** e o do repo **não muda de papel** (é entrada de
  build); o que muda é o que o **pacote** leva.
- **P1** — o mesmo portão vale para os pacotes do terra (que já removem o arquivo, `:47`/`:52`).

## Fase 4 — as telas nomeiam o descasamento (P1)

*Onde:* `ground/api.py` (painel da tela do bordo, `:10139`) · `bordo/index.html` · `/terra/dados` (D13).

- **P1** — `/api/bordo` passa a publicar `token.embarcacao`, `token.descasa` (embarcação do token ≠ a da licença) e
  `token.motivo`, com o texto em linguagem simples; hoje só há `token.presente` (booleano).
- **P1** — com token de outra embarcação a tela **nomeia** o descasamento; sem token nenhum o texto continua o de
  hoje — **nada de 401 mudo**.
- **P1** — `/terra/dados` leva o mesmo aviso quando o lado terra for o que recusa.
- **P0 (achado medido nesta rodada)** — a leitura do retrato no front codifica o nome da embarcação: sem
  isso o card fica **BORDO NUNCA VISTO com a entrega aceita**, que é justamente o aceite do dono.

## Fase 5 — prova vermelha → verde (P0)

*Onde:* `tests/test-089-o-token-de-ingestao-segue-a-embarcacao.py` (NOVO).

- **P0** — **vermelho** na árvore do **HEAD (0.95.0)**: instalação migrada com `ambiente.json` de **outra**
  embarcação + licença `7UBN` ⇒ **401** e front `nunca_visto`. Prova por **cópia do repo** (`git worktree` da base),
  raiz derivada do próprio arquivo.
- **P0** — **verde** na corrigida: token da embarcação da licença ⇒ **200**, sinal gravado, front **BORDO
  CONECTADO**.
- **P0** — caminho **401 → retoma → entrega** ponta a ponta (servidor de prova que recusa **uma vez**).
- **P0** — **portão do build** provado nos dois lados: pacote com token ⇒ build **para**; sem token ⇒ passa.
- **P0** — regressão da área `test-080..090` com os **mesmos vermelhos** do HEAD (comparados por **NOME**, não por
  contagem).

## Fase 6 — rotação do token da bancada (P0 no aceite; P1 na forma)

*Onde:* `ground/api.py` (`rotacionar_token_de_ingestao` + ação `rotacionar_token` na rota do admin) ·
`admin/admin.js` (botão **"rotacionar token de ingestão"** na tela de Licenças) — forma escolhida: **operação do
admin do diretório** (`Dúvida 1`, fechada no checkpoint).

- **P0** — o token que o instalador distribuiu **deixa de valer** depois do portão da Fase 3: quem baixou o
  instalador levou essa credencial.
- **P0** — a rotação é **medida**, não presumida: token antigo ⇒ **401**; token novo (retomado pela chave nos dois
  lados) ⇒ **200**.
- **P0 — a rotação precisa CHEGAR na ponta que aceita (D15/RN-40, medido nesta rodada):** o lado terra que
  **tem o REGISTRO** do token (o caso do Servidor 2, diretório e terra na mesma máquina) aceita o **token do
  registro** a cada entrega, então a rotação vale **já na próxima entrega**: o token antigo leva **401** e a
  outra ponta **retoma pela chave** (RN-34). Sem registro local (instalação que só tem a cópia, ou licença
  sem embarcação), a régua continua no token do ambiente e **nada muda**.
- **P1** — a rotação é operação do diretório, com auditoria (`auditar`) e **sem valor de token** em log/chat.

---

## Fase 7 — a troca de chave fala com o SERVIDOR CENTRAL e diz o que mediu (defeito do aceite da 0.96.0) — ✅ IMPLEMENTADA 29/12

*Aprovada pelo dono em 29/12: "Aprovado. valida no servidor central, teto de 15s".* *Onde:* `ground/api.py`
(`_trocar_licenca` / novo `_validar_chave_no_central`) — **a fase ficou TODA em `api.py`**, mais a frase de
caminho da tela (`licenca/index.html:157`) e a prova nova. `ground/licenca.py` **não foi tocado**: o `motivo`
cru continua sendo gerado lá e quem **nomeia** o central, o endereço e o tempo é o `api.py`.

*Defeito (medido no aceite, 29/12 14:06):* a troca de chave levou **`TimeoutError`** duas vezes; a central
responde **200 em 0,07 s** de fora e a rede da máquina está de pé (§3.2 da `requirements.md`, fatos 7.1–7.5).

- **P0 — F7.1 o endereço da validação é o do SERVIDOR CENTRAL (RN-22) — FEITO:** `_validar_chave_no_central`
  fala com `endereco_do_diretorio(lic)` (o `diretorio` guardado) e, sem ele, o lado terra que o ambiente
  declara (`base_do_lado_terra()`) — **nunca** o endereço do cache/chave, que é o endereço do **terra de
  destino** e não de quem valida. O teto por tentativa é **`TETO_CENTRAL_S = 15`** e a rota do central é
  chamada com `segundos=15` (antes ia sem teto explícito e pendurava o mesmo 15 s num endereço mudo).
- **P0 — F7.2 re-resolve antes de desistir — FEITO (com uma correção declarada de rumo):** o primeiro
  endereço que não atende leva a uma **segunda tentativa no outro endereço do central** (o do ambiente),
  com a auditoria gravando **endereço + tempo + motivo de cada tentativa**. **A cura `curar_endereco_do_terra`
  NÃO é usada aqui**, e isso é deliberado: medida na fonte, ela cura o endereço do **TERRA** (pergunta ao
  diretório onde está o terra da chave) — para **validar a troca** ela não serve, e rodá-la gravaria o
  endereço do terra por cima do diretório. Quem re-resolve para validar é o par (diretório guardado →
  ambiente).
- **P0 — F7.3 a tela nomeia o que aconteceu — FEITO:** a mensagem é
  `"nao falei com o SERVIDOR CENTRAL — <endereço> em <N>s: <motivo medido>; ... (teto de 15s por tentativa;
  a chave atual continua valendo)"`; a palavra "lado terra" **saiu** da mensagem de erro da troca (o
  `motivo` cru do `licenca.py` é traduzido na borda) e o texto de caminho da tela passou a
  `"Falando com o servidor central…"`.
- **P0 — F7.4 prova nova — FEITA:** `tests/test-090-troca-de-chave-fala-com-o-servidor-central.py`.
  **Vermelho no código antigo: 14 falhas**, com o caso (A) reproduzindo o defeito do dono —
  `http 502 em 15.0s` e `"nao falei com o lado terra (URLError)"` (o endereço mudo consumindo o teto
  inteiro); **verde com o conserto: tudo passou**, com a troca validada no central em **0,1 s**.
- **P1 — F7.5 custo medido da central — FEITO:** a troca **aceita** passa a devolver `central`
  (`endereco`, `segundos`, `teto`, `tentativas`) — medido na prova: central local **0,1 s** de resposta,
  porta fechada consumindo **2,0 s** por tentativa com teto de 15 s; a central real medida hoje:
  `/api/saude` **200 em 0,07 s** e `POST /api/licenca/ativar` **404 em 0,20 s** (a central em produção é a
  **0.89.0** e ainda não tinha a rota — o central foi ATUALIZADO nesta rodada para a **0.97.0** e a rota
  responde **422** (existe, rejeita corpo vazio) — bloqueio do aceite **removido por medição**).
- **P0 — F7.6 aceite — PENDENTE (depende do dono na tela):** na tela do Servidor 2, trocar para a **chave
  da bancada** ⇒ troca validada, front saindo de **SEM SINAL** e a entrega do bordo **aceita**.

**Números desta fase (fecham com o dono):** ≥1 falha nomeada antes do fix e 0 depois ✅ (14 → 0) ·
0 valor de token em chat/log/artefato ✅ · 0 vermelho novo na suíte da área `test-084..090` ✅ ·
release `v0.97.0` publicada (4 assets) ✅ · central na **0.97.0** com a rota `POST /api/licenca/ativar`
respondendo **422** ✅ · **1 troca validada na tela do `.25` com o front fora de SEM SINAL ⏳ (aceite do dono,
que agora só depende de instalar a 0.97.0 na tela dele)**.


## Fase 8 — a tela do terra mostra UM bordo só (o da embarcação da chave), sem contradição (reabre a rodada; defeito do aceite de 29/12 15:56) — ✅ IMPLEMENTADA 29/12 (8.A–8.C, 8.E–8.G) — **publicada**; o 8.D/RN-42 é a Fase 10 e **o aceite não fecha sem ele** (§3.8)

**Publicação da fase 8 (29/12/2026):** bump **0.98.0** (`26ec2b4`, push `67c677d..26ec2b4`), **central da VPS
atualizada para 0.98.0** (`/opt/pipeline/antes-0.98.0-20261229-192533`; `/api/saude`,
`/api/bordo`, `/bordo`, `/licenca` 200; `_validar_chave_no_central` 2, `TETO_CENTRAL_S` 5, `SERVIDOR
CENTRAL` 4; `POST /api/licenca/ativar` **422**; símbolos novos no disco: `entrega_recusa_resolvida`,
`excluded.embarcacao_id`, `terra_id_da_chave`/`divergencia_da_chave`, radar escopado no front). Pacote do
deploy: `0.98.0.tar.gz` 67.797.092 B, sha256 `cbb079cd…`. Scripts: `scratch/deploy-075-f8/`.

**Release `v0.98.0` publicada** (id `502915078`, 4/4 assets, `latest`, digest GitHub = sha256 local):
`LECSOR-0.98.0-x64.exe` 172.147.819 B (`7bf50d47…`), `lecsor-terra-0.98.0-linux-amd64.tar.gz` 182.409.865 B
(`81ad4755…`), `lecsor-terra-0.98.0-windows.zip` 138.742.178 B (`fb76bb1c…`), `LECSOR-Terra-0.98.0-x64.exe`
172.147.607 B (`202f5d02…`). Registro do deploy: `75659d8`.

**Origem:** aceite da `v0.97.0` no Servidor 2 — o dono mediu a tela misturando dois bordos
(`requirements.md §3.3`, defeitos 8.1–8.9). Rodada reaberta: `current-stage` volta a `coding`.

**Regra de negócio nova (proposta, fecha com o dono):** a tela do terra desenha **um** bordo — o da embarcação
da licença desta instalação — e cada bloco lê **onde o dado existe**: o retrato/câmeras/recusas do lado que
RECEBEU a entrega desta embarcação; nada de cadastro de outra instalação desenhado como se fosse desta.

### P0
- **8.A — origem única das leituras.** `_buscar_do_lado_terra` (`ground/api.py:9776-9820`) passa a resolver
  câmeras/radar/recusas pela **regra da entrega** (a mesma de `bordo.estado`), não pelo rótulo da rota.
  Prova: com a fixture de OUTRA instalação no lado terra, a grade desta não mostra nenhuma câmera dela.
- **8.B — um radar.** `ground/front_do_terra.py:203,234-238`: a linha genérica só entra quando a embarcação
  NÃO tem câmera de tipo radar no cadastro — nunca duplicando a que existe.
- **8.C — card 2 e selo coerentes; `mudo_s` com a idade real.** `front_do_terra.py:129-198` e
  `ground/api.py:3938-3957`: uma única fonte para "último sinal", e o texto de `mudo_s` nomeia a idade medida
  (nunca "nunca reportou" com retrato presente). Prova: nenhuma resposta com `estado=conectado` **e**
  `mudo_s="nunca reportou"`, nem `equipamentos` vazio com retrato.
- **8.D — a entrega chega a este terra.** Fechada a regra da DÚVIDA 7: o bordo entrega no terra anunciado da
  própria embarcação quando ele existe (LAN) e cai para o diretório sem ele; a tela do terra local mede sinal
  contínuo. Prova: sinal contínuo por ≥ 5 min na instalação do dono.

### P1
- **8.E — recusas nomeadas e com desfecho.** `front_do_terra.py:284-294,512` + `ground/api.py:737-752`: a faixa
  nomeia quem/quando (a recusa LOCAL, não a auditoria de outra instalação) e a contagem cai a zero quando a
  entrega daquela embarcação é aceita (desfecho — DÚVIDA 9).
- **8.F — a identidade é a DESTA máquina.** `front_do_terra.py:429-432`: o nome do terra e o endereço
  anunciado são os desta instalação; o `terra_id`/`endereco` do payload da chave não são desenhados como se
  fossem dela (DÚVIDA 10).

### P2
- **8.G — a página servida em `/terra` ganha o rodapé de leitura por bloco** (de onde cada bloco leu: esta
  instalação × lado terra × diretório), para o dono conferir sozinho o que 8.A mudou.

- **8.H — a chave de isolamento (RN-41).** Grade/radar/fluxos passam a isolar por **embarcação da chave +
  equipamento (uid)**; `fluxo_id` casa câmera só dentro dela; a linha mostra de qual embarcação/equipamento é
  (8.10/8.11/8.12). Prova: com duas embarcações e um fluxo sem cadastro na fixture, a tela desta instalação
  mostra **só** as linhas desta embarcação+equipamento.

**Números do critério de pronto desta fase (proposta; fecham com o dono):** 0 câmera de outra instalação na
grade · 1 radar por radar físico · 0 frase contraditória entre selo/card/`mudo_s` · 0 recusa sem nome e hora ·
≥ 5 min de sinal contínuo no aceite · 0 diferença entre o bloco 1 e o bloco 4 sobre o endereço desta máquina.

**allowedPaths que esta fase precisa liberados (ato do dono, um a um):** `ground/api.py`,
`ground/front_do_terra.py`, `ground/agente_de_ordens.py`, `tests/test-091*`, `_reversa_forward/075-*/**`.

## §10 — Critério de pronto

- [x] `tests/test-089` **vermelho** no HEAD (19 falhas) e **verde** na corrigida (22 OK / rc=0), no **mesmo arquivo**.
- [x] Entrega **200** e front **BORDO CONECTADO** com a licença `7UBN` e o token da embarcação da licença.
- [x] Caminho **401 → retoma o token → entrega** provado ponta a ponta.
- [x] Pacote do PC de captura **sem** token e **sem** embarcação; **portão do build** barrando o contrário.
- [x] Telas **nomeando** o descasamento (bordo: selo + ficha; terra: entrega recusada registrada e nomeada).
- [x] **Rotação** do token da bancada executada e medida (antigo ⇒ 401; novo ⇒ 200; o REGISTRO é a fonte do lado
      terra, D15/RN-40).
- [x] Regressão da área `test-080..090` **sem vermelho novo** (suíte OK, rc=0, 253,5 s).
- [x] **Commit e push** (`3295bee` F1–F6 + `9551e62` release 0.96.0), commit sozinho e push sozinho.
- [x] **Build e release** `v0.96.0` **id `502702455`**, 4/4 assets `uploaded` com `digest_igual_local=True`
      (bordo, terra Windows, zip do terra Windows, tar.gz do terra Linux) e portão do ambiente medido no build
      (credencial ⇒ rc=1; filtrado ⇒ rc=0).
- [ ] **Aceite na tela do Servidor 2** com as duas câmeras gravando — hoje **de pé em `10.10.100.25`** (v0.87.3,
      front `nunca_visto`), exigindo **instalar por cima** a `v0.96.0`; enquanto isso não acontece, a rodada
      fica **PARADA no gate**, sem declarar fechado.
- [x] **0** valor de token em chat, log, memória ou artefato do Reversa.

## Ordem de execução (uma frente de cada vez)

1. **D15 (esta rodada, 075)** — Fases 1→6.
2. **D-074-4** (`robocopy /MOVE`: colisão mesmo nome/tamanho com destino mais novo ⇒ perda silenciosa) e **D-074-5**
   (`ERRO 32` na reserva por `Rename` com arquivo travado).
3. **D-074-1..3** (19 vermelhos pré-existentes diagnosticados um a um; prova instável do stand-by; acervo contínuo
   no bordo).

O dono pode **inverter** a ordem no checkpoint.


## Fase 9 — a pendência declara IDADE e ORIGEM, e a limpeza do teste tem caminho nomeado (adendo do aceite da 0.98.0, 29/12/2026 16:46) — ✅ APROVADA (respostas 12–15) e IMPLEMENTADA — **aceite NÃO fechado** (§3.8: o critério de pronto não fecha com o bloqueio do 8.8/RN-42; último retrato 15:53 medido às 17:21)

Adendo do dono (verbatim): *"câmera de bordo que não reporta mais não pode seguir marcada nem aguardando sem
declaração de idade e origem, e limpeza de cadastro de teste precisa de caminho nomeado com backup, como a
limpeza de 28/12."*

### 9.A (P0) ✅ — a marcação de gravação declara a idade e a origem (nunca por derivação)
- Onde: `admin/admin.js:4512-4515` (`marcadasAgora`/selo "N de M marcadas") e `:2758-2771` (o `marcadas` nasce
  com todas as câmeras quando nada foi publicado).
- O que muda: a linha "quais câmeras gravam" passa a dizer, por câmera, **se a marcação veio publicada** (com
  a hora e a origem), **se é o padrão da instalação**, e **a idade do último retrato** daquela câmera; câmera
  sem retrato não fica marcada sem essa declaração.
- Prova (vermelha→verde): fixture com câmera que não reporta + publicação antiga; o vermelho é a linha
  "marcada" sem idade/origem.

### 9.B (P0) ✅ — a pendência declara a idade e a origem ("aguardando o bordo") e a VARREDURA EXPIRA (24 h)
- Onde: `admin/admin.js:4391-4395` (nota da varredura, hoje com o ISO cru e 4 dias de espera), `:4435` (chip
  "bordo: aguardando"), `:4628-4629` (nota do HD).
- O que muda: "aguardando o bordo **há N dias/horas**" + **quem publicou** (a instalação desta máquina),
  medido pelo relógio do terra; a varredura de 22/12 deixa de aparecer como se fosse de agora.
- Prova: fixture com pedido de 4 dias; o vermelho é a pendência sem idade/origem.

### 9.C (P1) ✅ — o selo "sem retorno do bordo" diz a idade do último retrato
- Onde: `admin/admin.js:3086` (`tomDaCamera`), `:4156`, `:4280`, `:4892`.
- O que muda: o selo nomeia a idade do último retrato (ou "nunca reportou"), em vez de só "sem retorno".

### 9.D (P1) ✅ — o caminho nomeado da limpeza do cadastro de teste (botão no admin + backup + auditoria)
- Onde: `tools/limpar-cameras-teste.py` (backup CONSISTENTE por `sqlite3.backup`; aplica com `--aplicar`) e
  `tools/limpar-dados-de-teste.py` (seco por padrão; `--confirmar` + linha de auditoria) — o precedente de
  28/12 (`_reversa_forward/074-.../evidencia/28-12-medicoes-do-dono-vivo-suite-e-chave.md §1`).
- O que muda: o caminho vira NOMEADO — a tela declara como limpar (o roteiro, o backup antes, a linha de
  auditoria depois) e/ou um botão que roda o mesmo roteiro; nada automático, nada por tempo (RN-49).
- Prova: o roteiro em seco mostra o que sai e não toca nada; com `--confirmar` gera o backup nomeado e a
  linha de auditoria.

### Critério de aceite da Fase 9
0 câmera marcada sem idade e origem da marcação; 0 pendência sem idade e origem; 1 caminho nomeado de limpeza
com backup consistente e linha de auditoria; provas vermelho→verde das três telas; foto do admin.

**Publicação da fase 9 (29/12/2026):** bump **0.99.0** (`d390b90`), **central da VPS na 0.99.0**
(`/opt/pipeline/antes-0.99.0-20261229-200017`; `/api/saude` 200; `/bordo` `/licenca` 200; `POST
/api/licenca/ativar` **422**; símbolos novos no disco: `TETO_PENDENCIA_S`/`limpeza_de_teste`/
`_idade_em_segundos` (9), `idadeHumana`/`deQuemEQuando`/"limpar cadastro de teste" (12), `api/limpeza-de-teste`
(1)). Pacote: `0.99.0.tar.gz` 67.800.038 B, sha256 `8a6709f9…`. **Release `v0.99.0` publicada** (id
`502957617`, 4/4 assets, `latest`, digest GitHub = sha256 local): `LECSOR-0.99.0-x64.exe` 172.150.767 B
(`87d90b41…`), `LECSOR-Terra-0.99.0-x64.exe` 172.150.443 B (`66a781cb…`),
`lecsor-terra-0.99.0-linux-amd64.tar.gz` 182.430.399 B (`a63a6f3f…`), `lecsor-terra-0.99.0-windows.zip`
138.745.890 B (`e9cf9b26…`). Scripts: `scratch/deploy-075-f9/`.


## Fase 10 — 8.8/RN-42: o bordo entrega no TERRA ANUNCIADO da própria embarcação, caindo para o diretório — PLANO, aguarda `aprovado`

**É a única frente desta rodada** (ordem de 29/12/2026 17:22 + o adendo das respostas 7–11). A regra nova
(§3.8) proíbe declarar este defeito "fora da frente": sem ele o critério de pronto não fecha.

### O que está medido hoje (arquivo:linha)

- `ground/licenca.py:249-254` — `endereco_do_terra()`: **o endereço que veio DENTRO da chave vence tudo**.
- `ground/licenca.py:516-518` — `base_do_terra()`: `da_chave = endereco_do_terra()` e **retorna antes** de
  tentar o diretório; só quem NÃO tem endereço na chave é que resolve no diretório (`:520-523`).
- `ground/agente_de_ordens.py:117-131` — `base_do_lado_terra()` é a FONTE ÚNICA do endereço de entrega do
  bordo, e ela chama `licenca.base_do_terra()`.
- Medido pelo dono/Muse (29/12 15:56:44): o bordo entrega em `lado_terra=http://187.127.60.250:8085` (o
  serviço CENTRAL) com o terra anunciado desta embarcação de pé (`10.10.100.25:8765`) — é por isso que o
  último retrato no Servidor 2 é das 15:53 (87 min na foto das 17:21).
- O anuncio já existe e já tem conferência de identidade: `licenca.resolver_terra()` (`:573-…`), com
  `conferir_terra_esperado()`; e o lado terra anuncia com o `terra_id` desta máquina.

### 10.A (P0) — a ordem de preferência do endereço de entrega — ✅ IMPLEMENTADA (`licenca.endereco_de_entrega`, RN-51/53)
- O terra **ANUNCIADO para a embarcação desta chave** passa a ser o PRIMEIRO (resolução pela chave no
  diretório + conferência de identidade); o **diretório** (o serviço central) é a QUEDA quando não há anunciado
  para a embarcação; o endereço de dentro da chave deixa de vencer sozinho.
- Arquivo: `ground/licenca.py` (`base_do_terra`, `endereco_do_terra`, `resolver_terra`) +
  `ground/agente_de_ordens.py` (`base_do_lado_terra`).
- Regra dura: **nunca adotar o terra de OUTRA embarcação** (a conferência de identidade já existe e passa a
  valer também para o anunciado).

### 10.B (P0) — o caminho usado é DECLARADO nas duas telas — ✅ IMPLEMENTADA (`retrato.entrega` + `_bordo` + card do bordo, RN-52)
- O bordo e o terra dizem QUAL caminho a entrega usou: `anunciado` (o terra desta embarcação) / `diretorio`
  (queda) / `cache` / `chave` — com o endereço e a hora da última entrega aceita.
- Arquivo: `ground/agente_de_ordens.py` (`:1285`, `:1331` — onde a rodada segue no endereço), a tela do terra
  (`ground/front_do_terra.py`) e a do bordo (`bordo/index.html`).

### 10.C (P0) — prova vermelha e verde — ✅ `tests/test-093-…py`: 9 falhas antes → 0 agora
- **Vermelho:** com o terra anunciado de pé (10.10.100.25:8765) e a chave com o endereço do central, a entrega
  de HOJE vai para o central — o teste tem de medir isso (o comportamento de hoje, arquivo:linha).
- **Verde:** a entrega vai para o terra anunciado, é ACEITA (200), e o último sinal fica fresco por ≥ 5 min.

### 10.D (P0/P1) — o nível equipamento/uid do RN-41 entra AQUI, se for necessário — NÃO foi preciso (o sinal fecha sem ele; a chave de isolamento segue embarcação)
- Se o sinal só fechar isolando por embarcação+equipamento (dois bordos da MESMA embarcação), o nível uid entra
  nesta fase — **não depois** (regra §3.8, item 2).

### 10.E (P0) — o critério de pronto, medido na máquina real do dono — PENDENTE DO ACEITE (é o dono quem mede: sinal contínuo ≥5 min + foto)
- Sinal contínuo do bordo neste terra por **≥ 5 min**, último sinal sempre fresco, entrega aceita SEM recusa
  nova, e **foto da tela do dono** (no Servidor 2) — mais a limpeza do ruído que o dono já viu (a varredura de
  22/12 expirada, a câmera de prova fora do cadastro pelo caminho nomeado).
- **O aceite é no Servidor 2.** Se ele estiver fora do ar, declarar o bloqueio medido e PARAR no gate.


### Fase 10 — publicação (29-30/12/2026)

- **Bump `0.100.0`** — commit `dd5e20b`; suíte `test-093` OK (18,2 s); push `4f1902e..dd5e20b`.
- **Implementação** — commit `4f1902e` (`licenca.endereco_de_entrega`, `agente_de_ordens`, `front_do_terra`,
  `bordo/index.html`, `terras.resolver` devolvendo o nome, `tests/test-093-…py`).
- **Instaladores** — `LECSOR-0.100.0-x64.exe` 172.154.419 B; `LECSOR-Terra-0.100.0-x64.exe` 172.154.174 B;
  `lecsor-terra-0.100.0-linux-amd64.tar.gz` 182.418.219 B; `lecsor-terra-0.100.0-windows.zip` 138.750.167 B.
  (O primeiro build do `LECSOR-Terra` falhou com `Acesso negado` porque um `LECSOR-Terra` de bancada estava
  rodando de `desktop/dist/terra/win-unpacked`; encerrado e refeito — RC=0.)
- **Deploy do central (VPS)** — central **0.100.0**; backup `/opt/pipeline/antes-0.100.0-20261230-114735`;
  pacote `0.100.0.tar.gz` 67.803.493 B sha256 `4d1f14abe882fc7b40f35eac82c89133818dbb96a748671a5d004ef8c3d15b7b`;
  `/api/saude` 200 servindo 0.100.0, `/api/bordo` `/licenca` `/bordo` 200, `POST /api/licenca/ativar` 422;
  símbolos da F10 no disco (`endereco_de_entrega`, `TENTATIVAS_DO_ANUNCIADO`, `BACKOFF_DO_ANUNCIADO_S`,
  `_declaracao_da_entrega`, `entrega_destino`, `CAMINHO_TXT`).
- **Release `v0.100.0`** id **`503852702`** (4/4 assets, `latest`, digest GitHub = sha256 local):
  - `LECSOR-0.100.0-x64.exe` 172154419 B `6129642ef701…`
  - `lecsor-terra-0.100.0-linux-amd64.tar.gz` 182418219 B `e0a9f97f71c8…`
  - `lecsor-terra-0.100.0-windows.zip` 138750167 B `98c55db781fd…`
  - `LECSOR-Terra-0.100.0-x64.exe` 172154174 B `a1d331f8fdd1…`
- **ACEITE (o dono mede)**: sinal contínuo do bordo no terra do Servidor 2 por **≥ 5 min**, último sinal
  fresco, entrega aceita sem recusa nova, **foto da tela** — a Fase 10 **não fecha** sem isso (§3.8).


## Fase 11 — A versão no cabeçalho das duas telas (dono, 30/12/2026)

Entra por serem DOIS os pareamentos de aceite da F10 (30/12 09:12–09:14): bancada = bordo com terra na VPS,
e notebook Engenharia01 = bordo com terra local no Servidor 2. Sem a versão estampada no cabeçalho do bordo
não se sabe o que roda no notebook. RN-54/RN-55 (§3.10); prova `test-094`.

- P0: bordo estampa `versao_bordo` no cabeçalho (`v` + `saude.versao_app`, o app em execução).
- P0: prova vermelha→verde (`test-094`).
- P1: declaração de pareamento do teste 2 (`declaracao-pareamento-teste-2.md`) — troca de chave só com
  aprovado do dono.


## Fase 11 — publicação (30/12/2026)

- **Implementação** `5e4c955` (test-094 vermelho 4 falhas no commit anterior → verde; suíte afetada OK).
- **Bump `0.101.0`** `1cfa705`; instaladores: `LECSOR-0.101.0-x64.exe` 172.154.836 B,
  `LECSOR-Terra-0.101.0-x64.exe` 172.154.546 B, `lecsor-terra-0.101.0-linux-amd64.tar.gz` 182.417.903 B,
  `lecsor-terra-0.101.0-windows.zip` 138.750.167 B (RC_INST/RC_TL/RC_TW = 0).
- **Deploy do central**: 0.101.0, backup `/opt/pipeline/antes-0.101.0-20261230-123025`, pacote 67.803.838 B
  sha256 `622363f471d7c2c8ca41b6272490651c7e5a8ba37af082044f705ffebff28294`; `/api/saude` 200 servindo 0.101.0,
  `/bordo` `/api/licenca` 200, `versao_bordo` no `bordo/index.html` do pacote, service `active`.
- **Release `v0.101.0`** id **`503899679`** (4 assets, digest GitHub = sha256 local):
  - `LECSOR-0.101.0-x64.exe` 172154836 B `7c02dbe1bd170d9d…`
  - `lecsor-terra-0.101.0-linux-amd64.tar.gz` 182417903 B `034c96a90c4e3897…`
  - `lecsor-terra-0.101.0-windows.zip` 138750167 B `39ff4589d7a0ed8e…`
  - `LECSOR-Terra-0.101.0-x64.exe` 172154546 B `06f6803c77088e61…`
- **ACEITE (o dono mede)**: nos DOIS pareamentos (bancada=bordo/terra na VPS; notebook=bordo/terra no
  Servidor 2), sinal contínuo ≥ 5 min, último sinal fresco, entrega aceita sem recusa nova, **foto das duas
  telas com a versão no cabeçalho**, caminho de entrega declarado. Laboratório não é veredito (§3.8).

## Fase 12 — a troca legítima de chave (30/12/2026)

- **Conserto** (`ground/licenca.py` `conferir_identidade_da_troca`; `ground/api.py` `_identidades_de_terra`,
  `_assentar_no_terra`, `licenca_do_terra(deferir_uso=)`, `_validar_chave_no_central`): a conferência da
  ativação usa a identidade DESTA máquina; uso só na ativação aceita; recusa respondida vai à tela com a
  causa real (RN-56/RN-57).
- **Prova**: `tests/test-095-…py` vermelho em `5126ffa` (403, a recusa da foto) → verde (200);
  suíte `test-093*,test-094*,test-095*` OK (51,4 s).
- **Resíduo de uso**: declarado em §3 do documento da frente; nada apagado; `maquinas_max` não é porteiro.
- **`vps-principal`**: endereço espúrio (`http://10.10.100.25:8765`, anunciado pelo Servidor 2 em
  30/12 12:47:21 sob o id do VPS) corrigido para `http://187.127.60.250:8085`, com backup
  (`db-antes-correcao-vpsprincipal-20261230-130513.db`), registro e auditoria; **durável só após a troca da
  chave** na tela do Servidor 2.
- **Pendente do dono**: `aprovado` para o deploy do central na VPS (o Servidor 2 só recebe release porque a
  mensagem de erro mudou) e a troca da chave `…7UBN` na tela do terra do Servidor 2.
- **Aceite (§3.8)**: troca aceita na tela do dono, sinal contínuo ≥ 5 min do notebook neste terra, foto das
  duas telas com a versão no cabeçalho, caminho de entrega declarado.

### Fase 12 — publicação (30/12/2026, aprovada pelo dono)

- **Bump `0.102.0`** `9b57fa1` (o conserto em `37e2081`), instaladores: `LECSOR-0.102.0-x64.exe`
  172.156.763 B, `LECSOR-Terra-0.102.0-x64.exe` 172.156.563 B, `lecsor-terra-0.102.0-linux-amd64.tar.gz`
  182.424.540 B, `lecsor-terra-0.102.0-windows.zip` 138.752.735 B (RC_INST/RC_TL/RC_TW = 0).
- **Deploy do central**: `0.102.0`, backup `/opt/pipeline/antes-0.102.0-20261230-132229`, pacote 67.806.406 B
  sha256 `42e309904e1f9a38e5c61a31db96e034f2c8546feadf01949bbd7ddd816630f5`; `/api/saude` 200 servindo
  `0.102.0`; service `active`; símbolos F12 no disco (`conferir_identidade_da_troca` 1,
  `_identidades_de_terra` 1, `_ativacao_e_desta_maquina` 1, `deferir_uso` 4,
  `licenca_reativada_em_outra_embarcacao` 1, `recusada_pelo_central` 1); `vps-principal` seguia
  `http://187.127.60.250:8085`.
- **Fumaça no central (sem mudar estado)**: `POST /api/licenca/ativar` com chave inexistente →
  `{"erro": "chave não encontrada"}` (a causa vem do servidor, sem o embrulho de rede).
- **Release `v0.102.0`** id **`503965137`** (4 assets, digest GitHub = sha256 local, `latest`):
  `LECSOR-0.102.0-x64.exe` `fddece18…`, `LECSOR-Terra-0.102.0-x64.exe` `81003ec6…`,
  `lecsor-terra-0.102.0-linux-amd64.tar.gz` `c118df0d…`, `lecsor-terra-0.102.0-windows.zip` `0a7c3d6e…`.
- **Pendente do dono**: instalar a `0.102.0` no **Servidor 2** (o terra local medido segue `0.101.0`) e trocar
  a chave `…7UBN` na tela "Trocar chave"; depois a medição do aceite (§3.8) nos dois pareamentos.

## Fase 13 — a identidade da troca vem do DIRETÓRIO (F12-b; dono, 30/12/2026 10:45)

A segunda foto do dono (terra do Servidor 2 em **v0.102.0**, central 0.102.0) mostrou a troca para `…7UBN`
recusada de novo: *"esta chave é de outro terra: ela aponta para servidor-2, e esta máquina é vps-principal"*.
O central **aceitou** (`licenca_ativada | lic-be16a59b23eb -> Bancada testes 2`, 13:45:23); a recusa nasceu no
terra, que comparava a chave nova com a identidade **herdada da chave antiga** (`vps-principal`).

- **Código:** `ground/terras.py` (coluna `terras.maquina`; `identidades_da_maquina`; `autoriza`;
  `_contar_uso` no anúncio; **RN-60** — endereço de outro terra recusado com o conflito declarado),
  `ground/licenca.py` (`conferir_identidade_da_troca`: o `guardado` é declaração, não referência),
  `ground/api.py` (`_identidades_de_terra(endereco, maquina)` do DIRETÓRIO; rota nova
  `POST /api/diretorio/identidades`; `_validar_chave_no_central` e o ramo local de `_trocar_licenca`;
  os anúncios levam `maquina`), tudo medido por `arquivo:linha` (requirements §3.12).
- **Prova:** `tests/test-096-a-troca-de-chave-pela-identidade-do-diretorio.py` — **vermelho** em `f746898`
  (`HTTP 403 — esta chave é de outro terra: ela aponta para servidor-2, e esta máquina é vps-principal`: a
  recusa da foto) → **verde** no conserto (200; `Bancada testes 2`/`servidor-2`; pegada auditada; uso uma vez;
  terra alheio recusado sem uso; anúncio do endereço alheio recusado).
- **Suíte da área** (`test-093*,test-094*,test-095*,test-096*`): **OK**, 56,5 s.
- **Pendente:** bump `0.103.0`, release e deploy do central **só com `aprovado`**; instalar no Servidor 2 e
  medir o aceite (troca aceita na tela + sinal contínuo ≥ 5 min + foto das duas telas com a versão).

### Fase 13 — bump, build e release (30/12/2026)

- **Bump `0.103.0`** (`VERSION`/`desktop/package.json`/`VERSOES_PUBLICADAS`/`NOTAS["0.103.0"]`), commit
  `9a93a0b`, push `8cb4b15..9a93a0b`; suíte da área OK (53,1 s).
- **Builds** (RC_INST/RC_TL/RC_TW = 0): 4 artefatos — `LECSOR-0.103.0-x64.exe` **172.159.006 B**,
  `LECSOR-Terra-0.103.0-x64.exe` **172.158.767 B**, `lecsor-terra-0.103.0-linux-amd64.tar.gz`
  **182.444.723 B**, `lecsor-terra-0.103.0-windows.zip` **138.755.435 B**.
- **Verificação no pacote**: `servidor/VERSION` = **0.103.0**; `ground/terras.py` com
  `identidades_da_maquina`/`_contar_uso`/`anuncio_recusado` (4 ocorrências); `ground/api.py` com
  `/api/diretorio/identidades` (2).
- **Release `v0.103.0`** id **`504009553`** (4 assets, `PUBLICACAO_rc=0`, **digest GitHub = sha256 local**):
  `b296dd28…` (LECSOR), `3c491c8c…` (Terra), `d302ede7…` (linux-amd64), `d8993e77…` (windows.zip).
- **Pendente (só com `aprovado`)**: deploy do central na VPS com `scratch/deploy-075-f13/` e a instalação da
  0.103.0 no **Servidor 2** (Windows) para a troca da chave na tela e o aceite (§3.8).

### Fase 13 — deploy do central (VPS) — `aprovado` do dono, 30/12/2026

- **Aplicação 1** (a partir do `HEAD` `14c21f2`): pacote `67.810.081 B`, sha256 `241d211f…`; backup
  `/opt/pipeline/antes-0.103.0-20261230-141410` (app 1,3 G + banco copiado); `py_compile` OK; service `active`;
  `/api/saude` **200** servindo `0.103.0`.
- **Achado na verificação**: o corpo vazio na rota nova respondia **200** — a árvore tinha uma edição **não
  commitada** (o portão da rota) e o deploy, corretamente, veio do commit. Fechado como manda a regra:
  `d9c3625` ("a rota /api/diretorio/identidades exige credencial (terra ou chave)"), suíte OK (54,1 s), push.
- **Aplicação 2** (a partir do `d9c3625`): pacote `67.810.069 B`, sha256 `e12b9f76…`; `py_compile` OK; service
  `active`; verificação: `/api/saude` `/api/bordo` `/bordo` `/licenca` **200**, versão servida **0.103.0**;
  símbolos da F13 no disco (`identidades_da_maquina` 1, `autoriza` 1, `_contar_uso` 1, `anuncio_recusado` 2,
  rota nova 2, coluna `terras.maquina` **True**); **`POST /api/diretorio/identidades` sem credencial → 403**
  (antes da correção, 200); `terras` = `vps-principal` → `http://187.127.60.250:8085`, `servidor-2` →
  `http://10.10.100.25:8765`.
- **Declarado**: os pacotes já publicados em `v0.103.0` (Terra `.exe`, `.zip`, `.tar.gz`) trazem o conserto da
  F13 (verificado no pacote) mas **não** a linha do `d9c3625` (o portão da rota, que só existe no central);
  ela entra no próximo build. O aviso `motor da trilha indisponivel (ModuleNotFoundError: 'trilha')` no log é
  **pré-existente** e não-fatal (o serviço serve 200; é aviso dentro de `try`).
- **Pendente**: instalar a `0.103.0` no **Servidor 2** (Windows) e trocar a chave `…7UBN` na tela; depois o
  aceite (§3.8) — troca aceita + sinal contínuo ≥ 5 min + foto das duas telas com a versão no cabeçalho.

### Fase 14 — a TROCA retoma o TOKEN na hora; a ENTREGA volta (dono, 30/12/2026 11:23–11:30)

- **Medição (dono, 30/12 11:23–11:30, duas telas):** terra do Servidor 2 em **v0.103.0**, troca **ACEITA**
  (`Bancada testes 2`/`Notebook`, chave `…7UBN`, anncio `14:22:28`, endereço `http://10.10.100.25:8765`), mas
  **sem sinal do bordo**: *"agente de ordens sem sinal, token de ingestão presente, nada transmitindo"*, **0 de
  1 câmeras gravando**, radar desligada, *"nenhuma entrega medida ainda"*.
- **Causa medida (arquivo:linha):** o processo do terra, de pé desde antes da troca, guardava o token da
  embarcação **ANTIGA**; `_token_do_bordo` montava o `esperado` com ele → o token **certo** do bordo era
  recusado para sempre (401 → retoma → mesmo token → 401). `_trocar_licenca` **não retomava** o token da
  embarcação nova; o descarte (D15/RN-33) só rodava no boot. **Não é regressão do deploy 0.103.0.**
- **Duas causas distintas:** (a) bancada → VPS: `entrega_recusada` desde **29/12 18:53:29** (7 019 recusas;
  ~1 a cada 10 s) e a última `saude_do_bordo_recebida` em **29/12 18:53:17** — bordo 0.95.0 **sem retomada**
  (`token_de_ingestao_retomado`: 0); (b) notebook → Servidor 2: o token velho no processo do terra.
- **Conserto (F14/RN-61, RN-62, RN-63):** a troca aceita retoma o token da embarcação nova na hora (auditada,
  resposta com `fonte`); o descarte vale a **cada entrega**; sem token desta embarcação a recusa **nomeia** a
  causa (o campo `causa` do 401). Nada de valor de token em tela/log/auditoria.
- **Prova `test-097`**: **vermelho** em `8b962c7` (11 falhas — a troca aceita não retoma, a entrega com o
  token CERTO é recusada e nada é medido) e **verde** no conserto (retomada + auditoria; entrega **aceita e
  MEDIDA**; token antigo recusado com as duas embarcações nomeadas).
- **Pendente (só com `aprovado`)**: bump 0.104.0, release, instalação no Servidor 2 e na bancada; o deploy do
  central com `scratch/deploy-075-f14/`.

### Fase 14 — bump, build e release `v0.104.0` (30/12/2026)

- **Bump 0.104.0**: `VERSION`, `desktop/package.json`, `VERSOES_PUBLICADAS` (novo primeiro) e `NOTAS["0.104.0"]`;
  suíte da área **OK** (61,4 s); commit `e46a91a`; push `f7edf84..e46a91a`.
- **Build** (máquina de dev, backgrounds encadeados, `RC_INST=0` / `RC_TL=0` / `RC_TW=0`): 4 artefatos —
  `LECSOR-0.104.0-x64.exe` **172.159.846 B**, `LECSOR-Terra-0.104.0-x64.exe` **172.159.604 B**,
  `lecsor-terra-0.104.0-linux-amd64.tar.gz` **182.436.309 B**, `lecsor-terra-0.104.0-windows.zip`
  **138.756.584 B**.
- **Verificação no pacote**: `servidor/VERSION` = **0.104.0**; `ground/api.py` do pacote com
  `_motivo_do_token` (7), `token_de_ingestao_retomado` (1), `token_pode_valer_aqui` (5); limpeza do pacote
  `proibidos: 0` (os três casamentos do padrão são cabeçalhos `pycore_runtime*.h` do Python embutido, não dado
  de runtime).
- **Release `v0.104.0`** id **`504075869`** (4 assets; `LECSOR` 172.159.846 B, `Terra` 172.159.604 B, sha256
  local `7f336ce2…` e `e1e71b52…`; `ad4e8b4d…` linux-amd64; `e2660f2e…` windows.zip).
- **Declarado**: o bordo da **bancada** (0.95.0) **não retoma** o token — a entrega dela só volta instalando a
  `0.104.0` (o código da retomada entrou em `3295bee`, já presente desde a 0.102.0); o **notebook** já tem a
  retomada no bordo e o que faltava era o terra (esta frente).
- **Pendente (só com `aprovado`)**: deploy do central com `scratch/deploy-075-f14/` (scripts prontos, LF,
  `bash -n` OK) e a instalação da 0.104.0 no **Servidor 2** e na **bancada** para o aceite (§3.8).

### Fase 15 — nenhum cache de token vence a entrega (30/12/2026; ordem do dono 11:43)

- **Causa (declarada antes do código):** os dois pareamentos pararam pela MESMA raiz — **token da embarcação
  antiga contra licença nova** — e a entrega não voltava porque um **cache** continuava mandando: bancada 0.95.0
  apresentando o token do **pacote** contra o **registro novo** no central (**7 019 recusas** de 29/12 18:53:29
  a 30/12 14:33:25); notebook com o token descasando da licença `…7UBN` e a retomada não fechando.
- **Conserto (F15/RN-64..RN-68):** token de origem **`pacote` nunca é credencial** (marcado em
  `ferramentas.carregar_ambiente`; o boot retoma pela chave); o **401 descarta** o token (ambiente **e** arquivo —
  `gravar_ambiente(..., remover=…)`) e **repete a mesma entrega** com o retomado; no terra, o cache velho é
  descartado e retomado **na mesma rodada** (uma sonda por minuto), então o cache velho **não veta nem atrasa**;
  a recusa repetida vira **alerta nomeado** (`recusas_contagem` + `api.alerta_de_entrega()`, exposto no
  `/api/bordo` e na tela do terra com a **ação que resolve**); o **portão do build** recusa pacote com
  `LECSOR_TOKEN_INGESTAO`/`LECSOR_EMBARCACAO`/`LECSOR_TOKEN_ORIGEM`. Nada de valor de token em tela/log/auditoria.
- **Prova `test-107`**: **vermelho** em `cb2a30e` e **verde** no conserto — (A) token do pacote recusado e a
  retomada aceita; (B) 401 descarta (ambiente + arquivo) e a mesma entrega passa; (C) rotação: o velho recusado
  com causa nomeada e o cache velho do terra **não veta** quem tem o vigente; (D) alerta nomeado com contagem,
  desde e ação, sem valor de token; (E) portão do build filtra e recusa.
- **Bump/build/release (F15) — v0.105.0 CONTAMINADA, não serve para aceite nem para instalação nova**: bump
  **0.105.0** (`VERSION`, `desktop/package.json`, `VERSOES_PUBLICADAS` e `NOTAS["0.105.0"]`), suíte da área
  **OK** (274 s), commit `81e0b86`; build original dos quatro artefatos (`RC_INST=0` / `RC_TL=0` / `RC_TW=0`) —
  `LECSOR-0.105.0-x64.exe` **172.162.796 B**, `LECSOR-Terra-0.105.0-x64.exe` **172.162.537 B**,
  `lecsor-terra-0.105.0-linux-amd64.tar.gz` **182.430.670 B**, `lecsor-terra-0.105.0-windows.zip`
  **138.759.996 B**; **release `v0.105.0` id `504141981`** publicada com 4 assets casando com o local.
  Verificação no pacote: `VERSION` = **0.105.0** nos dois formatos do terra, **nenhum `ambiente.json`** no
  `.tar.gz` nem no `.zip` (o pacote nasce sem token) e os símbolos da F15 presentes (`alerta_de_entrega`,
  `recusas_contagem`, `_ULTIMA_RETOMADA_POR_RECUSA`, `LECSOR_TOKEN_ORIGEM`, `_descartar_token_recusado`).
  **Depois disso** o guard do `_token_do_bordo` (o registro local é autoritativo ⇒ `not do_registro`, commit
  `d1ee608`) entrou como `81e0b86..d1ee608` e os assets da 0.105.0 começaram a ser recriados — **troca de asset
  por baixo da mesma versão, proibida** (regra do dono desde 22/12: correção nova é versão nova). Medido no
  ato da interrupção: `v0.105.0` no ar com **3 assets** (exe, terra-exe e tar.gz reconstruídos,
  `digest = sha256 local` nos três) e o **`.zip` do Windows ausente** (o asset antigo foi apagado e o envio
  interrompido). Dono já havia instalado a 0.105.0 no notebook e no Servidor 2 a partir dos assets
  **originais** ⇒ existem duas "0.105.0" diferentes ⇒ **a v0.105.0 fica declarada contaminada/mista: não serve
  para aceite e não é instalada de novo em ninguém**.
- **Decisão do dono (30/12 13:19) — a entrega do F15 vai na `v0.106.0`**: bump a partir do HEAD `d1ee608` com o
  **mesmo conteúdo** da F15 (`04d6a7b` + `d1ee608`; `test-107` vermelho em `cb2a30e` → verde; suíte da área
  093..107 OK), build único, **release nova `v0.106.0` com 4 assets** e `digest GitHub = sha256 local`
  declarado no commit de release. Publicada, **nenhum asset da 0.106.0 é trocado** — correção posterior é
  **0.107.0**. Se algum arquivo mudar além do bump/roadmap, a 0.106.0 deixa de ser só renumeração: declarar o
  que mudou e rodar a prova de novo.
- **Por que o bordo 0.95.0 precisa de release (medido, `arquivo:linha`)**: no commit do 0.95.0 (`f989e18`)
  `ground/agente_de_ordens.py` tem **0** ocorrência de `retomar_token_da_licenca`/`_retomar_token_pela_chave`
  e **0** de `token_pode_valer_aqui` (o mesmo em `ground/api.py` e `ground/ferramentas.py`); no HEAD
  (0.105.0) são 6/7 retomadas e 2/11 descartes. O app 0.95.0 **nunca retoma nem descarta** o token — não se
  cura sozinho; a bancada só volta com o app novo instalado.
- **Pendente (só com `aprovado`)**: deploy do central com `scratch/deploy-075-f15/` (scripts prontos, LF,
  `bash -n` OK) e a instalação da **0.106.0** no **Servidor 2** e na **bancada** para o aceite (§3.8).
- **Validação desta versão (ordem do dono 15:38 — ATALHO)**: a 0.106.0 se valida pela **suíte da área** (093..107
  verde, 30/12 15:47, 297 s) e pelo **`test-107` vermelho em `cb2a30e` → verde no HEAD**, como fecharam F11–F15.
  A comparação **completa base `cb2a30e` × HEAD, por nome de teste**, foi interrompida por ordem do dono e fica
  como **dívida nomeada**, a rodar **depois da release**, em paralelo, com **log preservado** e resultado
  reportado em 30/12 à noite; **regressão nova fora da área do 075 = 0.107.0** (nenhum asset é trocado depois
  de publicada).
- **Medido antes da interrupção**: a suíte completa rodada no turno anterior deu **FAILED com 38 falhas** em
  3139 s (`python -m unittest discover -s tests -p 'suite.py' -t .`) — log **não** preservado; nomes não
  diagnosticados (é exatamente o que a dívida acima vai fechar).
- **Push** (ordem do dono, 30/12): `e3c98a4` aprovado e enviado; o plano de escopo do passo está em
  `.hermes/plans/2026-12-30-075-f15-publicacao-0.106.0.md`.
- **Release `v0.106.0` (id `504375147`, `draft: false`) — publicada em 30/12, 4 assets, `digest GitHub =
  sha256 local` nos quatro** (medido por `scratch/verifica-release-106.py`):
  `LECSOR-0.106.0-x64.exe` **172.162.904 B** `ffa0ef94a3d6701cdafffb9b049f818d5e76603b81771b9a2b56cd217faa5c6f`;
  `LECSOR-Terra-0.106.0-x64.exe` **172.162.603 B** `3fe841fc394c23d93602e9846f208d69f2107479f723b02757d788f21e08b905`;
  `lecsor-terra-0.106.0-linux-amd64.tar.gz` **182.431.300 B** `f87e4cfb0488761103fe4773b341ab397409ab323866dd551dc49180d72ded54`;
  `lecsor-terra-0.106.0-windows.zip` **138.760.001 B** `9acefa84d2baa41dab029a602f687f0652a6340098f0b02ecbbe7cddeda76c03`.
  Verificação no pacote: `VERSION` = **0.106.0** no `.tar.gz` e no `.zip`, **nenhum `ambiente.json`** em
  nenhum dos dois e os símbolos da F15 presentes. **Nenhum asset da 0.106.0 é trocado depois de publicada.**
- **Efeito colateral medido no ato da publicação**: o `tools/publicar-releases.py` percorre também as versões
  antigas e **devolveu o `.zip` que faltava à `v0.105.0`** (`-> 201`, 87 s) — a 0.105.0 ficou de novo com 4
  assets, agora todos do build reconstruído (digest = sha256 local). Ela **segue contaminada** (o dono instalou
  os assets originais) e **não serve para aceite nem para instalação nova**; nada foi tocado nela depois disso.


## F16 — O BORDO DO NOTEBOOK VOLTA A REPORTAR (30/12/2026, madrugada)

**Defeito (medido pelo dono e pelo Muse, ~16:22, tudo na 0.106.0; diagnóstico aceito por escrito às ~20:32)**:
o bordo do notebook NUNCA reportou ao terra anunciado do Servidor 2 — `/api/saude` do terra com
`tentativas={}` e `ultimo=""`; tela do terra, seção 2: *"mudo_s — este computador de captura nunca
reportou"*; bordo com "agente de ordens sem sinal" e radar DESLIGADO. **O defeito era do BORDO, não do
terra** (o terra estava de pé, com o alvo certo `http://10.10.100.25:8765`).

**Três causas medidas em `arquivo:linha`** (não presunção):
1. **Radar desligado = CONFIGURAÇÃO**: o gravador só sobe com `LECSOR_GRAVACAO_CONTINUA=1`
   (`desktop/servidor.js:275-283`; `gravacao-continua.log`: *"DESLIGADA (o admin liga com
   LECSOR_GRAVACAO_CONTINUA=1)"*) e nenhuma câmera marcada como radar de óleo
   (`embarcacoes.radar_fonte` vazio). Não é correção de código: é passo de preparação do teste.
2. **Agente de ordens sem sinal = portão velho do SUBIDOR**: `desktop/servidor.js:253` só subia
   `ground/agente_de_ordens.py` com `LECSOR_TOKEN_INGESTAO` vindo do PACOTE; depois da F15 o token é
   RETOMADO pela chave (medido no log do bordo: *"[api] bordo: token de ingestao retomado pela chave
   (Bancada testes 2, fonte diretorio)"*). Resultado medido: **só o `api.py` no ar** — nenhum
   `agente_de_ordens.py`. *Mesma raiz da 0.105.0*, como o dono suspeitava.
3. **A identidade IMPEDIA a entrega**: `ground/varredura_do_bordo.py:117` (0.106.0) abortava a varredura
   quando a embarcação da licença não existia no banco local — medido no log do bordo, 2×: *"a embarcacao
   'Bancada testes 2' do pacote nao existe no banco desta maquina"*. A licença diz `Bancada testes 2`
   (**nome** `Notebook`) e o banco local só tinha `bancada`/`psv-exemplo`. Sem varredura não há cadastro
   publicado — logo o terra nunca recebe tentativa nenhuma.

**Correções (versão nova 0.107.0 — nada de asset trocado)**:
- `ground/varredura_do_bordo.py`: função nova `_adotar_embarcacao_da_licenca` — a embarcação da PRÓPRIA
  licença entra no banco local (id/nome/cliente da licença, com auditoria `embarcacao_da_licenca_adotada`)
  em vez de abortar; embarcação PEDIDA divergente da licença continua RECUSADA com causa nomeada.
- `desktop/servidor.js`: `licencaAtiva(env)` — o agente de ordens sobe com a máquina ATIVADA (licença
  guardada), sem exigir token do pacote; sem licença E sem token o motivo aparece na tela.
- Radar: ligar `LECSOR_GRAVACAO_CONTINUA=1` e marcar a câmera de radar de óleo — passo do ambiente de teste.

**Prova (regressão permanente)**: `tests/test-108-a-embarcacao-da-licenca-entra-e-o-agente-sobe.py`
**VERMELHO no código da 0.106.0 (9 falhas)** → **VERDE com a correção (0 falhas, rc=0)**, medido em
30/12/2026. Cobre: varredura adota a embarcação da licença e publica as câmeras; recusa da embarcação
pedida divergente; subidor sobe o agente sem token de pacote.

**Separação obrigatória (não misturar)**: as recusas `bancada → licenca bancada` no central são do OUTRO
pareamento (bordo da bancada 0.95.0 → central, token velho) — em 30/12 o Muse instalou a 0.106.0 na
bancada e as recusas congelaram (422, última 17:21:42). Este defeito é do bordo do notebook.

**Aceite final (regra da frente, não negociável)**: entrega aceita + sinal contínuo ≥5 min medido nas
máquinas do dono, com foto das duas telas com a versão no cabeçalho; **install-over é a aceitação** (a
0.107.0 instalada por cima na pasta de instalação, com `hd-escolha.json` apontando para a pasta do app
instalado que está rodando e o acervo preservado). Instalação nas pontas: ato do dono/Muse.
