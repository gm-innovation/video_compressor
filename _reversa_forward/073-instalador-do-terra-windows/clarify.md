# 073 — clarify (o app do terra pede SÓ a chave)

Rodada: 073 · Pedido 2 (dono, 22/12/2026) · Estágio: `clarify`.

## O que o dono já respondeu (verbatim, e vira requisito)

**P (dono, 22/12/2026):** *"o app terra está abrindo pedindo email e senha, quando seleciono modo terra no menu
superior, ele pede o endereço ip, mas ele deveria receber apenas a chave da licença!"*
**R (dono, 22/12/2026):** *"Corrija o app terra para pedir SÓ a chave da licença. Chame o Reversa antes de qualquer
código."*

O desenho exigido, escrito por ele (dono, 22/12/2026, usado verbatim como critério):

- Primeira abertura do app terra pede **SÓ** a chave da licença, a mesma chave do bordo e a que o admin mostra.
  **Sem e-mail, sem senha, sem endereço IP digitado.**
- A chave **valida no diretório**, resolve a **identidade do terra esperado**, guarda a identidade localmente com
  **escrita atômica e backup**, e o terra **anuncia o próprio endereço automaticamente**, sem o usuário digitar IP.
- Chave de **outra identidade ou inválida**: recusada com **erro claro**, **nada gravado**, **auditoria**.
- Depois de ativado, **abre o painel do terra sem pedir credencial para ativar**. A autenticação de **acesso
  remoto existente não muda**.
- **Trocar chave** disponível no painel do terra, validando antes de substituir, **como foi feito no bordo na
  v0.78.0**. **Chave errada não derruba a atual.**
- **Isolamento da 070 intacto**: terra de uma embarcação **nunca** adota bordo de outra; **pendente explícito**,
  nunca VPS silenciosa.

## Decisões técnicas (fonte: medição no código, 22/12/2026)

