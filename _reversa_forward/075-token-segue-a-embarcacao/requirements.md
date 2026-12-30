# 075 — D15: o token de ingestão segue a EMBARCAÇÃO (não o arquivo que veio no pacote)

**Rodada:** 075 · **feature-id:** 075 · **slug:** token-segue-a-embarcacao
**Fonte:** ordem do dono de 29/12/2026 (verbatim abaixo) retomando o plano de 23/12
(`_reversa_forward/073-instalador-do-terra-windows/plano-token-segue-a-embarcacao.md`) e a medição do aceite da
0.87.3 (`.../evidencia/d15-token-de-ingestao-nas-instalacoes-migradas-23-12.md`).

## 1. Pedido (verbatim do dono, 29/12/2026)

> "D15 — token de ingestão segue a embarcação: Defeito: no aceite do terra físico, bordo gera medida e entrega,
> Servidor 2 responde 401 por token com a mesma licença nos dois lados; terra aceita o token que veio dentro do
> pacote e recusa o token da embarcação da licença; front preso em BORDO NUNCA VISTO. Plano já desenhado em 23/12,
> retomar dele: não adotar token de outra embarcação e retomar pela chave com sinal na tela; 401 dispara retomada
> do token e nova tentativa da mesma entrega; instalador sai sem token e sem embarcação embutidos, com portão no
> build; telas nomeiam o descasamento; prova vermelha em instalação migrada e verde com entrega 200 e front BORDO
> CONECTADO. Incluir rotação do token da bancada, porque quem baixa o instalador leva essa credencial. Valor de
> token nunca em chat, log ou memória. Aceite só na tela do Servidor 2; se ele seguir fora do ar, declarar o
> bloqueio medido e parar no gate, sem declarar fechado."
> — ordem de 29/12/2026, sobre a bancada gravando na 0.95.0 com aceite aprovado.

## 2. Estado atual, MEDIDO

| # | Fato medido | Onde |
|---|---|---|
| 1 | A régua que aceita a entrega do bordo compara **só o token** com o `LECSOR_TOKEN_INGESTAO` do **env desta máquina**; **nunca** olha a embarcação | `ground/api.py:5496-5504` (`_token_do_bordo`) |
| 2 | O token de ingestão nasce **uma vez por embarcação** no diretório (`tokens_ingestao`, PK `embarcacao_id`) e é **o MESMO para sempre** para aquela embarcação | `ground/api.py:643-670` (`token_de_ingestao_da_chave`) |
| 3 | O pacote do **PC de captura** leva o `ambiente.json` (Supabase + token de ingestão + embarcação) **para dentro do instalador** | `desktop/construir-instaladores.sh:31-45` (`leva_ambiente=1` ⇒ `cp ./ambiente.json ../ground/ambiente.json`) |
| 4 | No `desktop/ambiente.json` deste repo o token embarcado é da embarcação **`bancada`** (valor do token: **nunca citado**; o arquivo é fora do git por `.gitignore:70-72`) | `desktop/ambiente.json:4-5` |
| 5 | A leitura do ambiente preenche **qualquer** chave que esteja **vazia** — não compara embarcação | `ground/ferramentas.py:148-152` (`carregar_ambiente`) |
| 6 | No boot, o token só é provisionado **quando está vazio** — token do pacote nunca é reconciliado | `ground/api.py:788-812` |
| 7 | A embarcação DESTA máquina é a **da licença** quando existe, senão a do pacote | `ground/licenca.py:410-419` (`embarcacao()`) |
| 8 | Na **ativação pela chave** o token entra no env e no arquivo **com a embarcação da licença** | `ground/api.py:10224-10247` |
| 9 | Na entrega, o 401 (e a conexão recusada) curam **só o ENDEREÇO** no diretório; **ninguém** retoma o token | `ground/agente_de_ordens.py:1147-1207` (`enviar_saude`) |
| 10 | A tela do bordo publica só `token.presente` (**booleano**) — não nomeia a embarcação nem o descasamento | `ground/api.py:10139` |
| 11 | O pacote do **terra** já sai SEM `ambiente.json`/`licenca.json` (remove no build) | `desktop/construir-instalador-terra.sh:47` · `desktop/construir-instalador-terra-windows.sh:52` |
| 12 | **Servidor 2 fora do ar hoje**: `curl -m 8 http://10.10.100.63:8765/` ⇒ `http 000` (medido 29/12/2026) | prova deste turno |

### 2.1 Causa-raiz (medida)

O token é **por embarcação** (fato 2) e a **régua de aceitação é o env da máquina** (fato 1): um token de **outra**
embarcação — o que o instalador distribui (fatos 3-4) — passa a valer como se fosse o desta; e o 401 não faz
ninguém reconciliar (fato 9). Resultado: **lado terra e lado bordo da MESMA licença podem ter tokens de
embarcações diferentes** — o terra aceita o do pacote (`bancada`) e recusa o da licença (`7UBN` / `Bancada testes
2`), o front fica preso em **BORDO NUNCA VISTO**. Medido no aceite da 0.87.3 (embarcação `bancada` ⇒ **200**;
embarcação da licença ⇒ **401**).

### 2.2 Peça que o plano de 23/12 não cobria (achado desta retomada)

O plano de 23/12 corrigia o **bordo** (não adotar token alheio, retomar pela chave) e a **tela**. Falta o **lado
terra**: a régua `_token_do_bordo` (`api.py:5496-5504`) usa o env do terra, que é justamente onde o token do
pacote (`bancada`) ficou — enquanto ela não descartar o token de outra embarcação e **retomar o da própria licença
pela chave**, o terra continua aceitando o token errado e recusando o certo. **Consertar só o bordo não fecha a
D15.**

## 3. Aceite (o que fecha)

1. **Vermelho** — instalação MIGRADA com `ambiente.json` de **outra** embarcação (`bancada`) e licença `7UBN`: o
   terra de prova responde **401** e o front fica `nunca_visto` (o defeito do dono, reproduzido por prova).
2. **Verde** — com o token da embarcação **da licença**: entrega **200**, sinal gravado, front **BORDO
   CONECTADO** com último sinal.
3. O caminho **401 → retoma o token pela chave → nova tentativa da MESMA entrega** provado ponta a ponta num
   servidor de prova que recusa **uma vez** e aceita depois da retomada.
4. O instalador do PC de captura sai **sem** `LECSOR_TOKEN_INGESTAO` e **sem** `LECSOR_EMBARCACAO`, com **portão
   no build** que **falha** se o `ambiente.json` empacotado levar token de ingestão.
