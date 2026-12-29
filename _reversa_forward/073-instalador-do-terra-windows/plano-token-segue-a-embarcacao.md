# 073 D15 — o token de ingestão segue a EMBARCAÇÃO (não o arquivo que veio no pacote)

**Defeito medido** (23/12/2026, aceite da 0.87.3): o bordo gera a medida e entrega; o terra do Servidor 2
responde **401 por token** — com a **mesma licença 7UBN** (`Bancada testes 2`) nos dois lados. Medido contra a
tela real (`10.10.100.63:8765`, 0.87.3): o terra **aceita** o token que veio **dentro do pacote**
(`desktop/ambiente.json`, embarcação `bancada`, sha256 `7ae22f61d4bf…` → 200) e **recusa** o token do
**diretório** para a embarcação da licença (`c9a7df194f72…` → 401). Evidência completa, por arquivo:linha:
`evidencia/d15-token-de-ingestao-nas-instalacoes-migradas-23-12.md`.

**Causa-raiz**: o token de ingestão é `secrets.token_urlsafe(32)` por **embarcação** (`api.py:643-669`) e a
régua de aceitação é **o env desta máquina** (`api.py:5463-5469`) — mas o instalador **distribui** um token
(da embarcação `bancada`) dentro do `ambiente.json` do pacote, e **nada reconcilia** esse token com a licença
da instalação: a cura no boot só provisiona quando está **vazio** (`api.py:787-806`), a leitura do arquivo só
preenche chave **ausente** (`ferramentas.py:145`), e o 401 na entrega só cura o **endereço**
(`agente_de_ordens.py:1168` → `licenca.py:629`).

**Proposta do dono (verbatim)**: *"Correção pelo Reversa com prova vermelha de instalação migrada com token
antigo, verde com entrega aceita e front BORDO CONECTADO. Aceite só na tela do Servidor 2"*.

---

## Fase 1 — o token do arquivo só vale para a embarcação dele (P0)

- `ground/ferramentas.py` (`carregar_ambiente`) e `ground/api.py` (cura no boot): o `LECSOR_TOKEN_INGESTAO` do
  `ambiente.json` **não é adotado** quando a embarcação do arquivo/token ≠ o `embarcacao_id` da licença desta
  instalação — trata-se como **ausente** e o token é retomado pela chave.
- Vale igual para o processo já de pé (o env herdado do pacote não pode continuar valendo).
- **Sinal na tela** (o que foi descartado e por quê): "o token em uso é da embarcação `bancada` e a licença é da
  `Bancada testes 2` — retomando o token pela chave".

## Fase 2 — 401 na entrega retoma o TOKEN e tenta de novo (P0)

- `ground/agente_de_ordens.py` (`enviar_saude`): além de `curar_o_endereco_do_terra` (D9 — endereço), o 401
  dispara **retomar o token pela chave** (diretório, ou local quando esta máquina É o diretório) e **uma** nova
  tentativa da MESMA entrega. Sem retomada possível, o log nomeia o endereço e o motivo (como já faz com o
  endereço).
- A retomada **não** troca a embarcação da licença nem adota o terra de outro: só o token **daquela** licença.

## Fase 3 — o pacote não distribui token de embarcação (P0)

- `desktop/construir-instaladores.sh`: o `ambiente.json` que entra no instalador sai **sem**
  `LECSOR_TOKEN_INGESTAO` e sem `LECSOR_EMBARCACAO` (o pacote continua levando o lado terra/Supabase, que não são
  credencial de bordo); o token nasce na **ativação pela chave**.
- Portão no build: falha se o `ambiente.json` empacotado levar token de ingestão.
- O `ambiente.json` do repositorio/bancada (`desktop/ambiente.json`) **não** muda de conteúdo (é entrada de
  build); o que muda é o que o build **empacota**.

## Fase 4 — a tela diz de qual embarcação é o token (P1)

- `/api/bordo`: `token.embarcacao` + `token.descasa` (a embarcação do token ≠ a da licença) e o texto em
  linguagem simples; `/terra/dados` (D13) leva o mesmo aviso quando o lado terra for o que recusa.
- Sem token nenhum o texto continua o de hoje; com token de outra embarcação a tela **nomeia** o descasamento —
  nada de 401 mudo.

## Fase 5 — prova vermelha → verde (P0)

- `tests/test-089-o-token-de-ingestao-segue-a-embarcacao.py`:
  1. **Vermelho** — instalação MIGRADA com `ambiente.json` de **outra** embarcação (`bancada`) + licença 7UBN:
     o terra de prova responde **401** e o front fica `nunca_visto` (o mesmo defeito do dono, reproduzido);
  2. **Verde** — com o token da embarcação da licença: entrega **200**, sinal gravado, front **BORDO CONECTADO**
     com último sinal e a **causa nomeada** quando não houver entrega;
  3. o caminho de **401 → retoma o token → entrega** provado ponta a ponta (servidor de prova que recusa uma vez
     e aceita depois da retomada);
  4. `test-085`/`test-086`/`test-088` sem quebra.
- **Aceite só na tela do Servidor 2**: bordo entregando com a chave 7UBN, front em **BORDO CONECTADO** com último
  sinal. Release só depois do aceite; **sem deploy na VPS** até a palavra do dono.

---

## Critério de pronto

`test-089` vermelho e verde no mesmo arquivo; as provas de 073 seguem verdes; o pacote **não** leva token de
embarcação (portão no build); a tela nomeia o descasamento; a entrega do bordo é aceita e o front mostra **BORDO
CONECTADO** na tela do Servidor 2.

## Fora de escopo (declarado)

- Trocar o token de uma instalação para o de OUTRA embarcação (a licença manda — nunca se adota o token de outra).
- Mexer no formato da chave ou no diretório (`POST /api/diretorio/token` continua como está).
- Qualquer deploy na VPS (só depois do aceite e da palavra do dono).

---

## 29/12/2026 — retomada como frente própria (rodada 075)

A D15 foi **retomada** pela ordem do dono de 29/12 e virou a rodada **075**
(`_reversa_forward/075-token-segue-a-embarcacao/` — `requirements.md`, `clarify.md`, `roadmap.md`, `actions.md`,
`plan.html`; apontador em `.hermes/plans/2026-12-29-d15-token-segue-a-embarcacao.md`). Este documento fica como o
**plano de origem** (medição de 23/12).

**O que a retomada acrescentou (medido):** (a) **o lado TERRA na mesma régua** — a régua `_token_do_bordo`
(`ground/api.py:5496-5504`) roda na máquina que **recebe** a entrega e usa o env dela, que é exatamente onde ficou
o token do pacote; consertar só o bordo **não fecha** a D15; (b) **rotação do token da bancada** (o instalador
distribuiu a credencial); (c) o **aceite está bloqueado por medição hoje**: o Servidor 2 (`10.10.100.63:8765`)
responde `http 000` (curl de 29/12) — a rodada para no gate, sem declarar fechado.
