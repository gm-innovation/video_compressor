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
