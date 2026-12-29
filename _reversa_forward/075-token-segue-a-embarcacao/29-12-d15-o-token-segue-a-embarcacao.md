# 075 D15 — o token de ingestão segue a EMBARCAÇÃO: o que foi medido e o que mudou (29/12/2026)

**Prova:** `tests/test-089-o-token-de-ingestao-segue-a-embarcacao.py` — **19 OK / rc=0** na árvore corrigida
(A–F); **VERMELHO na cópia do HEAD** (`00cd3f1`, worktree `$LOCALAPPDATA/Temp/d15-red`), nomeando cada
defeito. **Suíte da área:** `test-080..090` (inclui o 089) — medida neste turno, antes e depois.

## 1. Causa (arquivo:linha, medida no HEAD)

| # | Fato | Onde |
|---|---|---|
| 1 | A régua que aceita a entrega compara **só o token** com o `LECSOR_TOKEN_INGESTAO` do **env desta máquina** — **nunca** olha a embarcação | `ground/api.py:5496-5504` (`_token_do_bordo`) |
| 2 | O token nasce **uma vez por embarcação** no diretório (`tokens_ingestao`, PK `embarcacao_id`) | `ground/api.py:643-670` |
| 3 | O instalador do PC de captura **empacota o `ambiente.json`** (token + embarcação `bancada`) | `desktop/construir-instaladores.sh:31-45` (`leva_ambiente=1` ⇒ `cp`) |
| 4 | `carregar_ambiente` preenche **qualquer chave vazia** — não compara embarcação | `ground/ferramentas.py:148-152` |
| 5 | O boot só provisiona o token quando ele está **vazio** | `ground/api.py:755-812` (`retomar_o_terra_no_boot`) |
| 6 | O 401 na entrega cura **só o endereço**; ninguém retoma o token | `ground/agente_de_ordens.py:1176-1207` |
| 7 | A tela do bordo publica só `token.presente` (booleano) | `ground/api.py:10139` |
| 8 | **O front do terra monta a query com o nome da embarcação SEM codificar** — e o nome do Servidor 2 tem **espaço** (`Bancada testes 2`): o pedido saía partido (`?embarcacao_id=Bancada testes 2`), `atual` vinha vazio e o card ficava **BORDO NUNCA VISTO com a entrega ACEITA (200) e o retrato gravado** | `ground/front_do_terra.py:98,108,175,279` (`_bordo`/`montar_dados`) |

**Causa-raiz:** token **por embarcação** (fato 2) + régua no **env da máquina** (fato 1) ⇒ o token do
pacote (`bancada`) valia como se fosse o desta instalação; o terra **aceitava o do pacote** e **recusava o
da licença** (`7UBN` / `Bancada testes 2`) ⇒ **401** e front preso em **BORDO NUNCA VISTO**, com a mesma
licença nos dois lados. O conserto do **bordo** sozinho não fecha: a régua roda **no terra**.

## 2. Correção (arquivo:linha)

