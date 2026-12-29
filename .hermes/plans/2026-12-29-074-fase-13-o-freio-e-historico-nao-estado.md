# 074 Fase 13 — o freio é HISTÓRICO, não estado (limpa ao medir bloco novo regular; estado por câmera e nomeado)

**Rodada:** 074 (o disco que lota e o vivo que não sobe) · **Fase:** 13 · **Aberto:** 29/12/2026
**Origem:** aceite da 0.93.0 na bancada — **operação APROVADA** (2 de 2 gravando, 2 paths ready, 2 ffmpeg novos do app novo, zero órfão, blocos regulares das duas a cada minuto — radar ~9,0 MB, Cam1 ~6,0 MB —, acervo preservado 2.318 blocos, cards sem estouro) com **um resíduo**: o card do gravador e o `/api/bordo` seguem dizendo **"gravador EM FREIO (tentativa 2, espera 5.0s) — erro de I/O na gravação (muxer)"** com as duas câmeras gravando.
**Resíduo = o mesmo defeito de estado mentiroso** das rodadas anteriores, agora ao contrário: freio declarado como estado **atual** quando é **histórico**.
**Regras da ordem (verbatim):** pelo **Reversa**; commit sozinho; push sozinho; release pelo GitHub **só validada**; **não mistura** com D15 nem dívidas D-074; **não é urgente** a ponto de parar a bancada — entra na **próxima release validada**.
**Status:** `aprovado` (29/12, `prossiga`) — **implementada e provada** (F13.1–F13.4); F13.5 (release 0.94.0) em andamento.

---

## 1. Causa MEDIDA no código (0.93.0)

| # | Fato medido | Onde |
|---|---|---|
| 1 | O estado só vira `no ar` na **subida** e **somente se `falhas == 0`** — `if not falhas: anotar_estado_do_gravador(estado="no ar", ...)` | `ground/gravacao_continua.py:2732-2733` |
| 2 | `falhas` **só volta a zero quando o processo MORRE** depois de viver ≥ `VIDA_MINIMA_DO_GRAVADOR_S` | `:2712-2726` |
| 3 | Com o gravador **VIVO e gravando** (o caso do aceite: 2 ffmpeg do app novo, blocos regulares), `falhas` **nunca zera** ⇒ o freio da tentativa anterior **fica colado como estado atual** | `:2718` (escreve o freio) + `:2732` (não limpa) |
| 4 | O `/api/bordo` serve **UM** estado de gravador (o da câmera **padrão/radar**) como se fosse o de todas — sem nome de câmera e sem confrontar com a medida do bloco novo | `ground/api.py:10017` (`estado_do_gravador()` sem nome) + `:10129` (`"gravador": self._gravador_do_bordo()`); card `data-gravador="freio"` no `bordo/index.html` |
| 5 | **VERMELHO MEDIDO** (sonda `f13-vermelho.py`, 29/12 11:13): freio velho no estado + bloco **novo e regular** (6,0 MB, `mtime` 0,2 s) no acervo ⇒ `estado_do_gravador("cam1")` devolve **`freio` / `True`** e o texto **"gravador EM FREIO (tentativa 2, espera 5.0s) — erro de I/O na gravacao (muxer)"**; não existe medida de bloco regular (`blocos_regulares_desde` ausente) | sonda em `$LOCALAPPDATA/hermes/cache/scratch/f13-vermelho.py` |

**Leitura:** o freio é um estado **de subida**; a operação **não tem medida de "estou gravando agora"** para limpá-lo. Faltava o único sinal que o dono sempre exigiu: **o bloco novo regular da câmera**.

## 2. Correção pedida (verbatim do dono, pelo Reversa)

> "O estado de freio limpa quando o gravador mede bloco novo regular da câmera, e o texto passa a declarar 'no ar' com a hora da última falha como histórico, não como estado atual. Se uma câmera está em freio e a outra gravando, o estado é por câmera e nomeado — nunca um freio global escondendo quem grava."

## 3. Fases (P0/P1 marcados dentro de cada fase)

### Fase 13.1 — a limpeza do freio por MEDIDA (P0)
- **P0** — `blocos_regulares_desde(quando)` em `ground/gravacao_continua.py`: o bloco **novo** desta câmera (nome casando `NOME_BLOCO`, `mtime > quando` do freio, tamanho dentro da faixa do perfil vigente) — a MEDIDA que limpa o freio.
- **P0** — no laço do `rodar()` (a cada 2 s, custo de um `glob`) e na leitura (`estado_do_gravador`/`resumo`): medido bloco novo regular ⇒ `estado="no ar"` preservando `ultima_falha` = {quando, motivo, tentativa, espera_s} **como histórico**.
- **P1** — `reiniciar_gravador`/troca de disco e a subida por atualização também consultam a medida (nada de freio velho depois de uma subida que já está gravando).

