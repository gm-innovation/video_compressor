# 073 — o instalador do lado terra no Windows (v0.79.0)

**Pedido (dono, 22/12/2026, verbatim):** *"o app terra continua sem instalador"* / *"sim, a v0.79.0 precisa ter o
instalador, isso já havia sido determinado na v0.77.0"*.
**Pedido 2 — o motivo desta rodada continuar aberta (dono, 22/12/2026, verbatim):** *"Corrija o app terra para pedir
SÓ a chave da licença. Chame o Reversa antes de qualquer código."* — com a regra literal: *"ele deveria receber
apenas a chave da licença!"*.
**Plano (aprovado com o "prossiga" do dono):** `.hermes/plans/2026-12-22_instalador-do-terra-na-079.md`.
**Plano do pedido 2 (aguardando aprovação — CHECKPOINT):** `.hermes/plans/2026-12-22-terra-so-a-chave-da-licenca.md`.
**Rodada anterior:** 072 (pendências organizadas) · **Round:** 0.79.0 (o bump do pedido 2 é o próximo).

## Estado atual, MEDIDO (antes desta rodada)

| Fato | Medição |
|---|---|
| O lado terra Windows só saía como `.zip` + `instalar-terra.ps1` (PowerShell **como Administrador**, interativo) | listagem do `lecsor-terra-0.78.0-windows.zip`: `instalar-terra.ps1` (144 linhas), sem `.exe`/`.msi` de instalação |
| O lado terra Linux sai como `.tar.gz` + `instalar-terra.sh` (systemd, tem `--ensaio`) | `desktop/servidor-linux/instalar-terra.sh`; vault `20-runbooks/2026-12-07-o-instalavel-do-lado-terra-rodada-030.md` |
| O terra **já teve instalador `.exe`** (NSIS, papel `terra`) até a 0.2.8 | `desktop/dist/terra/LECSOR-Terra-0.2.7-x64.exe` e `LECSOR-Terra-0.2.8-x64.exe` |
| Ele saiu de linha em 17/11/2026 (aplicativo único, papel `unico`) | `desktop/construir-instaladores.sh` (antes desta rodada só `construir "LECSOR" entrada unico unico 1`) |
| O papel `terra` existe no produto, **mas não liga o servidor local nem pede licença** | `desktop/papeis.json`: `"terra": {"base": "http://187.127.60.250:8085", "servidorLocal": {"ligado": false}}` — sem `capturaLocal` |
| A superfície `terra` abre a **rota `/entrada`** (login da VPS) | `desktop/main.js:167` → `terra: { titulo: 'LECSOR — Terra', rota: '/entrada', ... }` |
| A tela da chave (`/licenca`) só é escolhida quando a máquina sobe o servidor local **e** ele responde `tem: false` | `desktop/main.js` `definirEnderecoDaEntrada()` → `precisaDeLicenca` só é calculado dentro de `if (config.capturaLocal && config.servidorLocal.ligado)`; `desktop/configuracao.js:114` (`enderecoDaEntrada`) devolve `cfg.base` quando a captura não está ligada |
| O pedido de endereço IP é do menu, e grava `config.base` | `desktop/main.js:501` e `:517` — `pedirTexto('Endereco do lado terra', ...)` no item `Servidor local ▸ Papel desta instalação ▸ Usar como lado terra (servidor na rede)` |
| O fluxo "só a chave" hoje existe **apenas para o PC de captura** | `ground/api.py:70-72` (`ROTAS_CAPTURA_LOCAIS` = `/api/licenca`, `/api/licenca/ativar`, `/api/licenca/esquecer`, `/api/licenca/trocar`, `/licenca`); o comentário de `main.js` registra o pedido do dono de 19/11/2026 |
| O **diretório** já existe e já resolve chave → terra | `ground/terras.py:293` `resolver(c, chave)`; `ground/api.py:6512` rotas `/api/diretorio/anunciar` e `/api/diretorio/resolver`; `ground/api.py:583` lê `LECSOR_DIRETORIO_URL` |
| O terra já sabe **anunciar o próprio endereço** | `ground/terras.py:272` `anunciar(c, terra_id, credencial, endereco, porta_liberada, em)` |
| A identidade do terra é lida do ambiente | `ground/api.py:554` `LECSOR_TERRA_ID`; `ground/api.py:547` "CONFERENCIA DO LADO TERRA" (070 T007) |
| A licença do bordo já grava com escrita atômica e tem `trocar_chave` que valida antes de substituir | `ground/licenca.py:327` `gravar()`, `:360` `trocar_chave(chave_nova, ativar)`, `:298` `ler()` com fallback de arquivo corrompido; provado na v0.78.0 (PR #6, `8dfb424`, `tests/test-070-terra-plug-and-play.py`) |
| O gate do Reversa está fechado no legado | `.reversa/reversa-config.json`: `allowLegacyEdits: false`; `allowedPaths` **não** lista `desktop/` |

## Defeito medido nesta rodada (achado no aceite de campo)

| # | defeito | medição que o sustenta | estado |
|---|---|---|---|
| D1 | O `.exe` do terra subia e **não abria nenhuma janela** (dono, 22/12/2026: *"não está abrindo o app terra"*) | rodando o `LECSOR-Terra-0.79.0-x64.exe`: `UnhandledPromiseRejectionWarning: TypeError: Cannot read properties of undefined (reading 'titulo') at abrir (…\app.asar\main.js:300:40)`; o `main.js:131` faz `config.abrirAoIniciar = [SUPERFICIE]` e a superfície `terra` **não estava** no mapa `SUPERFICIES` → `SUPERFICIES['terra']` = `undefined` | **fechado com prova** — `desktop/main.js` (entrada `terra`, rota `/entrada`), prova `tests/test-079-superficie-de-cada-instalador.py` (vermelho: 4 falhas com `faltando: ['terra']`; verde: "tudo passou"), commit `39d543f`; app abre a janela `LECSOR · entrar` em `http://187.127.60.250:8085/entrada` com 0 `TypeError` (medido por CDP) |
| D1b | O mesmo defeito existia no instalador antigo do terra | `desktop/dist/terra/LECSOR-Terra-0.2.7/0.2.8-x64.exe` e a linha histórica do build | **fechado** no mesmo conserto |
| D3 | **A MESMA chave que ativa o bordo é recusada no terra com "esta licença já está no limite de computadores"** (dono, 22/12/2026, verbatim: *"Gerei a chave da licença e inseri no app bordo e no app terra, em mais lugar nenhum. No bordo funcionou. No terra surgiu: 'esta licença já está no limite de computadores'"*) | medido no código: `ground/api.py:646` — `if contar and nome_maquina and nome_maquina not in usadas and len(usadas) >= int(linha["maquinas_max"] or 1): return 409, {"erro": "esta licença já está no limite de computadores", ...}`; `maquinas_max` nasce **1** (`ground/api.py:9498`, `admin/admin.js:625`) e o bordo, ao ativar, grava o nome da máquina em `licenca_usos` → a segunda ponta da MESMA embarcação bate no teto. A regra antiga está declarada em `ground/licenca.py:8` ("quantos PCs por licenca -> AJUSTAVEL (`maquinas_max` e' campo da licenca, por EMBARCACAO)") | **fechado com prova** — porteiro removido (`ground/api.py`, commit `df555ad`), prova `tests/test-080-a-licenca-e-da-embarcacao.py` (vermelha reproduzindo a mensagem do dono → verde), release **v0.81.0** (id `492997641`) e deploy no **lado terra** (D3b) |
| D3b | **O dono continuou vendo "limite de computadores" DEPOIS do conserto entrar no `main`** — o conserto não estava na ponta que IMPÕE o limite (dono, 22/12/2026, verbatim: *"mesmo erro, ainda está acusando limite de computadores"*) | medido ao vivo no lado terra: `ssh root@187.127.60.250` → `cat /opt/pipeline/app/VERSION` = **0.70.0** e `grep -n "limite de computadores" ground/api.py` = **linha 574** com o `return 409` vivo (o `main` estava corrigido, a VPS não). Deploy feito em 22/12 (backup `/opt/pipeline/app/.antes-081/antes-081-1450.tgz`), serviço reiniciado (`active`, `/api/saude`=200) e **prova live**: `POST /api/licenca/ativar` com chave inexistente de **duas máquinas diferentes** → `404 "chave não encontrada"` nas duas, **nunca 409** | **fechado** |
| **D2** | **O app do terra abre pedindo e-mail e senha e, no menu, pede o endereço IP — o dono exige que ele receba SÓ a chave da licença** (dono, 22/12/2026, no Servidor 2: *"o app terra está abrindo pedindo email e senha, quando seleciono modo terra no menu superior, ele pede o endereço ip, mas ele deveria receber apenas a chave da licença!"*) | medido ao vivo: a janela do app do terra carrega `http://187.127.60.250:8085/entrada` (login); o papel `terra` não tem `capturaLocal`/`servidorLocal.ligado` (`desktop/papeis.json`), então `precisaDeLicenca` nunca é ligado (`desktop/main.js` `definirEnderecoDaEntrada()`) e a entrada é `config.base` (`desktop/configuracao.js:114`); o pedido de IP é `pedirTexto('Endereco do lado terra', ...)` (`desktop/main.js:501`/`:517`) | **aberto** — é o escopo do pedido 2 (abaixo) |
| **D9** | **No BORDO o cache de endereço do terra nunca expira nem se corrige: a entrega segue em `WinError 10061` (conexão recusada) com o terra de pé** (dono, 23/12/2026: *"bordo com cache 8085 e terra em 8765 nao entrega"*, *"entrega recusada ou endereco sem escuta dispara nova resolucao no diretorio"*) | medido por SSH, 23/12 11:11: terra v0.86.1 `sou_o_lado_terra=true`, `de_pe=true`, escuta `10.10.100.63:8765`; **notebook bordo** v0.86.1, **mesma chave**, `terra_id servidor-2`, mas `licenca.json.endereco` **e** `terra_cache_endereco` = `http://10.10.100.63:8085`; do próprio notebook, terra `:8765` responde **200** e o diretório/VPS responde **200**. Causa por `arquivo:linha`: `ground/licenca.py:508` (`base_do_terra`) — `da_chave = endereco_do_terra()` (`ground/licenca.py:502-510`) e, **se ele existe, retorna sem nunca chamar `resolver_terra()`**; a resolução nova só acontece com o endereço **vazio** (`ground/licenca.py:512-515`), então o valor fantasma é *auto-perpetuante*. O consumidor pega o endereço **uma vez por rodada** (`ground/agente_de_ordens.py:118-125` `base_do_lado_terra()` → `licenca.base_do_terra()`) e na falha a `enviar_saude` só escreve no log (`ground/agente_de_ordens.py:1098-1107`: `aviso: nao consegui enviar a saude do bordo (…: …)`), sem re-resolver e sem tentar de novo; `ground/repasse.py:80` (`_base_do_terra_efetiva`) tem a mesma dependência | **aberto** |
| **D10** | **A entrega do bordo CHEGA e o front do terra continua vazio: `/terra/dados` em `nunca_visto`/`sem_sinal`, `ultimo_sinal` vazio e equipamentos sem estado do bordo** (dono, 23/12/2026 12:09, aceite da 0.87.0: *"Defeito: entrega chega e front nao ve. Corrigir a fonte do sinal que o front le"*) | medido em bancada (sonda `probe-d10.py`) e nas máquinas do dono: terra `sou_o_lado_terra=true`, `de_pe=true`, entregas do bordo **HTTP 200** com linha em `saude_bordo` — e o front vazio. A **fonte** que o front lê era errada: `ground/front_do_terra.py` `montar_dados` resolvia a embarcação **só** pela licença (`emb = lic.get("embarcacao_id")`) — que na instalação do Servidor 2 **não carrega** o campo — e a leitura `GET /api/saude-do-bordo` (sem `embarcacao_id`) devolvia **apenas** a tabela `embarcacoes` DESTA máquina (`ground/api.py`, handler da rota): nem a embarcação que ENTREGOU, nem o retrato atual. Como a árvore do painel local sai vazia, o front caía em `nunca_visto`. | **aberto** |
| **D11** | **O Controle Inteligente de Aplicativos do Windows bloqueia a instalação do `LECSOR-Terra-0.87.1-x64.exe` por falta de assinatura digital** (dono, 23/12/2026, Servidor 2: *"desinstalei a versão antiga, a reinstalação não passa e o app ficou fora — licença e dados preservados"*) | o pacote publicado não tem nenhuma assinatura Authenticode nossa: medido, **10 de 21** exe/dll sem assinatura no bordo e no terra (`LECSOR(-Terra).exe`, `ffmpeg.exe`, `ffprobe.exe`, `mediamtx.exe`, `elevate.exe`, `ffmpeg.dll`, `libEGL.dll`, `libGLESv2.dll`, `vk_swiftshader.dll`, `vulkan-1.dll`) + os **2 instaladores** e o **desinstalador**; só o Python portátil (PSF) e runtimes da Microsoft vêm assinados. O SAC bloqueia app sem assinatura válida e libera quando há assinatura de CA do Microsoft Trusted Root Program; o cliente em campo usa Windows 11 com SAC ligado. Assinar instaladores e executáveis internos, com timestamp, verificar a assinatura no pipeline de release e provar instalação limpa em máquina com SAC ligado. **Nenhuma compra sem decisão do dono** — rotas, custo anual, exigências de identidade e tempo de reputação em `plano-assinatura-de-codigo.md` | **aberto (plano proposto)** |
| **D12** | **O front do terra fica `nunca_visto`/"sem retorno do bordo" porque o sinal é casado pelo identificador RENOMEÁVEL da embarcação** (dono, 23/12/2026, foto do cadastro real: embarcação **Notebook**, identificador **`Bancada testes 2`**, terra Servidor 2 em `10.10.100.63:8765`, máquinas em 0.87.1) | `embarcacoes.id` **é** o identificador exibido e renomeável (`db/schema-fase4.sql:20`; `ground/api.py:7734` → `renomear_identificador`, `ground/api.py:289`) e é por ele que o sinal é casado: o bordo manda `embarcacao_id` vindo de `licenca.embarcacao()` (`ground/agente_de_ordens.py:1074`, `ground/licenca.py:410`) e o terra grava em `saude_bordo` **sem** `REFERENCES` (`db/schema-transmissao.sql:163`) — renomear deixa licença e série no valor antigo e a tela procura o novo. Além disso **não há identidade de equipamento**: uma série por embarcação, com o hostname solto no retrato (`ground/saude_do_bordo.py:479`), então duas máquinas na mesma embarcação se sobrescrevem. Correção: identidade **estável e imutável** da embarcação (uid) separada do nome/identificador exibido; identidade **estável por equipamento/app do bordo**; entrega grava sinal **por equipamento**; front lista equipamentos (estado, último sinal, versão) **com resumo da embarcação**; licença segue da embarcação com a mesma chave em todos. Prova vermelha com o cadastro real e **dois equipamentos na mesma embarcação**, depois verde. Release só validado; sem deploy na VPS sem aceite | **implementado (F1–F4; provas: test-086 13 falhas na base `94ce6f7` → verde; test-085 verde) — release só após o aceite** |

## O que esta rodada entrega (escopo aprovado — inteiro, sem fatia)

**Bloco A — o instalador (feito, release v0.79.0):**

1. O papel `terra` volta ao build (`desktop/construir-instaladores.sh` → `LECSOR-Terra-<versão>-x64.exe`).
2. O `.exe` do terra entra no que o processo publica (`tools/publicar-releases.py` → `instaladores()`).
3. Bump `0.78.0 → 0.79.0` (`VERSION`, `desktop/package.json`, `VERSOES_PUBLICADAS` + `NOTAS`).
4. Build dos 4 artefatos, limpeza conferida **dentro** de cada pacote, release **v0.79.0** publicada (id 492845930).
5. Conserto do D1 (superfície `terra` no mapa) + prova `tests/test-079-superficie-de-cada-instalador.py`.

**Bloco B — o app do terra pede SÓ a chave (pedido 2, a executar):**

6. **Primeira abertura pede SÓ a chave** — a mesma chave do bordo e a que o admin mostra. Nenhum campo de
   e-mail, senha ou endereço IP na ativação do terra.
7. **A chave valida no diretório** e **resolve a identidade do terra esperado** (`terra_id`); a identidade é
   **gravada localmente com escrita atômica e backup** (mesmo desenho de `ground/licenca.py:327` `gravar()`).
8. **O terra anuncia o próprio endereço automaticamente** (`ground/terras.py:272` `anunciar()`), sem o usuário
   digitar IP.
9. **Chave de outra identidade ou inválida: recusada com erro claro, NADA gravado** (o `licenca.json` atual fica
   intacto) **e auditoria** (`auditar()`).
10. **Depois de ativado, abre o painel do terra sem pedir credencial de ativação.** A autenticação de acesso
    remoto existente **não muda**.
11. **Trocar chave disponível no painel do terra**, validando antes de substituir — como foi feito no bordo na
    v0.78.0 (`ground/licenca.py:360` `trocar_chave`). **Chave errada não derruba a atual.**
12. **Isolamento da 070 intacto:** o terra de uma embarcação **nunca** adota o bordo de outra; endereço não
    resolvido é **pendente explícito**, nunca um endereço "escolhido sozinho" (`ground/licenca.py:556`
    `resolver_terra` + `conferir_terra_esperado`).


### D3 — a licença é da EMBARCAÇÃO, não por computador (dono, 22/12/2026)

Verbatim do dono: *"1. Só utilizei no app de bordo, teria que aceitar no terra. 2. Se houver mais de um equipamento em uma embarcação, ela vai ter que parear com o mesmo terra, ou seja, a licença pode ser utilizada por mais computadores."* e *"a licença é da embarcação, não por computador. Bordo e terra são pontas do mesmo sistema e a mesma chave pareia todos os equipamentos daquela embarcação com o mesmo terra."*

Entrega: **remover o limite de computadores da ativação** (`ground/api.py:646`) e deixar claro no admin que aquilo é **registro de uso**, não teto. A proteção continua sendo por IDENTIDADE: chave de outra embarcação ou terra de outra identidade é recusada com erro escrito e auditada, e o isolamento da 070 fica intacto.

### D4 — os apps identificam SEMPRE qual é a versão do app (dono, 22/12/2026)

Verbatim do dono: *"nos apps precisa ser identificado sempre qual a versão do app"*. Medido no código: o motor já sabe
a versão (`ground/api.py:1933` `versao_do_app()` — `LECSOR_VERSAO_APP`, depois `VERSION`, depois `desktop/package.json`;
`desktop/main.js:601` já publica `app.getVersion()`), e o bordo já mostra (`bordo/index.html:618` "App deste PC"), mas
**o terra não mostra em lugar nenhum**: a tela da chave (`licenca/index.html`) não tem versão, o `/api/saude` não
devolve versão e o título da janela (`desktop/main.js:328`) não carrega o número.

Entrega: **a versão aparece na cara do app** — tela da chave, admin do terra, título da janela de cada superfície e
`/api/saude` com campo `versao`. Sem versão informada a tela diz **"versão não informada"** (nunca inventa).

### D5 — o painel do terra abre em erro: dashboard e area do cliente pedem login (dono, 22/12/2026)

Verbatim do dono: *"No app terra abriu a área do admin com os erros: "não consegui ler o dashboard:
(\"erro\":\"entre no sistema\")" e "não consegui ler a área do cliente: (\"erro\":\"entre no sistema\")". Causa: a D1
aprovada (painel do terra = /admin na própria máquina com sessão local dispensada) ainda não está implementada na
versão instalada. O terra ativou com a chave, mas dashboard e área do cliente exigem login."*

**Medido no codigo (arquivo:linha):** a dispensa local existe (`ground/api.py:4851` `_sessao()` cria
`usuario_local_do_terra()` quando `self._local() and sou_o_lado_terra()`), mas o servidor LOCAL do terra **encaminha**
tudo o que nao e' rota de captura para o lado terra (`ground/api.py:5273` → `_encaminhar`, `:5193`), e as duas rotas
que a tela chama nao tem dispensa nenhuma no lado que responde: `/api/empresas` (`ground/api.py:6221` exige sessao de
`PAPEL_ADMIN`/observador) e `/api/frota-resumo` (`ground/api.py:6269` exige `PAPEL_ADMIN`). Chegando pela ponte, o
lado terra ve o IP da maquina do terra — nao o loopback — e responde `401 {"erro": "entre no sistema"}`. E a tela
mostra o JSON cru (`admin/admin.js:3112` e `:3652` fazem `JSON.stringify(r.corpo)`).

**Correcao exigida (dono, verbatim):** (1) sessao local dispensada DE VERDADE no `/admin` da propria maquina
(`self._local()`), cobrindo dashboard e area do cliente, sem pedir e-mail/senha a quem acabou de ativar com a chave;
(2) login remoto inalterado — a dispensa vale so' para o acesso local da maquina do terra; (3) erro de autenticacao
nunca vaza JSON cru na tela: mensagem humana e caminho claro; (4) aceite: ativar com a chave no Servidor 2 e abrir
admin, dashboard e area do cliente sem nenhum login e sem erro, com o acesso remoto ainda pedindo login.

### D6 — em campo o painel do terra continua 401: a PROVA LOCAL nao chega ao lado terra (dono, 22/12/2026)

Verbatim do dono: *"agora os erros são os seguintes: 'não consegui ler o dashboard a sessão desta máquina não está
ativa - clique em "entrar"...' e 'não consegui ler a área do cliente: a sessão desta máquina não está ativa...'
chame o reversa pra ajudar a resolver isso"*. Ou seja: a mensagem humana do **D5 chegou a tela** (a pagina veio de um
servidor 0.83.0) mas a **dispensa nao aconteceu** no lado terra.

**Medido no lado terra (VPS, `187.127.60.250`, 22/12/2026):**
- `auditoria_acesso` **nao tem nenhuma** linha `sessao_local_do_terra` nem `sessao_local_recusada` — a prova
  `X-LECSOR-Terra-Local` **nao chegou** (so' o servidor LOCAL da maquina do terra a envia, e so' em pedido de
  loopback). Sem prova, o lado terra responde 401 — que e' o que a tela mostrou.
- A tabela `terras` mostra o terra desta instalacao anunciado: **`servidor-2`**, endereco
  `http://10.10.100.63:8085`, `estado='anunciado'`, `anunciado_em=2026-12-22T15:07:50`.
- `licenca_ativada lic-be16a59b23eb -> Bancada testes 2` no mesmo instante: a ativacao pela chave aconteceu.
- O papel `terra` do pacote manda o servidor local subir em **127.0.0.1:8765** (`desktop/papeis.json`
  `servidorLocal.portaApi`, `desktop/servidor.js:218`), enquanto o terra anunciou-se em **:8085** — divergencia a
  medir em campo.
- No codigo, as superficies do terra caem para o **lado terra** quando o servidor local nao respondeu a tempo
  (`desktop/main.js` `urlDe()`: `raiz = baseLocalDaCaptura || (nome==='entrada' ? baseDaEntrada() : config.base)`;
  `esperarServidorLocal()` desiste depois de 12 tentativas de 1 s e zera `baseLocalDaCaptura`).

**CAUSA MEDIDA (fim da hipotese):** `sou_o_lado_terra()` (`ground/api.py:366`) le' `LECSOR_PAPEL`, e ele **nunca
chegava a nenhuma das duas pontas**:
1. **app/cliente** — `desktop/configuracao.js:35` montava o config de fabrica **sem** campo `papel`, e
   `desktop/servidor.js:113` (`if (papel) saida.LECSOR_PAPEL = papel; else delete saida.LECSOR_PAPEL`) **apagava**
   a variavel -> o servidor LOCAL do terra subia sem papel; `_sessao()` (`ground/api.py:4889`) exigia
   `self._local() and sou_o_lado_terra()` -> nunca dispensava -> **401 "entre no sistema" na propria maquina**.
2. **lado terra (VPS)** — o unit `/etc/systemd/system/pipeline-api.service` nao declarava `LECSOR_PAPEL=terra`
   (medido: `systemctl show -p Environment` mostrava so' SRT/bind) -> a prova que a ponte mandava era descartada
   em silencio (`_usuario_da_prova_local`, `ground/api.py:4861`, voltava None ANTES de auditar): **401 mudo, sem
   rastro**. A diag instrumentada registrou `prova=True` em `/api/licencas` vindo de IP publico: a prova chegava.

**Por que o D5 passou verde nos testes e falhou em campo:** todas as provas subiam os servidores com
`LECSOR_PAPEL=terra` no ambiente (`tests/test-080-o-admin-do-terra-nao-pede-login.py:108/128`), config que o
pacote real nunca produzia — a prova media o codigo, nao o AMBIENTE que o app entrega.

**Conserto (D6):** o papel viaja no config (`papel: PAPEL` em `configuracao.js`) e o unit do lado terra
(`deploy/vps/pipeline-api.service`, agora versionado) declara `LECSOR_PAPEL=terra`; prova descartada por papel
ausente passa a auditar `prova_local_ignorada` (fim do 401 mudo).

**Correcao a entrar (Reversa antes do codigo):** o painel do papel `terra` tem de ser servido **SEMPRE** pelo
servidor LOCAL da propria maquina (nunca cair para o lado terra), com espera maior pela subida do servidor e pagina
de erro explicita quando ele nao subir; e a prova local tem de acompanhar o pedido. So' entao a dispensa do **D5**
vale em campo.

### D7 — o FRONT PROPRIO do terra (pedido do dono, 22/12/2026 — Pedido 3 desta rodada)

Verbatim do dono: *"precisamos desse front próprio do terra, até mesmo porque não faz sentido abrir o admin,
dessa forma eu nem tenho como saber se está funcionando corretamente, se está se comunicando com a embarcação
correta, etc..."*

**Estado atual, MEDIDO (o "front" de hoje e' o admin generico):**

| fato | arquivo:linha |
|---|---|
| Depois de ativar, a tela da chave manda o terra para o painel que o SERVIDOR indica | `licenca/index.html:198-203` (`window.location.href = painel`) |
| No papel terra o painel indicado e' o `/admin` | `ground/api.py:8932` (`corpo["painel"] = "/admin" if sou_o_lado_terra() else "/bordo"`) |
| A janela do app do terra carrega `<servidor local>/admin` | `desktop/main.js:290` |
| O `/admin` e' o painel GENERICO (admin/operacao/cliente) — nao diz de quem e' o terra nem se o bordo responde | `admin/index.html`, `admin/admin.js` |
| **As LEITURAS que o front proprio precisa JA EXISTEM no servidor:** identidade/licenca | `GET /api/licenca` -> `ground/api.py:8938` (`_estado_da_licenca`) |
| … frota/bordo/ultimo sinal | `GET /api/frota-resumo` -> `ground/api.py:6316`; `GET /api/saude-do-bordo` -> `:5900` |
| … cameras e radar | `GET /api/cameras` -> `:6332`; `GET /api/cameras/prontidao` -> `:6248`; `GET /api/embarcacoes/radar` -> `:5396` |
| … anuncio no diretorio e caminho de conexao | `GET /api/terras` -> `:6505`; `GET /api/vinculo/terra` -> `:6596`; `GET/POST /api/diretorio/anunciar\|resolver` -> `:6646` |
| … disponibilidade de atualizacao | `GET /api/atualizacao/terra` -> `ground/api.py:6600` |
| … erros e recusas (inclusive identidade recusada) | `GET /api/auditoria` -> `ground/api.py:6526` (auditoria_acesso) |
| **NAO existe front proprio do terra** (nem rota, nem diretorio de tela) | medido: nenhuma superficie/rota propria do papel terra em `ground/`, `desktop/`, `admin/` |

**O que o pedido exige — a TELA INICIAL do terra prova identidade e comunicacao, no minimo nos 6 blocos:**

1. **Identidade:** de qual empresa/embarcacao e' este terra, os **4 ultimos da chave**, com **trocar chave**.
2. **Bordo:** conectado ou nao, qual embarcacao/equipamento, **ultimo sinal de vida e ha quanto tempo**.
3. **Cameras/radar da embarcacao:** presentes, gravando, transmitindo ou em espera — **sem abrir video para saber**.
4. **Endereco anunciado no diretorio e o caminho de conexao em uso** (direto com porta liberada, encontro via VPS
   ou tunel), **sem jargao**.
5. **Saude do proprio terra:** servico de pe, disco, versao instalada e **se ha atualizacao**.
6. **Erros e recusas recentes em linguagem humana**, incluindo **identidade recusada**.

**Estado errado tem de ser OBVIO** (nada de tela verde generica): bordo de outra embarcacao, terra pendente,
sem anuncio, sem sinal.

**Invariantes declarados no mesmo pedido:** sem e-mail, senha ou IP na ativacao; login de acesso remoto
inalterado; dispensa de sessao SO local; isolamento da 070 e regra da licenca por embarcacao intactos (a mesma
chave pareia bordo, terra e demais equipamentos da embarcacao).

## Aceite

**Bloco A (medição minha, já feita):** o `.exe` do terra existe com o tamanho medido e a árvore montada dele
(`win-unpacked/resources/servidor`) traz `ground/`, `admin/`, `bordo/`, `licenca/` sem nenhum `.db`, `.log`,
`.env`, `gravacoes/`, `envios/` ou clipe; zip e tar.gz limpos e publicados; release v0.79.0 no ar com 4 assets.

**Bloco B (critério NUMÉRICO — fecha antes do código):**

| # | Critério | Número |
|---|---|---|
| C1 | Campos de e-mail, senha ou IP na ativação do terra | **0** |
| C2 | Passos até ativar o terra | **1** (digitar a chave; o endereço é anunciado pelo próprio terra) |
| C3 | Chave inválida / de outra identidade | recusa **com erro escrito**; bytes gravados no `licenca.json`: **0** (arquivo ausente antes ⇒ continua ausente; existente ⇒ hash idêntico) |
| C4 | Chave válida | grava `terra_id` + endereço; o diretório confirma o anúncio em **≤ 1 ciclo** do laço de anúncio |
| C5 | Trocar chave com chave errada | chave atual **intacta** (hash do `licenca.json` idêntico) e **0** derrubada de serviço |
| C6 | Prova automatizada | todos os casos acima verdes numa prova nova, vermelha antes do fix |
| C7 | Pacotes | `LECSOR-Terra-<nova versão>-x64.exe` + zip + tar.gz, **0** proibidos dentro do pacote, publicados no GitHub |
| C8 | **A MESMA chave ativando bordo + terra + um segundo equipamento da mesma embarcação** | **3 de 3 ativam**, sem nenhuma mensagem de limite; `licenca_usos` registra as máquinas (registro, não porteiro) |
| C9 | **Chave de OUTRA embarcação** | continua **recusada** com erro escrito e auditada; a chave atual fica intacta |
| C10 | **A versão do app aparece nos apps** (dono, 22/12/2026) | bordo **e** terra, sempre: tela da chave, admin e título da janela com o número; `/api/saude` devolve `versao`; sem o número a tela escreve **"versão não informada"** |
| C11 | **O painel do terra abre sem login na propia maquina (D5)** | `/admin`, o dashboard (`/api/frota-resumo`) e a area do cliente (`/api/empresas`) respondem **sem sessao de usuario** quando o pedido chega pela ponte LOCAL desta maquina; a prova e' a chave da licenca desta instalacao |
| C12 | **Acesso REMOTO continua exigindo login (D5)** | pedido sem a prova local (de outra maquina, sem sessao) responde **401** nas mesmas rotas |
| C13 | **Nenhum JSON cru de autenticacao na tela (D5)** | erro 401/403 na tela vira mensagem humana + caminho para entrar (nunca `{"erro":"entre no sistema"}` cru) |
| C14 | **O painel do terra no campo abre sem login (D6)** | no Servidor 2, o painel e' servido pelo servidor LOCAL desta maquina (`127.0.0.1:8765`) e a prova `X-LECSOR-Terra-Local` chega ao lado terra: `auditoria_acesso` registra `sessao_local_do_terra` e dashboard/area do cliente respondem **200** |
| C15 | **O painel nunca cai para o lado terra (D6)** | com o servidor local fora do ar a tela mostra erro explicito ("o servidor desta maquina nao subiu"), **nunca** o login/painel do lado terra |
| C16 | **Ativado, o terra abre o FRONT PROPRIO (D7)** | depois de ativar com a chave, a janela abre a tela propria do terra servida pelo **servidor local** desta maquina; o `/admin` deixa de ser o destino do papel terra |
| C17 | **Bloco 1 — identidade** | a primeira tela diz de qual **empresa/embarcacao** e' este terra, os **4 ultimos da chave**, e oferece **trocar chave** |
| C18 | **Bloco 2 — bordo e ultimo sinal** | mostra **conectado / sem sinal**, a embarcacao/equipamento e **ha quanto tempo** foi o ultimo sinal de vida |
| C19 | **Bloco 3 — cameras/radar sem abrir video** | cada camera/radar da embarcacao aparece com o estado: **presente, gravando, transmitindo ou em espera** |
| C20 | **Bloco 4 — anuncio e caminho de conexao** | mostra o **endereco anunciado no diretorio** e o **caminho em uso** (porta liberada / encontro via VPS / tunel) em linguagem humana |
| C21 | **Bloco 5 — saude do terra** | **servico de pe, disco, versao instalada** e **se ha atualizacao** |
| C22 | **Bloco 6 — erros e recusas** | lista os erros/recusas recentes em **linguagem humana**, incluindo **identidade recusada** |
| C23 | **Estado errado e' OBVIO** | bordo de outra embarcacao, terra pendente, sem anuncio ou sem sinal **acusam na tela** (nunca tela verde generica) |
| C24 | **Invariantes do pedido** | sem e-mail/senha/IP na ativacao; **acesso remoto continua 401**; dispensa de sessao **so local**; isolamento da 070 e licenca por embarcacao **intactos** |
| C25 | **Estado sem o bordo e' ULTIMO RETRATO, nunca atual (correcao do dono)** | com o bordo silencioso a tela **nao** afirma "gravando": diz **ultimo retrato <hora>** na coluna do bordo e, no presente, so' o que o terra MEDE (nao chega video) |
| C26 | **Barra de disco rotulada (correcao do dono)** | a barra diz explicitamente **usado** (rotulo + "75% usado · 128 GB livre") e o painel traz usado **e** total |

**Aceite final (não é prova minha):** a **tela real do Servidor 2 na mão do dono** — instalar, digitar **só a
chave**, conectar. Teste verde sozinho **não** fecha a rodada.

## Fora de escopo (declarado, continua aberto)

- **T010 da rodada 030:** o instalador **perguntar o endereço público** e **registrar o serviço** sozinho no
  Windows (hoje o `.exe` instala e o `instalar-terra.ps1` faz o registro). Continua como T022, P1.
- O `arm64` do terra Linux (rodada 040) e o canal de atualização (T012-T015 da 030).
- Caminhos legado `entrada/` e `portal/` (fechados; não tocados).
- O login/senha do admin, do cliente e do observador **não mudam** (o pedido é só sobre a ativação do terra).

## Esclarecimentos

### Sessão 2026-12-22 — o dono fecha a dúvida e aprova o plano

**P (dono, 22/12/2026, verbatim):** *"Aprovado. D1: /admin na própria máquina com sessão local dispensada, não
/app. Login de acesso remoto inalterado. Prossiga do T014."*

**R:** o plano está **aprovado** e a dúvida D1 está fechada com a palavra dele. Vira **RN-07** e **RN-08**:

- **RN-07 — o painel que abre depois de ativado é o `/admin` da PRÓPRIA máquina**, com a sessão local
  dispensada (o `self._local()` do `ground/api.py`); **não** é o `/app`.
- **RN-08 — o login de ACESSO REMOTO não muda:** pedido vindo de outra máquina continua exigindo autenticação;
  o que a rodada dispensa é só a sessão da própria máquina que acabou de ativar.

## Lacunas

Nenhuma aberta. O desenho fechou: o dono deu o pedido (só a chave), o desenho (identidade + anúncio do
endereço) e a tela do painel (`/admin` local).

### Sessão 2026-12-22 (2) — D3 no aceite de campo

O dono mediu o defeito **D3** na própria tela: a mesma chave do bordo recusada no terra por limite de computadores. A causa é uma regra de produto ANTERIOR a esta rodada (`maquinas_max`, teto por licença, nasce 1) que o escopo do Bloco B não encostou — nem o Reversa nem as provas cobriam ativar a MESMA chave em duas pontas da mesma embarcação. Fica registrado como lacuna de requisito: **toda ativação passa a ser provada com a chave já em uso por outra ponta da mesma embarcação** (C8).


### D8 — o terra anuncia ONDE ESCUTA, com token e com o servidor central certo (dono, 22/12/2026 — Pedido 4)

Defeito medido pelo dono no PC do terra (`DESKTOP-83326N1`), verbatim:

> "Front v0.85.0 aberto, identidade Notebook/servidor-2 correta, mas BORDO NUNCA VISTO. Medição por SSH na
> máquina: LECSOR-Terra rodando, mediamtx de pe (8554/8888/8889/9997); API do terra escuta so em
> 127.0.0.1:8765; endereco anunciado no diretorio http://10.10.100.63:8085, mas nada escuta na 8085; tela
> declara 'Anuncio de pe: nao - falta token de ingestao'; 'Servidor central' mostra o IP local 10.10.100.63,
> quando central e' a VPS/diretorio."

Correccao exigida (verbatim, numerada pelo dono):

> "1. Terra anuncia somente endereco onde realmente atende; API do terra acessivel no endereco/porta
> anunciados para o bordo entregar.
> 2. Token de ingestao provisionado na ativacao pela chave, sem passo manual escondido. Se faltar,
> ativacao nao pode parecer completa.
> 3. Servidor central correto (VPS/diretorio) na tela e na configuracao.
> 4. Aceite: bordo Notebook pareia com servidor-2, front muda para BORDO CONECTADO com ultimo sinal,
> cameras com estado medido. Prova vermelha reproduzindo anuncio sem escuta, verde depois. Release so
> depois de validado."

**Causa medida no codigo (nao presumida)** — `ground/api.py`:

- `principal()` le a porta do **argumento** (`porta = next((int(a) for a in args if a.isdigit()), 8765)`,
  `api.py:9843`) e o app abre o servidor exatamente assim (`desktop/servidor.js:218` passa
  `config.servidorLocal.portaApi` como argv; `:248` exporta so' `LECSOR_PORTA_LOCAL`).
- `endereco_anunciavel()` (`api.py:405`) monta o endereco com `os.environ.get("LECSOR_PORTA_API") or 8085`
  (`api.py:416`) — **argumento nao entra no ambiente**: o terra escuta na 8765 e **anuncia 8085**, onde
  ninguem escuta. E' o "anuncio sem escuta" medido na tela.
- `LECSOR_BIND`/escuta: a API sobe em loopback por padrao; o bordo nao alcanca `127.0.0.1`.
- Token: `ambiente.json` do pacote traz `LECSOR_TOKEN_INGESTAO` (passo manual de instalacao) e a ativacao
  pela chave **nao** provisiona nada — a tela fica `anuncio.de_pe=false` com `faltando=['token de ingestão']`
  **depois** de a ativacao responder `ok`.
- `front_do_terra.py:341` imprime como **"Servidor central"** o campo `identidade.endereco_do_lado_terra`,
  que vem de `/api/licenca` **local** = o proprio endereco do terra (`licenca.json:endereco`), nunca o
  diretorio (`licenca.json:diretorio`, a VPS).

Aceite (novos):

- **C31** — o endereco anunciado e' um endereco onde ESTE terra realmente escuta: a porta anunciada e' a
  mesma em que a API atende e uma conexao TCP em `host:porta` anunciados responde `/api/saude` 200.
- **C32** — a ativacao pela chave provisiona o token de ingestao (a resposta da ativacao o entrega, sem
  passo manual escondido); sem token, `anuncio.de_pe=false` com o motivo nomeado — a ativacao nao parece
  completa.
- **C33** — a tela e o contrato trazem o **servidor central** = endereco do **diretorio/lado terra**, nunca
  o IP local desta maquina.
- **C34** — o bordo entrega a saude no endereco anunciado (POST `/api/saude-do-bordo` com o token) e o front
  muda para **BORDO CONECTADO** com ultimo sinal; as cameras aparecem com estado medido.
- **C35** — prova vermelha ANTES (`tests/test-081-o-terra-anuncia-onde-escuta.py`) reproduzindo o anuncio sem
  escuta e o token ausente; verde depois; release so' com a prova verde.

## D13 — o aceite que nao fechou na maquina real (instalacao migrada, medicao 2026-12-23)

Medicao e `arquivo:linha` em `evidencia/d13-medicao-na-maquina-real-23-12.md`; escopo em
`plano-aceite-real-do-terra.md`. Situacao: a 0.87.2 mostra `BORDO NUNCA VISTO` no Servidor 2 com o anuncio de pe —
e a medicao real mostra que **nenhuma entrega chegou a esta instalacao** (diretorio: 0 linhas para
`Bancada testes 2`), que o front **nao diz isso**, que a empresa sai de leitura remota sem prova local
("nao medida"), que o anel local so' e' escrito no papel bordo (disco "nao medido") e que `_quando` imprime UTC
(horario do anuncio 3h a frente).

- **C36** — a prova da D12 tem de reproduzir **instalacao MIGRADA real** (schema antigo -> cadastro real ->
  entregas ANTES da migracao -> boot novo), nunca cadastro novo inventado; vermelho antes, verde depois.
- **C37** — `empresa` e escopo desta instalacao sao lidos ONDE o dado existe (cadastro local quando houver);
  quando a leitura remota falhar a tela nomeia a falha — nunca "nao medida" por efeito de 401.
- **C38** — no papel terra o proprio anel de saude e' escrito (CPU/disco medidos); falha continua `pontos: []`.
- **C39** — todo carimbo de hora do front sai no fuso local da maquina (nao em UTC), com o fuso declarado.
- **C40** — o bloco do bordo nomeia a CAUSA medida (nenhuma entrega / entrega de outro vaso / casamento por uid
  falhou), e o aceite da fase e' na TELA DO SERVIDOR 2 — release so' depois, **sem deploy na VPS**.

## D14 — a entrega de saude nao nasce no bordo (medicao 2026-12-23)

Medicao em `evidencia/d14-a-entrega-de-saude-nao-nasce-23-12.md`; escopo em `plano-entrega-da-saude-do-bordo.md`.
Medido: o retrato de saude MEDE nesta instalacao (cpu 21,1 % · mem 98,0 % · 1 disco · `nao_medido {}`, psutil 7.2.2
no pacote), mas (a) `enviar_saude` so' e' chamado dentro do ramo da flag/ordens (`agente_de_ordens.py:1202`,
`:1210-1212`) e a rodada estoura antes na conexao recusada (`ler_flag` → `WinError 10061`), (b) `/api/bordo` manda
`retrato()` (sem `estado`/`resumo`) e a pagina le `estado`/`resumo.estado`, (c) o carimbo troca unidade: servidor manda
idade (`api.py:9625`) e a pagina subtrai como epoch (`bordo/index.html:376-380`) — "ha 1798054491 s".

- **C41** — a entrega da saude nasce em toda rodada que vence o intervalo, **sem depender** da flag/ordens nem da
  resposta do lado terra; conexao recusada e' logada com o endereco tentado e nao pula a saude.
- **C42** — `/api/bordo` manda `estado` e `resumo` da saude pela MESMA classificacao do lado terra (uma regua so');
  a pagina usa o retrato quando o estado nao vier — nunca inventa numero nem verde de enfeite.
- **C43** — carimbo de hora com UMA unidade explicita no nome; idade legivel na tela; relogio adiantado vira "agora".
- **C44** — o card de conexao do retrato mede a ENTREGA (hora da ultima entrega aceita, ou ultima recusa com motivo).
- **C45** — prova vermelha de instalacao MIGRADA sem medidas e verde com medida gerada, entregue ao lado terra e o
  front do terra em **BORDO CONECTADO com ultimo sinal**; aceite so' com entrega real chegando ao Servidor 2.

**Estado D13/D14 (23/12/2026)**: C36–C45 implementados e provados na arvore por
`tests/test-088-d14-a-saude-nasce-sai-e-a-tela-conta.py` — **vermelho na base `646674d` (21 falhas)**, verde depois;
`test-085`/`test-086` sem quebra. Falta o **aceite na tela do Servidor 2** (entrega real): a instalacao estava fora
do ar (`10.10.100.63:8765` -> `http 000`) no momento da prova.

- **C46** — o token de ingestao e' POR EMBARCACAO e so' vale para a embarcacao da licenca desta instalacao: token
  de outra embarcacao (o que viaja dentro do pacote) e' descartado e retomado pela chave.
- **C47** — 401 na entrega retoma o TOKEN pela chave e tenta a MESMA entrega de novo (uma vez), como o D9 ja' faz
  com o endereco; sem retomada possivel, o log nomeia endereco e motivo.
- **C48** — o pacote NAO distribui token de ingestao (nem a embarcacao do bordo) no `ambiente.json`; o token nasce
  na ativacao pela chave, e o build FALHA se o pacote levar credencial de bordo.
- **C49** — a tela diz de QUAL embarcacao e' o token em uso e NOMEIA o descasamento (nunca 401 mudo).
- **C50** — prova vermelha de instalacao MIGRADA com token antigo (de outra embarcacao) e verde com o token da
  embarcacao da licenca: entrega aceita e front BORDO CONECTADO com ultimo sinal; aceite na tela do Servidor 2.
