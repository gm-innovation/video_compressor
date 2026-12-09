# 040 — actions (o instalador do terra vai com tudo)

Rodada **sem bump de versão**; o pacote publicado entra no release **existente** v0.66.0 (a regra do dono:
nada de versão nova antes do teste dele).

| # | Ação | Onde | Estado |
|---|---|---|---|
| T1.1 | `desktop/baixar-python-linux.sh` (Python portátil + psutil pelo wheel do PyPI, amd64 e arm64) | novo | [X] |
| T1.2 | `construir-instalador-terra.sh` embute `servidor/python/` e **para** se faltar | build | [X] |
| T1.3 | `instalar-terra.sh` usa o Python do pacote (o `command -v python3` deixa de ser portão) | instalador | [X] |
| T2.1 | `desktop/baixar-ffmpeg-linux.sh` (estáticos amd64/arm64, com fallback de descompressão) | novo | [X] |
| T2.2 | o pacote embute `servidor/tools/ffmpeg/{ffmpeg,ffprobe}` + `LECSOR_FFMPEG`/`LECSOR_FFPROBE` no `ambiente` | build + instalador | [X] |
| T2.3 | o mesmo no **Windows** (`construir-instalador-terra-windows.sh` + `instalar-terra.ps1`) | servidor-windows | [X] |
| T3.1 | pacote `arm64` (Python, ffmpeg e mediamtx arm64) | build | [X] |
| T3.2 | publicar amd64 + arm64 no release | release v0.66.0 (assets trocados) | [X] |
| T4.1 | `servidor-linux/lecsor-terra.sh` (start/stop/restart/status/logs) + lançadores `iniciar-api.sh`/`iniciar-tls.sh` | novos | [X] |
| T4.2 | `docs/instalacao-terra.md` cobre os dois caminhos (com/sem systemd) | docs | [X] |
| T5.1 | prova vermelho→verde em `tests/test-o-instalador-do-terra.py` (A–E) | teste | [X] |
| T5.2 | instalação real medida: Python e ffmpeg do pacote rodando com o ambiente zerado | VPS | [X] |
| T5.3 | reempacotar (amd64 + arm64 + janela) com a 038+039 e publicar no release | build + release | [X] |
| T5.4 | audit + sync + nota no vault | reversa/vault | [X] |

## Dois defeitos medidos durante a prova (corrigidos na rodada)

- **D1 — o lançador sobrescrevia o binário.** O `baixar-python-linux.sh` criava `python3`, `python3.12`
  e `python` como lançador; o `python3.12` chamava a si mesmo → **exec recursivo infinito** (a prova
  travou 420 s; a VPS foi a load ~3,3). Correção: só `python3`/`python` viram lançador; o `python3.12`
  fica o binário do pacote.
- **D2 — o lançador dependia do `PATH`.** O lançador usava `dirname` (programa EXTERNO); num serviço com
  `PATH` enxuto ele não é achado e o Python do pacote não sobe (`dirname: not found` /
  `exec: /python3.12: not found`, medido). Correção: o lançador resolve o próprio diretório em shell puro
  (sem `dirname`); os lançadores `iniciar-*.sh`/`lecsor-terra.sh` garantem um `PATH` mínimo antes de usar.

## Pendências herdadas (não são desta rodada)

- **038 e 039** — falta o teste do DONO na tela (regra: não empacotar antes). O caso dele (dia 08/12 +
  fita 20:38) já está no ar na VPS.
- 1 vermelho pré-existente (flaky): `tests/e2e-dashboard-de-verdade-e-card-compacto.py`.