| # | O que mudou | Onde |
|---|---|---|
| 1 | **Regra com nome:** `token_pode_valer_aqui(emb_do_token, emb_da_licenca)` — o token só vale para a **embarcação dele**; sem licença vale a regra antiga; token de outra embarcação **ou sem embarcação declarada** é descartado | `ground/ferramentas.py` (`embarcacao_da_licenca`, `token_pode_valer_aqui`) |
| 2 | `carregar_ambiente` aplica a regra ao **arquivo E ao env herdado** e devolve o **motivo** em `faltando` (nomeia as duas embarcações, **nunca o valor do token**) | `ground/ferramentas.py:185-220` |
| 3 | **Regra única de retomada:** `retomar_token_da_licenca(lic)` — o token da **chave**, do diretório (esta máquina quando ela É o diretório) ou pela rede; grava no ambiente, **audita sem o valor** | `ground/api.py` (nova; antes era código solto dentro do boot do terra) |
| 4 | Boot do **TERRA** usa a regra única (o que foi descartado entra aqui, pela chave) | `ground/api.py:843-856` |
| 5 | Boot do **BORDO** retoma o token quando ficou sem ele — antes só curava o endereço | `ground/api.py:773-790` (`curar_o_bordo_no_boot`) |
| 6 | **401 ⇒ retoma o token pela chave ⇒ UMA nova tentativa da MESMA entrega** (sem laço; nunca adota outra embarcação) | `ground/agente_de_ordens.py` (`enviar_saude`, `_retomar_token_pela_chave`) |
| 7 | **Portão do build:** o ambiente empacotado sai **sem** `LECSOR_TOKEN_INGESTAO` e **sem** `LECSOR_EMBARCACAO`, e o build **para** se a credencial voltar por algum caminho | `tools/portao-do-ambiente.py` (novo) + `desktop/construir-instaladores.sh:36-45` |
| 8 | **A query do front codifica o nome da embarcação** (`_q`) — o retrato volta a casar com espaço no nome | `ground/front_do_terra.py` (`_q`, `_txt`) |
| 9 | **F4 — as telas nomeiam o descasamento:** `/api/bordo` publica `token.embarcacao`, `token.embarcacao_da_licenca`, `token.descasa` e `token.motivo` (a MESMA regra `token_pode_valer_aqui`); a tela do bordo mostra o selo **"token de outra embarcação"** e as duas embarcações na ficha | `ground/api.py:10209-10235`, `bordo/index.html:472-500` |
| 10 | **F4 (lado terra):** a entrega que leva **401** é **REGISTRADA** com os nomes (`entregas_recusadas`) e o painel do terra passa a dizer **"a entrega CHEGOU e foi recusada: o bordo apresentou 'bancada' e esta instalação é 'Bancada testes 2'"** — em vez do genérico "nenhuma entrega chegou" | `ground/api.py` (`registrar_recusa_de_entrega`, `ultima_recusa_de_entrega`, rota `/api/saude-do-bordo`), `ground/front_do_terra.py:147-165` |
| 11 | **F6 — rotação do token da bancada:** `rotacionar_token_de_ingestao(emb)` **substitui** o token da embarcação no diretório; ação `rotacionar_token` na rota do admin (`POST /api/licencas/<id>/rotacionar_token`) e botão **"rotacionar token de ingestão"** na tela de Licenças. O valor **nunca** sai em log/resposta | `ground/api.py:672-692` e `:10740-10760`, `admin/admin.js:686-696` |
| 12 | **A rotação precisa CHEGAR nas pontas:** o lado terra que **tem o REGISTRO** do token (é o caso do Servidor 2, que é diretório e terra na mesma máquina) passa a aceitar o **token do registro** a cada entrega (`token_do_registro_local`) — a rotação vale **já na próxima entrega**, o token antigo leva **401** e a outra ponta **retoma pela chave** (RN-34). Sem registro local (instalação que só tem a cópia, ou licença sem embarcação), nada muda | `ground/api.py` (`token_do_registro_local`, `_token_do_bordo` — D15/RN-40) |

## 3. Provas (programáticas; nada a olho)

`test-089` cobre, no MESMO arquivo, com o terra real (subprocesso) e o registro do diretório na própria
máquina de prova:

- **A (régua)** — A1 o token do pacote **não é adotado**; A2 a embarcação do pacote **não é adotada**;
  A3 o motivo **nomeia** o descasamento; A4 sobra o que retomar pela chave; **A5 o token da embarcação da
  licença continua sendo adotado (sem falso positivo)**; A6 o token **herdado no env** também é descartado.
- **B (terra de ponta a ponta)** — entrega com o **token do pacote ⇒ 401**; entrega com o **token da
  embarcação da licença ⇒ 200**, sinal gravado e front `/terra/dados` em **`conectado`** com último sinal.
- **C (401 → retoma → entrega)** — `enviar_saude` com um token que o terra recusa devolve a entrega
  aceita (retomada pela chave) e a linha fica em `saude_bordo`.
- **D (portão do build)** — barra o `ambiente.json` com token (rc=1) e passa o filtrado (rc=0).
- **E (a tela nomeia)** — o 401 responde com `embarcacao_apresentada` × `embarcacao_da_licenca`; a entrega
  recusada fica **registrada** (`recusas.descasa=true`); e a **causa do front** (medida no código sob
  prova, com um bordo que nunca entregou) sai **nomeando as duas embarcações**.
- **F (rotação)** — a rotação **substitui** o token do registro; o terra **em pé** passa a recusar o token
  antigo **já na próxima entrega** (`velho=401`) e aceita o novo (`novo=200`) — o REGISTRO é a fonte; e
  segue assim depois do boot (`velho=401`, `novo=200`): **o que viajou dentro do instalador deixa de valer**.
- **Vermelho na base:** cada defeito acima, nomeado, incluindo o do dono ao pé da letra (`[200]` com o
  token do pacote e `[401]` com o da licença, front `nunca_visto`).
- **Nada de valor de token** em comando, log, prova, evidência, commit ou memória.

## 4. Achados desta rodada (viram regra)

