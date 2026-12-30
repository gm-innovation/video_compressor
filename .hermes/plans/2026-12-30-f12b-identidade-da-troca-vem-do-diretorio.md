# 075 F12-b — a identidade da troca de chave vem do DIRETÓRIO (não da chave antiga)

Dono, 30/12/2026 (após o aceite falhar com a 0.102.0 na mão). Conserto anterior provado em laboratório e
recusado na máquina real — pelo critério de 29/12 isso é **defeito aberto**, não veredito. Este é o plano.

## 1. O que foi MEDIDO (antes de qualquer código)

| Medição | Onde | Resultado |
|---|---|---|
| A recusa da tela "esta chave é de outro terra: ela aponta para servidor-2, e esta máquina é vps-principal" | `_validar_chave_no_central`, `ground/api.py:10849-10861` (lado TERRA) | a mensagem nasce no **terra**, DEPOIS do central aceitar |
| O central aceitou a ativação? | `auditoria_acesso` do diretório, `licenca_ativada \| lic-be16a59b23eb -> Bancada testes 2`, **30/12 13:45:23** | **SIM** — a recusa é do lado terra |
| Qual identidade o terra usou | `licenca.json` do Servidor 2: `terra_id = vps-principal` (herdado da chave antiga `…VR9U`/embarcação `bancada`); `/api/licenca` mostra `terra_id_da_chave = vps-principal` | a referência é a **identidade herdada da chave antiga** |
| Por que `_identidades_de_terra()` não salvou | `ground/api.py:10576-10596`: usa `licenca_modulo.ler()` (a licença DO PROCESSO) + o DB local do processo + `endereco_anunciavel()` — no terra isso dá `['vps-principal']`; o DB local não tem o `servidor-2` | o `servidor-2` nunca entrava na lista |
| Qual identidade deveria mandar | RN-45: a máquina física é `DESKTOP-83326N1-50f06fba`; o diretório resolve a chave do notebook para **`servidor-2` em `http://10.10.100.25:8765`** (`diretorio_eventos` 2291, 12:08:38) | endereço anunciado + pegada da máquina |
| O anúncio espúrio voltou | `terras`: `vps-principal` **de novo** com `http://10.10.100.25:8765`, `anunciado_em 13:44:50` (a correção das 13:05 foi sobrescrita pelo boot do Servidor 2) | cada boot do Servidor 2 rouba o endereço do VPS |

## 2. A regra (o que o conserto faz)

- **RN-58** — a identidade da máquina na troca vem do **DIRETÓRIO**: os `terras` que anunciam o endereço que
  ela mede de si (`endereco_anunciavel()`) **e/ou** cuja pegada de máquina (`DESKTOP-…`, RN-45) é a dela. A
  identidade **herdada da chave antiga** (`licenca.json.terra_id`) deixa de ser referência: ela vira
  **declaração** (`de`/`divergência`) e **não veta** a troca.
- **RN-59** — a troca **reativa esta máquina física** na nova embarcação e isso fica **auditado**
  (`licenca_reativada_em_outra_embarcacao`, com a pegada da máquina e o de/para); a recusa não conta uso.
- **RN-60** — o anúncio de um endereço **já anunciado por outro terra** é **recusado**, com o conflito
  declarado — nunca sobrescrever em silêncio (é o que rouba o endereço do VPS a cada boot do Servidor 2).
- Sem identidade nenhuma medida (diretório fora do ar e nada local): a chave **segue** e a divergência é
  **declarada na tela** — quem decide o pareamento é o dono. Chave de terra **alheio** (com identidade
  conhecida) continua **recusada com a causa real**.

## 3. Mudanças (arquivo:linha, previsto)

1. `ground/terras.py`
   - `garantir_schema`: coluna `maquina TEXT NOT NULL DEFAULT ''` na tabela `terras` (idempotente).
   - `anunciar(..., maquina="")`: grava a pegada de quem anuncia; **recusa** o endereço que outra linha já
     anuncia (RN-60, `evento=anuncio_recusado` + motivo nomeado).
   - `identidades_da_maquina(c, endereco, maquina)`: ids cujo `endereco` **ou** `maquina` batem.
2. `ground/api.py`
   - rota `POST /api/diretorio/identidades` (leitura; mesmo portão do `/api/diretorio/anunciar`: credencial ou
     chave válida): corpo `{endereco, maquina, chave}` → `{ok, identidades:[{id,nome,endereco}]}`.
   - `_identidades_de_terra(endereco=None, maquina=None)`: (a) **diretório** pela rota nova; (b) DB local via
     `identidades_da_maquina`; (c) `LECSOR_TERRA_ID`; **sem** o `terra_id` herdado.
   - `_validar_chave_no_central` (lado terra): a conferência passa a usar
     `_identidades_de_terra(endereco_anunciavel(), licenca_modulo.maquina())`; o herdado entra só na
     declaração; audita a reativação **e** o reanúncio na embarcação nova.
   - `_trocar_licenca`: o ramo local (`sem central`) usa a mesma conferência nova (hoje ainda usa
     `conferir_terra_esperado(ja_sou, …)` com `ja_sou` herdado — mesmo defeito).
   - os anúncios (boot `:1004`, `_assentar_no_terra` `:10710`, `_trocar_licenca` `:10935`) passam a levar
     `maquina=licenca_modulo.maquina()`.
3. `ground/licenca.py` — `conferir_identidade_da_troca(terra_da_chave, identidades, terra_guardado)`: o
   `guardado` deixa de ser referência (é só `de`/`divergencia`); sem identidade conhecida, aceita e declara.

## 4. Prova (o estado REAL tem de ser montado, senão não prova nada)

`tests/test-096-a-troca-de-chave-pela-identidade-do-diretorio.py`, no mesmo processo, com **dois** bancos e
**duas** licenças (troca-se `api.BANCO`/`LECSOR_LICENCA` entre os lados pelo dispatcher do
`licenca.pedir_ao_terra` — o central atende de verdade a rota `/api/diretorio/identidades`):

- **estado montado**: TERRA = Servidor 2 (licença `…VR9U`, embarcação `bancada`, `terra_id=vps-principal`
  herdado; DB local SEM `servidor-2`; endereço medido `http://10.10.100.25:8765`; pegada
  `DESKTOP-83326N1-50f06fba`); DIRETÓRIO = `servidor-2` **nesse** endereço (e `vps-principal` no endereço do
  VPS). Chave nova = `…7UBN` (embarcação `Bancada testes 2`, terra `servidor-2`).
- **vermelho** (código de hoje): a troca é recusada com a frase da foto, *"esta chave é de outro terra: ela
  aponta para servidor-2, e esta máquina é vps-principal"* — reproduzida.
- **verde**: troca aceita; a licença do terra passa a `Bancada testes 2`/`servidor-2`; a pegada auditada; o
  terra reanuncia sob `servidor-2`; uso contado **uma** vez.
- **negativo**: chave cujo terra é alheio de verdade (`servidor-9`, outro endereço e outra pegada) →
  recusada com a causa real, licença intacta, **sem** uso novo.
- **RN-60**: o diretório **recusa** o anúncio do endereço do VPS feito pelo terra (`vps-principal` deixa de
  ser roubado) e declara o conflito.