| # | Decisão | De onde vem (medido) |
|---|---|---|
| DT1 | A tela de ativação do terra é a **mesma `/licenca`** (uma tela só, dois lados) | `licenca/index.html` já faz `GET /api/licenca` e `POST /api/licenca/ativar`/`trocar`; `ground/api.py:5473` serve `GET /licenca` |
| DT2 | O papel `terra` **não** liga o servidor de captura — ganha um sinal próprio de "exige licença" | `desktop/papeis.json` papel `terra` (`servidorLocal.ligado: false`); ligar `capturaLocal` subiria python/ffmpeg/mediamtx no lado que só recebe |
| DT3 | O terra **valida a chave em si mesmo** (não em loopback, não encaminhando para a VPS) | `ground/api.py:70-72` põe `/api/licenca/ativar` em `ROTAS_CAPTURA_LOCAIS` (rotas locais, não encaminhadas); no terra, o caminho "pedir ao terra" apontaria para ele mesmo |
| DT4 | A identidade do terra vem da chave, pelo **diretório** | `ground/terras.py:293` `resolver(c, chave)`; `ground/licenca.py:556` `resolver_terra` + `:545` `conferir_terra_esperado` (070 T008/T012) |
| DT5 | O anúncio do endereço usa o que **já existe** | `ground/terras.py:272` `anunciar(c, terra_id, credencial, endereco, porta_liberada, em)`; rota `ground/api.py:6512` `/api/diretorio/anunciar` |
| DT6 | A escrita local reusa `licenca.gravar()` (atômica + backup) e a troca reusa `licenca.trocar_chave()` | `ground/licenca.py:327` e `:360`; provados na v0.78.0 (PR #6, `8dfb424`) |
| DT7 | A credencial com que o terra anuncia é a que o serviço já tem no ambiente | `ground/api.py:554` `LECSOR_TERRA_ID`; `ground/api.py:547` (conferência do lado terra, 070 T007) |

## Dúvidas

### Sessão 2026-12-22

**D1 — `[DÚVIDA]` Qual tela é "o painel do terra" que abre sem credencial depois de ativado?**
O pedido diz *"abre o painel do terra sem pedir credencial para ativar"*. O produto tem **`/admin`** (operação/
administração, hoje com login) e **`/app`** (cliente, hoje com login).
**Proposta técnica:** abrir **`/admin` na própria máquina** dispensando a sessão (o `self._local()` já existe em
`ground/api.py` para o bordo) e **não** abrir `/app`; o login de **acesso remoto** (de outra máquina) **não muda**.
**Decisão do dono (22/12/2026, verbatim):** *"D1: /admin na própria máquina com sessão local dispensada, não
/app. Login de acesso remoto inalterado."* — vira **RN-07**/**RN-08** no `requirements.md`. A dúvida está
**fechada** e o plano **aprovado**; o estágio `coding` começou no T014.

## Lacunas

Nenhuma outra aberta. As demais dúvidas do pedido (identidade, endereço, auditoria, troca de chave) têm resposta
**medida** na tabela acima — o dono deu o desenho e o código já tem as peças; o que falta é ligar as peças.

## RN-09 — a licença é da EMBARCAÇÃO, não por computador (dono, 22/12/2026)

- **Decisão:** a chave pareia **todos os equipamentos daquela embarcação** com o mesmo terra. O limite de
  computadores (`maquinas_max`) **deixa de barrar a ativação**; `licenca_usos` continua sendo o REGISTRO de quem
  usa a chave (o admin vê os PCs, não um teto).
- **O que NÃO muda:** a proteção por **identidade** — chave de outra embarcação, ou terra de outra identidade, é
  recusada com erro escrito e auditada, e o isolamento da 070 segue intacto (C9).
- **Onde dói hoje:** `ground/api.py:646` (`return 409, "esta licença já está no limite de computadores"`),
  com `maquinas_max` nascendo 1 (`ground/api.py:9498`, `admin/admin.js:625`).
- **Lacuna que deixou passar:** o Reversa do Bloco B não mediu a ativação com a chave JÁ em uso por outra ponta
  da mesma embarcação — passa a ser caso obrigatório de prova (C8).

## RN-10 — o app diz SEMPRE a sua versão (dono, 22/12/2026)

- **Decisão:** toda superfície do app (bordo e terra) identifica a versão com que está rodando — na tela e no título da
  janela — e `/api/saude` devolve o campo `versao`. A pergunta "sua tela é velha ou nova?" tem de ser respondível sem
  abrir pacote, porque em 26/11/2026 o dono viu "gravação contínua: publicada LIGADA" com um bordo 0.25.0 que não
  gravava, e nada na tela dizia que o app era velho.
- **Fonte da verdade:** `versao_do_app()` (ambiente → `VERSION` → `package.json`), que **nunca chuta**: sem número, a
  tela escreve **"versão não informada"** — o silêncio é o defeito, não um "em dia".
- **Onde falta hoje:** `licenca/index.html` (tela da chave), `admin/index.html` (admin do lado terra) e o título das
  janelas (`desktop/main.js:328`).

## RN-11 — o painel do TERRA abre sem login NA PROPRIA MAQUINA (dono, 22/12/2026)

- **Decisao:** quem acabou de ativar com a chave abre `/admin`, o dashboard e a area do cliente **sem digitar
  e-mail/senha** — a dispensa e' da MAQUINA do terra e vale para o pedido que sai dela.
- **Como se prova que o pedido e' da maquina:** o servidor LOCAL do terra encaminha ao lado terra com a **chave da
  licenca desta instalacao** (a mesma que ativou) e o lado terra confere a chave antes de dispensar. Sem a prova, a
  regra de sempre: sessao de usuario.
- **O que NAO muda:** o acesso REMOTO (outra maquina, sem sessao) continua exigindo login; o isolamento da 070 e a
  protecao por identidade (RN-09) ficam intactos.
- **Regra de tela:** erro de autenticacao NUNCA aparece como JSON cru — mensagem humana e o caminho para entrar
  (dono: *"erro de autenticação nunca vaza como JSON cru"*).

## RN-12 — em campo, o painel do terra tem de vir do SERVIDOR LOCAL da maquina (dono, 22/12/2026)

- **Decisao:** o painel do papel `terra` e' sempre servido pelo servidor LOCAL da propria maquina (127.0.0.1:8765).
  Nao existe caminho em que ele caia para o lado terra: quem tem a prova local e' o servidor local, e sem ele a
  dispensa (RN-11) nao acontece — foi o que o dono viu em campo (401 na tela, com a mensagem humana nova).
- **Quando o servidor local nao subir:** tela de erro explicita dizendo que o servidor DESTA maquina nao subiu (com o
  endereco tentado), nunca o login/painel do lado terra — cair para o lado terra e' o defeito, nao o remedio.
- **Espelho em campo:** a prova de que a dispensa funcionou e' `auditoria_acesso` no lado terra registrar
  `sessao_local_do_terra` com o IP da maquina do terra; a ausencia dessa linha = a prova nao chegou.
- **RN-12b (medido, 22/12/2026):** o papel do terra e' um **fato de ambiente** que precisa chegar as duas pontas —
  `LECSOR_PAPEL=terra` no ambiente do **servidor local** (vem do `config.papel` resolvido, `configuracao.js`) e no
  do **lado terra** (unit do servico). Prova que monta o ambiente a mao (`LECSOR_PAPEL=terra` no `env=`) nao mede o
  pacote: e' exatamente onde o D5 passou verde e o campo falhou. Toda prova de papel deve usar o `amb()` real.
- **RN-12c:** quando a prova local for descartada por papel ausente, o lado terra **audita**
  (`prova_local_ignorada`) — nunca 401 mudo.

## RN-13 — o FRONT PROPRIO do terra e' a tela inicial do papel terra (dono, 22/12/2026 — Pedido 3)

- **Decisao:** ativado com a chave, o app do terra abre o **front do terra** — nao o `/admin`. O front e' servido
  pelo **servidor local** desta maquina (mesma ponte do D5/D6) e e' o destino do papel `terra`; `licenca/index.html`
  e a janela do app deixam de mandar o terra para `/admin`.
- **O `/admin` nao morre:** ele continua sendo o painel de OPERACAO/administracao. Ele so' deixa de ser a tela que
  o terra ve ao ser ativado.
- **Motivo do dono, verbatim:** *"nao faz sentido abrir o admin, dessa forma eu nem tenho como saber se esta
  funcionando corretamente, se esta se comunicando com a embarcacao correta"* — a tela inicial tem de PROVAR
  identidade e comunicacao, nao ser um menu generico.

## RN-14 — o front NAO inventa dado: ele LE o que o servidor ja' mede (e o que faltar vira leitura declarada)

- Os 6 blocos saem das rotas ja' medidas no `requirements.md` D7 (`/api/licenca`, `/api/frota-resumo`,
  `/api/saude-do-bordo`, `/api/cameras`, `/api/cameras/prontidao`, `/api/embarcacoes/radar`, `/api/terras`,
  `/api/vinculo/terra`, `/api/diretorio/resolver`, `/api/atualizacao/terra`, `/api/auditoria`).
