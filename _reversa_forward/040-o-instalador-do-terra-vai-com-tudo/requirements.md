# 040 — o instalador do terra vai com tudo (requirements)

**Dono (09/12/2026, verbatim):** *"o instalador já deve ir com tudo que for necessário, da mesma forma que o
app de captura, não podemos depender do que o cliente tem, se ele for instalar, precisa ser fácil, instalar
apenas o nosso sistema, ele já leva empacotado tudo que precisa"*.

**Escala:** 🟢 CONFIRMED (medida no próprio pacote/script) · 🟡 INFERRED · 🔴 GAP.

## O que a medição mostrou (no pacote `lecsor-terra-0.66.0-linux-amd64.tar.gz` e nos scripts, 09/12/2026)

| O que | Bordo (captura) | Terra Linux | Terra Windows |
|---|---|---|---|
| Python | 🟢 embutido (`tools/python`) | 🔴 **NÃO** — exigia o `python3 ≥ 3.10` do cliente (`instalar-terra.sh:36`) | 🟢 embutido (`tools/python` → `servidor/python`) |
| ffmpeg/ffprobe | 🟢 embutidos (`package.json:37-42`) | 🔴 **NÃO** — o código chama (`api.py:2516`, `ingestao.py:15/97`) e caía no `PATH` do cliente (`ferramentas.py:34-41`) | 🔴 **NÃO** — o build copiava só o python e o mediamtx |
| mediamtx | 🟢 embutido | 🟢 embutido (ELF x86-64) | 🟢 embutido |
| psutil | 🟢 | 🔴 **pip na hora** (`instalar-terra.sh:67-72`: exige internet) | 🟢 no Python do pacote |
| Serviço | Tarefas Agendadas | 🔴 **systemd obrigatório** (`systemctl`, `useradd`) | Tarefas Agendadas |
| Arquitetura | x64 | 🔴 **só amd64 publicado** (o script sabe `arm64`, nada gerado) | x64 |
| Código | 0.66.0 | 🔴 o pacote estava **atrás do `main`** (tinha a 037 e não a 038/039) | idem |

## Requisitos

- **RF-01** 🟢 — O pacote do terra leva o **Python** que ele usa, com o `psutil` dentro: instalar numa
  máquina **sem python3 nenhum** funciona.
- **RF-02** 🟢 — O pacote leva o **ffmpeg e o ffprobe** e o ambiente aponta `LECSOR_FFMPEG`/`LECSOR_FFPROBE`
  para eles (a 1ª ordem de resolução do `ground/ferramentas.py`): o lado terra **nunca** usa o ffmpeg do
  cliente. Vale para o **Linux e o Windows**.
- **RF-03** 🟢 — Instalar **não** depende de internet (nada de `pip`/download na hora).
- **RF-04** 🟢 — Instalar **não** depende de `systemd` (NAS/container): o pacote traz o
  `lecsor-terra.sh start|stop|restart|status|logs`.
- **RF-05** 🟢 — O pacote é publicado em **arm64** (NAS ARM) além do amd64.
- **RF-06** 🟢 — O pacote publicado leva as correções do `main` (a 038 e a 039 inclusive).
- **RF-07** 🟢 — O pacote do **bordo** (captura) já cumpre tudo isto — é a referência; **nada muda nele**.
- **RF-08** 🟢 — A prova roda o instalador DE VERDADE (modo ensaio) e cobra (a) o Python e o ffmpeg do
  pacote, (b) o `LECSOR_FFMPEG`/`LECSOR_FFPROBE` no ambiente, (c) o caminho sem systemd, (d) o endereço
  inválido recusado. Sem medição, nada é "OK".

## Fora de escopo

- O desenho do vídeo (mediamtx), o player e as telas.
- O bordo (captura), que já leva tudo.

## Rastreio SPEC ↔ CODE ↔ TESTE

| Requisito | Onde vive | Prova |
|---|---|---|
| RF-01 | `desktop/baixar-python-linux.sh`, `construir-instalador-terra.sh`, `servidor-linux/instalar-terra.sh` | `tests/test-o-instalador-do-terra.py` (D) + a instalação real medida |
| RF-02 | `baixar-ffmpeg-linux.sh`, `iniciar-api.sh`, `instalar-terra.sh`, `servidor-windows/instalar-terra.ps1` | idem (D) + `test-o-instalador-do-terra-windows.py` |
| RF-03 | `baixar-python-linux.sh` (wheel do PyPI no BUILD, não no cliente) | inspeção do `instalar-terra.sh` (nenhum `pip` no caminho do pacote novo) |
| RF-04 | `servidor-linux/lecsor-terra.sh` + `instalar-terra.sh` (deteção de systemd) | `tests/test-o-instalador-do-terra.py` (E) |
| RF-05 | `construir-instalador-terra.sh arm64` | pacote arm64 medido (ELF aarch64) |
| RF-06 | o pacote ser montado do `main` | `grep` no `servidor/app/app.js` do pacote |
| RF-07 | — | `desktop/package.json:37-42` |
| RF-08 | `tests/test-o-instalador-do-terra.py` | a própria prova |
