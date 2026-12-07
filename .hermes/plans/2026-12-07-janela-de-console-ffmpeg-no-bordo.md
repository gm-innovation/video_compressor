# Plano — a janela de console que abre e fecha no PC de captura (dono, 07/12/2026)

Dono: *"a última versão está causando um problema, o terminal fica abrindo e fechando… desinstalei o app e
parou"*. Medido nesta bancada, e o defeito é o mesmo no PC de captura.

## O defeito (medido, não suposto)

- Em `ground/` há **45** chamadas `subprocess.Popen/run/check_output` e **1 só** esconde a janela
  (`creationflags=CREATE_NO_WINDOW`, em `ground/gravacao.py:189`). No Windows, cada chamada **sem** essa
  flag abre e fecha uma janela de console — é o "terminal abrindo e fechando".
- O caso que **repete**: `ground/saude_do_bordo.py:319` roda `subprocess.run([ffmpeg, "-version"], …)` sem
  `creationflags` — e a saúde do bordo é medida em cadência (é o que o terra recebe a cada retrato).
- O app também pisca ao subir o serviço: `desktop/servidor.js:138` usa `spawnSync(python, ['-c', …])` **sem**
  `windowsHide` (os outros dois `spawn` do mesmo arquivo já usam `windowsHide: true`).

## Correção (uma só regra, num só lugar)

**P0 — nenhuma janela de console no Windows (`ground/sem_janela.py`).**
1. Módulo novo `ground/sem_janela.py` que **aplica no import** o esconderijo em `subprocess.Popen`
   (`creationflags=CREATE_NO_WINDOW` + `startupinfo` com `SW_HIDE`, só no Windows, idempotente).
   Como o `subprocess.run`/`check_output` passam pelo `Popen` do módulo, os **45** pontos ficam cobertos
   sem tocar em cada chamada.
2. `import sem_janela` nos módulos do `ground/` que chamam `subprocess` (17 arquivos) — garante o
   esconderijo em qualquer processo Python do sistema (api, ingestão, saúde, gravação, repasse, ordens).
3. `desktop/servidor.js:138`: `windowsHide: true` no `spawnSync` (o terceiro ponto).

**P0 — a prova.**
4. `tests/test-ffmpeg-sem-janela-no-bordo.py`:
   - a varredura estática: **todo** módulo de `ground/` que usa `subprocess` importa `sem_janela`;
   - o teste de comportamento: com `sem_janela` importado, um `Popen` de teste recebe
     `creationflags`/`startupinfo` escondendo a janela (e nada muda fora do Windows).
   Vermelho **antes** (nenhum módulo importa `sem_janela`), verde **depois**.
5. `tools/regressao-0130.py` ganha a prova (rede passa a 106).

**P1 — a entrega.**
6. `git commit` + `git push` (o app é do PC de captura: a correção só chega lá com o **instalador novo**).
7. Rodar a rede inteira e conferir que nada regrediu (o esconderijo é global; quem depende do `Popen`
   cru precisa continuar passando).

**P2 — depois do teste do dono.** Bump de versão + release + instalação no PC de captura (nada disso
antes do "aprovado", como na 026).
