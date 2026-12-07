# 027 — audit (medido em 07/12/2026)

## Julgamento por requisito

- **R-A (nenhuma janela de console) — 🟢 CONFIRMED.** `ground/sem_janela.py` troca o `subprocess.Popen` do processo e os **17** módulos de `ground/` que chamam `subprocess` (45 pontos) o carregam. Medido no intérprete: com a troca aplicada, o `Popen` recebe `creationflags` **e** `startupinfo` (o teste de comportamento, num processo novo, imprime `FLAGS 1 1`); e o `esconderijo` é idempotente (`IDEMPOTENTE 1 1`).
- **R-A (o caso que repetia) — 🟢 CONFIRMED.** `ground/saude_do_bordo.py` (que roda `ffmpeg -version` a cada retrato) e `ground/gravacao_continua.py` carregam o `sem_janela`; os dois `spawnSync` e os dois `spawn` do `desktop/servidor.js` ficaram com `windowsHide: true` (medido: `spawn()=2`, `spawnSync()=2`, `windowsHide=4`).
- **R-B (a VPS não muda) — 🟢 CONFIRMED.** `esconder()` começa com `if os.name != "nt": return False`; o teste prova, fora do Windows, `FLAGS 0 0` (o `Popen` fica intocado). Na VPS (Linux) é um `import` que não faz nada.
- **R-C (o app não abre janela ao subir) — 🟢 CONFIRMED.** `tests/test-app-sobe-o-servidor-local.py` (que conta as chamadas escondidas no `servidor.js`) passa — e era ele o segundo vermelho da rede antes deste ajuste.
- **R-D (nada publicado) — 🟢 CONFIRMED.** `VERSION` = `0.58.0`; nenhum commit/bump/release desta rodada até aqui.

## Prova vermelha (antes do conserto)

`scratch/janela-vermelho.log` (rodado com `git stash` do conserto): **`RC_ANTIGO=1`**, com as duas falhas — os **17** módulos sem o `import sem_janela` (`['acervo_continuo.py', 'api.py', … 'trecho.py']`) e o `spawnSync` do `temAnalise` sem `windowsHide`. Verde com o conserto: `tests/test-ffmpeg-sem-janela-no-bordo.py` = **TUDO VERDE**.

## Rede

- **026d: 104 verdes / 2 vermelhas** — a `e2e-gravacao-no-cliente.py` (mediamtx da bancada, **pré-existente**) e a `test-app-sobe-o-servidor-local.py`, que era uma **consequência do próprio conserto** (ela exigia exatamente 2 chamadas escondidas; agora são 4) e foi corrigida junto — verde isolada.
- **026e (rede, 106 provas): 103 verdes / 3 vermelhas** — as três **ambientais**, não do conserto, cada uma medida:
  1. `e2e-gravacao-no-cliente.py` — o mediamtx da bancada não sobe (**pré-existente**, falha igual com e sem o conserto).
  2. `e2e-reproducao-continua-sem-travar.py` — 502 do relay; rodada **isolada: `RC=0`, 7 OK** ✓.
  3. `e2e-o-player-nao-vaza-de-tela.py` — a checagem da agulha encostava no limiar: o salto media **0,0005%** e o teste exige `> 0,0005%` (`"47.9196% -> 47.9201%"`); rodada 3× com o conserto deu **verde nas 3** (0,0024/0,0007/0,0008). Não é regressão: o conserto não toca no `currentTime` do `<video>` (o flag é do processo filho). **Conserto da fragilidade:** o teste passou a pôr o `<video>` no início do trecho antes de medir — o salto virou **0,0040% determinístico** (8× o limiar) e deu verde nas 3 rodadas.
- **026f (rede com o conserto fechado + o teste robustecido, 106 provas): 104 verdes / 2 vermelhas** — a `e2e-gravacao-no-cliente.py` e a `e2e-reproducao-continua-sem-travar.py`, as duas do **relay/mediamtx da bancada** (a segunda roda **verde isolada**: `RC=0`, 7 OK). A checagem da agulha, que era frágil, passou a ficar verde nas 3 rodadas seguintes.
