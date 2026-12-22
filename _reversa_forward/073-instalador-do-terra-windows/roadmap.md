# 073 — roadmap (plan) — o app do terra pede SÓ a chave

Rodada: 073 · Pedido 2 (dono, 22/12/2026) · Estágio: `plan` (aguardando o **aprovado** do dono) · Round: 0.80.0.

## §1 Objetivo

Na máquina do lado terra, a **primeira abertura do app pede SÓ a chave da licença** — a mesma chave do bordo e a
que o admin mostra — e, a partir dela, o app **descobre sozinho quem ele é e onde está**: valida a chave no
diretório, resolve o `terra_id` esperado, grava a identidade localmente (atômico + backup) e **anuncia o próprio
endereço**. Nenhum campo de e-mail, senha ou endereço IP na ativação. Chave errada é recusada com erro claro e
**nada é gravado**. Ativado, o app abre o painel do terra sem pedir credencial de ativação.

## §2 Estado atual (medido — o defeito D2)

| fato | arquivo:linha |
|---|---|
| A superfície `terra` abre `/entrada` (login da VPS) | `desktop/main.js:167` |
| `precisaDeLicenca` só é calculado com a captura local ligada | `desktop/main.js` `definirEnderecoDaEntrada()` |
| Papel `terra` não tem `capturaLocal` nem `servidorLocal.ligado` | `desktop/papeis.json` |
| Entrada cai em `config.base` (VPS) quando a captura não está ligada | `desktop/configuracao.js:114` |
| O menu pede o IP e grava `config.base` | `desktop/main.js:501`, `:517` (`pedirTexto('Endereco do lado terra', …)`) |
| As rotas de licença são LOCAIS (não encaminhadas) | `ground/api.py:70-72` (`ROTAS_CAPTURA_LOCAIS`) |
| O diretório resolve chave → terra | `ground/terras.py:293`, `ground/api.py:6512` |
| O terra sabe anunciar o endereço | `ground/terras.py:272` |
| A licença local grava atômico e troca validando | `ground/licenca.py:327`, `:360` |

## §3 Princípios da rodada (não negociáveis)

1. **Um só caminho de licença** no produto: a tela é a mesma (`/licenca`), muda quem responde (o PC de captura ou
   o próprio terra). Nada de segunda tela só para o terra.
2. **A chave é a única credencial de ativação.** O que o app precisa depois dela (identidade, endereço) ele
   **resolve**, não pergunta.
3. **Nada é gravado quando a chave não vale** — e a licença que já existe fica intacta (mesmo princípio do
   `trocar_chave` da v0.78.0).
4. **Isolamento da 070 intacto:** identidade esperada × respondida é conferida (`conferir_terra_esperado`);
   endereço não resolvido é `pendente` explícito, nunca "escolhe um sozinho".
5. **A autenticação de acesso remoto não muda.** O que muda é só a ativação **nesta máquina**.

## §4 Fases e prioridades

### Fase 1 — Preparação (P0)
- **P0** Medir o fluxo de hoje no app do terra (feito: tabela §2).
- **P0** Escrever `requirements.md` + `clarify.md` + este `roadmap.md` + `actions.md` e **pedir o aprovado**.
- **P1** Fotografar a tela atual do terra (login) e a do bordo ativado, para o antes/depois.

### Fase 2 — Testes (P0)
- **P0** Prova vermelha: com o código de HOJE, a prova mede que a ativação do terra **não** oferece a chave
  (falha nomeada: "a primeira abertura do terra não é a tela da chave"), que **existem** campos de e-mail/senha/IP
  no caminho, e que chave inválida **não** tem resposta de recusa no lado terra.
- **P0** A prova sobe o **próprio servidor** (harness local, sem VPS) com o diretório dublado — determinística e
  sem rede real (hosts sob `.invalid` para endereço de fora).

### Fase 3 — Núcleo (P0)
- **P0** Papel `terra` nasce com o sinal de "exige licença" (sem subir captura) — `desktop/papeis.json` +
  `desktop/configuracao.js` (o papel declara; config velha da máquina não desfaz).
- **P0** `desktop/main.js`: com esse sinal, a entrada **é a tela da chave** (`/licenca`) na primeira abertura e o
  **painel** depois de ativada; o item de menu que hoje pede o IP **some/para de ser o caminho** para o terra.
- **P0** O terra **atende a ativação em si mesmo**: `POST /api/licenca/ativar` no papel terra valida a chave no
  diretório, resolve o `terra_id`, grava com `licenca.gravar()` (atômico + backup), registra auditoria e responde
  erro claro sem gravar quando não vale.
- **P0** **Anúncio automático do endereço** (`terras.anunciar()`) logo depois da ativação e na subida do serviço.
- **P0** **Trocar chave no painel do terra**: valida antes de substituir (`licenca.trocar_chave()`); chave errada
  não derruba a atual.

