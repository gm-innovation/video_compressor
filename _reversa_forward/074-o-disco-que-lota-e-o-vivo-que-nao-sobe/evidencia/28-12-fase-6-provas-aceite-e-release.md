# 074 Fase 6 — provas, aceite e release (o que está pronto e o que depende da máquina)

## 1. Prova vermelha/verde de cada defeito (C1…C8) — PRONTO em teste
| defeito medido | prova | base `829634e` | árvore |
|---|---|---|---|
| C1 cota por câmera (95,82 GB com a tela em 45,4/50) | `test-090` | vermelho (13) | verde |
| C1/C3 alerta de disco por faixas (90% / 97%) | `test-090` (item 4) | vermelho | verde |
| C2 acervo abandonado (85,74 GB) alerta e não some | `test-091` | vermelho (8) | verde |
| C3/C4 disco cheio e erro nomeado | `test-093` (log `No space left on device` → motivo nomeado) | vermelho | verde |
| C4 freio do gravador (24.012 fragmentos; ffmpeg morto calado) | `test-093` (esperas 0,05 s vs 0,46/0,85 s) | vermelho | verde |
| C5 `/api/bordo` fora do tempo (90 s real; 11,86 s simulado) | `test-094` (acervo GRANDE: 24.012 fragmentos + 2.400 blocos) | **13,15 s / 22,39 s**, 12 varreduras | **0,94 s / 0,02 s**, 2 varreduras |
| C7 divergência de ID | `test-095` | vermelho (11) | verde |
| C7/C8 grade só pede o publicado; "conectando" com vivo medido | `test-096` (rota real) | **HTTP 201 e sessão criada** | **409 nomeado, zero sessão** |
| QuickSync por timeout de sonda (adendo aprovado) | `test-092` | vermelho (teto 2) | verde (teto 6) |

O acervo grande simulado do C5 e o disco cheio do C3/C4 estão dentro das provas (`test-094` monta
24.012 + 2.400 arquivos; `test-093` escreve o erro real de disco cheio no log do gravador).

## 2. A 0.74.0 tinha o "Sem medidas de saúde ainda" e o `main` não — evidência do git
```
$ git show v0.74.0:bordo/index.html | grep -n "Sem medidas de saúde ainda"
894:      : (estado === 'alerta' ? 'Máquina em atenção' : 'Sem medidas de saúde ainda'));
$ grep -rn "Sem medidas de saúde ainda" bordo/index.html     # main: NADA
```
No `main` a string só sobrevive no COMENTÁRIO que explica o conserto (`ground/api.py:10046`,
D14/RN-30(c)). A prova de tela é o `test-088` (D14) — verde na árvore.

## 3. Regressões da 073 (`test-083`…`test-088`) — sem quebra
- `test-084`, `test-085`, `test-086`, `test-087`, `test-088`: verdes na árvore.
- `test-083`: **vermelho na árvore e vermelho IGUAL na base** — o defeito é do próprio teste (compara o
  `md5` do `api.py` empacotado da 0.87.3 com o repo, que já está acima) e passa sozinho em 30 s.
  Registrado como dívida **D-074-1** (a comparação completa dos 20 vermelhos está na evidência
  `28-12-comparacao-da-suite-com-a-base.md`).

## 4. P1 aceite (na bancada, `DESKTOP-78DSH57`) — PENDENTE, é do dono
A bancada está na **0.74.0** e só sai dela na próxima release validada instalada **pelo GitHub**.
O aceite pede: as duas câmeras gravando e transmitindo, painel sem "conferindo…" eterno, cota total
conferindo com o disco e a simulação de disco enchendo — na máquina real.

## 5. P2 release — NÃO antes do aceite
O roadmap da 074 é explícito: *"Release no GitHub só depois do aceite, com o registro do id e dos
tamanhos (nunca instalador solto)"*. Com o aceite do dono: bump de versão → build → verificação no pacote
→ release no GitHub (id + tamanhos registrados) → deploy do `main`.
