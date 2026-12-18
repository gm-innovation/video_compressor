# Plano — a câmera só se escolhe embarcação antes (Gravações → "Gravado do HD")

> **Status: APONTADOR.** A spec desta rodada vive no forward do Reversa —
> `_reversa_forward/070-a-cascata-da-linha-do-tempo/` (`requirements.md`, `clarify.md`, `roadmap.md`,
> `actions.md`), aberto em 18/12/2026 por correção de processo (dono: *"nada é feito sem passar pelo
> reversa primeiro, independente se saiu de mim"*). O código já saiu antes da abertura, no commit
> `351dbe9` do `main` — declarado em `requirements.md` ("Registro de execução FORA DE ORDEM").

**Estado:** IMPLEMENTADO e no `main` (commit `351dbe9`, 18/12/2026), com prova verde em `tests/e2e-a-cascata-da-linha-do-tempo.py`; falta o deploy no VPS a partir do `main` e o aceite na tela. (A linha antiga dizia "aguardando aprovação do dono" e ficou velha — o dono aprovou e o código saiu.)
**Pedido (dono, 18/12/2026, verbatim):** *"se está marcado todas as embarcações, não tem porquê escolher a câmera, só escolhe câmera se escolher embarcação antes"*.
**Onde ele mediu:** tela Gravações → aba "Gravado do HD", sidebar com **"todas as embarcações"** marcada, e o seletor **câmera: Radar de Óleo** à vista na linha da data (print de 18/12/2026).

## 1. O que o código faz hoje (medido, `arquivo:linha`)

- `app/app.js:950` `preencherSeletorDeCamera()` decide a visibilidade numa linha:
  `caixa.hidden = chaves.length === 0;` (`app/app.js:957`) — ou seja, o seletor aparece **sempre que houver
  alguma câmera no escopo**, com ou sem embarcação escolhida. É exatamente o que o print mostra.
- `app/index.html:120` o componente é `<span class="grupo-hd" id="hd-camera-caixa" hidden>` com o
  `<select id="hd-camera">`; o rótulo "câmera" mora dentro dele.
- O escopo (a embarcação escolhida) tem uma fonte por papel, em `app/app.js:3636` `embarcacoesDoHd()`:
  observador → `S.embarcacaoDoHd` (a árvore do menu); cliente → `embarcacoesDaConsulta()` (o seletor do
  cabeçalho). **`''` significa "todas"** — o comportamento de sempre.
- Quem filtra pelo que o seletor decide é `S.cameraDoHd`: `app/app.js:955` normaliza com
  `cameraDoHd(cat, S.cameraDoHd)` (se a câmera escolhida não está no catálogo, cai na primeira);
  `trechosDoCatalogo()` (`app/app.js:975`), a fita e a lista do HD usam os catálogos do escopo.
- O seletor de câmera se desenha **antes** da fita, e só na tela de Gravações
  (`app/app.js:2798` `if (S.tela === 'gravacoes') preencherSeletorDeCamera();`).

## 2. A regra proposta (uma frase)

**A câmera é uma escolha DENTRO da embarcação:** com o escopo em "todas as embarcações" o seletor de câmera
**não aparece** (e não filtra nada — vale o acervo inteiro do escopo); escolhida **uma** embarcação, ele
aparece como hoje.

## 3. Fases

### Fase 1 — P0 · a visibilidade (o pedido, direto)

1. Em `preencherSeletorDeCamera()` (`app/app.js:950`), a condição passa a ser:
   `caixa.hidden = chaves.length === 0 || !embarcacoesDoHd();`
   (a função já existe e é a fonte única do escopo — nada de uma segunda regra).
2. Com o escopo em "todas", **não filtrar por câmera**: `S.cameraDoHd` fica `''` nesse estado (hoje ele é
   normalizado para a primeira câmera da lista, e é isso que dá a impressão de que "já escolheu" uma).
3. Escolhida a embarcação, o seletor volta a aparecer e **pré-seleciona** a primeira câmera daquele escopo
   (comportamento de hoje, mantido).
4. Voltar para "todas" **limpa** `S.cameraDoHd` (senão a câmera de uma embarcação ficaria filtrando o acervo
   de todas — o mesmo defeito por outro caminho).

### Fase 2 — P1 · o rastro na tela

5. O `sub` da tela de Gravações já diz a embarcação escolhida (`app/app.js:2766`): com "todas", ele diz
   "todas as embarcações" — conferir que continua verdadeiro com o seletor fora.
6. Se a lista do HD ficar sem filtro de câmera com "todas", cada linha **já** carrega a coluna EMBARCAÇÃO
   (`desenharListaDoHd()`), que é o que diz de onde veio cada trecho — conferir no navegador.

### Fase 3 — P1 · a prova (não a olho)

7. **Prova de tela** (a mesma família do `test-tela-sem-piscar-e-varredura.py`, Chrome + CDP contra o
   `Handler` de verdade): em Gravações → "Gravado do HD", medir `#hd-camera-caixa.hidden`:
   - escopo "todas as embarcações" → **`true`** (seletor fora); hoje mede `false` = o defeito;
   - com uma embarcação escolhida e 1+ câmera → **`false`** e a primeira câmera pré-selecionada;
   - voltar para "todas" → `true` e `S.cameraDoHd === ''`.
8. **Sem regressão**: `test-catalogo-por-camera.py`, `test-intervalo-continuo.py` e as provas da área do HD
   (`rc=0` hoje) continuam `rc=0`; a suíte completa não pode ganhar nome novo de falha.
9. Registro: `_reversa_forward/` (a rodada de correção) ou, se ele prefere, uma linha em `actions.md` da 069
   como **T025** — a decisão é dele.

## 4. O que NÃO muda (declarado)

- O servidor (`ground/api.py`) e as regras de quem vê o quê (069: arquivo é do dono, lista é da empresa).
- O escopo por embarcação (árvore do observador / seletor do cliente) e o seletor de **data**.
- A lista do HD, a fita e o player: nada de layout, só a decisão de mostrar/esconder a câmera.
- Nada em `desktop/`, `entrada/`, `portal/` (legado).

## 5. Risco e volta

- **Risco baixo**: é a visibilidade de um componente e o estado de um filtro (`S.cameraDoHd`), sem tocar
  banco, servidor ou arquivo de dado. O pior caso é a fita voltar a mostrar todas as câmeras do escopo —
  que é o comportamento pedido.
- **Volta**: `git revert` do commit da fase (o arquivo é `app/app.js` só) e, se já estiver no VPS, o
  `app/app.js` anterior fica guardado em `/opt/pipeline/app/app/app.js.antes-0760`.

## 6. Respostas do dono (18/12/2026, verbatim) — o plano fica 100%

1. *"1. sumir"* → com "todas as embarcações" o seletor de câmera **some** (nada de acinzentado).
2. *"2. todas as câmeras"* → sem embarcação escolhida, vale o acervo **inteiro** do escopo (nenhum filtro
   de câmera; `S.cameraDoHd` fica `''`).
3. *"3. só para Gravado do HD, para linha do tempo precisa selecionar empresa>embarcação>câmera/radar"* →
   a Fase 1 vale **só** para a aba "Gravado do HD"; a **Linha do tempo** ganha regra própria (Fase 4).

## 7. Fase 4 — P1 · a Linha do tempo: a cascata empresa → embarcação → câmera/radar (INTEIRA)

Palavra do dono (18/12/2026, verbatim): "Entrega inteira. Sem divisão 4a/4b." e
"para linha do tempo precisa selecionar empresa>embarcação>câmera/radar".

**Medições que sustentam a fase (feitas, não supostas):** o nível EMPRESA já vem no payload dos DOIS papéis —
`ground/api.py:5748` (observador) e `:5786` (cliente) gravam `COALESCE(cl.nome,'') AS empresa_nome` em
`cat["empresa_nome"]` de cada embarcação — e o front já agrupa por ele (`app/app.js:3697`). Nenhuma rota nova.

**Passos (ordem de execução):**

1. **Nível 1 — seletor de EMPRESA (novo).** Em `app/index.html`, na barra da tela de Gravações, um
   `#hd-empresa-caixa` com `<select id="hd-empresa">` antes do seletor de câmera, com a 1ª opção vazia
   ("escolha a empresa"). As opções saem de `S.hd.embarcacoes` agrupando por `e.empresa_nome` (vazio →
   "Sem empresa"), em ordem alfabética. Trocar a empresa grava `S.empresaDoHd` e LIMPA `S.embarcacaoDoHd` e
   `S.cameraDoHd`.
2. **Nível 2 — embarcação filtrada pela empresa.** `embarcacoesDoHd()` devolve só as embarcações da empresa
   escolhida: filtra o seletor do cliente e a lista da árvore do observador (`desenharArvoreDeGravacoes()`),
   que mantém o agrupamento por empresa mas mostra só o grupo escolhido. Uma embarcação só → pré-seleciona;
   trocar a embarcação LIMPA a câmera.
3. **Nível 3 — câmera/radar filtrada pela embarcação.** `preencherSeletorDeCamera()` lista só os catálogos da
   embarcação escolhida; sem embarcação a caixa fica escondida (Fase 1) e a fita não desenha (regra já no
   código: `faltaEscolher`).
4. **Escopo da fita pelos três níveis.** `catalogosDoHd()` devolve os catálogos de UMA embarcação e a fita só
   desenha com câmera/radar escolhido — nada de costurar embarcações diferentes (defeito da rodada 054).
5. **Prova em `tests/` (nova, família das provas de tela do repo).** Mede a cascata completa: escolher empresa
   A → as embarcações listadas são só as de A; escolher embarcação → as câmeras são só as dela; **trocar para a
   empresa B → embarcações E câmeras trocam**; escolha incompleta → a fita não desenha; escolha completa → a
   fita é de 1 catálogo. Vermelho antes (o seletor de empresa não existe), verde depois.
6. **Ordem de entrega (regra nova do dono).** Commit no `main` PRIMEIRO: o `app.js` que está hoje no VPS fica
   onde está até o commit passar; só então o deploy — e o deploy é do `main`, nunca da árvore de trabalho.

**Fora de escopo:** mudar o servidor, a lista do HD, a árvore do observador (ela já é empresa → embarcação),
e a Fase 1 (aba "Gravado do HD", que fica como está).

## 8. Estado (18/12/2026)

- **Fase 1 IMPLEMENTADA** (aprovada pelo "prossiga" do dono): a condicao virou
  `caixa.hidden = chaves.length === 0 || !escopoDaVez;` e `S.cameraDoHd` fica vazio quando o escopo e'
  "todas" (respostas 1 e 2). Efeito colateral DITO: a fita da "Linha do tempo" tambem usa `catalogosDoHd()`,
  entao com "todas" ela passa a ver todas as cameras do escopo ate a Fase 4 (a cascata) entrar.
- **Aprovado o "prossiga" tambem para a Fase 4**, que ainda depende da medicao do nivel empresa para o cliente.

## 9. O que falta

- O **"aprovado"** do dono para a Fase 1 (que já está 100% especificada pelas respostas 1 e 2).
- Para a Fase 4, a medição acima — eu a faço antes de escrever o passo a passo dela.