5. As telas **nomeiam** o descasamento (a embarcação do token × a da licença) — nada de 401 mudo.
6. **Rotação** do token da bancada: depois do portão no build, o token que o instalador distribuiu **deixa de
   valer**.
7. **Aceite na tela do Servidor 2** com as duas câmeras gravando. **Servidor 2 fora do ar (fato 12) ⇒ paro no
   gate, declaro o bloqueio medido e NÃO declaro fechado.**

### 3.1 Critério de pronto NUMÉRICO (proposta; números fecham com o dono)

| Alvo | Número |
|---|---|
| Prova nova | `tests/test-089-*.py`: **≥1 falha nomeada** na árvore do HEAD (0.95.0) e **0 falhas** na corrigida |
| Portão do build | **0** `LECSOR_TOKEN_INGESTAO` dentro do pacote; o portão **barra** (rc≠0) com o `ambiente.json` de hoje e **passa** com o filtrado |
| Regressão da área | `test-080..090` com os **mesmos vermelhos** do HEAD (0 novos, comparados por NOME) |
| Aceite de campo | **1** entrega `200` + front **BORDO CONECTADO** na tela do Servidor 2 |
| Segredo | **0** valor de token em chat, log, memória ou artefato do Reversa |
| Rotação | **0** token da bancada válido depois da rotação (o antigo ⇒ 401) |

### 3.2 Defeito medido nesta rodada (aceite da `v0.96.0`, 29/12/2026 14:06–14:11 — Servidor 2, terra 0.96.0)

Relato do dono, verbatim: *"trocar a chave do terra para a chave da embarcação bancada falha duas vezes com
«nao falei com o lado terra (TimeoutError)». No mesmo minuto, o navegador da mesma máquina abre
`http://187.127.60.250:8085` e carrega o painel central, e Muse mediu `/api/saude` da VPS respondendo 200 em 1,6 s
de fora. Rede da máquina e central estão de pé; o timeout é do app."*

| # | Defeito | Medição que o sustenta | Estado |
|---|---|---|---|
| 7.1 | A troca de chave valida contra o **endereço errado**: o POST vai para o endereço que veio **dentro da chave nova** (e, sem ele, o `endereco` gravado na licença) — não para o **servidor central/diretório** (RN-22) | `ground/api.py:10579-10580` (`pedir_ao_terra("/api/licenca/ativar", …)` **sem `base`**) → `ground/licenca.py:543` → `base_do_terra()` `licenca.py:502-518` → `endereco_do_terra()` `licenca.py:249-254`; a regra RN-22 existe e é usada na retomada do token (`endereco_do_diretorio`, `api.py:793-802`, usado em `api.py:824,835`) | **corrigido** — `_validar_chave_no_central` fala com `endereco_do_diretorio(lic)` / `base_do_lado_terra()` (F7.1) |
| 7.2 | Nada **re-resolve** antes de desistir: o fantasma `.63:8085` já tem cura no boot do bordo (`curar_o_bordo_no_boot`, `api.py:863-910`, D9/RN-25) e no boot do terra, mas a **troca de chave não passa por nenhuma** | `api.py:10561-10580` não chama `curar_endereco_do_terra` nem `base_do_terra(revalidar=True)` | **corrigido** — o endereço que não atende leva à tentativa do **outro endereço do central** (o do ambiente), com as duas tentativas declaradas (F7.2; `curar_endereco_do_terra` **não** é usado: ele cura o endereço do **terra**, não o do central — medido na fonte) |
| 7.3 | O timeout da validação é **15 s** e não é declarado na tela | default de `pedir_ao_terra` (`ground/licenca.py:532`), chamado sem `segundos` em `api.py:10579` | **corrigido** — teto explícito `TETO_CENTRAL_S = 15` por tentativa, e o tempo de cada tentativa vai na resposta e na mensagem (F7.1/F7.3/F7.5) |
| 7.4 | A tela diz **"lado terra"** para o servidor central e não diz o endereço tentado nem o motivo medido — o dono estava NO terra e leu a mensagem como defeito dele | `ground/licenca.py:558` (`f"nao falei com o lado terra ({type(e).__name__})"`, sem endereço) | **corrigido** — a mensagem da troca passa a dizer `SERVIDOR CENTRAL` + endereço + segundos + motivo; a expressão "lado terra" sai da mensagem; o texto de caminho da tela vira "Falando com o servidor central…" (F7.3) |
| 7.5 | **NÃO é** a central lenta, **NÃO é** a rede da máquina: medido de fora — `187.127.60.250:8085` `/api/saude` **200 em 0,07 s** (`/api/licenca` 200 em 0,06 s; `POST /api/licenca/ativar` **404 em 0,20 s**; `POST /api/licenca/trocar` 403 em 0,09 s; a central é a **0.89.0** e **não expõe** `/api/licenca/ativar`); e `10.10.100.63:8085`/`:8765` ⇒ **http 000**, connect pendurando 6–8 s, enquanto `10.10.100.25:8765` responde **200** | `curl` desta bancada, 29/12/2026 | medido — **e é o bloqueio do aceite**: com a validação agora indo para o central, a central **precisa ter a rota** `POST /api/licenca/ativar` (a 0.89.0 responde 404 em 0,20 s) |
| 7.6 | A prova do defeito e do conserto | `tests/test-090-troca-de-chave-fala-com-o-servidor-central.py` — **código antigo: 14 falhas** (caso A: `http 502 em 15.0s`, `"nao falei com o lado terra"`); **com o conserto: tudo passou**, troca validada no central em **0,1 s** | **corrigido e provado** |

**Estado da D15 na instalação do dono (medido agora, 0.96.0):** `/api/licenca` ⇒ `ativada=true`, `7UBN`,
`endereco=http://10.10.100.25:8765`, `terra_id=servidor-2`, `diretorio=http://187.127.60.250:8085`;
`/terra/dados` ⇒ **`bordo.estado = conectado`** — a entrega do bordo está aceita (a D15 funcionou).

### 3.3 Defeito medido no aceite de 29/12/2026 15:56 (Servidor 2, terra 0.97.0 recém-instalado) — a TELA MISTURA OS DOIS BORDOS

Relato do dono (verbatim, 15:56): *"parece que ele está misturando os dois bordos"*. Toda linha abaixo foi
MEDIDA na instalação dele (`curl` em `http://10.10.100.25:8765`, 29/12 15:59-16:00) e/ou lida no código.

