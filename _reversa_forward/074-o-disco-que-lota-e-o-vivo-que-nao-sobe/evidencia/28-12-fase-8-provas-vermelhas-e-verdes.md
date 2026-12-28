# 074 Fase 8 — o aceite da 0.88.0: prova vermelha e verde (28/12/2026)

Ordem do dono: *"correcao, provas vermelhas/verdes, commit sozinho, push sozinho, release nova pelo GitHub so'
validada, e o aceite refeito na bancada instalando por cima da 0.88.0 com blocos presentes."*

## P0-1 — a instalacao apagou as gravacoes (acervo dentro da pasta do app)

| # | prova | vermelho (antes do fix) | verde (depois do fix) |
|---|---|---|---|
| 1 | escolha **sem disco** nao cai dentro da pasta do aplicativo (`tests/test-097`, item 1) | `definir_escolha('', 50)` -> pasta = `<app>/ground/hd`, **dentro** do pacote (`gravacao_continua.py:636`) | pasta = `%LOCALAPPDATA%\LECSOR\hd`; `acervo_fora_do_aplicativo()` = `True` |
| 2 | escolher a pasta/disco do app e' **recusado com motivo nomeado** (item 2) | `ok=True` — ia aceitar e gravar dentro do pacote | `ok=False`, motivo: *"recuso gravar o acervo dentro da pasta do aplicativo (…): a instalacao/atualizacao substitui essa pasta e as gravacoes iriam junto — escolha um disco ou uma pasta fora da instalacao"* |
| 3 | o **pacote** nao leva o acervo para dentro de si (item 3, `desktop/package.json`) | filtro do `extraResources` de `../ground`: `*.py, *.json, *.yml, *.sql, !status.json, …` — **sem** exclusao de `hd` | filtro passa a excluir: `!hd`, `!hd/**` |
| 4 | a **migracao declarada** move TUDO sem perder arquivo (item 4) | acervo antigo com 4 arquivos (2 blocos + 1 bloco em `blocos/cam-345f/` + `indice.json`) -> `moveram=2`, **restaram 2** (`blocos\cam-345f\bloco-…mp4`, `indice.json`) — `:766-786` so' via `bloco-*.mp4` do nivel de cima | `moveram=4` de 4; destino com os 4 arquivos, estrutura preservada (`blocos/cam-345f/…`), nada sobrou no acervo antigo |
| 5 | as **datas e tamanhos** dos blocos (`test-097`) | — | contagem antes = depois e os MESMOS nomes no destino |

Codigo: `ground/gravacao_continua.py` — `_dentro_da_instalacao()` (nova), `definir_escolha()` (recusa nomeada +
padrao fora do app), `migrar_acervo_antigo()` (`rglob` + `relative_to`, conta e declara `destino`).

## P0-2 — o texto do encoder estava solto entre os cards

| # | prova | vermelho | verde |
|---|---|---|---|
| 1 | o encoder e' **card** no painel (`tests/test-098`, item 1) | `painel.appendChild(encLinha)` com `className='fraco'` e verde, FORA de card (`bordo/index.html:1123-1133`) | sem `appendChild` de texto solto; `tile('Encoder', …)` com `encTile.setAttribute('data-encoder', …)` e `painel.appendChild(encTile)` |
| 2 | encoder vigente **e** teto vigente escritos dentro do card (item 2) | — | *"encoder vigente: QuickSync (hardware) — teto de 6 envios ao vivo ao mesmo tempo"* dentro do card |
| 3 | o marcador `data-encoder` continua (a prova da F7 nao quebra) | — | presente no card |

## Registro — "Maquina em atencao" sem motivo nomeado

| # | prova | vermelho | verde |
|---|---|---|---|
| 1 | `motivosDaAtencao()` mede o motivo (item 3) | nao existia | existe; o titulo depende de `motivos.length` |
| 2 | atencao **sem** motivo nao e' atencao (item 3) | titulo saia de `estado` puro: com `atencao`/`alerta` escrevia *"Maquina em atencao"* sem motivo | `motivos.length ? 'Maquina em atencao' : 'Estado nao medido'` |
| 3 | o ponto nao fica verde sem motivo (item 3) | tom vinha so' do estado | `semMotivo ? 'neutro' : TOM_DO_ESTADO[…]` |
| 4 | o motivo escrito na **mesma linha** (item 4) | — | linha do titulo ganha `' · atencao: ' + motivos.join(' · ')` |
| 5 | rodando no **node** (item 5) | `ReferenceError: motivosDaAtencao is not defined` | sinal em atencao -> `['disco_pct: libere espaco na pasta de gravacao']`; tudo ok -> `[]`; sem medida -> `['sem medida de saude desta maquina: psutil ausente']` |

Codigo: `bordo/index.html` — `motivosDaAtencao()` (marcada `/* motivosDaAtencao:inicio … :fim */` para a prova
rodar a funcao no node), `titulo`/`semMotivo`/`tom` no `pintarDashboardDoBordo`, linha do titulo com os motivos,
e o encoder como `tile('Encoder', …)`.

## Regressoes da 073/074 (mesmo comando dos aceites anteriores)
- `LECSOR_SUITE_APENAS='test-088*,test-090*,test-091*,test-092*,test-093*,test-095*,test-096*,test-097*,test-098*'`
  — resultado no log `f8-suite.log` (anexado ao aceite).
- Sintaxe do front: `node --check` sobre o bloco `<script>` de `bordo/index.html` -> `rc=0`.

## O que NAO fecha aqui
- o aceite **na bancada instalando por cima da 0.88.0 com blocos presentes** — depende da release nova;
- a prova de tela no **pacote instalado** (RN-15) — vai com o aceite, no pacote, nao so' no HTML;
- D15 (token por embarcacao) e D-074-1 (os 19 vermelhos pre-existentes) — fora da Fase 8, por ordem do dono.

## Achado de regressao (na prova, nao no produto)
- `tests/test-acervo-fora-do-app.py` (prova antiga, de 30/11/2026) falhava 3 provas de migracao **igual na base
  `c16542b`** — verificado em worktree (`git worktree add --detach ... c16542b`): `moveram=0` porque a prova
  chamava `migrar_acervo_antigo()` **sem** a decisao declarada, e desde 074/RN-02 (28/12) a migracao automatica
  acabou (o boot alerta e espera). A prova foi atualizada para DECLARAR a decisao
  (`LECSOR_MIGRAR_ACERVO_ANTIGO=1`) — o produto nao mudou: segue alertando sem decisao declarada.
