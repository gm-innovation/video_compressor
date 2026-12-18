# 070 — actions (to-do)

| ID | Fase | Ação | Alvo | Feito |
|---|---|---|---|---|
| T001 | Preparação | Medir onde o nível EMPRESA existe para os dois papéis (`empresa_nome` em `ground/api.py:5748` e `:5788`) e registrar no `requirements.md` | `_reversa_forward/070-a-cascata-da-linha-do-tempo/requirements.md` | [X] |
| T002 | Preparação | Marcar o estado ANTES no `b14eae0` (worktree): `grep -c hd-empresa app/index.html` = 0 | worktree `b14eae0` | [X] |
| T003 | Núcleo | Nível 1: `#hd-empresa-caixa`/`#hd-empresa` + `preencherSeletorDeEmpresa()`/`empresasDoHd()` e o handler que zera embarcação e câmera ao trocar a empresa | `app/index.html`, `app/app.js` | [X] |
| T004 | Núcleo | Nível 2: `embarcacoesDaEmpresa()`, `embarcacaoDaVez()`, `embarcacaoEscolhida()` (embarcação só dentro da empresa) [//] | `app/app.js` | [X] |
| T005 | Núcleo | Nível 3: `daEmbarcacaoEscolhida()` recortando `preencherSeletorDeCamera()` e `catalogosDoHd()` [//] | `app/app.js` | [X] |
| T006 | Integração | Fita: `desenharLinhaDoDia()` exige a escolha completa e a nota diz o que falta | `app/app.js` | [X] |
| T007 | Testes | Prova de tela da cascata (11 checagens por DOM, troca de empresa trocando embarcações E câmeras) | `tests/e2e-a-cascata-da-linha-do-tempo.py` | [X] |
| T008 | Polimento | Commit no `main` antes de qualquer deploy (`351dbe9`) e prova vermelha em `b14eae0` | `main` | [X] |
| T009 | Polimento | Deploy no VPS **a partir do `main`** (conteúdo extraído do commit, não da árvore de trabalho) | `/opt/pipeline/app/app/` | [X] |
| T010 | Polimento | Aceite do dono na tela (`:8085`) | VPS `:8085` (aguarda o dono) | [ ] |

## Resumo

- Total: 9 · `[//]`: 2 (T004, T005 em paralelo com o resto do núcleo) · maior cadeia: T001 → T003 → T004/T005 → T006 → T007 → T008.

## Notas de execução

- **O `coding` rodou FORA do pipeline** (declarado em `requirements.md`): o código saiu no commit `351dbe9` e esta rodada foi aberta **depois**, por correção de processo exigida pelo dono em 18/12/2026 ("nada é feito sem passar pelo reversa primeiro"). Vale daqui em diante: o plano de implementação do que ele pede nasce no forward, antes da primeira linha de código.
- Ordem de entrega desta rodada: commit no `main` (T008) **antes** do deploy (T009).
- Sem bump/release: o pacote sai depois do teste do dono.
