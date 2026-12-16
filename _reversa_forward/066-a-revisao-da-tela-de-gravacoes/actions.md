# 066 — Ações (o to-do)

**Resumo:** 20 ações · 5 fases · maior cadeia: T001 → T004 → T009 → T016. Nenhuma `[//]`.
Cada linha termina no checkbox do Reversa. As chaves fecham na ordem; nenhum `[X]` antes de a prova entrar.

## Fase 1 — A suíte da tela rodada inteira, contra a instalação real

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T001 | Rodar as provas da tela (as 22 e2e + os 8 unit da área) e escrever o mapa verde/vermelho por prova | `tests/e2e-*gravaco*`,`e2e-*fita*`,`e2e-*agulha*`,`e2e-*trecho*`,`e2e-*player*` + `tests/test-*` da área | 1 | P0 | [X] |
| T001b | **FEITO 15/12/2026:** 38 provas rodadas → **32 verdes, 6 vermelhos** (`scratch/066/fase1-resumo.txt`) | `scratch/066/` | 1 | P0 | [X] |
| T002 | Classificar CADA vermelho: da rodada × pré-existente, linha a linha | `scratch/066/*` | 1 | P0 | [X] |
| T002b | **FEITO 15/12/2026:** a classificação é MEDIDA — `app/app.js`/`app/index.html`/`ground/api.py` com **0 linhas de diff** contra `d3a1de5` ⇒ os 6 são **pré-existentes**. A re-rodada fechou: **5 repetiram vermelho** (A001, A002, A003, A004, A005 = defeitos) e **1 virou VERDE** (A006, `test-o-nome-da-camera-e-a-agulha.py`, 23 s = **flake do driver**, não defeito) | `scratch/066/fase1-vermelhos.txt` + `audit/cross-check.md` | 1 | P0 | [X] |
| T003 | Medir e fechar a D2: o custo real do pedido de HD no ambiente da prova (nº de pedidos, `estado`, consumo) | `/api/hd/pedido/<id>` + o bordo | 1 | P1 | [ ] |

## Fase 2 — A medição funcional dos cinco blocos da emenda (papel cliente)

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T004 | Provar a **seleção do trecho** no SEGUNDO (clique em segundo ímpar; ler `S.cursor` e `minutosDaSelecao`) | `app/app.js:1201/:1458/:1535` | 2 | P0 | [ ] |
| T005 | Provar o **download**: o link só sai com o arquivo em terra; sem ele, o 404 "trecho não está pronto em terra" | `app/app.js:637/:2295/:2496` + `ground/api.py:5356/:5371` | 2 | P0 | [ ] |
| T006 | Provar a **agulha** onde se clica e que o desenho do vídeo NÃO sobrescreve `S.cursor` | `app/app.js:1413/:1310/:1545` | 2 | P0 | [ ] |
| T007 | Provar o **início da reprodução** (`/api/hd/tocar`, o bloco que cresce) e a recuperação do player do erro | `app/app.js:1753/:1659/:902` | 2 | P0 | [ ] |
| T008 | Provar o **fim do trecho (o `até`)**: fecha no `até` certo, sem o "agora" invadir | `app/app.js:1444-1483/:1462` | 2 | P1 | [ ] |
| T009 | A varredura visual (tela cheia, caber na tela, o piscar) como sintoma — não como prova principal | a tela `/app` | 2 | P2 | [ ] |

## Fase 3 — O relatório

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T010 | Escrever o `audit/cross-check.md`: ID, severidade e evidência por achado; causa de runtime **sem medição de runtime** entra como INFERÊNCIA | `_reversa_forward/066-*/audit/cross-check.md` | 3 | P0 | [ ] |
| T011 | Cruzar achado × cobertura: o que passou verde e mesmo assim é defeito é **lacuna de prova** | idem | 3 | P1 | [ ] |
| T012 | Anexar os artefatos brutos (logs, o JSON do resultado da suíte, capturas) | `_reversa_forward/066-*/audit/` | 3 | P2 | [ ] |

## Fase 4 — As correções

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T013 | A **prova vermelha antes**: rodar a prova do defeito contra o código antigo e guardar a saída | `tests/` (a prova nova) | 4 | P0 | [ ] |
| T014 | Corrigir cada defeito achado dentro do escopo (patch mínimo) | `app/app.js` / `ground/api.py` | 4 | P0 | [ ] |
| T015 | A **prova verde depois** + a suíte inteira comparada contra o `HEAD` | `tests/` | 4 | P0 | [ ] |

## Fase 5 — O re-teste e o fechamento

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T016 | Rodar a suíte da Fase 1 de novo, inteira: nenhum verde de antes pode virar vermelho | `tests/` | 5 | P0 | [ ] |
| T017 | O **teste do dono** no `/app` — é ele que fecha a rodada (sem release antes) | a tela `/app` | 5 | P0 | [ ] |
| T018 | A comparação do mapa antes × depois, prova por prova | `scratch/066/*` | 5 | P1 | [ ] |
| T019 | O sync para `_reversa_sdd/addenda/066-*.md` | `_reversa_sdd/addenda/` | 5 | P2 | [ ] |
| T020 | Registrar os achados que sobrarem (o que não for defeito vira nota, não patch) | o relatório | 5 | P2 | [ ] |