| # | defeito | medição que o sustenta | estado |
|---|---|---|---|
| 8.1 ✅ | A tela lê os blocos 3 (câmeras/radar), 4 (conexão/terras) e 6 (recusas) de OUTRA instalação, e 1/2/5 desta | `ground/api.py:9798-9810` — a lista `propria` cobre só `/api/licenca`,`/api/saude`,`/api/sistema`,`/api/bordo/serie`,`/api/saude-do-bordo` (+`eh_escopo`=`/api/frota-resumo`); **todo o resto vai para `self._base_do_lado_terra()`**; medido: `/terra/dados` devolve `identidade.servidor_central=http://187.127.60.250:8085` (a licença desta máquina traz `diretorio=187.127.60.250:8085`) | corrigido |
| 8.2 ✅ | "Cam1 sem gravação" com o bordo gravando | a coluna *Gravando (bordo)* sai de `estado_bordo WHERE camera_id=<fluxo_id>` do banco LIDO (`ground/api.py:7094-7131`), casada por `fluxo_id`; Muse mediu no bordo `Cam1 gravando=True, Radar de Óleo gravando=True, 2.943 blocos` no mesmo minuto | corrigido |
| 8.3 ✅ | Dois radares na grade onde o bordo tem um | `ground/front_do_terra.py:203` busca `/api/embarcacoes/radar` **sem** a embarcação e `:234-238` acrescenta uma linha genérica "Radar" ("o bordo é quem grava o radar") somada à câmera de tipo radar já listada | corrigido |
| 8.4 ✅ | `mudo_s` contradiz o retrato na MESMA resposta | medido: `/terra/dados` devolveu `bordo.estado=sem_sinal`, `ultimo_sinal=29/12 15:53` **e** `problemas=[{sinal:mudo_s, o_que_fazer:"este computador de captura nunca reportou"}]`; o texto é fixo em `ground/api.py:3953` (idade ausente) e `:3938` | corrigido |
| 8.5 ✅ | Card 2 diz "nenhum equipamento do bordo reportou ainda" com o selo no ar | medido na mesma resposta: `equipamento=DESKTOP-78DSH57` + `equipamentos: []`; `ground/front_do_terra.py:442-458` escreve o vazio quando `saude.equipamentos` está vazio, sem olhar `b.estado`/retrato | corrigido |
| 8.6 ✅ | Faixa "N recusa(s) registrada(s) na auditoria" sem quem/quando/solução | `ground/front_do_terra.py:512` conta `recusas`, que vêm de `/api/auditoria` (`:284-294`) — rota lida no lado terra (8.1); a recusa NOMEADA existe em `ground/api.py:737-752` (`ultima_recusa_de_entrega`) e não entra na faixa | corrigido |
| 8.7 ✅ | "Este terra: vps-principal" numa máquina `servidor-2`, e o endereço anunciado trocado | `ground/front_do_terra.py:429-432` desenha `terra_id`/`endereco` do payload da licença; medido: `/api/licenca` = `terra_id:"vps-principal"`, `endereco:"http://187.127.60.250:8085"` (o central) e `maquina:"DESKTOP-83326N1-50f06fba"` — o rótulo *"Endereço anunciado (onde o bordo entrega)"* mostra o endereço do CENTRAL | corrigido |
| 8.8 (frente própria: RN-42) | O bordo entrega no CENTRAL; o terra local fica sem sinal (o aceite de 15:53 não se sustenta) | `ground/agente_de_ordens.py:117,1285,1331` (base da rodada) + cura `:1247-1270` (pergunta ao DIRETÓRIO); dono mediu (Muse, 15:56:44) `lado_terra=http://187.127.60.250:8085` no bordo; esta instalação mediu `ultimo_sinal=15:53` e **nada depois** | corrigido |
| 8.9 ✅ (RN-44) | Recusas crescendo 2→10 na faixa | `registrar_recusa_de_entrega` (`ground/api.py:712-734`) insere uma linha por entrega recusada e `auditar(None,"entrega_recusada",…)`; a entrega roda por rodada (`agente_de_ordens.py:1283-1284`) | corrigido |

**Natureza do defeito:** não é (só) um bug de desenho — é a **tela desenhar duas origens diferentes** (o retrato
local e o cadastro do diretório) como se fossem uma só instalação. A regra de negócio nova é: *a tela do terra
mostra UM bordo — o da embarcação da CHAVE — com estado medido onde o dado existe, sem contradição entre
blocos*.

### 3.4 Defeito medido no adendo de 16:01 — a grade ao vivo mostra DUAS embarcações e a chave de isolamento não é uma só

| # | defeito | medição que o sustenta | estado |
|---|---|---|---|
| 8.10 ✅ | A grade ao vivo lista fluxos de DUAS embarcações, incluindo `vivo-standby-1901` (da Notebook) "conectando" sem ninguém assistindo | `ground/api.py:7076-7081`: sem o parâmetro `embarcacao=` a consulta é `SELECT * FROM cameras WHERE ativo=1` (**todas** as embarcações) e `:7136-7145` acrescenta todo fluxo do mediamtx SEM cadastro (`fluxo:<nome> (no ar, sem cadastro)`) quando o papel é admin; o front chama `/api/cameras` do lado terra | corrigido |
| 8.11 ✅ | O segundo "Radar" é o radar da PRIMEIRA embarcação da tabela | `ground/api.py:6074-6084`: `/api/embarcacoes/radar` **sem** `embarcacao_id` faz `embarcacao_id = embarcacoes[0]["id"]` (a primeira por NOME); `ground/front_do_terra.py:203` chama sem o parâmetro | corrigido |
| 8.12 ✅ | A tela não declara de quem é cada linha | nenhum bloco do front escreve a embarcação/equipamento de origem da linha (`ground/front_do_terra.py:470-478` desenha nome/tipo/gravando/transmitindo, sem a origem) | corrigido |

**Chave de isolamento — MEDIDA (uma linha por chave que o produto usa hoje):**

| o que | chave de isolamento usada HOJE | arquivo:linha |
|---|---|---|
| grade de câmeras | **embarcação só** (`embarcacao_id IN (…)`); **sem parâmetro = todas** | `ground/api.py:7076-7081` |
| fluxos "no ar, sem cadastro" | **nenhuma** (só quando admin e sem parâmetro) | `ground/api.py:7136-7145` |
| radar | **embarcação só**; sem parâmetro = **primeira da tabela** | `ground/api.py:6074-6084` |
| bordo / equipamentos | **embarcação + equipamento (uid)** | `ground/front_do_terra.py:121-127` |
| "Gravando (bordo)" | **fluxo_id** (câmera) no banco LIDO | `ground/api.py:7094-7097` |
| recusa de entrega | **embarcação** (`apresentada` × `da_licenca`) na tabela LOCAL | `ground/api.py:707-709,737-752` |

