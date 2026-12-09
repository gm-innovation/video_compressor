# 040 — roadmap (o instalador do terra vai com tudo)

## Fase 1 — o Python e o psutil dentro do pacote (P0)
- **T1.1** `desktop/baixar-python-linux.sh`: Python portátil do Linux (`python-build-standalone`,
  `install_only`) para amd64 **e** arm64, com o **psutil** (o wheel abi3 do PyPI para a arq do alvo —
  baixado no BUILD, sem `pip` no cliente e sem `pip` na máquina de build).
- **T1.2** `desktop/construir-instalador-terra.sh` embute em `servidor/python/` (e **para** se faltar).
- **T1.3** `servidor-linux/instalar-terra.sh`: o Python do pacote é o que roda; o `command -v python3` do
  cliente deixa de ser portão.

## Fase 2 — o ffmpeg e o ffprobe dentro do pacote (P0)
- **T2.1** `desktop/baixar-ffmpeg-linux.sh`: os binários **estáticos** (amd64/arm64), com fallback de
  descompressão (o `tar` do MSYS precisa do `xz` no PATH).
- **T2.2** o pacote embute `servidor/tools/ffmpeg/{ffmpeg,ffprobe}` e o instalador grava
  `LECSOR_FFMPEG`/`LECSOR_FFPROBE` no `ambiente` (a 1ª ordem do `ground/ferramentas.py`).
- **T2.3** o mesmo no **Windows**: `construir-instalador-terra-windows.sh` embute o `tools/ffmpeg` e o
  `instalar-terra.ps1` grava as variáveis no `ambiente.json`.

## Fase 3 — o pacote arm64 (P1)
- **T3.1** `construir-instalador-terra.sh arm64` (Python, ffmpeg e mediamtx arm64).
- **T3.2** publicar amd64 + arm64 no release.

## Fase 4 — instalar sem systemd (P1)
- **T4.1** `servidor-linux/lecsor-terra.sh` (start|stop|restart|status|logs) + os lançadores
  `iniciar-api.sh`/`iniciar-tls.sh` (fora do app, junto do `ambiente`); o instalador usa systemd quando há,
  e avisa quando não há.
- **T4.2** `docs/instalacao-terra.md` cobre os dois caminhos.

## Fase 5 — a prova e o fechamento (P0)
- **T5.1** a prova: instalar (ensaio) e cobrar o Python/ffmpeg **do pacote**, o `LECSOR_FFMPEG`/`FFPROBE`
  no ambiente e o caminho sem systemd; red→green em `tests/test-o-instalador-do-terra.py`.
- **T5.2** a instalação **real** medida: o Python do pacote roda a API com o `PATH` vazio (sem python3 nem
  ffmpeg do cliente) e o ffmpeg do pacote responde `-version`.
- **T5.3** reempacotar (amd64 + arm64) com a 038+039 e publicar o release (o dono autoriza o bump aqui).
- **T5.4** audit + sync + nota no vault.
