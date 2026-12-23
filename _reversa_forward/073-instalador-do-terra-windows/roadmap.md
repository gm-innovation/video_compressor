# 073 — roadmap (plan) — Pedido 3 (D7): o FRONT PROPRIO do terra

Rodada: 073 · Pedido 3 (dono, 22/12/2026) · Estágio: `plan` (**aguardando o aprovado + a liberacao de gate**) · Round: 0.85.0 (o bump so' sai depois do commit no `main`).

## §D7.1 Objetivo

Ativado com a chave, o app do terra abre o **front proprio do terra** — uma tela inicial que **prova identidade e
comunicacao**: de quem e' este terra, se o bordo responde e ha quanto tempo, o estado de cameras/radar sem abrir
video, por onde ele esta' sendo alcancado, a saude da propria maquina e os erros/recusas recentes. Estado errado
(bordo de outra embarcacao, terra pendente, sem anuncio, sem sinal) e' **obvio** na tela.

## §D7.2 Estado atual (medido — ver `requirements.md` D7 para a tabela completa)

| fato | arquivo:linha |
|---|---|
| Depois de ativar, o terra vai para o painel que o servidor indica (`/admin`) | `licenca/index.html:198-203`, `ground/api.py:8932` |
| A janela do app carrega `<servidor local>/admin` | `desktop/main.js:290` |
| O admin e' generico: nao prova identidade nem comunicacao | `admin/index.html`, `admin/admin.js` |
| As leituras dos 6 blocos JA' existem no servidor | `ground/api.py`: `8938`, `6316`, `5900`, `6332`, `6248`, `5396`, `6505`, `6596`, `6646`, `6600`, `6526` |
| Nao existe front proprio do terra | medido: nenhuma tela/rota propria do papel `terra` |

## §D7.3 Principios (nao negociaveis)

1. **A tela inicial PROVA, nao navega:** os 6 blocos do pedido aparecem juntos, sem abrir video e sem abrir admin.
2. **Um so caminho de licenca e de ponta:** o front e' servido pelo servidor global local desta maquina (D5/D6);
   nada de novo canal, nada de nova credencial.
3. **O dado e' o do servidor:** o front so' desenha o que as rotas ja' medem (RN-14). Leitura que faltar entra
   declarada, com ID proprio.
4. **Estado errado nunca vira verde** (RN-15) e a regua de "no ar" e' a MEDIDA do fluxo.
5. **Nada muda para quem e' de fora:** login remoto intacto, dispensa so' local, isolamento da 070 e licenca por
   embarcacao intactos (C24).

## §D7.4 Fases e prioridades

### Fase 1 — Preparacao (P0)
- **P0** `requirements.md` D7 + aceite C16..C24, `clarify.md` RN-13..RN-17, este plano, `actions.md` T054.. e
  **pedir o aprovado + a liberacao de gate dos caminhos novos** (checkpoint do dono).
- **P0** Medir o payload real de cada uma das 11 rotas na **instalacao viva** (a que responde hoje, com a chave do
  Servidor 2) e fixar no plano o que cada bloco consome — nenhum campo inventado.
- **P1** Fotografar a tela de hoje (o `/admin` que o terra abre) para o antes/depois do aceite.

### Fase 2 — Testes (P0)
- **P0** Prova vermelha, nomeada por bloco: (a) ativado, o destino do papel `terra` **nao** e' mais `/admin`;
  (b) a tela inicial traz os **6 blocos** com dado real do servidor; (c) estado errado pinta ERRO; (d) remoto
  continua 401 e a dispensa e' so' local.
- **P0** A prova sobe os **dois servidores de verdade** (o local do terra e o lado terra — como a prova do D5) com
  um diretorio dublado, e le' o **DOM**: texto visivel de cada bloco, sem video e sem Playwright obrigatorio.

### Fase 3 — Nucleo (P0)
- **P0** A tela do front do terra (caminho novo, servido pelo servidor local) com os 6 blocos.
- **P0** Ligacao do destino: `licenca/index.html` + `desktop/main.js` mandam o papel `terra` para o front (nao para
  o `/admin`), mantendo o `/admin` para operacao.
- **P0** Leitura nova **somente se** a medicao da Fase 1 mostrar lacuna (ex.: tempo desde o ultimo sinal, caminho de
  conexao em uso) — cada uma com ID proprio no `actions.md`.

### Fase 4 — Integracao (P0)
- **P0** Suite da area verde + regressao **contra o HEAD** (falhas comparadas **linha a linha**), prova nova no
  harness.
- **P0** Commit no `main` **primeiro**; depois bump + pacotes conferidos **dentro** de cada pacote + release.
- **P0** Deploy do lado terra na VPS **a partir do `main`**.

### Fase 5 — Polimento (P1/P2)
- **P1** Textos em linguagem humana revisados (sem jargao: porta liberada / encontro via VPS / tunel).
- **P2** Runbook no vault (segundo cerebro) com o que a tela inicial mostra e como ler cada estado.

## §D7.5 Interfaces (o que o front consome — todas JA' existem)

| bloco | rota | hoje |
|---|---|---|
| 1 identidade | `GET /api/licenca` | estado local da licenca (+ `painel`) |
| 2 bordo/ultimo sinal | `GET /api/frota-resumo`, `GET /api/saude-do-bordo` | bordo por embarcacao, saude do bordo |
| 3 cameras/radar | `GET /api/cameras`, `GET /api/cameras/prontidao`, `GET /api/embarcacoes/radar` | estado medido por camera + prontidao local |
| 4 anuncio/caminho | `GET /api/terras`, `GET /api/vinculo/terra`, `GET/POST /api/diretorio/resolver\|anunciar` | diretorio e vinculo |
| 5 saude/atualizacao | `GET /api/saude`, `GET /api/atualizacao/terra` | servico, versao, atualizacao |
| 6 erros/recusas | `GET /api/auditoria` | auditoria_acesso (recusas de identidade, sessao) |

## §D7.6 Riscos e mitigacao

| risco | mitigacao |
|---|---|
| virar um segundo admin (duplicar tela e regra) | o front so' LE e so' prova; operacao continua no `/admin` |
| tela "verde" com dado ausente | estado ausente = ERRO declarado (RN-15); a prova mede o texto |
| front cair para o lado terra (o defeito do D6) | servido pelo servidor local; a prova cobre o caminho real da ponte |
| caminho novo fora do gate do Reversa | liberacao por fase pedida no checkpoint (RN-16) — nada e' escrito antes |

## §D7.7 Fora de escopo

Operacao/administracao (continua no `/admin`); abrir video na tela inicial; `entrada/`/`portal/` (legado fechado);
redefinir a licenca por embarcacao (D3 fechado); bump/release antes do commit.

## §D7.8 Mapa de prova

| criterio | prova |
|---|---|
| C16 destino | a prova ativa o terra e mede que a janela abre o front (nao `/admin`) nas duas pontas reais |
| C17..C22 (6 blocos) | a prova le' o DOM com dado semeado: cada bloco com o valor esperado, sem abrir video |
| C23 estado errado | com bordo de outra embarcacao / sem sinal / sem anuncio, a prova mede o estado de ERRO na tela |
| C24 invariantes | remoto 401 nas rotas do painel; ativacao sem campo de e-mail/senha/IP; 070/identidade intactas |
| aceite final | tela real do Servidor 2 na mao do dono (**nao e' prova minha**) |

## §D7.9 Criterio de pronto

1. Ativado com a chave, o app do terra abre o **front do terra** (servido pelo servidor local) e nao o `/admin`.
2. Os 6 blocos aparecem com dado REAL do servidor; o que nao existe no servidor esta' declarado como leitura nova.
3. Estado errado (bordo de outra embarcacao, terra pendente, sem anuncio, sem sinal) aparece como **ERRO**.
4. Prova nova verde + **vermelha no codigo de HOJE** (falhas nomeadas) + no harness da regressao.
5. Regressao da area: **mesmos vermelhos do HEAD** (linha a linha), nenhum novo.
6. Commit no `main` **antes** do deploy; deploy do lado terra a partir do `main`; `/api/saude` = 200.
7. Release com bump **depois** do commit — e a rodada **so' fecha no aceite do dono na tela do Servidor 2**.

---

# 073 — roadmap (plan) — Pedido 2: o app do terra pede SÓ a chave (entregue ate' D6)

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


## Pedido 4 (D8) — o terra anuncia onde escuta, com token, com o servidor central certo (aberto 22/12/2026)

Ordem de execucao (P0 -> P1) e criterio de pronto: a prova `tests/test-081-o-terra-anuncia-onde-escuta.py`
sai do vermelho (8 falhas medidas: anuncio em `:8085` sem escuta, sem token, sem `servidor_central`, bordo
sem entrega) para verde; depois as 7 provas de 073 + `test-080-o-front-do-terra` seguem verdes; release
so' DEPOIS, com o aceite do dono na tela (bordo Notebook pareado com servidor-2, front BORDO CONECTADO e
cameras com estado medido).

## §D9 Objetivo — o BORDO re-resolve o endereço do terra quando a entrega é recusada (dono, 23/12/2026)

O bordo guarda o endereço do terra (`licenca.json.endereco` / `terra_cache_endereco`) e **nunca o revisa**: com o
valor fantasma (`…:8085`) toda entrega morre em `WinError 10061` mesmo com o terra de pé em `:8765` e o diretório
respondendo. Alvo: **entrega recusada ou endereço sem escuta ⇒ nova resolução no diretório, cache corrigido e a
mesma entrega tentada de novo**, mais a cura no boot para instalação já ativada.

## §D9.1 Princípios (não negociáveis)
1. O endereço da chave vence — **mas não é eterno**: ele é revisto quando não há escuta ou a entrega é recusada.
2. Curar endereço **não** é trocar de terra: identidade continua conferida (`conferir_terra_esperado`).
3. Nada de endereço inventado: sem diretório e sem cache, o estado é **pendente explícito** (hoje já é assim).
4. Uma fonte só de endereço (`licenca.base_do_terra`) — `repasse.py` e `agente_de_ordens.py` pela mesma função.

## §D9.2 Fases e prioridades
| fase | escopo | prioridade |
|---|---|---|
| 7.1 | prova vermelha do defeito (`test-084`) | **P0** |
| 7.2 | cura do endereço (`licenca.curar_endereco_do_terra`) + re-entrega (`agente_de_ordens`) + cura no boot (`api.py`) | **P0** |
| 7.3 | uma fonte só no `repasse.py` (**P1**) e prova verde + regressão (**P0**) | P0/P1 |

## §D9.3 Mapa de prova
| prova | o que mede |
|---|---|
| `test-084` (nova) | cache fantasma ⇒ entrega recusada (vermelho) ⇒ re-resolve ⇒ entrega **200**, `licenca.json` corrigido, front do terra `BORDO CONECTADO` |
| regressão | provas de 073, `test-070`, `test-081`, `test-082`, `test-083` seguem `rc=0` |

## §D9.4 Critério de pronto
`test-084` verde (vermelho → verde) + regressão verde + `arquivo:linha` da causa e do conserto relatados +
**sem release** até o aceite do dono (RN-23) — o pacote a instalar no aceite é o que contém esta cura.

## §D10 Objetivo — a entrega do bordo é a fonte do sinal que o front do terra lê (dono, 23/12/2026)

Com a 0.87.0 instalada nas máquinas, o bordo entrega (200, `saude_bordo` gravado) e o `/terra/dados` do terra
continua `nunca_visto`/`sem_sinal`, `ultimo_sinal` vazio, equipamentos sem estado. Alvo: o front lê o sinal **onde
ele chega** — a entrega — e não a licença/árvore local do terra.

## §D10.1 Princípios (não negociáveis)
1. A entrega é a fonte: quem entregou aparece na leitura da saúde **mesmo** que a licença não carregue
   `embarcacao_id` e a árvore do painel local esteja vazia.
2. Uma fonte só: o front resolve a embarcação da licença **ou** da entrega — nunca de um terceiro lugar.
3. Honestidade: sem entrega não há retrato; `conectado` exige último sinal medido.

## §D10.2 Mapa de prova
`tests/test-085-o-front-do-terra-le-o-sinal-da-entrega.py` — **7 falhas na base `20dcaeb`** → **0** com o conserto
(`conectado` + `ultimo_sinal` + `equipamento=Engenharia01` + `embarcacao_id` vindo da entrega).

## §D10.3 Critério de pronto
Verde a prova acima; as provas de 073 e as do front sem regressão; **nenhuma release** até o aceite nas máquinas
(Muse mede os dois lados) e **deploy da VPS parado**.

## §D11 Objetivo — assinatura de código (dono, 23/12/2026)

Instalar em campo (Windows 11 com Controle Inteligente de Aplicativos ligado) exige assinatura Authenticode
válida de CA do Microsoft Trusted Root Program — hoje o pacote não tem nenhuma assinatura nossa (medido: 10 de 21
exe/dll sem assinatura + instaladores + desinstalador).

## §D11.1 Princípios
1. Assinatura é requisito de **release**, verificada no pipeline (arquivo:status), não "a olho".
2. Timestamp RFC 3161 em tudo (a assinatura sobrevive à expiração do certificado).
3. Nenhuma compra nem código antes do "aprovado" do dono; rota escolhida com custo e exigências registradas.
4. SmartScreen ≠ SAC: assinatura resolve o **bloqueio**; o **aviso** depende de reputação acumulada no tempo.

## §D11.2 Mapa de prova
Prova de instalação limpa em máquina com SAC em imposição (vermelho: sem assinatura bloqueia; verde: assinado
instala) + `tools/verificar-assinaturas.py` no pipeline falhando release sem assinatura/timestamp.

## §D11.3 Critério de pronto
Pacote assinado (instaladores + executáveis internos, com timestamp), verificação automática no release,
prova de instalação limpa com SAC ligado, e nenhuma compra/push/release sem a palavra do dono.

## §D12 Objetivo — identidade estável (dono, 23/12/2026)

O sinal não pode ser casado pelo identificador renomeável: a embarcação precisa de **uid imutável**, cada
equipamento/app do bordo precisa da **sua** identidade estável, a entrega precisa gravar **por equipamento** e o
front precisa **listar equipamentos** com estado, último sinal e versão, com **resumo da embarcação**.

**Estado: implementado (F1–F4).** `embarcacoes.uid` imutável + tabela `equipamentos` + apelidos do
identificador antigo (migração idempotente no boot); entrega por equipamento (`ground/equipamento.py`,
`entregar_saude` com `equipamento_uid`/`equipamento`/`app`) com ponte legada; `saude_de`/`_tem_saude`/
`_sinais_com_janela`/`_saude_resumida` e o front do terra casam pelo **uid**; `/terra/dados` e a área da
embarcação listam equipamentos + resumo. Prova `tests/test-086-...py`: **13 falhas na base `94ce6f7` → verde**;
`test-085` (D10) verde. Evidência: `evidencia/d12-identidade-estavel-do-sinal-23-12.md`. Pendente: F5 (aviso na
tela do admin ao renomear) e F6 (espelho Supabase por uid). Release só após o aceite; sem deploy na VPS.

## §D12.1 Princípios
1. Identidade ≠ exibição: renomear identificador/nome nunca perde sinal.
2. Uma embarcação, N equipamentos, N apps: cada um entrega o seu; nada se sobrescreve.
3. Licença é da embarcação, mesma chave em todos os equipamentos.
4. Ponte legada para bordo antigo é explícita, registrada e temporária; migração dos dados é determinística
   (`uid = id`) e auditada.

## §D12.2 Mapa de prova
`tests/test-086-o-sinal-casa-pelo-uid-e-nao-pelo-identificador.py` — cadastro real (Notebook / `Bancada testes 2`)
com **dois equipamentos** entregando na mesma embarcação: vermelho na base atual (`nunca_visto` após renomear,
equipamentos misturados) → verde (renomear não perde sinal; dois equipamentos com estado/último sinal/versão;
resumo fecha; equipamento sem entrega fica mudo).

## §D12.3 Critério de pronto
Vermelho reproduzido e verde obtido; `test-085` (D10) adaptado ao formato por equipamento; regressão de 073 sem
quebra; release só depois de validado e **deploy da VPS só após o aceite**.

---

## §D13. O aceite que não fechou na máquina real (instalação migrada) — aberto

**Medição (2026-12-23, v0.87.2, Servidor 2 + diretório VPS)**: front mostra `BORDO NUNCA VISTO` (Notebook /
`Bancada testes 2` / chave `7UBN` / servidor-2 / anúncio de pé); o diretório tem **0 linhas** de `saude_bordo` para
esse vaso e o único fluxo vivo é `bancada`/`DESKTOP-78DSH57`/`0.74.0`; `empresa=''` ("não medida"); `disco.usado_pct=null`
("não medido"); o carimbo do anúncio sai em UTC (3h à frente do relógio local). Detalhe e `arquivo:linha`:
`evidencia/d13-medicao-na-maquina-real-23-12.md`.

**Causa medida**: o casamento D12 não é exercido (não há entrega para casar) — o que quebra é o front **não dizer
por que**, ler o escopo numa rota remota sem a prova local, não medir o próprio anel no papel terra e imprimir UTC.
"Onde a entrega grava" numa instalação viva: sob o `terra_id` do vínculo (o `bancada` grava no próprio diretório).

**Fases (detalhe em `plano-aceite-real-do-terra.md`)**: F1 prova vermelha de instalação **migrada** (P0) · F2
empresa/escopo lidos onde existem (P0) · F3 anel local no papel terra (P1) · F4 fuso local (P0) · F5 a tela diz por
que não há bordo (P1) + aceite na tela do Servidor 2 (P0).

**Critério de pronto**: `test-087` vermelho na base atual e verde depois, reproduzindo a instalação migrada;
regressão de 073 sem quebra; **aceite na tela do Servidor 2**; release só depois e **sem deploy na VPS**.

---

## §D14. A entrega de saúde não nasce no bordo — implementado (F1–F5) e provado (23/12/2026)

**Medição (2026-12-23, bordo real)**: tela OPERANDO · "Sem medidas de saúde ainda" · "agente de ordens no ar ·
último sinal há **1798054491** s" · token presente · card "Bordo → terra (retrato)" verde.

**Causa medida**: o retrato **mede** (cpu 21,1 % · mem 98,0 % · 1 disco · `nao_medido {}`, psutil 7.2.2 no pacote),
mas a entrega só é tentada dentro do ramo da flag/ordens (`agente_de_ordens.py:1202`, `:1210-1212`) e a rodada
estoura antes com a conexão recusada (`ler_flag` → `WinError 10061`) — medido: `enviar_saude chamado? False`; a tela
descarta a medida porque lê `estado`/`resumo.estado` de um payload que manda `retrato()` (`api.py:9891-9892` ×
`bordo/index.html:885-887`); e o carimbo troca unidade (`api.py:9625` idade × `bordo/index.html:376-380` epoch).

**Fases (detalhe em `plano-entrega-da-saude-do-bordo.md`)**: F1 entrega nasce sem depender da flag (P0) · F2
`/api/bordo` manda `estado`/`resumo` (P0) · F3 carimbo na unidade certa (P0) · F4 card de conexão mede a entrega
(P1) · F5 prova vermelha de instalação migrada sem medidas → verde com entrega no front do terra (P0).

**Critério de pronto**: `test-088` vermelho e verde no mesmo arquivo; `test-085/086/087` sem quebra; F2–F5 da D13
seguem; **aceite só com entrega real chegando ao Servidor 2**; release só depois e **sem deploy na VPS**.

**Estado (23/12/2026)**: F1–F5 implementadas com F2–F5 da D13. Prova
`tests/test-088-d14-a-saude-nasce-sai-e-a-tela-conta.py`: **vermelho na base `646674d` (21 falhas)** e **verde na
árvore**; `test-085` (D10) e `test-086` (D12) seguem verdes. Onde mudou: `ground/agente_de_ordens.py` (saúde antes e
independente da flag; `ler_flag` tolera conexão recusada; `ordens/entrega-saude.json`), `ground/api.py`
(`estado`/`resumo` no `/api/bordo`, `entrega_saude`, `em_idade_s`, escopo lido nesta instalação primeiro com a prova
local e motivo nomeado, anel de saúde no papel terra), `ground/front_do_terra.py` (empresa com origem/motivo, causa
medida, `_quando` no fuso local) e `bordo/index.html` (`idadeTexto`, card de conexão medindo a entrega).
**Falta o aceite**: entrega real chegando ao Servidor 2 (a instalação está fora do ar — `:8765` → `http 000`).

## §D15. O token de ingestão segue a EMBARCAÇÃO — aberto (plano em `plano-token-segue-a-embarcacao.md`)

Aceite da 0.87.3 na tela do Servidor 2 (23/12/2026): empresa/disco/fuso/causa **de pé** (D13 F2–F5) e a medida do
bordo nascendo (D14), mas a entrega **recusada 401 por token** — com a MESMA licença 7UBN nos dois lados.

**Medido por arquivo:linha** (`evidencia/d15-token-de-ingestao-nas-instalacoes-migradas-23-12.md`): o token de
ingestão é `secrets.token_urlsafe(32)` **por embarcação**, criado em `tokens_ingestao` de quem responde
(`api.py:643-669`) e entregue pelo diretório em `POST /api/diretorio/token` (`api.py:7190-7202`); a aceitação é
**o env desta máquina** (`api.py:5463-5469`, `hmac.compare_digest` — sem licença, sem embarcação, sem consulta ao
diretório). O instalador **distribui** um token dentro do `ambiente.json` do pacote
(`construir-instaladores.sh:35-45` → `desktop/package.json` `extraResources` → `desktop/servidor.js:64-65`), o da
embarcação `bancada` — e **nada reconcilia**: a cura no boot só provisiona quando o token está **vazio**
(`api.py:787-806`), a leitura do arquivo só preenche chave **ausente** (`ferramentas.py:145`) e o 401 na entrega
só cura o **endereço** (`agente_de_ordens.py:1168` → `licenca.py:629`).

**Medição direta** (rota de LEITURA `GET /api/config-desejada`, que passa pelo mesmo `_token_do_bordo()` e não
grava nada) contra `10.10.100.63:8765` (0.87.3): token do **pacote** (`bancada`) → **200**; token do
**diretório** para `Bancada testes 2` → **401**.

**Fases**: F1 o token do arquivo só vale para a embarcação dele — descasado, é descartado e retomado pela chave
(P0) · F2 401 na entrega retoma o TOKEN e tenta de novo (P0) · F3 o pacote não distribui token de embarcação,
com portão no build (P0) · F4 a tela diz de qual embarcação é o token e nomeia o descasamento (P1) · F5 prova
vermelha de instalação migrada com token antigo → verde com entrega aceita e front BORDO CONECTADO (P0).

**Critério de pronto**: `test-089` vermelho e verde; provas de 073 sem quebra; pacote sem token de embarcação;
entrega aceita e front **BORDO CONECTADO** na tela do Servidor 2. Release só depois; **sem deploy na VPS**.