**Regra de negócio nova (RN-41, proposta — fecha com o dono):** a tela do terra isola por **embarcação da
chave + equipamento (uid do bordo)**, e o `fluxo_id` só casa câmera DENTRO dessa embarcação; linha sem
embarcação/equipamento de origem declarada **não é desenhada** — ou é desenhada com a origem escrita nela.

### 3.5 Regras fechadas pelo dono em 29/12/2026 (Fase 8)

- **RN-41** (chave de isolamento) — a tela isola por **embarcação da chave + equipamento (uid do bordo)**; o
  `fluxo_id` só casa câmera DENTRO dessa embarcação; linha sem origem não é desenhada.
- **RN-42** (entrega) — o bordo entrega no **terra local anunciado da própria embarcação** e **cai para o
  diretório** quando não há terra anunciado dela. *"é o sentido do terra físico"*.
- **RN-43** (conflito de cadastro) — quando o diretório apontar a mesma embarcação para outro terra, a tela
  **declara o conflito, nunca ignora**.
- **RN-44** (recusa) — a recusa **resolve quando a entrega seguinte é aceita** (sai da faixa nesse momento).
- **RN-45** (identidade) — a tela mostra o **nome e a identidade DESTA máquina**, nunca o que veio dentro da
  chave (`terra_id` da chave não é desenhado como se fosse desta instalação).

**Critério de pronto fechado (números do dono = os propostos):** 0 câmera de outra embarcação/equipamento na
grade · 0 fluxo sem cadastro de outra máquina sem origem declarada · 1 radar por radar físico · 0 frase
contraditória entre selo/card/`mudo_s` · 0 recusa sem nome e hora · ≥ 5 min de sinal contínuo no aceite ·
0 divergência de endereço entre os blocos 1 e 4.

## 4. Fora de escopo (declarado)

- Trocar o token desta instalação pelo de **outra** embarcação — a licença manda; nunca se adota token alheio.
- Formato da chave e `POST /api/diretorio/token` (contrato atual mantido).
- Qualquer **deploy na VPS** (só com a palavra do dono, depois do aceite).
- As dívidas **D-074-1..5** (frentes próprias, cada uma com o seu plano).

## 5. Dúvidas

1. **Rotação**: rota na tela do admin do diretório (rota nova, botão "rotacionar token da embarcação") ou por
   operação na bancada (limpar o registro e deixar a chave reemitir)? Quem aperta?
2. **Régua do terra**: continua **token-vs-env** reconciliado pela chave (mínimo, e resolve), ou a entrega passa a
   conferir a **embarcação do token** contra o diretório?
3. **Build**: eu libero as fases que tocam `desktop/construir-instaladores.sh` **sem** release (release só depois
   do aceite), ou o build entra só na fase final?
4. **Ordem das frentes**: confirmo **D15 → D-074-4/5 → D-074-1..3**?

### 3.6 Estado da correção (29/12/2026, madrugada) — o que está corrigido e o que NÃO está

**Corrigido e provado** (`tests/test-091-...py`: 4 falhas no código antigo → 0 com o conserto):

- 8.1/8.10 — `/api/auditoria` passa a ser lida NESTA instalação (`_buscar_do_lado_terra`), e câmeras/radar
  são SEMPRE escopados à embarcação DESTA licença (o front manda o parâmetro e o servidor injeta o escopo
  quando ele falta);
- 8.2 — a declaração de gravação desenhada é a DA EMBARCAÇÃO DESTA CÂMERA: a leitura filtra por embarcação e
  a entrega não sobrescreve mais a linha de outra embarcação (`ON CONFLICT … WHERE`);
- 8.3/8.11 — o radar é lido com o escopo desta licença e a linha genérica só entra quando não há câmera de
  radar cadastrada (um radar por radar físico);
- 8.4/8.5 — com retrato conhecido, "nunca reportou" sai do card (a idade medida é quem fala) e o card 2 não
  diz mais "nenhum equipamento reportou ainda" quando há retrato;
- 8.6/8.9 — a faixa conta as recusas DESTA instalação, nomeadas (quem → licença de quem, com hora
  formatada) e **resolvidas quando a entrega seguinte é aceita** (RN-44, `guardar_estado_real`);
- 8.7 — "Este terra" passa a ser a identidade DESTA máquina, com o valor da chave declarado ao lado quando
  diverge (RN-45 + RN-43: declarar, nunca ignorar).

**NÃO corrigido nesta frente (declarado, frente própria):** 8.8/RN-42 — o **bordo entregar no terra anunciado
da própria embarcação e cair para o diretório**: exige mudar a cadeia de anúncio/resolução
(`api.py:10472` anuncia com o `terra_id` da chave; `licenca.resolver_terra` compara o `terra_id` do payload da
chave com o do diretório), com prova própria contra o diretório + bordo + terra. E o nível **equipamento
(uid)** do RN-41 (dois bordos da MESMA embarcação) — hoje o isolamento implementado é por embarcação.

### 3.7 Adendo ao aceite da 0.98.0 (29/12/2026 16:46/16:47, tela do admin) — defeitos 9.1–9.4

Fotos do dono (admin 0.98.0): embarcação **Notebook — Bancada testes 2** com selo "sem retorno do bordo",
`vivo-standby-1901` **marcada para gravar** (só ela, "1 de 1 marcadas", "HD: sem medição"), varredura
**pedido: 2026-12-22T17:13:07+00:00 — aguardando o bordo**, "publicada LIGADA / bordo: aguardando",
"escolha publicada — aguardando o bordo", "o PC de captura ainda não mediu os discos desta máquina (sem
retrato de saúde)". Ordem do dono: *"câmera de bordo que não reporta mais não pode seguir marcada nem
aguardando sem declaração de idade e origem, e limpeza de cadastro de teste precisa de caminho nomeado com
backup, como a limpeza de 28/12."*