### Fase 13.2 — o texto do freio é HISTÓRICO, nunca estado atual (P0)
- **P0** — `estado_do_gravador()`: `freio` (a flag) só é `True` quando **não há** bloco novo regular desde o freio; havendo, o estado é `no ar` e o `texto` declara: `no ar (gravando bloco novo desde HH:MM) — última falha HH:MM: motivo`.
- **P0** — o card e o `/api/bordo` mostram **quem grava** primeiro; o motivo da falha aparece como **histórico nomeado** (nunca "erro de I/O" como estado de agora).
- **P1** — a hora da última falha entra no `resumo()`/API (`ultima_falha`) para a tela poder declarar o histórico.

### Fase 13.3 — estado POR CÂMERA e nomeado (P0)
- **P0** — `resumo()`/`/api/bordo` publicam o estado **de cada câmera** (Cam1, Radar) com o **nome**; o card de freio só aparece para a câmera **em freio de verdade** (sem bloco novo regular).
- **P0** — prova do caso misto: uma câmera em freio e a outra gravando ⇒ **estado por câmera e nomeado** — **nunca** um freio global escondendo quem grava.
- **P1** — `fronts/dashboard.css`/`bordo/index.html`: a atenção nomeia a câmera em freio (sem perder o "no ar" das demais).

### Fase 13.4 — prova vermelho→verde (P0)
- **P0** — `tests/test-105-o-freio-e-historico-nao-estado.py` (NOVO): **vermelho na 0.93.0** reproduzindo o caso do aceite (estado de freio anterior + bloco novo **regular** da câmera ⇒ card/API dizem "em freio") e **verde na corrigida** ("no ar" + histórico da última falha). Processos/blocos **reais** na bancada.
- **P0** — negativos: (a) **sem** bloco novo regular desde o freio, o freio **continua** sendo estado; (b) uma câmera em freio e a outra gravando ⇒ o estado sai **por câmera e nomeado**; (c) bloco novo **irregular** (tamanho fora da faixa) **não** limpa o freio.
- **P0** — regressão da área: `test-100`..`test-105` pela suite do repo (verde).

### Fase 13.5 — release na PRÓXIMA validada (P0)
- **P0** — bump **0.94.0** (ou a próxima da fila), **commit no `main` primeiro**, build, verificação **dentro do pacote**, **release só validada**.
- **P0** — aceite na bancada por **Muse**: instalar por cima com as **duas** gravando e o card declarando **no ar** (com a última falha como histórico), 2 paths ready, blocos regulares das duas, **foto do painel no pacote instalado**.

## 4. Critério de pronto (numérico)

1. Com as **duas** câmeras gravando e bloco regular saindo: card/API dizem **`no ar`** — **0** ocorrências de "em freio" como estado atual.
2. A **hora e o motivo da última falha** aparecem como **histórico** (não como estado).
3. Câmera em freio **real** (sem bloco novo) aparece **em freio nomeada**; a outra, **gravando** — estado **por câmera**, nunca global.
4. **Vermelho→verde** medido (0.93.0 × corrigida) e **zero** regressão em `test-100..105`.
5. Release **só validada** e aceite refeito na bancada.

## 5. Não entra nesta fase

D15 (401 na instalação migrada, licença `7UBN`, `test-089` reservado) e as dívidas **D-074-1..5** (19 vermelhos pré-existentes; `test-acervo-continuo-no-bordo`; `test-stand-by-do-captura`; colisão robocopy `/MOVE`; `ERRO 32` na reserva por `Rename`).

## 6. O que depende do dono antes do código

- **`aprovado`** nesta fase.
- **Faixa do "bloco regular"** (a proposta): bloco com `mtime > quando` do freio e tamanho **≥ 50% da mediana dos últimos 5 blocos** da câmera (regularidade medida no aceite: radar ~9,0 MB/min, Cam1 ~6,0 MB/min); **1** bloco novo já limpa.
- **Janela do histórico**: manter a **última falha** visível no texto até a **próxima** falha (proposta) — sem apagar o histórico por tempo.
- **Liberação de gate**: `ground/gravacao_continua.py`, `ground/api.py`, `bordo/index.html`, `fronts/dashboard.css`, `tests/test-105-*.py`.
- **Confirmação**: a bancada **segue gravando** (não parar) — a fase entra na próxima release validada.
