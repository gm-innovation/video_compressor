# Plano 040 — o instalador do terra vai com tudo (como o app de captura)

**Status: aprovado** (dono, "prossiga" — D1…D5 = sim)
**Pedido (dono, 09/12/2026, verbatim):** *"o instalador já deve ir com tudo que for necessário, da mesma
forma que o app de captura, não podemos depender do que o cliente tem, se ele for instalar, precisa ser
fácil, instalar apenas o nosso sistema, ele já leva empacotado tudo que precisa"*.

## O que medi (fatos verificados agora, no pacote e nos scripts)

| O que | Bordo (captura) | Terra Linux | Terra Windows |
|---|---|---|---|
| Python | embutido (`tools/python`) | **NÃO** — exige o `python3 ≥ 3.10` do cliente (`instalar-terra.sh:36`) | embutido (`tools/python` → `servidor/python`) |
| ffmpeg/ffprobe | embutidos (`package.json:37-42`) | **NÃO** — o pacote não tem nenhum binário ffmpeg; o código chama (`api.py:2516`, `ingestao.py:15/97`) e cai no `PATH` do cliente (`ferramentas.py:34-41`) | embutidos |
| mediamtx | embutido | embutido (ELF x86-64) | embutido |
| psutil | — | **pip na hora** (`instalar-terra.sh:67-72`, precisa de internet) | embutido no Python do pacote |
| Serviço | Tarefas Agendadas (Windows) | **systemd obrigatório** (`systemctl`, `useradd`) | Tarefas Agendadas |
| Arquitetura | x64 | **só amd64 publicado** (o script sabe `arm64`, nada gerado/publicado) | x64 |

E o pacote publicado (`lecsor-terra-0.66.0-linux-amd64.tar.gz`, montado 09/12 09:15) está **atrás do `main`**:
o `servidor/app/app.js` tem a 037 (`nomeDoCatalogo`) e **não** tem a 038 (`blocoAnteriorDe`) nem a 039
(`fecharOTrechoDoDia`).

## As decisões (responder por D1…D5)

- **D1 — empacotar um Python do Linux dentro do `.tar.gz`** (o `python` do pacote, sem depender do do
  cliente), com o `psutil` já dentro → **recomendo SIM** (é o que o Windows já faz).
- **D2 — empacotar o `ffmpeg` + `ffprobe` do Linux** e apontar `LECSOR_FFMPEG`/`LECSOR_FFPROBE` para eles
  (como o bordo faz) → **recomendo SIM**.
- **D3 — gerar e publicar o pacote `arm64`** (a maioria dos NAS é ARM) → **recomendo SIM**.
- **D4 — instalar sem `systemd`** (NAS com init próprio/sem systemd): o pacote ganha um iniciador próprio
  (`bash lecsor-terra.sh start|stop|status`), com as unidades systemd mantidas quando existirem → **recomendo
  SIM**.
- **D5 — reempacotar com a 038+039** (o release atual está atrás do `main`) → **recomendo SIM**.

## Fases

### Fase 1 — o pacote leva o Python e o psutil (P0)
- **T1.1** — `desktop/baixar-servidor.sh` (ou um `desktop/baixar-python-linux.sh` novo) baixa o Python
  standalone do Linux (`python-build-standalone`), com o `psutil` e as demais dependências instaladas.
- **T1.2** — `desktop/construir-instalador-terra.sh` embute esse Python em `servidor/python/` (como o
  Windows já faz com `tools/python`).
- **T1.3** — as unidades systemd e o instalador passam a usar `$DESTINO/app/python/bin/python3` — o do
  pacote — e o `command -v python3` do cliente deixa de ser um portão.

### Fase 2 — o pacote leva o ffmpeg e o ffprobe (P0)
- **T2.1** — um `desktop/baixar-ffmpeg-linux.sh` baixa os binários estáticos (a mesma versão do bordo).
- **T2.2** — o pacote embute `servidor/tools/ffmpeg/{ffmpeg,ffprobe}` e o instalador grava
  `LECSOR_FFMPEG`/`LECSOR_FFPROBE` no `ambiente` — assim `ferramentas.py` acha o binário embutido (a 1ª
  ordem de resolução já é a variável).
- **T2.3** — a prova mede o "juntar o intervalo" (o `ffmpeg -f concat` do `api.py`) com o ambiente do
  pacote, sem ffmpeg no `PATH`.

### Fase 3 — o pacote `arm64` (P1)
- **T3.1** — gerar `lecsor-terra-<v>-linux-arm64.tar.gz` (o script já aceita `arm64`) com o Python, o
  ffmpeg e o mediamtx arm64.
- **T3.2** — publicar os dois no release (amd64 + arm64) via `tools/publicar-releases.sh`.

### Fase 4 — instalar sem systemd (P1)
- **T4.1** — um iniciador próprio no pacote (`lecsor-terra.sh start|stop|status`) que sobe a API e o
  mediamtx em segundo plano; o instalador o usa quando não há `systemctl`, e mantém as unidades systemd
  quando houver.
- **T4.2** — a documentação (`docs/instalacao-terra.md`) cobre os dois caminhos.

### Fase 5 — a prova e o fechamento (P0)
- **T5.1** — a prova VERMELHO→VERDE: instalar o pacote numa máquina **sem python3 e sem ffmpeg** (só o
  pacote) e cobrar: a API responde em `/api/saude`, o `ambiente` aponta para o python e o ffmpeg DO PACOTE,
  e o "juntar o intervalo" roda.
- **T5.2** — `tests/test-o-instalador-do-terra.py` (o ensaio que já existe) atualizado para cobrar que
  **nenhum** binário venha do cliente.
- **T5.3** — reempacotar com a 038+039 e subir um **release** (o dono autoriza o bump aqui — é o empacote
  dele).
- **T5.4** — audit + deploy + nota no vault.

## O que NÃO muda

- O bordo (captura) já leva tudo — nada a fazer nele.
- O pedido/envio de trechos, o player e as telas (038/039 já estão no `main`).