| # | defeito | medição (arquivo:linha) | estado |
|---|---|---|---|
| 9.1 | a câmera que não reporta mais segue MARCADA para gravar, e a marcação não diz quem marcou nem quando | `admin/admin.js:4512-4515` (`marcadasAgora` = `escolhidas.length ? escolhidas.includes(c.id) : c.tipo==='radar'` e o selo "N de M marcadas"); `:2758-2771` (`marcadas` nasce com TODAS as câmeras quando nada foi publicado) | corrigido 29/12 |
| 9.2 | varredura pedida em **22/12** segue "aguardando o bordo" sem IDADE (4 dias) e sem ORIGEM | `admin/admin.js:4391-4395` (nota imprime o ISO cru `pedidoVarrer.valor` + ' — aguardando o bordo'); o pedido é da EMBARCAÇÃO (`ground/api.py:2756-2758`) | corrigido 29/12 |
| 9.3 | "bordo: aguardando" / "escolha publicada — aguardando o bordo" / selo "sem retorno do bordo" sem idade | `admin/admin.js:4435`, `:4628-4629`, `:3086` (`tomDaCamera` devolve 'sem retorno do bordo') | corrigido 29/12 |
| 9.4 | a limpeza do cadastro de teste não tem caminho NOMEADO na tela (com backup), como a de 28/12 | roteiros que já existem: `tools/limpar-cameras-teste.py` (backup CONSISTENTE por `sqlite3.backup` → `pipeline.db.antes-limpeza`; aplica com `--aplicar`) e `tools/limpar-dados-de-teste.py` (seco por padrão; `--confirmar` + linha na auditoria `dados_de_teste_apagados`). Precedente registrado: `_reversa_forward/074-.../evidencia/28-12-medicoes-do-dono-vivo-suite-e-chave.md §1` | corrigido 29/12 |

**RN-46..RN-49 (FECHADAS pelo dono em 29/12/2026 — respostas 12–15):**

- **RN-46** — a marcação FICA, declarando a idade e a origem — *"cair sozinha apaga intenção do operador
  sem ele saber"*. A marcação veio PUBLICADA (origem nomeada) ou é declarada como o padrão da instalação, e a
  linha diz a idade do último retrato da câmera (ou "nunca reportou").
- **RN-47** — toda pendência declara **idade** (desde o carimbo do pedido, em segundos, declarada pelo
  servidor) e **origem** (o usuário do admin E a máquina, os dois nomeados); a **varredura EXPIRA** passado o teto
  de 24 h (`TETO_PENDENCIA_S`) — *"pedido de 4 dias esperando bordo que não vem é ruído, não pendência"*.
- **RN-48** — o cadastro de teste tem caminho NOMEADO com **botão no admin** (`POST /api/limpeza-de-teste`),
  backup CONSISTENTE antes (`sqlite3.backup` → `pipeline.db.antes-limpeza-<carimbo>`) e linha na auditoria
  (`dados_de_teste_apagados`); nasce em SECO — *"roteiro solto é semi-automatização pela tua mão"*.
- **RN-49** — a limpeza nunca é automática nem por tempo: só por decisão declarada, com backup nomeado e
  auditoria.

**Números do aceite desta fase:** 0 câmera marcada sem idade e origem da marcação; 0 pendência
("aguardando o bordo") sem idade e origem; 1 caminho nomeado de limpeza com backup consistente e linha de
auditoria; foto do admin.


**Provas da Fase 9 (29/12/2026):** `tests/test-092-a-pendencia-declara-idade-e-origem.py` — **21 FALHAS no código
anterior** (worktree `base-092` @ `5507f85`) e **0 no conserto**; suíte da área (`test-091*`, `test-092*`),
3 scripts, rc=0. Implementado: `ground/api.py` (`TETO_PENDENCIA_S`, `_idade_em_segundos`, `idade_s`/`pendente`/
`expirada` em `config_publicada`, `limpeza_de_teste` + rota `POST /api/limpeza-de-teste`) e `admin/admin.js`
(`idadeHumana`, `deQuemEQuando`, selo de silêncio com idade, nota da varredura com EXPIRADO, chips e linha de
HD com idade/origem, botão da limpeza).


### 3.8 **REGRA DA RODADA 075 (e das próximas) — registrada pelo dono em 29/12/2026 17:22, verbatim:**

> "preciso que o reversa me garanta isso"

O dono apresentou a regra assim (contexto medido: terra 0.99.0 no Servidor 2, grade de um bordo só, mas o
último retrato das 15:53 — há 87 min na foto das 17:21; o dia foi gasto em fases de tela (8 e 9) enquanto o
8.8/RN-42 — bordo entregar no terra anunciado da própria embarcação, caindo para o diretório — ficou
**declarado fora da frente**. *"Tela certa com dado velho não é aceite."*)

1. **Nenhuma fase fecha, e nenhuma release sai como "funcionou", sem o critério de pronto MEDIDO NA MÁQUINA
   REAL DO DONO:** sinal contínuo do bordo neste terra por **pelo menos 5 minutos**, último sinal sempre
   fresco, entrega aceita sem recusa nova, **foto da tela do dono**.
2. **Defeito que bloqueia o critério de pronto não pode ser declarado "fora da frente" para fechar fase:**
   ou entra na fase, ou a fase fica aberta declarando o bloqueio.
3. **Fatiar escopo aprovado sem a palavra do dono é proibido.**
4. **Prova em laboratório, suíte verde e deploy são ETAPAS, nunca veredito.** Veredito só com aceite medido.

**Consequência direta desta regra:** a frente da Fase 8 (tela do terra) e a da Fase 9 (pendência declara idade
e origem) foram publicadas, mas **o aceite da D15 NÃO FECHOU** — fica aberto, declarando o bloqueio medido
(último retrato de 15:53; o bordo entrega no servidor central e não no terra anunciado desta embarcação).
A próxima frente é o **8.8/RN-42 e só ele** (mais o nível equipamento/uid do RN-41 se for necessário para o
sinal fechar).


### 3.9 Fase 10 (8.8/RN-42) — a ordem do endereço de entrega do bordo: RN-51..RN-53 FECHADAS

**Respostas do dono (29/12/2026), verbatim:**

> 16: tenta o anunciado com backoff curto e só então cai para o diretório — cair na primeira falha faz o
> terra local nunca receber em rede instável
> 17: nomeia a instalação de destino também — tipo e endereço sem nome foi o que gerou a confusão de hoje
> 18: endereço de dentro da chave nunca entrega — foi ele o fantasma .63 que travou a troca de chave
> Aprovado: tenta o anunciado com backoff curto e cai pro diretório, caminho nomeia a instalação, endereço da
> chave nunca entrega

- **RN-51 — a ordem da entrega (dono, 29/12/2026).** O bordo entrega no **TERRA ANUNCIADO para a embarcação
  desta chave** (resolvido no diretório, com a identidade conferida — nunca o terra de outra embarcação);
  **sem anunciado, cai para o DIRETÓRIO**. O anunciado é tentado com **backoff curto**
  (`licenca.TENTATIVAS_DO_ANUNCIADO = 2`, `BACKOFF_DO_ANUNCIADO_S = 2.0`) antes da queda — cair na primeira
  falha faz o terra local nunca receber em rede instável. ✅ `ground/licenca.py:endereco_de_entrega`,
  `ground/agente_de_ordens.py:base_do_lado_terra/enviar_saude`.
