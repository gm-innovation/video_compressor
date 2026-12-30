# Declaração — a TROCA LEGÍTIMA DE CHAVE do teste 2 (conserto)

Dono, 30/12/2026. Conserto aprovado a partir da declaração medida em `5126ffa`
(`declaracao-recusa-da-troca-de-chave-teste-2.md`). Tudo abaixo é medido, com `arquivo:linha`.

## 1. O que mudou (arquivo:linha)

| Onde | Antes (defeito) | Depois (conserto) |
|---|---|---|
| `ground/licenca.py:650-677` | — (não existia) | `conferir_identidade_da_troca(terra_da_chave, identidades_desta_maquina, terra_guardado)` — a chave é aceita quando o terra dela está entre as identidades **desta máquina** |
| `ground/api.py` (`_identidades_de_terra`) | — (não existia) | as identidades desta máquina: `LECSOR_TERRA_ID` + `licenca.json` + os ids do diretório apontados para o endereço que ela anuncia |
| `ground/api.py:10556` (`_assentar_no_terra`) | `conferir_terra_esperado(ja_sou, lic["terra_id"])` com `ja_sou` = terra_id do **próprio diretório** (`licenca.py:685-688`) | `conferir_identidade_da_troca(lic["terra_id"], self._identidades_de_terra(), guardado)` — a referência é a máquina que pede a troca |
| `ground/api.py` (ativação) | gravava a licença e auditava só `licenca_guardada_no_terra` | audita `licenca_reativada_em_outra_embarcacao` nomeando embarcação e terra **de/para**, e declara `divergencia` (RN-43/RN-45) |
| `ground/api.py` (`licenca_do_terra(..., deferir_uso=)`) | o uso era contado na RESOLUÇÃO (a recusa já contava) | `deferir_uso=True` na ativação: o uso é contado **só na aceitação** |
| `ground/api.py` (`_validar_chave_no_central`) | recusa do central chegava à tela como *"nao falei com o SERVIDOR CENTRAL"* | recusa **respondida** vai como veio (`recusada_pelo_central` + causa real do central); a mensagem de rede fica só para quando ninguém atendeu |

**RN-45 x `terra_id` (declarados diferentes):** a identidade da MÁQUINA (`DESKTOP-83326N1-50f06fba`) e o
`terra_id` (`servidor-2`) são coisas distintas — a chave resolve o `terra_id`; a identidade da máquina é a
pegada dela (hostname/MAC). A conferência da troca usa o `terra_id` desta máquina; a pegada da máquina segue
auditada na reativação.

## 2. Prova (vermelho → verde)

`tests/test-095-a-troca-legitima-de-embarcacao-no-terra.py`, no banco e no `licenca.json` de verdade (pasta
temporária, schema do pacote, chaves de prova falsas — nunca valor de chave real).

- **VERMELHO** no commit `5126ffa` (código anterior ao conserto), RC=1: a prova dirige o caminho real de
  ativação e a TELA do terra responde
  `HTTP 403 — esta chave é de outra identidade: ela aponta para um terra diferente desta máquina`
  → **é a recusa da foto do dono, reproduzida linha a linha**.
- **VERDE** na árvore do conserto, RC=0: `HTTP 200 — troca aceita`; a licença desta máquina passa a
  `Bancada testes 2` / `servidor-2`; o uso é contado **uma vez**; a reativação fica auditada
  (`bancada -> Bancada testes 2 (terra vps-principal -> servidor-2; divergencia=sim)`); a chave de um terra
  ALHEIO é recusada com a causa nomeada e **sem** contar uso; a recusa respondida pelo central chega à tela
  com a causa real e **sem** "nao falei com o SERVIDOR CENTRAL".
- Suíte da área (`LECSOR_SUITE_APENAS='test-093*,test-094*,test-095*'`): **OK, 51,4 s**.

## 3. O resíduo de uso (declarado, sem apagar auditoria)

Medido no diretório em 30/12 13:05:

- `lic-be16a59b23eb` (`…7UBN`, embarcação `Bancada testes 2`): `Engenharia01-e4b018b7` (22/12 13:04 → 30/12
  12:47) **e** `DESKTOP-83326N1-50f06fba` (22/12 15:07 → **30/12 12:49:30**, o instante da recusa).
