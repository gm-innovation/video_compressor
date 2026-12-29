# D15 — o token de ingestão segue a EMBARCAÇÃO (rodada 075)

**Status:** **`aprovado`** (29/12) e em execução: **F1–F6 fechadas no código** (a régua que segue a embarcação, a retomada pela chave nos três caminhos, o portão do build, as telas nomeando o descasamento e a rotação do token — com o **REGISTRO como fonte** do lado terra, `Dúvida 2`, opção "conferir no diretório"); a prova `test-089` está **VERMELHA na base** (19 falhas na cópia do HEAD `00cd3f1`, `d15-red`) e **VERDE na corrigida** (**22 OK**, rc=0); suíte da área `test-080..090` medida. Evidência: `_reversa_forward/075-token-segue-a-embarcacao/29-12-d15-o-token-segue-a-embarcacao.md`. Artefato do Reversa:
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

**Caminhos a liberar no `allowedPaths` (ato do dono):** `ground/ferramentas.py`, `ground/api.py`,
`ground/agente_de_ordens.py`, `desktop/construir-instaladores.sh`, `bordo/index.html`, `tests/test-089-*.py`,
`admin/admin.js`, `admin/index.html`. Hoje liberados: só `ground/api.py`, `ground/agente_de_ordens.py` e `admin/*`.