- **RN-52 — a declaração nomeia a INSTALAÇÃO de destino (dono, 29/12/2026).** O caminho usado
  (`anunciado` | `cache` | `diretorio` | `instalacao`) e o **nome** da instalação de destino são declarados
  na tela dos DOIS lados. O bordo declara dentro do próprio retrato (`retrato.entrega`, `_declaracao_da_entrega`)
  — payload que ele já entrega — e a tela do terra lê daí (`front_do_terra._bordo`); a tela do bordo lê do seu
  estado (`bordo/index.html`, card de conexão). ✅
- **RN-53 — o endereço de dentro da chave NUNCA entrega (dono, 29/12/2026).** *"foi ele o fantasma .63 que
  travou a troca de chave"*. O endereço da chave não entra na conta de entrega nem como último recurso (na
  instalação antiga, sem diretório, vale o que a **instalação** declara — nunca o da chave). ✅
- **Offline**: com o diretório fora do ar vale o **último endereço ANUNCIADO já aprendido**
  (`terra_cache_endereco`) — caminho `cache`; sem ele, não há onde entregar e isso é DECLARADO (nada
  inventado). ✅

**Prova:** `tests/test-093-o-bordo-entrega-no-terra-anunciado.py` — **vermelho no código anterior (9 falhas)**
e **verde agora** (4 blocos: A o defeito do dono com entrega aceita 200 no anunciado, B a queda para o
diretório, C o endereço da chave nunca entrega, D o offline com o aprendido).

**Fora desta frente, declarado:** `base_do_terra()` (conferência da licença, repasse e as PERGUNTAS do bordo)
mantém a ordem D3 — a medir/propor depois, com o dono, se/quando essas falas também devem migrar para a mesma
ordem de entrega.


## 3.10 Fase 11 — a VERSÃO no cabeçalho das DUAS telas (dono, 30/12/2026 09:12–09:14)

**Defeito nomeado pelo dono (verbatim):** *"ele já pediu a versão estampada no cabeçalho e a tela do bordo do
notebook não mostra versão nenhuma — não dá para saber se ali roda 0.95.0 ou 0.100.0 depois de instalar por
cima. O terra mostra v0.100.0 no cabeçalho; o bordo tem que mostrar igual, sempre, nas duas telas."*

- **RN-54** — a tela do **bordo** estampa a versão no **cabeçalho**, igual à do terra. O número é o do app que
  está **RODANDO** (`saude.versao_app`, `app.getVersion()` do Electron via `LECSOR_VERSAO_APP`,
  `ground/saude_do_bordo.py:42-60`) — não o do instalador — porque é ele que responde "a instalação por cima
  trocou o executável ou o app aberto segurou a versão antiga?". Sem medida: "versão não informada".
- **RN-55** — as duas telas nomeiam a versão **sempre**; a ausência dela é declarada, nunca silenciosa.
- **Medição em arquivo:linha (antes):** terra estampa (`front_do_terra.py:410-414`, `:439`); bordo **não**
  (`bordo/index.html:211` + `pintarDashboardDoBordo()`, versão só no cartão de diagnóstico `:659`).
- **Prova:** `tests/test-094-o-cabecalho-do-bordo-estampa-a-versao.py` (vermelho antes, verde depois).

## 3.11 Fase 12 — a TROCA LEGÍTIMA DE EMBARCAÇÃO no terra (dono, 30/12/2026 09:50 — a foto da tela)

**Defeito medido pelo dono (verbatim):** *"A nova chave não foi aceita: nao falei com o SERVIDOR CENTRAL —
@url:`http://187.127.60.250:8085` em 0.0s: esta chave é de outra identidade: ela aponta para um terra
diferente desta máquina (teto de 15s por tentativa); a chave atual continua valendo"* — o dono digitou a chave
do pareamento do teste 2 (embarcação `Bancada testes 2` / *Notebook*) no terra do Servidor 2.

- **Causa medida (auditoria do diretório, 30/12 12:49:30, IP 189.1.136.122):**
  `licenca_recusada_no_terra | identidade esperada vps-principal x respondida servidor-2 (a180869295e54639)`.
  A recusa nasce **no servidor central** (`_assentar_no_terra`, `ground/api.py:10556`, rodado pelo diretório ao
  atender `POST /api/licenca/ativar`), que conferia a chave NOVA contra o `terra_id` **dele mesmo**
  (`conferir_terra_esperado`, `ground/licenca.py:685-688`) — a referência estava errada: a chave aponta
  exatamente para a máquina que pediu a troca (`servidor-2`).
- **RN-56 — a conferência de identidade da ATIVAÇÃO usa a identidade DESTA máquina, nunca a do diretório
  consigo mesmo.** A referência é o conjunto de identidades de terra da máquina que pede a troca
  (`LECSOR_TERRA_ID` + `licenca.json` + os ids do diretório apontados para o endereço que ela anuncia);
  `servidor-2` entre elas aceita a troca do teste 2. RN-45 (identidade da máquina,
  `DESKTOP-83326N1-50f06fba`) e `terra_id` (`servidor-2`) ficam **distinguidos** e a reativação na nova
  embarcação é **auditada** (`licenca_reativada_em_outra_embarcacao`, nomeando embarcação e terra de/para).
- **RN-57 — troca RECUSADA não conta uso na chave nova, e a tela declara a causa REAL do servidor central.**
  O uso passou a ser registrado só na ativação **aceita** (`deferir_uso` + `registrar_uso`, uma porta só);
  quando o central **responde e recusa**, a mensagem dele vai à tela como veio (`recusada_pelo_central`),
  nunca embrulhada como *"nao falei com o SERVIDOR CENTRAL"* (só quando ninguém atendeu).
- **Prova:** `tests/test-095-a-troca-legitima-de-embarcacao-no-terra.py` — **vermelho** no commit `5126ffa`
  (a TELA do terra responde `HTTP 403 — esta chave é de outra identidade: ela aponta para um terra diferente
  desta máquina`: a recusa da foto, reproduzida) e **verde** na árvore do conserto (HTTP 200, embarcação e
  terra gravados, uso contado uma vez, reativação auditada, chave de terra alheio recusada com a causa).
- **Fora desta frente:** o deploy do central na VPS (só com `aprovado`) e a troca da chave do Servidor 2 na
  tela (o dono).

## 3.12 Fase 13 — a IDENTIDADE DA TROCA vem do DIRETÓRIO (dono, 30/12/2026 10:45 — a segunda foto)

