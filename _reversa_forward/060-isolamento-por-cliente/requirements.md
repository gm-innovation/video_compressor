# 060 — o isolamento por cliente (requirements)

**Pedido (dono, verbatim, 11/12/2026):** *"estou com um receio: os clientes estão todos no mesmo docker? se
der problema nesse docker, caem todos os clientes?"* · *"não consigo isolar cada cliente?"* → *"faça
isso!!!!"* (medir) → *"onde está o reversa?! só retorne quando tiver uma resposta definitiva"*.
**Status:** REVERSA aberto — `requirements` → `clarify`; nada de código antes do **"aprovado"**.

## A pergunta, em uma frase

**Hoje, se a API ou o `mediamtx` da VPS cair, TODOS os clientes caem juntos? E é possível isolar cada
cliente?** Resposta definitiva em `roadmap.md` (o veredito) — abaixo, só o que foi MEDIDO.

## RF — o que "isolar" tem de significar (para o dono confirmar no `clarify`)

- **RF1 — o que isolar:** uma **falha de um cliente** (processo, banco, vídeo ou disco) **não pode derrubar
  os outros**. Hoje o destino é **compartilhado em tudo** (medido abaixo).
- **RF2 — o nível:** isolar por **CLIENTE** (a empresa) ou por **EMBARCAÇÃO** (o navio)? Um cliente pode ter
  várias embarcações (`embarcacoes.cliente_id`, medido: 4 embarcações, 2 clientes) — **[DUVIDA 1]**.
- **RF3 — o dado:** cada cliente só pode ler/escrever o dado DELE (hoje por filtro lógico em código).
- **RF4 — a mídia:** o vídeo/HD de um cliente não pode ficar no mesmo disco plano dos outros.
- **RF5 — o vídeo ao vivo:** o fluxo (mediamtx) de um cliente não pode depender da instância de outro.
- **RF6 — a operação:** o que o admin vê tem de continuar funcionando (frota/monitoramento) sem perder a
  visão do conjunto.

## O que foi MEDIDO (a evidência desta rodada — nada é suposição)

### 1. O banco é UM arquivo, para todos
- **45 tabelas** (medido); **18 com coluna de dono** direta (`embarcacao_id`/`cliente_id`/`embarcacao`/`empresa`) e ~25
  presas a um dono **por FK** (`ingestoes`→`camera_id`, `analytics_*`→`camera_id`, `sessoes`/`configs_do_cliente`
  →`usuario_id`, `trechos`/`medicoes_qualidade`→`fluxo_id`, `licenca_usos`→`licenca_id`).
- **2 furos medidos (sem dono nenhum):** `anuncios_recebidos` (**9.814 linhas**, só `fluxo_id`/`ip`) e
  `inventario_cameras` (1 linha) — não têm coluna de dono; as colunas de `anuncios_recebidos` são
  `id, em, rota, fluxo_id, aceito, motivo, ip` (nenhuma é o dono) e as de `inventario_cameras` trazem
  `local_instalacao`, mas **sem FK** para cliente/embarcação.
- O caminho do banco é resolvido por **`_banco()`** (`ground/saude_do_bordo.py:37`) → **um** caminho;
  **10 módulos** abrem o mesmo arquivo (`sqlite3.connect`): `api.py`, `agente_de_ordens.py` (2),
  `atualizacao.py`, `etapas.py`, `ingestao.py`, `saude_do_bordo.py` (3), `supabase_escrita.py`, `vinculo.py`
  (+ 2 scripts). O banco está em **WAL** (`pipeline.db` + `-wal` + `-shm`).

### 2. A autorização é LÓGICA (em código), não física
- `usuario_da_sessao(token)` (`ground/api.py:279`) → **`pode_ver_embarcacao(usuario, embarcacao_id)`**
  (`ground/api.py:471`): papel `unico` vê tudo; quem tem vínculo em `usuario_embarcacoes` vê **exatamente**
  as embarcações concedidas.
- `pode_ver_embarcacao` é chamada **8 vezes**; `embarcacao_id` aparece **303 vezes** em `ground/api.py` — o
  recorte é feito **rota a rota**, no mesmo processo.

### 3. O runtime é UM só, ponta a ponta
- **Um processo:** `pipeline-api.service` (systemd, `python3 ground/api.py 8085`) — não é docker.
- **Um container de vídeo:** `mediamtx` com `paths: all_others` (aceita **qualquer** nome de fluxo) e as
  portas `8554`/`8889`/`8890`/`9997` ligadas a um só `docker-proxy` (medido por `ss -lntup`).
- **Um destino de repasse:** `ground/repasse.py` monta `srt://<DESTINO>` a partir de **um** valor
  (`LECSOR_DESTINO_SRT`/`LECSOR_LADO_TERRA_API`) — todas as câmeras de todos os bordos publicam no mesmo destino.
- **Caches globais:** `_CACHE_METRICAS`, `_CACHE_DESEMPENHO_BORDO`, `_CACHE_HOST`, `_CACHE_MEDIAMTX` — um só
  por processo, servindo todas as embarcações.
- **Mídia num diretório plano:** `ground/gravacoes` (**11 G**), `ground/envios` (499 M), `ground/trechos` (25 M).

### 4. A VPS hoje
- 16 containers no docker; o LECSOR ocupa **1 container** (`mediamtx`) + **2 serviços systemd**
  (`pipeline-api`, `pipeline-fonte-vps`); um só `pipeline.db` (245 M) e um disco só (96 G, 61%).

## Saídas (o que este Reversa NÃO faz)
- **Não** implementa nada — para quando o dono disser **"aprovado"**.
- **Não** estima esforço "no escuro": o veredito em `roadmap.md` é **medido**, ponto a ponto.
