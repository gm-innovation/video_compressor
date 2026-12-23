# D15 — o token de ingestão nas instalações MIGRADAS (medido em 23/12/2026)

Ordem do dono (verbatim, 23/12/2026): *"fotos do aceite 0.87.3: terra com empresa/disco/fuso medidos e causa
nomeada; bordo gerando medida, agente há 3 s, mas entrega recusada HTTP 401 por token. Investigue por
arquivo:linha o token de ingestão nas instalações migradas — onde nasce, onde é guardado dos dois lados e por
que o terra recusa o bordo da mesma licença 7UBN. Correção pelo Reversa com prova vermelha de instalação
migrada com token antigo, verde com entrega aceita e front BORDO CONECTADO. Aceite só na tela do Servidor 2"*.

## 1. O que o aceite da 0.87.3 já mostrou de bom (medido na tela do Servidor 2)

`GET http://10.10.100.63:8765/terra/dados` (23/12 17:40 local, `versao 0.87.3`, `uptime 701 s`):

- `identidade.empresa = "LECSOR (interno)"` com `empresa_onde = "licença"` e `empresa_falta = ""` → **D13-F2 de pé**.
- `saude.disco = {usado_pct 19.3, livre_gb 806.1, medido_em 23/12 17:39:49-03:00, de_onde "anel local"}` e
  `/api/bordo/serie` com 3 pontos horários → **D13-F3 de pé** (o anel é escrito no papel terra).
- `agora = "23/12 17:40"` e `medido_em` com `-03:00` → **D13-F4 de pé** (fuso desta máquina).
- `bordo.causa = "nenhuma entrega chegou para a embarcação 'Bancada testes 2': o retrato do bordo desta
  instalação está vazio"` → **D13-F5 de pé** (a tela nomeia a causa).
- `/api/bordo` → `token.presente = true`, `licenca.embarcacao_id = "Bancada testes 2"`, `chave_ultimos4 = 7UBN`,
  `versao_app 0.87.3`, `saude.gerado_em 23/12 17:40:30-03:00` (a medida do bordo nasce — D14 de pé).

O que **não** fecha é a ENTREGA: 401 por token, com `recusas: []` no terra (a rota responde 401 **antes** de
gravar qualquer coisa — é por isso que a tela não tem o que mostrar além de `nunca_visto`).

## 2. Onde o token nasce

`ground/api.py:643-669` — `token_de_ingestao_da_chave(chave, embarcacao_id)`:

- **Não** é derivado da chave: é `secrets.token_urlsafe(32)` (43 chars) **na primeira vez** (`:666`) e guardado
  em `tokens_ingestao (embarcacao_id TEXT PRIMARY KEY, token, criado_em)` (`:661-668`) — **no banco de quem
  responder**. Se já existe token para a embarcação, devolve o mesmo (`:664-665`).