**Defeito medido pelo dono (verbatim):** *"A nova chave não foi aceita: esta chave é de outro terra: ela aponta
para servidor-2, e esta máquina é vps-principal — a chave atual continua valendo e nada foi desligado."* —
com o terra do Servidor 2 **já em v0.102.0** e o central em 0.102.0. O conserto da Fase 12 acertou o LUGAR
(a recusa saiu do diretório) e errou a REFERÊNCIA: `_identidades_de_terra()` lia o `terra_id` do **próprio
`licenca.json`** — que carrega a identidade **herdada da chave ANTIGA** (`vps-principal`, da embarcação
`bancada`) — e comparava a chave nova (`servidor-2`) com ela. A chave nova aponta exatamente para esta
máquina; quem vetava era a chave velha.

- **Medições (30/12/2026):** (a) o central **ACEITOU** a ativação — `auditoria_acesso`, `licenca_ativada |
  lic-be16a59b23eb -> Bancada testes 2`, **30/12 13:45:23**; a recusa nasceu no terra, depois; (b) `licenca.json`
  do Servidor 2: `terra_id = vps-principal` (**herdado** da chave `…VR9U`), `/api/licenca` mostra
  `terra_id_da_chave = vps-principal` e `divergencia_da_chave`; (c) o banco LOCAL do Servidor 2 **não**
  conhece `servidor-2` — era este o estado que derrubava; (d) o DIRETÓRIO conhece `servidor-2` em
  `http://10.10.100.25:8765` (`diretorio_eventos` 2291, 30/12 12:08:38) — é a máquina que mede esse endereço;
  (e) a identidade **física estável** (RN-45) é `DESKTOP-83326N1-50f06fba`; (f) o anúncio espúrio **voltou**:
  `vps-principal` de novo com `http://10.10.100.25:8765` às **13:44:50**, sobrescrevendo a correção das 13:05
  — a cada boot o Servidor 2 (carregando a chave da bancada) rouba o endereço do VPS.
- **RN-58 — a referência da troca é o DIRETÓRIO.** A identidade da máquina são os `terras` que o diretório
  conhece como sendo ela: o **endereço** que ela mede de si (`endereco_anunciavel()`) **e/ou** a **pegada**
  (RN-45, `DESKTOP-…`, coluna nova `terras.maquina`). A identidade **herdada da chave antiga** deixa de ser
  referência: vira **declaração** (`de`/`divergencia`) e **não veta**. Rota nova de leitura
  `POST /api/diretorio/identidades` (mesmo portão do anúncio) responde o que a máquina já sabe de si.
- **RN-59 — a troca reativa esta máquina FÍSICA na nova embarcação, com auditoria.** `licenca_reativada_em_outra_embarcacao`
  grava o de/para com a **pegada** da máquina; o terra reanuncia sob o `terra_id` novo (o diretório passa a
  conhecer a pegada dele na linha certa); o **uso é contado no anúncio autenticado** (ativação aceita) — uma
  recusa nunca deixa uso.
- **RN-60 — um endereço não pode ser de dois terras.** O diretório **recusa** o anúncio de um endereço que
  outra linha já anuncia e **declara o conflito** (`evento=anuncio_recusado`); era o roubo silencioso de
  `vps-principal` a cada boot do Servidor 2 (dono, 29/12, dúvida 8: *"declarar o conflito, nunca ignorar"*).
- **Chave de terra ALHEIO continua recusada** com a causa real (`ela aponta para servidor-9, e esta máquina é
  servidor-2, …`), sem trocar a licença e **sem contar uso**. Sem identidade nenhuma medida (diretório fora do
  ar e nada local), a chave **segue** e a divergência é declarada — *"quem decide o pareamento é o dono na tela"*.
- **Prova:** `tests/test-096-a-troca-de-chave-pela-identidade-do-diretorio.py` — monta o **estado real** (terra
  com a chave antiga e o `terra_id` herdado, banco local SEM `servidor-2`, diretório com `servidor-2` no
  endereço medido) e dirige o caminho da TELA. **Vermelho** em `f746898` (`HTTP 403 — esta chave é de outro
  terra: ela aponta para servidor-2, e esta máquina é vps-principal`: a segunda foto, reproduzida) e **verde**
  na árvore do conserto (HTTP 200; `Bancada testes 2`/`servidor-2`; pegada auditada; uso uma vez; chave de
  terra alheio recusada sem uso; anúncio do endereço alheio recusado com o conflito declarado).
- **Fora desta frente:** bump/release (0.103.0) e o deploy do central — só com `aprovado` do dono.

## 3.13 Fase 14 — a TROCA retoma o TOKEN na hora; a ENTREGA volta (dono, 30/12/2026 11:23–11:30 — as duas telas)

**Defeito medido pelo dono:** *"pareamento fechou, entrega não"* — terra do Servidor 2 em **v0.103.0**, troca
**ACEITA** (embarcação `Notebook`/`Bancada testes 2`, chave `…7UBN`, endereço anunciado
`http://10.10.100.25:8765`, anúncio **14:22:28**), mas o bordo mudo: *"agente de ordens sem sinal, token de
ingestão presente, nada transmitindo"*, **0 de 1 câmeras gravando**, radar desligada, *"nenhuma entrega medida
ainda"*.

- **Mecanismo (medido em `arquivo:linha` + no `/api/bordo` do Servidor 2):** o processo do terra estava **de
  pé desde antes da troca** e guardava o token de ingestão da embarcação **ANTIGA** (`bancada`) — que, antes
  da troca, era o certo. Depois da troca, `_token_do_bordo` (`ground/api.py`) montava o `esperado` com esse
  token **velho**, e o token **correto** do bordo (o da embarcação nova, retomado pela chave) era recusado
  **para sempre**: o bordo levava 401, retomava pela chave (D15/RN-34), recebia o MESMO token certo e levava
  401 de novo — *"nenhuma entrega medida"*. A troca aceita (`_trocar_licenca`) **não retomava** o token da
  embarcação nova; a regra do descarte (D15/RN-33) só rodava no **boot**.
- **RN-61 — a troca ACEITA retoma o token da embarcação NOVA na hora.** `_trocar_licenca` chama
  `retomar_token_da_licenca(lic)` no ramo aceito (retomada pela CHAVE, no diretório; grava o ambiente) e
  declara na resposta (`fonte`), com `token_de_ingestao_retomado` na auditoria. Best-effort: nada derruba a
  troca, e o VALOR do token nunca vai para tela, log, auditoria ou memória.