- Onde o dado **nao** existir, a rodada declara a **leitura nova** no plano (nada de prometer na tela o que o
  servidor nao mede) — e lista no `actions.md` com ID proprio.

## RN-15 — estado errado e' ERRO VISIVEL, e a regua e' a MEDIDA (nunca "no ar" com tela preta)

- Bordo de outra embarcacao, terra pendente, sem anuncio e sem sinal pintam **estado de erro** na tela — nunca
  verde generico.
- A regua de "no ar" e' a **medida** do fluxo (`/api/cameras`), nao o que o bordo diz: o proprio codigo ja' trata
  o caso ("o bordo diz que a camera esta no ar, mas o fluxo nao chegou ao terra", `ground/api.py:6368`) e o front
  segue a mesma regra.

## RN-16 — caminhos NOVOS de tela e o gate do Reversa (medido, nao presumido)

- Medido hoje em `.reversa/reversa-config.json`: `allowLegacyEdits: false` e `allowedPaths` = `ground/agente_de_ordens.py`,
  `ground/ingestao.py`, `ground/api.py`, `admin/admin.js`, `admin/index.html`, 3 provas de bug e
  `_reversa_forward/067-*/**`.
- O front novo nasce num **caminho que nao esta' nessa lista** (ex.: `terra/` ou `fronts/terra/`), e as provas novas
  ficam em `tests/` — **os dois exigem a liberacao de gate por fase, ato do dono** (checkpoint desta rodada).
- **NUNCA** editar o `.reversa/reversa-config.json`: e' ato exclusivo do dono.

