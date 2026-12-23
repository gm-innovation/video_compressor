# D14 — a entrega de saúde nunca nasce no bordo (medido 2026-12-23)

Foto da tela do bordo (dono): OPERANDO · "Sem medidas de saúde ainda" · "agente de ordens no ar · último sinal há
**1798054491** s" · token presente · radar desligada · card "Bordo → terra (retrato)" verde.

## 1. O que foi medido (ferramenta, não leitura)

| medida | comando / lugar | resultado |
|---|---|---|
| o retrato de saúde MEDE nesta instalação | `python Empacotado` + `saude_do_bordo.retrato()` (`resources/servidor/python`) | `cpu_pct 21.1`, `memoria_pct 98.0`, `discos 1`, `nao_medido {}` — **mede** |
| o retrato tem `estado`/`resumo`? | mesma execução | `tem estado? False \| tem resumo? False` |
| a entrega nasce com o lado terra mudo? | `uma_rodada(base=porta fechada, …)` com `enviar_saude` instrumentado | round estoura `URLError WinError 10061` **antes da saúde**; `enviar_saude chamado? False`; `ULTIMA_SAUDE` ficou `0.0` |
| psutil no pacote | `resources/servidor/python/Lib/site-packages` | `psutil 7.2.2` presente |

## 2. Por que a medida de saúde não é gerada nesta instalação (arquivo:linha)

1. **A entrega está atrás da conversa de flag/ordens com o lado terra.** `ground/agente_de_ordens.py:1194-1217`:
   `enviar_saude(...)` só é chamado dentro de `if flag is not None:` (`:1202`) e, no ramo alternativo, **depois** de
   `if s != 200: … return 0` (`:1210-1212`) — ou seja, com o lado terra mudo/recusando a flag e as ordens, a rodada
   termina **sem nunca entregar a saúde**. Medido acima. O agente continua "no ar" porque `marcar_vivo()`
   (`:1180`) roda no começo da rodada e o laço `principal()` engole a exceção (`:1265-1272`).
2. **A recusa de conexão derruba a rodada antes.** `ground/agente_de_ordens.py:238-250` (`ler_flag` → `_http`)
   não trata `WinError 10061`: a primeira chamada da rodada estoura e o resto da rodada não roda (medido).
3. **A tela descarta a medida que existe.** `ground/api.py:9891-9892` monta `saude = saude_do_bordo.retrato()`, mas
   `bordo/index.html:885-887` lê `s.estado` **ou** `s.resumo.estado` — e `retrato()`
   (`ground/saude_do_bordo.py:457-505`) **não tem** `estado` nem `resumo` (medido: ambos ausentes) → a frase
   "Sem medidas de saúde ainda" aparece sempre, mesmo com CPU/memória/disco medidos.
4. **O card de conexão do retrato é verde de enfeite.** `bordo/index.html:920-924` mostra
   "Bordo → terra (retrato)" = `ok` só com `tok.presente` — não mede entrega nenhuma (nada de "última entrega
   aceita" com hora).

## 3. Por que o carimbo do último sinal está quebrado (arquivo:linha)

`ground/api.py:9613-9626` (`_agente_do_bordo`) devolve `em_em_segundos = round(idade, 1)` — **idade em segundos** —
e `bordo/index.html:376-380` (`segundos(desde)`) calcula `Date.now()/1000 - desde`, tratando o valor como **epoch**.
Com idade ≈ 0 s o número exibido vira aproximadamente o próprio epoch: **1798054491 s** = epoch de 23/12/2026 — é
exatamente o valor da foto (a idade foi ~0,0 s, então `now - 0`). Uso do valor: `bordo/index.html:926`.

## 3.1 PROVA (fechada na árvore — `tests/test-088-d14-a-saude-nasce-sai-e-a-tela-conta.py`)

A/B rodado de verdade: **vermelho na base `646674d` (21 falhas)** e **verde na árvore** (tudo passou),
sem quebra em `test-085` (D10) e `test-086` (D12).

| o que a prova mede | base | árvore |
|---|---|---|
| a saúde é ENTREGUE com o lado terra recusando flag e ordens (servidor falso: flag 500, ordens 500, saúde 200) | entrega 0 | entrega 1, com CPU/memória/disco medidos |
| o ponto fica no anel local do bordo | sem ponto | 1 ponto |
| o resultado da entrega é gravado (`ok` + hora) | `{}` | `{'ok': True, 'status': 200, 'em': …}` |
| `/api/bordo` traz `estado`/`resumo` da saúde medida | `None` | `problema`/`medido: True` (8 sinais) |
| `/api/bordo` traz o resultado da ENTREGA no card de conexão | `{}` | `medido: True, ok: True` |
| carimbo do agente em IDADE (s) e a tela usando `idadeTexto` | `None` / `segundos(…)` | `12,6 s` / `idadeTexto(ag.em_idade_s …)` |
| TERRA migrado (banco sem `uid`/`equipamentos`, migrado no boot) recebe a entrega | `[422]` | `[200]` |
| front do terra: BORDO CONECTADO com último sinal | `sem_sinal` / `''` | `conectado` / `23/12 16:53` |
| D13-F2 empresa (cadastro desta instalação ou licença) + de onde veio | `''` / nada | `Empresa` / `licença` |
| D13-F3 anel de saúde no papel terra (disco medido) | 0 ponto | 1 ponto (`hd do radar`, 83,1 %) |
| D13-F4 carimbo no fuso da máquina (diretório grava `19:53+00:00`) | UTC `19:53` | local `16:53` |
| D13-F5 a tela nomeia a causa sem entrega | `''` | "nenhuma entrega chegou para a embarcação '…'" |

Também medido: o boot **migra** o banco envelhecido (a coluna `uid` e a tabela `equipamentos` voltam).

## 4. Correção (escopo D14, Reversa — ver `plano-entrega-da-saude-do-bordo.md`)

F1 (P0) a entrega nasce sem depender de flag/ordens + conexão recusada não derruba a rodada · F2 (P0) `/api/bordo`
manda `estado`/`resumo` (mesma classificação do terra) · F3 (P0) carimbo na unidade certa · F4 (P1) o card de
conexão mede a ENTREGA (última entrega aceita) · F5 (P0) prova vermelha da instalação migrada sem medidas → verde
com medida gerada, entregue ao lado terra e **front do terra mostrando BORDO CONECTADO com último sinal**.
F2–F5 da D13 seguem; **aceite só com entrega real chegando ao Servidor 2**; sem deploy na VPS.