- Quem responde por ele: o **diretório** (`POST /api/diretorio/token`, `api.py:7190-7202`, sem sessão — "a chave
  é a credencial") ou a **própria máquina**, quando ela É o diretório (`api.py:800`, `api.py:10071-10076`).

## 3. Onde é guardado — os DOIS lados

| lado | onde | arquivo:linha |
|---|---|---|
| processo (os dois) | env `LECSOR_TOKEN_INGESTAO` desta execução | `api.py:10080` (ativação) · `api.py:790` (cura no boot) |
| disco (os dois) | `ambiente.json` — `ambiente.json` na raiz ou `ground/ambiente.json`, o que existir | `ferramentas.gravar_ambiente` `ground/ferramentas.py:100-126`; ordem em `AMBIENTE_ARQUIVOS` `:87` |
| leitura no boot | `ambiente.json` → env, **só preenche o que estiver VAZIO** | `ferramentas.carregar_ambiente` `:129-151` |
| **bordo** (pacote) | o `ambiente.json` **viaja DENTRO do pacote**, escrito pelo BUILD a partir de `desktop/ambiente.json` | `desktop/construir-instaladores.sh:35-45` (`cp ./ambiente.json ../ground/ambiente.json`) + `desktop/package.json` (`extraResources` de `../ground`, sem excluir `ambiente.json`) + `desktop/servidor.js:64-65` (passa o env ao processo) |
| **terra** (pacote) | idem, quando instalado pelo app único | `construir-instaladores.sh:74` (o papel `terra` sai **sem** o ambiente.json do bordo) |

## 4. Por que o terra recusa o bordo da MESMA licença 7UBN (medido)

O que está dentro do pacote (`desktop/ambiente.json`, igual ao empacotado em
`desktop/dist/unico/win-unpacked/resources/servidor/ground/ambiente.json`):

- `LECSOR_EMBARCACAO = "bancada"` — **não** é a embarcação da licença 7UBN;
- `LECSOR_TOKEN_INGESTAO` de 43 chars, sha256 `7ae22f61d4bf…` — token da embarcação **`bancada`** (a bancada de
  quem construiu o pacote).

O que existe no **diretório** (VPS `187.127.60.250`, `/opt/pipeline/app/db/pipeline.db`): **um** token em
`tokens_ingestao` — `'Bancada testes 2'`, 43 chars, sha256 `c9a7df194f72…`, criado `2026-12-23T13:56:25+00:00`
(é o token que a chave 7UBN provisionou).

Prova direta contra o terra do Servidor 2 (`10.10.100.63:8765`, rota de LEITURA `GET /api/config-desejada`, que
passa pelo mesmo `_token_do_bordo()` e **não grava nada**):

| token apresentado | `/api/config-desejada` | `/api/estado-desejado` |
|---|---|---|
| o do **diretório** (embarcação `Bancada testes 2`) | **401** | **401** |
| o do **pacote** (embarcação `bancada`) | **200** | **200** |

Ou seja: **o terra do Servidor 2 espera o token que veio dentro do pacote** (`bancada`) e recusa o token da
licença que ele mesmo exibe (7UBN) — os dois lados têm "a mesma licença" e **tokens diferentes**.

A comparação é literal e sem chances de reconciliação — `ground/api.py:5463-5469`:

```python
def _token_do_bordo(self) -> bool:
    esperado = (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()   # ← o env DESTA máquina
    recebido = (self.headers.get("Authorization") or "").strip()
    if recebido.lower().startswith("bearer "):
        recebido = recebido[7:].strip()
    return bool(esperado) and hmac.compare_digest(recebido, esperado)
```

Não há conferência de licença, de embarcação nem consulta ao diretório: **a única régua é o env desta máquina**.
Quem instalou o app único no Servidor 2 herdou o `ambiente.json` do pacote (`bancada`); a ativação/cura só
trocaria esse token **se ele estivesse vazio** (`api.py:788`), e ele não está.

## 5. Por que nada se cura sozinho (o defeito)

| caminho | o que faz | arquivo:linha |
|---|---|---|
| cura no boot | só provisiona o token **quando ele está VAZIO** | `api.py:787-806` (`if not (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()`) |
| leitura do `ambiente.json` no boot | só preenche chave **ausente** — arquivo com token velho nunca é corrigido | `ferramentas.carregar_ambiente`, `ground/ferramentas.py:145` |
| entrega recusada (401) | **re-resolve só o ENDEREÇO** no diretório e tenta de novo — o **token não é tocado** | `agente_de_ordens.py:1168` → `licenca.curar_endereco_do_terra` `ground/licenca.py:629-...` (mexe em `endereco`/`terra_cache_endereco`) |
| tela | não diz **de qual embarcação** é o token em uso | `/api/bordo` só devolve `token.presente` |

Efeito medido: o bordo entrega, leva 401, cura o endereço, entrega de novo no mesmo endereço com o mesmo token,
401 outra vez — para sempre, **com a licença correta nos dois lados**. No bordo, o cartão de conexão fica
honesto (a entrega não passou), mas a causa do 401 não é nomeada em lugar nenhum da tela.

## 6. Correção (escopo proposto — ver `plano-token-segue-a-embarcacao.md`)

1. **F1 (P0)** — o token do `ambiente.json` **só vale para a embarcação dele**: se `LECSOR_EMBARCACAO` do arquivo
   (ou a embarcação do token) ≠ `embarcacao_id` da licença desta instalação, ele é **descartado** e o token é
   retomado pela chave (diretório, ou local quando esta máquina é o diretório).
2. **F2 (P0)** — 401 na entrega → **retomar o token pela chave e tentar de novo** (uma vez), do mesmo jeito que o
   D9 já faz com o endereço.
3. **F3 (P0)** — o pacote **não distribui token de embarcação**: o BUILD tira o `LECSOR_TOKEN_INGESTAO` (e a
   `LECSOR_EMBARCACAO`) do `ambiente.json` que entra no instalador; o token nasce na ativação pela chave.
4. **F4 (P1)** — a tela diz a **embarcação do token em uso** e nomeia o descasamento ("o token desta instalação é
   da embarcação `bancada` e a licença é da `Bancada testes 2`") — nada de 401 mudo.
5. **F5 (P0)** — prova vermelha de **instalação migrada com token antigo** (o do pacote, de outra embarcação) →
   401; verde com o token da embarcação → entrega **aceita** e front **BORDO CONECTADO** com último sinal.

## 7. Medições que ficaram em aberto (declarado)

- O `ambiente.json` **da máquina do bordo** que levou 401 não foi lido (sem acesso àquela instalação). O que está
  medido é o lado do terra (aceita o token do pacote, recusa o do diretório) e que o bordo **não** está mandando o
  token do pacote — senão seria 200.
- O aceite continua sendo **na tela do Servidor 2**, com a entrega real: `10.10.100.63:8765` está no ar em 0.87.3.
