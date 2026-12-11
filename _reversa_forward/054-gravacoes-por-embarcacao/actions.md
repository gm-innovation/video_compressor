# 054 — actions (arquivo por arquivo)



| arquivo | o que mudou | prova |

|---|---|---|

| `app/index.html` | `#embarcacao` saiu de `#controles` (agora irmão); novo `#arvore-grav` | `tests/e2e-gravacoes-por-embarcacao.py` F/H |

| `app/app.js` | `desenharArvoreDeGravacoes`, `escolherEmbarcacaoDoHd`, `embarcacoesDoHd`, `nomeDaEmbarcacaoDoHd`; `carregarHd` com `?embarcacao=`; `desenharTela` (subtítulo + visibilidade do seletor + árvore); faixa com o nome da embarcação; `recarregarPelaSelecao` recarrega o HD | A–H |

| `ground/api.py` | `/api/hd/catalogo`: observador com `empresa_nome`/`catalogos`/`tipos` + `?embarcacao=`; cliente com `?embarcacao=` e `embarcacao_nome` | D, H |

| `fronts/vms.css` | `.arvore-grav`, `.arvore-empresa`, `.arvore-embarcacao`, `.arvore-nome`, `.arvore-sem`, `.arvore-todas` | captura da prova |

| `tests/e2e-gravacoes-por-embarcacao.py` | 18 checagens (A–H) | verde 18 · vermelho 12 |


## A correção do colapso (1ª versão → versão do dono)

| arquivo | o que mudou | prova |
|---|---|---|
| `app/app.js` | `desenharArvoreDeGravacoes` (empresa = botão-sublink com seta/contador; embarcações só da empresa aberta; visível só na tela de Gravações), estado `S.empresasAbertas`, `escolherEmbarcacaoDoHd` abrindo a empresa da escolhida | `tests/e2e-gravacoes-por-embarcacao.py` A/A2/A3 |
| `fronts/vms.css` | `.arvore-empresa` (botão, hover, `.arvore-seta`, `.arvore-conta`), `.arvore-embarcacao` com recuo | visual (`scratch/054-arvore-fechada.png`, `054-arvore-aberta.png`) |
| `tests/e2e-gravacoes-por-embarcacao.py` | A/B medindo o colapso (fechada, abre só a empresa clicada, fecha de novo, ausente no Radar) | 24 ok · vermelho **7 falhas** |

## A correção 2 (as abas e a câmera comum)

| arquivo | o que mudou | prova |
|---|---|---|
| `ground/api.py` | `catalogo_do_observador()` (tipo radar/FLIR no catálogo do HD) e o ramo do observador usando-a | bloco J (servidor não manda `cam-a-cam1`) |
| `app/app.js` | `#grav-abas` só na tela de Gravações; `preencherSeletorDeCamera` descarta o que não é radar/FLIR para o observador | blocos I e J |
| `tests/e2e-gravacoes-por-embarcacao.py` | câmera comum no seed + blocos I/J | 30 ok · vermelho **3 falhas** |

## A correção 3 (o freio do "Ligar todas" + a varredura do limite por tipo + a embarcação de teste)

| arquivo | o que mudou | prova |
|---|---|---|
| `ground/api.py` | a regra de tipo do observador (`pode_o_observador_ver`) passou para **`pode_ver_camera`** — o ponto único por onde passam catálogo por id, intervalo (`/api/hd/intervalo`) e o **player ao vivo** (`/whep/<camera>`); cliente/admin são o controle | `tests/test-o-limite-de-tipo-do-observador.py` A–F (15 ok) |
| `app/app.js` | `ligarTodasAsCameras` com **teto por clique** (`LIMITE_DE_PEDIDOS_POR_CLIQUE = 12`; as já abertas não contam; avisa quantas ficaram de fora; clicar de novo continua) — Fase 3 do plano da 053 | `tests/e2e-o-freio-de-mao-do-ligar-todas.py` (7 ok) |
| `app/app.js` | **defeito pego na prova:** `deFora` era `const` dentro do `try` e usado fora → `ReferenceError` silencioso no `if (b)`, o botão travava em "ligando 12 de 12…". Promovido a `let` no topo | checagem B |
| `db/pipeline.db` (produção) | **apagada a embarcação `teste-emb-lecsor`** (duplicata vazia: 0 câmeras, 1 transmissão, 5 configs) — backup em `/opt/pipeline/backup-teste-emb-lecsor-20261211-110113.json` | SSH: `embarcacoes` agora = `bancada, psv-exemplo, teste-psv-2, teste-psv-3` |