- `lic-e1c47dea0350` (`…VR9U`, embarcação `bancada`): `DESKTOP-78DSH57-dd02cbca` **e**
  `DESKTOP-83326N1-50f06fba` (o Servidor 2 usando a chave da bancada — o pareamento errado de ontem).

Como o conserto trata:

1. **Daqui para a frente não há resíduo novo**: `deferir_uso` faz o uso ser registrado uma única porta — a
   ativação **aceita**. Troca recusada não toca `licenca_usos` (provado na parte C da `test-095`).
2. **O resíduo existente NÃO é apagado**: `licenca_usos` é o registro de quem já usou a chave (com
   `primeiro_em`/`ultimo_em`), e a trilha da recusa segue inteira em `auditoria_acesso`
   (`licenca_recusada_no_terra`, 30/12 12:49:30). Apagar a linha apagaria o histórico do uso legítimo de
   22/12 — o que o dono proibiu.
3. **`maquinas_max=1` não é porteiro** (`ground/licenca.py:11`: *"`maquinas_max` virou REGISTRO de uso, nunca
   porteiro"* — o `409` daquele ponto não existe mais). Duas máquinas na mesma chave não bloqueiam nada;
   o admin vê quem usou e quando.
4. Quando o dono trocar a chave na tela do Servidor 2 (`…7UBN`), a ativação **aceita** registra
   `DESKTOP-83326N1-50f06fba` sob `Bancada testes 2` — e aí o uso passa a contar para o pareamento certo.

## 4. O anúncio espúrio de `vps-principal` (medido e corrigido)

**Medição (diretório, 30/12 13:05):** `vps-principal` estava com `endereco = http://10.10.100.25:8765`,
`anunciado_em = 2026-12-30T12:47:21+00:00` — ~2 min antes da recusa da troca.

**Por que (arquivo:linha):** o boot do lado terra (`ground/api.py:1004-1010`) anuncia com o `terra_id` **da
licença** (`lic.get("terra_id")`) e grava no diretório DISTANTE. O Servidor 2 carregava a chave da bancada
(`…VR9U`, embarcação `bancada`), cuja embarcação aponta `vps-principal` — então ele se anunciou **sob o id do
VPS**, com o endereço **dele** (`10.10.100.25:8765`), sobrescrevendo a linha do VPS. Não é bug de escrita: é
o **pareamento errado de ontem** (teste 1 travestido de teste 2) aparecendo no diretório. Enquanto o bordo da
bancada resolve o terra dele pela chave `…VR9U`, ele recebia **o endereço do Servidor 2** como se fosse o
VPS — linha errada que quebra o teste 1.

**Corrigido (com backup e registro, nada apagado):**

- backup: `/opt/pipeline/db-antes-correcao-vpsprincipal-20261230-130513.db`
- registro: `/opt/pipeline/correcao-vps-principal-20261230-130514.json` (o "antes" completo + o motivo)
- auditoria: `terra_endereco_corrigido | vps-principal: http://10.10.100.25:8765 -> http://187.127.60.250:8085`
- releitura (medida): `vps-principal = http://187.127.60.250:8085` (o endereço que a PRÓPRIA VPS mede:
  `endereco_anunciavel()` no VPS = `http://187.127.60.250:8085`, máquina `srv1918673-726d5789`),
  `servidor-2` intacto.

**A correção só é durável depois da troca da chave na tela do Servidor 2**: o boot dele anuncia de novo com o
`terra_id` da licença — com a chave `…7UBN` ele anuncia `servidor-2` (a linha dele), não mais o VPS.

## 5. Observado no diretório durante esta medição (declarado, fora desta frente)

O bordo da bancada (teste 1) está **entregando ao terra do VPS a cada ~10 s e levando recusa**:
`entregas_recusadas` = `bancada -> bancada`, motivo **"token de ingestão inválido nesta instalação"**
(última às 13:04:43, sequência desde 13:02). As câmeras da bancada **estão anunciando**
(`anuncio_bordo`, 189.1.136.122, 13:04:01). É a frente do token (D15/T025, rotação do token da bancada
pendente), não a desta troca de chave — declarado aqui para não ser confundido com o verde da F10.
