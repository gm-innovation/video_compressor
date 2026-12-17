# OS ARTEFATOS BRUTOS DESTA REVISÃO (`audit/brutos/`)

Anexados em 17/12/2026 (ação T012). Antes disso viviam no `scratch/` da máquina de trabalho, que **não entra no
git** — ou seja, a evidência da Fase 1 não estava preservada. Agora está aqui, ao lado dos arquivos T*.

| Arquivo | O que é | De onde veio |
|---|---|---|
| `prova-por-embarcacao-108-checagens-20261217.log` | **a saída crua da prova por embarcação** — as 108 checagens, uma a uma, terminando em `2 FALHA(S) de 108 checagens` (as duas do A007: trocar câmera e trocar dia apagam a seleção) | `python tests/e2e-gravacoes-por-embarcacao.py`, rodada de 17/12/2026 09:00 |
| `fase1-resumo.txt` | o mapa da suíte da tela (Fase 1): 38 provas, 32 verdes, 6 vermelhos, o motivo em uma linha por prova | `scratch/066/rodar-fase1.sh` |
| `fase1-resultado.txt` | prova por prova com o tempo de cada uma (o detalhe que gera o mapa acima) | idem |
| `fase1-vermelhos.txt` | só os 6 vermelhos da Fase 1, com a queixa de cada um | idem |
| `rodar-fase1.sh` | o script que roda a suíte inteira e cospe os três arquivos acima (reprodutível) | escrito nesta revisão |
| `A004-sonda-20261216.txt` | a saída crua da sonda que mediu o **A004** (a prova lia a raiz do HD em vez de `blocos/<camera>/`) | sonda escrita nesta revisão |
| `T013-antes-tela-cheia-e-pausa-20261217.log` | a saída crua da **prova vermelha antes** do conserto do A005 (rc=1, as 2 falhas da contagem do destaque) | `python tests/e2e-tela-cheia-e-pausa.py`, 17/12/2026 |
| `capturas/prova-tela-de-gravacoes-20261217.png` | a tela de gravações **inteira** (página completa) como a prova a viu no fim da rodada de 17/12 | `tests/e2e-gravacoes-por-embarcacao.py` |
| `capturas/_t20-fita.png` | a fita do dia desenhada (blocos azuis, o "agora" e o cursor) | sonda da revisão (probe t20) |
| `capturas/_t21-agulha-clique.png` | a agulha **no ponto clicado** da fita (o objeto da T006) | sonda (probe t21) |
| `capturas/_t22-fim-do-trecho.png` | o trecho marcado terminando no `até` (o objeto da T008) | sonda (probe t22) |
| `capturas/_t25-agulha-no-ciclo.png` | a agulha depois do ciclo (bloco anterior/seguinte) | sonda (probe t25) |
| `capturas/_t36-troca-avisa.png` | a troca de câmera/embarcação avisando o que acontece com a seleção | sonda (probe t36) |
| `capturas/_t37-nome-e-agulha.png` | o nome do bloco sob a agulha e a agulha juntos | sonda (probe t37) |
| `capturas/_t38-dez-segundos.png` | o balão com os **segundos** (a marcação não arredonda para o minuto) | sonda (probe t38) |
| `capturas/_t39-trecho-do-dia.png` | o trecho do dia inteiro na tela | sonda (probe t39) |

Os arquivos `T001-*` … `T013-*` nesta mesma pasta são as **leituras** (o número medido, escrito à mão a
partir da saída crua); os arquivos daqui são a **saída crua** — quem quiser conferir um número, confere aqui.

Prova viva: `tests/e2e-gravacoes-por-embarcacao.py` (o código que produziu o log) e `scratch/066/rodar-fase1.sh`.