- **RN-63 — a regra do descarte vale a CADA entrega, não só no boot.** `_token_do_bordo` aplica
  `ferramentas.token_pode_valer_aqui` ao token do ambiente: **token de outra embarcação nunca é o esperado**;
  sem token desta embarcação, ele é retomado pela chave na própria entrega (a entrega não espera reiniciar a
  máquina).
- **RN-62 — sem token desta embarcação, a recusa NOMEIA a causa.** O motivo do descasamento ("o token em uso
  é da embarcação 'bancada' e a licença é da 'Bancada testes 2'") vai na recusa (`registrar_recusa_de_entrega`
  e o campo `causa` do 401) — nunca mais o genérico *"token de ingestão inválido nesta instalação"* quando não
  havia token nenhum.
- **Duas causas distintas nos dois bordos, mesma raiz:** (a) **bancada → VPS**: `entrega_recusada` desde
  **29/12 18:53:29** (7 019 recusas até 30/12 14:33:25, ~1 a cada 10 s) e a última `saude_do_bordo_recebida`
  em **29/12 18:53:17** — o mesmo segundo do registro do token (`tokens_ingestao[bancada]`, 29/12 18:53:28);
  o bordo da bancada é 0.95.0 e **não retoma** (`token_de_ingestao_retomado`: 0 registros no central) → 401
  permanente até instalar o app novo; (b) **notebook → Servidor 2**: o token velho no processo do terra (esta
  frente). **Não é regressão do deploy 0.103.0.**
- **Prova:** `tests/test-097-a-troca-retoma-o-token-na-hora.py` — monta o estado REAL (o terra de pé com o
  token da embarcação antiga; a troca aceita; o bordo entregando com o token da embarcação nova). **Vermelho**
  em `8b962c7` (11 falhas: a troca aceita não retoma o token, a entrega do bordo com o token CERTO é recusada
  e nenhuma entrega é medida — a foto reproduzida) e **verde** na árvore do conserto (retomada no ramo aceito
  + auditoria, entrega aceita e MEDIDA no terra, token antigo recusado com as **duas embarcações nomeadas**).
- **Fora desta frente:** bump/release e a instalação no Servidor 2/bancada — o deploy só com `aprovado` do dono.

## 3.14 Fase 15 — NENHUM CACHE DE TOKEN VENCE A ENTREGA (dono, 30/12/2026 11:43 — *"precisa resolver agora essa questão de cache, de usar token antigo, e cuidar pra que isso não aconteça mais"*)

**Defeito medido:** os dois pareamentos pararam pela MESMA raiz — **token da embarcação antiga contra licença
nova** — e a entrega não voltava porque um **cache de token** continuava mandando. Bancada 0.95.0 apresentando o
token que veio **dentro do pacote** contra o registro novo no central (**7 019 recusas** desde 29/12 18:53);
notebook com o token descasando da licença `…7UBN` e a retomada não fechando.

- **RN-64 — token do PACOTE/INSTALADOR nunca é credencial válida.** O token que veio no arquivo da instalação
  (ou herdado pelo processo que subiu o app) é marcado `LECSOR_TOKEN_ORIGEM=pacote`
  (`ferramentas.carregar_ambiente`) e **nunca** é o `esperado` de `_token_do_bordo` — nem quando a embarcação
  dele coincide com a da licença. Só valem o **REGISTRO** local (D15/RN-40) ou o token **RETOMADO pela chave**.
  O boot retoma sozinho quando o token é de origem `pacote` (`curar_o_bordo_no_boot`/`retomar_o_terra_no_boot`),
  em vez de esperar a primeira entrega levar 401. O portão do build (**RN-67**, `tools/portao-do-ambiente.py`)
  recusa o pacote que leve `LECSOR_TOKEN_INGESTAO`, `LECSOR_EMBARCACAO` ou `LECSOR_TOKEN_ORIGEM`.
- **RN-65 — token recusado é DESCARTADO na hora; a mesma entrega é repetida com o token novo.** No bordo
  (`agente_de_ordens._descartar_token_recusado`), o 401 tira o token do **ambiente E do arquivo**
  (`gravar_ambiente(..., remover=…)`, que agora apaga de verdade), retoma pela chave e **repete a mesma
  entrega** — inclusive quando o retomado coincide com o recusado (a recusa pode ter sido do cache do lado
  terra). No terra, o `_token_do_bordo` que vê o apresentado diferente do cache **descarta o cache, retoma pela
  chave e compara de novo na mesma rodada** (no máximo uma sonda ao diretório por minuto): o cache velho não
  veta nem atrasa a entrega. Com registro local, a rotação vale já na próxima entrega (D15/RN-40).
- **RN-66 — recusa repetida vira ALERTA NOMEADO com a ação que resolve.** A contagem vive em
  `recusas_contagem` (n, desde, última, motivo; o detalhe segue em `entregas_recusadas`, últimas 20) e
  `api.alerta_de_entrega()` devolve `nome`/`causa`/`acao`/`recusas`/`desde`/`ultima` — **nunca valor de
  token**. O alerta vai no `/api/bordo` (campo `alerta`) e a tela do bordo o exibe junto do descasamento; a
  tela do terra declara a causa **e o caminho de cura** (`front_do_terra.py`, campo `acao`), e a recusa entra
  com `causa`/`acao`/`recusas`/`desde`. Nada de laço mudo de recusa a cada 10 s.
- **RN-68 — prova vermelha nos dois estados reais e verde no conserto.**
  `tests/test-107-cache-de-token-nao-vence-a-entrega.py` monta o estado real (diretório + terra + licença +
  `ambiente.json`) e prova: **(A)** o token do pacote não é aceito e a retomada pela chave é; **(B)** o 401
  descarta o token (ambiente + arquivo) e a mesma entrega passa com o retomado; **(C)** a rotação no diretório —
  o token velho é recusado com a causa nomeada onde há registro e o cache velho do terra **não veta** a entrega
  de quem tem o token vigente; **(D)** a recusa repetida vira alerta nomeado, com contagem, desde e ação, sem
  valor de token; **(E)** o portão do build filtra e recusa credencial de bordo. **Vermelho** em `cb2a30e` e
  **verde** na árvore do conserto.
- **Aceite na máquina do dono (o que ainda falta):** entrega aceita e sinal contínuo ≥ 5 min nos DOIS
  pareamentos, vivo na grade e foto das duas telas com a versão no cabeçalho — exige **deploy do central
  (aprovado)** e a instalação do app novo no Servidor 2 e na bancada.
- **Fora desta frente:** bump/build/release e o deploy — commit sozinho, push sozinho, release pelo GitHub só
  validada, deploy só com `aprovado` do dono.