## RN-17 — vermelho antes, verde depois, e o aceite e' a tela do dono

- Prova vermelha primeiro (o front de hoje nao existe / o destino do terra e' `/admin`), verde depois; a prova nova
  entra no harness da regressao.
- O aceite final e' do dono, no Servidor 2: instalar, digitar **so' a chave**, ver o front provando embarcacao e
  comunicacao; desligar o bordo e ver **sem sinal**; chave de outra embarcacao **recusada e visivel**.
- Bump/release **depois** do commit no `main` (nao fecha a rodada: quem fecha e' o teste do dono).

## RN-18 — sem o bordo, o estado das cameras e' ULTIMO RETRATO (correcao do dono, 22/12/2026)

- **Correcao verbatim:** *"Contradicao na tela B: Camera 1 aparece 'gravando' verde e ao mesmo tempo 'SEM SINAL ha 12
  min'. Sem sinal do bordo, o terra nao sabe se esta gravando — tem que dizer 'ultimo estado conhecido' com o horario,
  nunca estado atual inventado. Isso e' a RN-14 levada a serio."*
- **Regra:** gravacao e' acao DO BORDO. Com o bordo silencioso, a tela **nao** mostra "gravando" como se fosse agora:
  mostra **"ultimo retrato <hora>: gravando"** (selo de atencao) e diz a hora do retrato. O que o terra **mede** e' se
  o video chega **aqui**: isso continua sendo dito no presente ("nao chega video ao terra ha 12 min").
- **Na tela:** as colunas ficam **"Gravando (bordo)"** e **"Transmitindo (medido aqui)"**, com a nota do ultimo retrato
  quando o bordo esta' silencioso. Sem essa separacao, a tela afirma um estado que nao mediu — o defeito que o dono viu.

## RN-19 — barra de disco ROTULADA (correcao do dono, 22/12/2026)

- **Correcao verbatim:** *"Barra de disco ambigua: '128 GB livres de 512 GB' com barra em 25% — 25% e' o livre ou o
  usado? Rotular explicitamente."*
- **Regra:** a barra mostra **usado**, com o rotulo "usado" na frente dela e a porcentagem escrita por extenso
  ("75% usado · 128 GB livre"), e o texto do painel diz o usado **e** o total ("384 GB em uso de 512 GB"). Nada de
  barra sem rotulo nem de dois sentidos possiveis.



## RN-20 — o terra anuncia o endereco onde ELE escuta, nao o que esta escrito no ambiente (medido, dono, 22/12/2026)

O anuncio e' o endereco que o bordo vai usar para entregar. Se a API escuta na 8765 e o anuncio diz 8085
(padrao de `LECSOR_PORTA_API`), o bordo entrega no vazio: "BORDO NUNCA VISTO". A porta anunciada tem de ser a
porta EFETIVA do servidor (o argumento com que o app abriu) e o endereco anunciado tem de atender de verdade
— inclusive no bind (a API nao pode escutar so' em `127.0.0.1` quando anuncia um IP de rede).

## RN-21 — o token de ingestao e' parte da ATIVACAO, nao de um passo manual (dono, 22/12/2026)

Quem ativa com a chave recebe o token que o bordo vai usar para entregar. Nada de `ambiente.json` editado a
mao como pre-requisito escondido, e nada de ativacao que responde `ok` com `anuncio.de_pe=false`: se falta
token, a tela diz que a ativacao esta' INCOMPLETA e o que fazer. (Ver D2/Bloco B: ativacao nao pede nada alem
da chave — provisionar o token nao pode reintroduzir pergunta.)

## RN-22 — "Servidor central" e' o DIRETORIO, nunca o IP local (dono, 22/12/2026)

Na tela do terra, "Servidor central" e' a VPS/diretorio (`licenca.json:diretorio`). O IP local com a porta
local e' o "Endereco anunciado" (bloco de conexao) — dois papeis, dois campos, sem trocar um pelo outro.

## RN-23 — release so' DEPOIS de validar (dono, 22/12/2026)

Nada de publicar release enquanto a prova da rodada ainda vai mudar: o dono instala e o app muda debaixo
dele. Ordem: codigo -> prova verde -> commit no `main` -> build -> release -> deploy.

- **RN-24 (dono, 23/12/2026 — D8 na maquina instalada)**: o PAPEL da instalacao (`LECSOR_PAPEL=terra`, que o
  app grava no ambiente do servidor local) e' a fonte de "esta maquina e' o lado terra" — a comparacao de
  endereco serve de apoio, nunca de veredito. O endereco GRAVADO e' o que a maquina MEDE de si; endereco
  vindo de fora ("echo" de quem validou) nunca entra. Instalacao ja' ativada tem de se CURAR no boot:
  token pela chave, endereco corrigido e anuncio medido antes de subir — sem passo manual escondido.

## RN-25 — entrega recusada ou endereço SEM ESCUTA dispara NOVA resolução no DIRETÓRIO (dono, 23/12/2026 — D9)

Correção do dono, verbatim: *"entrega recusada ou endereco sem escuta dispara nova resolucao no diretorio,
atualiza endereco/cache e tenta de novo; cura no boot igual a do terra para instalacao ja ativada com
endereco fantasma."*

- **(a)** O endereço que veio na chave vence — **mas não é eterno**. Falha de transporte (conexão recusada /
  `WinError 10061`, timeout) **ou** endereço onde nada escuta ⇒ **`resolver_terra()` forçado** (ignorando o
  cache), gravando `endereco` **e** `terra_cache_endereco`, e **a mesma entrega é tentada de novo** uma vez.
- **(b)** Curar ENDEREÇO não é trocar de TERRA: a conferência de identidade continua (`conferir_terra_esperado`);
  se o diretório responder outro `terra_id`, **não se adota** e o caso vai para a auditoria.
- **(c)** No **boot**, a instalação de bordo já ativada cujo endereço não escuta se cura — simétrico à cura do
  terra (`retomar_o_terra_no_boot`, 0.86.1).
- **(d)** Diretório fora do ar: comportamento atual preservado — segue com o último endereço válido e registra
  ("diretorio fora do ar; sigo com o ultimo endereco valido"). A cura **nunca** inventa endereço.

## RN-26 — a ENTREGA do bordo é a fonte do sinal que o front do terra lê (dono, 23/12/2026 — D10)

Correção do dono, verbatim: *"Defeito: entrega chega e front nao ve. Corrigir a fonte do sinal que o front le,
com prova vermelha reproduzindo entrega ok + nunca_visto e verde com bordo conectado e ultimo sinal."*

- **(a)** A leitura `GET /api/saude-do-bordo` **sem** `embarcacao_id` devolve a **união** das embarcações
  conhecidas (`embarcacoes`) com as que **ENTREGARAM** (`saude_bordo`), e no topo `embarcacao_id` + `atual` do
  **retrato mais recente que chegou nesta instalação**. A tela nunca fica cega para quem entregou.
- **(b)** O front resolve a embarcação **da licença, se houver; senão do que ENTREGOU** (`/api/saude-do-bordo`), e
  usa-a nos blocos de bordo, equipamentos e escopo. Uma leitura só, sem segunda régua.
- **(c)** Nada é inventado: sem entrega não há retrato; `conectado` continua exigindo último sinal medido
  (`nunca_visto`/`sem_sinal` seguem valendo quando não há sinal).
- **(d)** Sem release até o aceite nas máquinas; o deploy da VPS segue parado (RN-23).

## RN-27 — assinatura de código é pré-requisito de instalação (dono, 23/12/2026 — D11)

Correção do dono, verbatim: *"o Controle Inteligente de Aplicativos do Windows bloqueou a instalação do
LECSOR-Terra 0.87.1 por falta de assinatura digital... Cliente em campo vai bater no mesmo bloqueio, então
assinatura de código entra na 073 pelo Reversa antes de qualquer código... Nenhuma compra de certificado sem
decisão do Alexandre... Release só depois de validado, sem deploy na VPS."*

- **(a)** Enquanto o pacote não for assinado, **instalação em Windows 11 com SAC ligado pode ser bloqueada** —
  é defeito de entrega, não de código. Assinatura entra na 073 como requisito de release.
- **(b)** Assinar **instaladores** (bordo e terra), **desinstalador** e **executáveis internos** (incluindo os de
  terceiros embarcados), sempre **com timestamp RFC 3161**.
- **(c)** O pipeline de release **verifica** a assinatura de cada PE (válida + timestamp + signatário esperado) e
  **falha** o release quando faltar — prova programática, nunca a olho.
- **(d)** Prova de aceitação: **instalação limpa em máquina com Controle Inteligente ligado**
  (`VerifiedAndReputablePolicyState = 1`), com o vermelho (pacote sem assinatura → bloqueio) documentado antes.
- **(e)** **Nenhuma compra** de certificado sem decisão explícita do dono; rota escolhida registrada em evidência.
- **(f)** SmartScreen (aviso de reputação) é **outro** mecanismo e não se resolve por certificado: acumula com o
  tempo e a mesma identidade de assinatura. **EV não dá mais bypass** (removido em 2024) — não é motivo de compra.
- **(g)** Release só depois de validado; **deploy da VPS parado** (RN-23).

## RN-28 — identidade estável da embarcação e do equipamento (dono, 23/12/2026 — D12)

Correção do dono, verbatim: *"Causa: casamento de sinal por identificador renomeável. Correção pelo Reversa:
identidade estável e imutável da embarcação separada de nome/identificador exibido; identidade estável por
equipamento/app bordo, porque uma embarcação pode ter mais de um equipamento e mais de um app bordo; entrega grava
sinal por equipamento; front lista equipamentos com estado, último sinal e versão de cada um, com resumo da
embarcação; licença segue da embarcação, mesma chave em todos."*

- **(a)** **Um uid, um dono**: a embarcação tem identidade **imutável** (`uid`); nome e identificador exibidos são
  **renomeáveis** e **não** casam sinal. Renomear nunca perde leitura nem histórico.
- **(b)** **Identidade por equipamento**: uma embarcação pode ter **N equipamentos** e **N apps do bordo**; cada
  equipamento tem identidade estável própria (gerada no bordo, guardada localmente) — hostname **não** é
  identidade (muda).
- **(c)** **Entrega por equipamento**: o retrato é gravado por equipamento, somando sob a embarcação — a chegada de
  um **não** apaga a leitura do outro.
- **(d)** **Front por equipamento com resumo**: `/terra/dados` lista cada equipamento (estado, último sinal,
  versão, máquina, app) e resume a embarcação (pior estado, conectados/mudos, último sinal geral).
- **(e)** **Licença é da embarcação**, com a **mesma chave** em todos os equipamentos dela.
- **(f)** **Retrocompatibilidade com prazo**: bordo antigo que só manda `embarcacao_id` continua aceito por uma
  **ponte legada registrada**; migração dos dados existentes é determinística (`uid = id`), com auditoria.
- **(g)** Prova **vermelha** com o cadastro real (Notebook / `Bancada testes 2`) e **dois equipamentos** na mesma
  embarcação; **verde** depois. Honestidade: equipamento sem entrega aparece **mudo**, nunca "conectado" sem sinal.
- **(h)** Release só depois de validado; **deploy da VPS só com aceite** (RN-23).

---

## RN-29 — o front do terra diz o que MEDIU, onde mediu, no fuso da máquina (dono, 23/12/2026)

Medição real (v0.87.2 no Servidor 2, ver `evidencia/d13-medicao-na-maquina-real-23-12.md`): `BORDO NUNCA VISTO`
com o anúncio de pé; `empresa` vazia ("não medida") com o nome da embarcação presente; `disco.usado_pct=null` ("não
medido"); carimbo do anúncio **3h à frente** do relógio local.

Decisões:

- **(a)** A prova da D12 passa a exigir **instalação MIGRADA real** (schema antigo + cadastro real + entregas ANTES
  da migração + boot novo). Cadastro novo inventado **não** serve de prova.
- **(b)** O escopo/empresa desta instalação é lido **onde o dado existe** (cadastro local quando houver); falha de
  leitura remota é **nomeada na tela**, nunca vira "não medido" por efeito de `401`.
- **(c)** No papel **terra** o próprio anel de saúde é escrito — CPU/disco medidos; sem medição, `pontos: []` (a
  honestidade da RN-14 continua valendo: nunca inventar curva).
- **(d)** Todo carimbo de hora do front sai no **fuso local** da máquina, com o fuso declarado; sem data, vazio.
- **(e)** Quando não há sinal do bordo, o bloco do bordo nomeia a **causa medida**: nenhuma entrega recebida (com a
  última recusa/motivo), entrega de outro vaso, ou casamento por uid falhou — "nunca visto" deixa de ser o mesmo
  texto para casos diferentes.
- **(f)** Continua valendo: o casamento do sinal é pelo **uid imutável** da embarcação (RN-28) e por equipamento; a
  entrega grava sob o `terra_id` do vínculo.
- **(g)** **Aceite na tela do Servidor 2**; release só depois de validado; **sem deploy na VPS** (RN-23).

---

## RN-30 — a saúde do bordo tem de nascer e a tela tem de dizer o que mediu (dono, 23/12/2026)

Medição real (bordo com 0.87.2, ver `evidencia/d14-a-entrega-de-saude-nao-nasce-23-12.md`): tela OPERANDO,
"Sem medidas de saúde ainda", "agente de ordens no ar · último sinal há **1798054491** s", token presente, card
"Bordo → terra (retrato)" verde — e nenhuma entrega saindo.

Decisões:

- **(a)** A entrega da saúde **não depende** da conversa de flag/ordens: venceu o intervalo, o bordo tenta entregar —
  com o lado terra mudo, recusando ou apontando outro endereço, a tentativa acontece e o motivo fica no log com o
  endereço tentado (a cura D9 continua).
- **(b)** Conexão recusada/sem rota **não** pula a rodada inteira: o que falhou é nomeado e o resto da rodada segue.
- **(c)** Uma régua só: a classificação da saúde que a tela do bordo mostra é a **mesma** do lado terra; sem estado
  medido a tela diz "sem medida" com o motivo — nunca um verde de enfeite (o card de conexão do retrato **mede a
  entrega**: hora da última entrega aceita, ou a última recusa com motivo).
- **(d)** Carimbo de hora tem **unidade explícita no nome** (`*_segundos` = idade; epoch só se o nome disser epoch) e
  a tela escreve idade legível; relógio adiantado vira "agora", registrado no log — nunca um número de 57 anos.
- **(e)** A prova é vermelha em **instalação migrada sem medidas** e verde com medida gerada, **entregue ao lado
  terra** e o front do terra mostrando **BORDO CONECTADO com último sinal** (equipamento identificado e versão).
- **(f)** O aceite é só com **entrega real chegando ao Servidor 2**; as fases F2–F5 da D13 seguem; release só depois
  de validado e **sem deploy na VPS** (RN-23).

## RN-31 — o token de ingestão segue a EMBARCAÇÃO, não o arquivo do pacote (dono, 23/12/2026)

*"Investigue por arquivo:linha o token de ingestão nas instalações migradas — onde nasce, onde é guardado dos dois
lados e por que o terra recusa o bordo da mesma licença 7UBN. Correção pelo Reversa com prova vermelha de
instalação migrada com token antigo, verde com entrega aceita e front BORDO CONECTADO. Aceite só na tela do
Servidor 2"*.

(a) **A identidade do token é a embarcação.** O token de ingestão nasce **por embarcação**
(`token_de_ingestao_da_chave`, `api.py:643-669`) e a régua de aceitação é o **env desta máquina**
(`_token_do_bordo`, `api.py:5463-5469`): dois tokens diferentes da mesma chave = 401, mesmo com a licença certa.
(b) **O pacote não carrega credencial de bordo.** O `ambiente.json` empacotado leva o token da embarcação de
quem construiu o pacote (`bancada`) — nenhuma instalação pode adotar credencial que não seja da licença dela.
(c) **Nada se reconcilia sozinho hoje**: a cura no boot só provisiona token **ausente** (`api.py:787-806`), o
arquivo só preenche chave **vazia** (`ferramentas.py:145`) e o 401 só cura o **endereço**
(`agente_de_ordens.py:1168`). O conserto tem de cobrir os três.
(d) **Nunca se adota o token de outra embarcação**: a licença manda; trocar de token é re-provisionar pela chave
desta embarcação.
(e) **A tela nomeia**: com token de outra embarcação, a tela diz qual é a embarcação do token e qual é a da
licença — nada de 401 mudo.
(f) **Aceite na tela do Servidor 2**, com entrega real; release só depois, **sem deploy na VPS**.
