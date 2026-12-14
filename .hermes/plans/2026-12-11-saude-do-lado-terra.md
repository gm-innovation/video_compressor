# A saúde do lado terra no admin (plano)

**Pedido (dono, verbatim, 11/12/2026):** *"da mesma forma que o app de captura, preciso das informações de
saúde do lado terra"* · *"vamos fazer isso então, trazer pra mim no admin essas informações"*.
**Status:** PLANO — nada de código antes do **"aprovado"**.
**Data:** 11/12/2026 · **Feature:** 060 (a abrir no Reversa quando aprovado).

## O que já foi MEDIDO (a base do plano)

| fato | onde foi medido |
|---|---|
| O `/api/saude` do terra devolve só `ok`, `banco`, `python`, `anuncio`, `supabase` — **nenhum** CPU/memória/disco/rede da máquina | `curl localhost:8085/api/saude` na VPS (chaves conferidas) |
| **`psutil` já roda na VPS** e mede a própria máquina: `psutil 5.9.8`, `cpu_pct 22.0`, `mem 53.9%`, `disco 60.3%`, `net_io_counters` presente | `python3 -c "import psutil…"` em `/opt/pipeline/app` na VPS |
| `psutil` já é importado em `ground/api.py`; a coleta por psutil está montada só para o **bordo** (`saude_do_bordo.py`, `gravacao_continua.py`, `processos.py`, `consumo_de_rede.py`) | `grep -rln psutil ground/` |
| O admin já tem a tela **"Saúde do sistema"** (`saude: ['Saúde do sistema', 'Estado da API, do lado terra e das contagens do banco.']`) e a **"Saúde do bordo"** | `admin/admin.js:339-340` (mapa de telas) |
| O lado terra roda como **systemd** (`pipeline-api`, `python3 ground/api.py 8085`) — o deploy é servido direto, **sem instalador** | `systemctl show pipeline-api` na VPS |

## Fases (cada fase com a prioridade dentro)

### Fase 1 — a medida no terra (P0)
`ground/saude_do_terra.py` (**novo**), irmão do `saude_do_bordo.py`: lê `psutil` **da própria máquina** e devolve
`cpu_pct`, `memoria_pct` (+ disponível/total), `discos[]` (nome, `usado_pct`, `livre_gb`), `rede` (bytes e taxa
entre duas leituras, como `_rede()` já faz no bordo), `uptime_s`, `carga` (load average) e `python`.
**Sem medida não é zero:** o que não der para medir sai como `não_medido` **com o motivo** — o mesmo desenho do bordo.
- **Prova:** `tests/test-saude-do-terra.py` (**novo**) — verde; **vermelho no HEAD** (o módulo não existe).

### Fase 2 — publicar a medida (P0)
`ground/api.py`: rota **`GET /api/saude-do-terra`** (irmã da `/api/saude-do-bordo`, com o MESMO formato de
retrato: `global`/`discos`/`rede`/`nao_medido`) + a chave `terra` no `/api/saude` (o `ok` continua sendo o
portão). Só o **admin** lê (papel exigido como nas outras rotas de admin).
- **Prova:** seção nova no `tests/test-saude-do-terra.py` (a rota devolve o retrato; sem sessão → 401).

### Fase 3 — a tela no admin (P0)
`admin/admin.js` (tela **"Saúde do sistema"**, `telaSaude`): um bloco **"Servidor (lado terra)"** com os **quatro
números grandes** (CPU, memória, disco, rede) no MESMO desenho do bordo (`dash-kpi`/`dash-fila` de
`fronts/dashboard.css`), o **semáforo** com o limiar e o **uptime** — e o "não medido" com o motivo quando faltar.
O bloco NÃO remonta a tela toda (regra D5 do dono): só troca o corpo do bloco.
- **Prova:** prova visual no Chrome real (`channel="chrome"`) — o bloco desenha com o retrato de exemplo e com o
  retrato vazio (`não medido`), 0 erro de console.

### Fase 4 — o "o que está acontecendo" do servidor (P1)
No mesmo bloco: o **mediamtx** (paths no ar / prontos), as **ingestões no ar** (`ingestoes`), o **tamanho do
banco** (`pipeline.db`) e o **disco `/opt/pipeline`** — o que hoje só se vê por SSH. Cada linha com a fonte e
"não medido" + motivo quando faltar.
- **Prova:** seção no teste da Fase 1 (as contagens vêm do banco/`docker`, nunca de memória).

### Fase 5 — prova e fecho (P0)
`tests/test-saude-do-terra.py` verde e o **HEAD vermelho** (prova vermelha por `git stash`); a prova visual das
Fases 3/4; **deploy na VPS** (o lado terra é systemd → bastam `ground/api.py` + `ground/saude_do_terra.py` +
`admin/admin.js` + `fronts/`, com `py_compile`, backup `.antes-060`, `pipeline-api` active e smoke das rotas).
**Sem bump/release** — a regra do dono vale: versão só depois do teste dele (e nada disto muda o bordo).

## Pendências / limites declarados
- A rota nova no terra é servida **direto** (systemd), então o dono vê a tela sem reinstalar nada do bordo.
- Limiares do semáforo: os mesmos do produto (75/90 CPU, 80/92 memória, 88/95 disco) — **o dono confirma** ou manda outros.
- O consumo **mensal** de internet do terra (`consumo_de_rede.py`) NÃO entra agora: o pedido foi a saúde do
  servidor. Se ele quiser o "mês" do lado terra também, entra como Fase 6.
