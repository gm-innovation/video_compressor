# D15 — o token de ingestão segue a EMBARCAÇÃO (rodada 075)

**Status:** **D15 concluída no laboratório e publicada (v0.96.0)** — F1–F6 commitadas e empurradas (`3295bee`, `9551e62`, `cf370c4`), prova `test-089` **VERMELHA na base (19 falhas)** e **VERDE na corrigida (22 OK)**, suíte da área OK e release **`v0.96.0`** (id `502702455`, 4/4 assets). **Fase 7 (defeito do aceite) APROVADA e IMPLEMENTADA em 29/12** (`"Aprovado. valida no servidor central, teto de 15s"`): `_validar_chave_no_central` em `ground/api.py` + frase de caminho em `licenca/index.html` + prova nova `tests/test-090-troca-de-chave-fala-com-o-servidor-central.py` (**14 falhas no código antigo** — caso A `http 502 em 15.0s` com "nao falei com o lado terra" — e **tudo passou** com o conserto, troca validada no central em **0,1 s**); F7.6 (aceite na tela do Servidor 2) **pendente do dono** e com **bloqueio medido**: a central em produção é a **0.89.0** e **não expõe** `POST /api/licenca/ativar` (404 em 0,20 s) — a validação precisa dessa rota no central. Evidência: `_reversa_forward/075-token-segue-a-embarcacao/29-12-d15-o-token-segue-a-embarcacao.md`. Artefato do Reversa:
`_reversa_forward/075-token-segue-a-embarcacao/` (`requirements.md`, `clarify.md`, `roadmap.md`, `actions.md`,
`plan.html`). Plano retomado do de 23/12 (`_reversa_forward/073-instalador-do-terra-windows/plano-token-segue-a-embarcacao.md`).

**Ordem do dono (29/12/2026, verbatim):** *"atacar a D15 e as dívidas D-074-1..5, pelo Reversa, uma frente de cada
vez com plano e aprovado antes de código de produção. Bancada segue gravando na 0.95.0, aceite aprovado; nada aqui
pode quebrar a operação dela."* — D15 primeiro; depois **D-074-4/5**; por último **D-074-1..3** (o dono pode
inverter no checkpoint).

**Defeito (medido):** o terra do Servidor 2 aceita o token que veio **dentro do pacote** (embarcação `bancada`) e
recusa o token da **embarcação da licença** (`7UBN`) — **401** e front preso em **BORDO NUNCA VISTO**, com a mesma
licença nos dois lados. Régua de aceitação: `ground/api.py:5496-5504` (só o token contra o env desta máquina);
pacote leva o `ambiente.json`: `desktop/construir-instaladores.sh:31-45`; boot só provisiona token **vazio**:
`ground/api.py:788-812`; o 401 cura só o **endereço**: `ground/agente_de_ordens.py:1147-1207`; a tela publica só
`token.presente`: `ground/api.py:10139`.

**Achado desta retomada:** o plano de 23/12 corrigia só o **bordo** — a régua roda no **terra**, então **o lado
terra tem de entrar na mesma régua** senão a D15 não fecha.

**Fases (P0/P1 dentro de cada uma):**
1. **F1 (P0)** o token do arquivo/env só vale para a embarcação dele; boot retoma pela **chave** quando ausente
   **ou descasado**; **lado terra** na mesma régua. `ground/ferramentas.py`, `ground/api.py`.
2. **F2 (P0)** **401 ⇒ retoma o token pela chave ⇒ uma nova tentativa da MESMA entrega**. `ground/agente_de_ordens.py`.
3. **F3 (P0)** o instalador sai **sem token e sem embarcação**, com **portão no build**. `desktop/construir-instaladores.sh`.
4. **F4 (P1)** as telas **nomeiam** o descasamento (`token.embarcacao`/`descasa`/`motivo`). `ground/api.py`, `bordo/index.html`.
5. **F5 (P0)** prova `tests/test-089-*.py`: **vermelho** no HEAD 0.95.0 (401 + `nunca_visto`) → **verde** na
   corrigida (200 + sinal + **BORDO CONECTADO**) + caminho 401→retoma→entrega + portão do build + regressão `test-080..090`.
