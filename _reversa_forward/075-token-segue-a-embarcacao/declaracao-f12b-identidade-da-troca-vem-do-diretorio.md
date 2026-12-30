# Declaração — F12-b: a identidade da troca de chave vem do DIRETÓRIO

Dono, 30/12/2026. A sua segunda foto (**10:45**, terra do Servidor 2 já em **v0.102.0**, central 0.102.0)
mostrou que o conserto da F12 **não fechou**: a troca para a chave terminada em **7UBN** foi recusada de novo.
Pelo seu critério de 29/12 isso não é veredito — é **defeito aberto**. Esta é a medição e o conserto.

## 1. A mensagem da sua tela, e de onde ela nasce

> *"A nova chave não foi aceita: esta chave é de outro terra: ela aponta para servidor-2, e esta máquina é
> vps-principal — a chave atual continua valendo e nada foi desligado."*

| Medição | Onde | Resultado |
|---|---|---|
| O central aceitou ou recusou? | `auditoria_acesso` do diretório | **ACEITOU**: `licenca_ativada \| lic-be16a59b23eb -> Bancada testes 2`, **30/12 13:45:23**. A recusa nasceu **depois**, no terra |
| Onde a mensagem nasce | `ground/api.py` `_validar_chave_no_central` (lado TERRA) | a conferência roda na máquina que pede a troca, **depois** da resposta do central |
| Qual identidade ela usou | `licenca.json` do Servidor 2 | `terra_id = vps-principal` — **herdado da chave ANTIGA** (`…VR9U`, embarcação `bancada`); `/api/licenca` mostra `terra_id_da_chave = vps-principal` |
| Por que a lista não tinha `servidor-2` | `ground/api.py` `_identidades_de_terra()` (como estava) | lia `LECSOR_TERRA_ID` + o `terra_id` do **próprio** `licenca.json` + os ids do banco LOCAL — e o banco local do Servidor 2 **não conhece `servidor-2`** |
| Quem é esta máquina de verdade | diretório (`diretorio_eventos` 2291, 12:08:38) | a chave do notebook resolve para **`servidor-2` em `http://10.10.100.25:8765`** — o endereço que **esta** máquina mede de si; a pegada física (RN-45) é **`DESKTOP-83326N1-50f06fba`** |
| O endereço do VPS foi roubado de novo | `terras` | `vps-principal` com `http://10.10.100.25:8765`, `anunciado_em` **13:44:50** — a correção das 13:05 foi sobrescrita no boot do Servidor 2 |

**A causa em uma frase:** a conferência comparava a chave nova com a identidade **herdada da chave velha**
(`vps-principal`), em vez de com a identidade **desta máquina** (o `servidor-2` que o diretório conhece no
endereço dela). Trocar de embarcação era impossível por construção.

## 2. O conserto (Reversa: `requirements.md` §3.12 — RN-58/59/60)

**Regra (a sua):** *"quem decide o pareamento é o dono na tela; a conferência valida a chave no central e
reativa esta máquina física na nova embarcação, com auditoria, sem a identidade da chave antiga vetar a troca.
Chave de terra alheio de verdade continua recusada com causa real, e recusa não registra uso."*

| Antes | Depois | Onde |
|---|---|---|
| `_identidades_de_terra()` = `LECSOR_TERRA_ID` + `terra_id` do `licenca.json` (herdado) + ids do banco local | `_identidades_de_terra(endereco, maquina)` = o que o **DIRETÓRIO** conhece desta máquina (**endereço medido** e/ou **pegada RN-45**) + o banco local + o ambiente; o **herdado não entra** | `ground/api.py` |
| `conferir_identidade_da_troca` usava o `guardado` como referência | o `guardado` é só **declaração** (`de`/`divergencia`); sem identidade conhecida, a chave **segue** e a divergência é declarada | `ground/licenca.py` |
| a coluna `terras` não tinha quem anunciou | coluna nova **`maquina`** (a pegada RN-45 de quem anuncia) | `ground/terras.py` (`garantir_schema`, `anunciar`) |
| não havia como perguntar ao diretório quem é esta máquina | rota nova de leitura **`POST /api/diretorio/identidades`** (mesmo portão do anúncio) | `ground/api.py` |
| o anúncio sobrescrevia o endereço de outro terra em silêncio (o roubo do `vps-principal` a cada boot) | **RN-60**: o anúncio de um endereço que outra linha já anuncia é **recusado** e o conflito **declarado** | `ground/terras.py` (`anunciar`) |
| o uso era contado na resolução (antes do veredito) | o uso é contado no **anúncio autenticado** (ativação aceita); **recusa nunca conta** | `ground/terras.py` (`_contar_uso`) |
| o ramo local (instalação que é o próprio diretório) ainda usava `conferir_terra_esperado(ja_sou, …)` | usa a **mesma** conferência nova | `ground/api.py` (`_trocar_licenca`) |

## 3. A prova — vermelho com o estado REAL, verde com a troca aceita

`tests/test-096-a-troca-de-chave-pela-identidade-do-diretorio.py` monta **duas máquinas no mesmo processo**
(o DIRETÓRIO com o banco de verdade e o TERRA = Servidor 2 com a chave antiga, o `terra_id` herdado e o banco
local sem `servidor-2`) e dirige o **caminho da tela**.

- **Vermelho** em `f746898` (o código de hoje) — a recusa da sua foto, **reproduzida**:
  `HTTP 403 — esta chave é de outro terra: ela aponta para servidor-2, e esta máquina é vps-principal`.
- **Verde** na árvore do conserto: **HTTP 200**; a licença passa a `Bancada testes 2` / `servidor-2`; a
  **pegada** `DESKTOP-83326N1-50f06fba` fica na licença e auditada (`licenca_reativada_em_outra_embarcacao`);
  o `servidor-2` passa a declarar a pegada no diretório; o **uso é contado uma vez**; a chave de terra alheio
  (`servidor-9`) é **recusada com a causa, sem trocar nada e sem uso**; o anúncio do endereço alheio é
  **recusado com o conflito declarado**.
- **Suíte da área** (`test-093*,test-094*,test-095*,test-096*`): **OK** (56,5 s).

## 4. O que fica DECLARADO (nada apagado)

- **A recusa já gravou uso** (`licenca_usos`): a chave `…7UBN` ficou com `Engenharia01` + `DESKTOP-83326N1`.
  **Não apago** — o uso de 22/12 é legítimo e a trilha da recusa segue em `auditoria_acesso`. Daqui para
  frente a recusa **não** deixa resíduo novo (o uso só entra no anúncio autenticado).
- **`vps-principal`** foi corrigido para `http://187.127.60.250:8085` em 30/12 13:05 e **roubado de novo às
  13:44:50** pelo boot do Servidor 2 (que carrega a chave da bancada). Com a **RN-60** o roubo passa a ser
  **recusado e declarado**; a correção da linha é durável **depois da troca da chave**.
- `maquinas_max = 1` continua sendo **registro de uso**, nunca porteiro.

## 5. O que falta (fora desta frente, na sua palavra)

1. **`aprovado`** para o bump **0.103.0**, a release pelo GitHub e o **deploy do central** na VPS (a rota nova
   e a RN-60 são do central; a conferência nova é do app do terra).
2. Instalar a 0.103.0 no **Servidor 2** e trocar a chave na tela — o aceite é o seu: **troca aceita na tela,
   sinal contínuo do notebook ≥ 5 min, foto das duas telas com a versão no cabeçalho**.
3. `test-095` (F12) fica como prova de regressão: a troca legítima também passa por ela.