### Fase 4 — Integração (P0)
- **P0** Suíte da área verde + regressão completa **contra o HEAD** (comparação linha a linha das falhas).
- **P0** Bump + pacotes (exe do terra, zip, tar.gz) com **limpeza conferida dentro** de cada pacote + publicação
  da release no GitHub — **depois** do commit no `main` (ordem do dono).
- **P0** Deploy do lado terra na VPS **a partir do `main`**, com backup, e `/api/saude` = 200.

### Fase 5 — Polimento (P1/P2)
- **P1** T022 (T010 da 030): o instalador do Windows **registrar o serviço** e o endereço público sem passo manual.
- **P2** Documentar o novo passo único no runbook do terra (vault) e no `README` do instalador.

## §5 Interfaces (contratos tocados)

| rota | hoje | depois |
|---|---|---|
| `GET /licenca` | tela da chave (servida localmente no bordo) | **igual** — passa a ser servida também pelo terra (`ground/api.py:5473`) |
| `GET /api/licenca` | devolve o estado local (`licenca.resumo()`) | **igual** + informa se o papel é o terra |
| `POST /api/licenca/ativar` | valida no lado terra via `pedir_ao_terra(...)` | no papel terra, **valida em si mesmo** (diretório local) e grava a identidade |
| `POST /api/licenca/trocar` | troca validando antes de substituir | **igual**, disponível no painel do terra |
| `POST /api/diretorio/anunciar` | anúncio do terra (070 T010/T011) | **igual**, chamado automaticamente pelo terra |

## §6 Data-delta (o que entra no `licenca.json` do terra)

`chave` (cifrada), `chave_ultimos4`, `terra_id` (identidade esperada, resolvida pela chave), `endereco`
(o próprio endereço anunciado), `terra_cache_endereco`, `diretorio`, `ativada_em`, `origem: "terra"`, `maquina`.
Nenhum campo novo fora dos que `ground/licenca.py` já grava — a rodada **liga** as peças, não inventa formato.

## §7 Riscos e mitigação

| risco | mitigação |
|---|---|
| Ativar no terra encaminhando para si mesmo (laço) | o papel terra atende a rota localmente (DT3) e a prova cobre o caso |
| Sessão local dispensada no painel vazar para acesso remoto | `self._local()` (por endereço de origem) — a prova mede o 401 de fora |
| Chave de outra identidade ativando o terra errado | `conferir_terra_esperado` antes de gravar (070 T008); recusa sem gravar |
| Endereço anunciado errado (NAT/hostname) | o anúncio sai do que a máquina **sabe de si**; pendente explícito quando não resolve |

## §8 Fora de escopo

Ver `requirements.md` → **Fora de escopo** (T010 da 030, arm64, canal de atualização, `entrada/`/`portal/`, login
de admin/cliente/observador).

## §9 Mapa de prova

| critério | prova |
|---|---|
| C1 (0 campos e-mail/senha/IP) | prova nova: a ativação do terra só tem o input `#chave`; nenhum `input[type=email]`, `input[type=password]`, nem campo de endereço no DOM |
| C2 (1 passo) | a prova ativa com a chave e mede que o app passa ao painel sem outro pedido |
| C3 (inválida ⇒ nada gravado) | `licenca.json` ausente/hash idêntico depois da recusa + erro escrito na resposta |
| C4 (válida ⇒ grava + anuncia) | `terra_id` no `licenca.json` e o dublê do diretório registrando o `anunciar` |
| C5 (trocar com chave errada) | hash do `licenca.json` idêntico e serviço de pé |
| C6 (prova vermelha) | mesma prova no código de HOJE, com as falhas nomeadas por caso |
| C7 (pacotes) | conferência dos 3 pacotes (0 proibidos dentro) + release publicada com os 4 assets |
| aceite final | tela real do Servidor 2 na mão do dono (**não é prova minha**) |

## §10 Critério de pronto

1. `desktop/main.js` + `desktop/papeis.json` + `desktop/configuracao.js`: o papel terra abre `/licenca` na
   primeira abertura (sem e-mail/senha/IP) e o painel depois de ativado.
2. `ground/api.py` + `ground/licenca.py` + `ground/terras.py`: ativação no terra valida no diretório, resolve a
   identidade, grava atômico com backup, audita, recusa sem gravar, e anuncia o endereço sozinho.
3. `tests/`: prova nova verde + **a mesma prova vermelha no código antigo** (falhas nomeadas), e a prova no
   `tools/regressao-0130.py`.
4. Regressão da área: mesmos vermelhos do HEAD (comparação **linha a linha**), nenhum novo.
5. Commit no `main` **antes** do deploy; deploy do lado terra na VPS a partir do `main`; `/api/saude` = 200.
6. Release publicada com os pacotes limpos e conferidos; **a rodada só fecha com o aceite do dono na tela do
   Servidor 2** — teste verde sozinho não fecha.