6. **F6 (P0)** **rotação do token da bancada** (quem baixa o instalador levou a credencial). Forma a confirmar (`Dúvida 1`).
7. **F7 (P0, defeito medido no aceite da 0.96.0 em 29/12 14:06)** — a **troca de chave** do terra levou
   `TimeoutError` duas vezes: o POST sai **sem `base`** (`ground/api.py:10579-10580`) e o endereço vem **de dentro
   da chave nova** (`licenca.py:543` → `base_do_terra()` → `endereco_do_terra()`), não do **servidor central**
   (RN-22, `endereco_do_diretorio`, `api.py:793-802`); teto **15 s** (`licenca.py:532`); a central responde
   **200 em 0,07 s** e **não tem** `/api/licenca/ativar` (404 em 0,20 s, ela é a 0.89.0); `.63:8085`/`:8765` =
   **http 000** e `.25:8765` = **200** (medido). Fases: **F7.1** falar com o central (FEITO); **F7.2** re-resolver
   antes de desistir — o endereço que não atende leva à tentativa do **outro endereço do central** (o do
   ambiente), porque medido na fonte o `curar_endereco_do_terra` cura o endereço do **TERRA**, não o do central
   (FEITO); **F7.3** a tela nomeia "servidor central" + endereço + tempo + motivo (FEITO); **F7.4** prova nova
   `tests/test-090-troca-de-chave-fala-com-o-servidor-central.py` (vermelho → verde); **F7.5 (P1)** custo medido
   da central; **F7.6** aceite na tela do Servidor 2 trocando para a chave da bancada, front fora de SEM SINAL.
   Toda em `ground/api.py`; `ground/licenca.py` **não é tocado**.

**Critério de pronto (números):** ≥1 falha nomeada no HEAD e 0 na corrigida · 0 token dentro do pacote (portão
barra com o de hoje e passa com o filtrado) · 0 vermelho novo em `test-080..090` · 1 entrega **200** + front
**BORDO CONECTADO** no Servidor 2 · **0** valor de token em chat/log/memória/artefato · 0 token da bancada válido
depois da rotação.

**Bloqueio medido:** o aceite só pode ser na **tela do Servidor 2** e exige **instalar por cima** a versão com a D15.
Medido em 29/12: o Servidor 2 está **de pé em `10.10.100.25`** (tela=200, `/api/saude` versão `0.87.3`, `de_pe:true`,
`token:true`, `faltando:[]`, embarcação `Bancada testes 2`, anúncio `13:10:57-0300`; `/terra/dados` = `nunca_visto`)
— ou seja: **a instalação dele ainda é a 0.87.3, sem nenhuma correção da 075**; o endereço antigo `10.10.100.63`
dá `http 000`. Enquanto a instalação por cima não ocorrer, a rodada **para no gate** e **não se declara fechada**.

**Dúvidas para o checkpoint:** (1) onde mora a rotação e quem aperta; (2) régua do terra: token-vs-env reconciliado
pela chave (recomendado) × conferir a embarcação no diretório a cada entrega; (3) libero a fase do build **sem**
release; (4) confirmo a ordem **D15 → D-074-4/5 → D-074-1..3**.

**Caminhos liberados para a F7 (feito nesta rodada):** `tests/test-090-troca-de-chave-fala-com-o-servidor-central.py` (novo, F7.4), `licenca/index.html` (frase de caminho da tela) e `_reversa_forward/075-token-segue-a-embarcacao/**` — o resto da F7 vive em `ground/api.py`, **já liberado**. Histórico: `ground/ferramentas.py`, `ground/api.py`, `ground/agente_de_ordens.py`, `desktop/construir-instaladores.sh`, `bordo/index.html`, `tests/test-089-*.py`, `admin/admin.js`, `admin/index.html`. Medido hoje: `allowLegacyEdits: false` e liberados `ground/api.py`, `ground/agente_de_ordens.py`, `ground/ingestao.py`, `admin/admin.js`, `admin/index.html`, `tests/test-bug-*` (3) e `_reversa_forward/067-*`.