- **Fato 8** (query do front sem codificar) foi medido **durante** a rodada, com a entrega já aceita em
  200: o card continuava **BORDO NUNCA VISTO**. Entrou na Fase 4 (P0, porque é o aceite do dono: *"front
  BORDO CONECTADO"*) e a prova cobre justamente esse caso (o nome `Bancada testes 2` **tem espaço**).
  Caminhos novos que precisaram entrar na liberação: `ground/front_do_terra.py`, `tools/portao-do-ambiente.py`.
- **`UnboundLocalError` na F2** — medido pela própria suíte (`test-084`): com a entrega **levantando**
  (conexão recusada, sem rota, timeout), o `if s == 401` lia `s` **sem valor**. Correção: `s, r = 0, {}`
  antes do `try` (`ground/agente_de_ordens.py:1193-1198`) — sem entrega não há 401, e a cura do
  **endereço** (D9/RN-25) volta a decidir. Prova: `test-084` **verde**.
- **A rotação só vale se o lado terra olhar o REGISTRO** — com o token preso no `ambiente.json`, o terra e o
  bordo **concordavam entre si** com o token antigo e a rotação não revogava nada (medido: com a rotação só no
  diretório, o terra seguia aceitando o token antigo). Agora a régua do terra aceita o **token do registro**
  quando esta máquina o tem (`token_do_registro_local`) e a outra ponta retoma pela chave no 401.

## 5. O que falta nesta frente

- **Commit e push feitos:** `3295bee` no `main` (F1–F6), empurrado (`00cd3f1..3295bee`) — commit sozinho,
  push sozinho, sem release na mesma etapa.
- **Build 0.96.0:** o portão do ambiente agiu **no build de verdade** — `RECUSADO` no `desktop/ambiente.json`
  que levava `LECSOR_TOKEN_INGESTAO`/`LECSOR_EMBARCACAO` (**rc=1**) e `ambiente.json sem credencial de bordo —
  pode empacotar` no filtrado (**rc=0**); o build seguiu com o pacote **sem credencial de bordo**.
- **Release `v0.96.0` publicada** (id `502702455`, 4/4 assets `uploaded`, `digest_igual_local=True`; `latest` no
  GitHub) com os quatro pacotes e a nota da D15 — **commit no `main` primeiro** (`9551e62`), release **depois**.
- **Aceite na tela do Servidor 2** — a medição de hoje (29/12) mostra o serviço **de pé em `10.10.100.25`**
  (`/api/saude` ⇒ versão `0.87.3`, `de_pe: true`, anúncio fresco, embarcação `Bancada testes 2`), com o
  front em **BORDO NUNCA VISTO**; o endereço antigo (`10.10.100.63`) segue em **`http 000`**. O aceite
  exige **instalar por cima** a versão com a D15 (release `v0.96.0`) e conferir o **BORDO CONECTADO** na
  tela dele: enquanto isso não acontece, a rodada **para no gate** e **não se declara fechada**.

---

## Fase 7 — a troca de chave fala com o SERVIDOR CENTRAL (implementada e provada em 29/12/2026)

Ordem do dono (checkpoint): **"Aprovado. valida no servidor central, teto de 15s"**.

**O que mudou (arquivo:linha):**

- `ground/api.py` — novo `_validar_chave_no_central(chave_nova)` (método do Handler, antes de `_trocar_licenca`):
  monta a lista de candidatos do **servidor central** = `endereco_do_diretorio(lic)` e, se diferente,
  `base_do_lado_terra()`; tenta um a um com `TETO_CENTRAL_S = 15` (`pedir_ao_terra(..., segundos=15,
  base=<candidato>)`), medindo o tempo de cada tentativa; grava na tentativa `{endereco, segundos, ok, motivo}`
  (o `motivo` cru do `licenca.py` é traduzido: `"lado terra"` → `"servidor central"`); audita
  `troca_de_chave_validada_no_servidor_central` / `troca_de_chave_sem_servidor_central`; sem nenhum central
  atendendo devolve `{"ok": False, "sem_rede": True, "erro": "nao falei com o SERVIDOR CENTRAL — <endereços,
  segundos e motivos> (teto de 15s por tentativa; a chave atual continua valendo)"}`.
- `ground/api.py` — `_trocar_licenca.ativar`: no ramo remoto passou a chamar `_validar_chave_no_central(nova)`
  (antes: `pedir_ao_terra("/api/licenca/ativar", {...})` **sem `base`** — o endereço vinha do cache/chave). A
  troca **aceita** passou a devolver `central` (endereço, segundos, teto, tentativas) para a tela e para a prova.
- `licenca/index.html:157` — a frase de caminho da tela: `"Falando com o servidor central…"` no modo troca
  (a ativação continua dizendo "lado terra", que é o caminho dela).
- `tests/test-090-troca-de-chave-fala-com-o-servidor-central.py` (novo) — 3 casos: (A) o defeito do dono
  (cache/`endereco` num endereço que não atende, `diretorio` no central vivo): a troca tem de acertar o central;
  (B) a re-resolução (diretório guardado fora do ar + o do ambiente vivo → duas tentativas declaradas);
  (C) a falha declarada (nenhum central atende → mensagem nomeando central, endereços, segundos, motivo, sem
  "lado terra", e a chave antiga mantida).
- `.reversa/reversa-config.json` — liberados `tests/test-090-*`, `licenca/index.html` e
  `_reversa_forward/075-token-segue-a-embarcacao/**` no `allowedPaths`.

**Medições (o que a prova mediu):**

| Medida | Valor medido |
|---|---|
| Prova no **código antigo** | **14 falhas**; caso A: `http 502 em 15.0s` — `"nao falei com o lado terra (URLError)"` (o endereço mudo consumindo o teto inteiro — a mesma forma do defeito do dono, que viu `TimeoutError`) |
| Prova com o **conserto** | **tudo passou**; troca validada no central **em 0,1 s**; endereço do cache substituído pelo que o central respondeu |
| Re-resolução (caso B) | tentativa 1 no guardado (2,0 s, falhou) → tentativa 2 no do ambiente (0,0 s, ok) |
| Central real (VPS) | `/api/saude` **200 em 0,07 s**; `POST /api/licenca/ativar` **404 em 0,20 s** (é a **0.89.0**, sem a rota) |

**Bloqueio declarado do aceite (F7.6):** com a validação indo para o **servidor central**, o central **precisa
ter a rota** `POST /api/licenca/ativar`; a 0.89.0 em produção responde **404 em 0,20 s**. Até o central receber
uma versão com a rota, a troca na tela do Servidor 2 falha **declarando o servidor central** (e não pendura mais
15 s num endereço mudo). O aceite segue **aberto** e depende da palavra do dono sobre o central.

---

## Fase 7 — publicação, release e DEPLOY do lado terra (29/12/2026, noite)

Ordem do dono: **"prossiga com push e deploy"** (o push da Fase 7 havia ficado parado esperando consentimento).

| Passo | Medição |
|---|---|
| Push | `dcf16c7` (fase 7) e `b121d5e` (bump 0.97.0) em `main` |
| Build | `desktop/dist/unico/LECSOR-0.97.0-x64.exe` (172.145.646 B) e `desktop/dist/terra/LECSOR-Terra-0.97.0-x64.exe` (172.145.455 B); `dist/terra-linux-amd64/lecsor-terra-0.97.0-linux-amd64.tar.gz` (182.420.051 B) e `dist/terra-windows/lecsor-terra-0.97.0-windows.zip` (138.739.228 B); o portão do ambiente passou no build (build termina em 0 sem credencial de bordo no pacote) |
| Release | `v0.97.0` publicada pelo `tools/publicar-releases.sh` (credencial do GCM; o PAT de `.norm` só lê) |
| Deploy do lado terra | pacote `git archive HEAD` (67.795.039 B, sha256 `6391633f…`) → `/root/0.97.0.tar.gz` → `bash /root/aplica-075f7.sh`: backup `/opt/pipeline/antes-0.97.0-20261229-183321` (app 1,3 G + `pipeline.db`), extração sobre `/opt/pipeline/app`, **py_compile OK**, `chown 4096:4096`, `systemctl restart pipeline-api.service` |
| Verificação do deploy | `/api/saude` **200** com **versao 0.97.0**; `/api/bordo`, `/bordo`, `/licenca` **200**; `VERSION` no disco = 0.97.0; símbolos no `ground/api.py` publicado: `_validar_chave_no_central` **2**, `TETO_CENTRAL_S` **5**, `SERVIDOR CENTRAL` **4**; a página servida em `/licenca` traz a frase nova ("Falando com o servidor central…") **1**; `POST /api/licenca/ativar` → **422** (a rota EXISTE — antes, na 0.89.0, era **404**) |

**O bloqueio do aceite caiu por medição:** o que faltava para a troca validar na tela do Servidor 2 era a rota
no servidor central, e o central agora está na **0.97.0** com ela. O aceite segue na tela do dono (instalar a
**0.97.0** por cima no `.25`, trocar para a chave da bancada e ver o front sair de **SEM SINAL**).
