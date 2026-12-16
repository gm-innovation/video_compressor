# Capsula de reproducao — BUG-20261216-PCAP

- **Repositorio:** `lecsor-pipeline-video` (branch `main`)
- **Commit base:** `1d50405`
- **Ambiente essencial:** PC de captura (bordo) `HAVOX@100.123.98.62` (Windows), app `LECSOR` 0.71.0
  instalado em `C:\Users\HAVOX\AppData\Local\Programs\LECSOR\resources\servidor\`. Acesso por SSH saltando
  pela VPS (`root@187.127.60.250`, chave `/root/.ssh/lecsor_bordo`).
- **Reproduzido em bancada:** **nao** (`reproduced_in_lab: false`) — a "dormida" e' de longo ocio, em campo.
  A prova abaixo mede o **caminho causal** (quem poderia reabrir a camera), que e' o que decide o defeito.
- **Taxa:** nao medida em bancada (defeito intermitente de campo).

## Comandos e saida (a prova)

### 1) Quem roda no PC de captura

```
ssh root@187.127.60.250
  ssh -i /root/.ssh/lecsor_bordo HAVOX@100.123.98.62 \
    "powershell -NoProfile -Command \"Get-CimInstance Win32_Process | Where-Object { \$_.Name -match 'python|ffmpeg' } | ForEach-Object { \$_.ProcessId + ' | ' + \$_.Name + ' | ' + \$_.CommandLine }\""
```

Saida (16/12/2026), os `python.exe`:

```
10756 | python.exe | …\servidor\python\python.exe …\servidor\ground\api.py 8765
 9116 | python.exe | …\servidor\python\python.exe -u …\servidor\ground\agente_de_ordens.py
11960 | python.exe | …\servidor\python\python.exe …\servidor\ground\gravacao_continua.py
11212 | python.exe | …\servidor\python\python.exe …\servidor\ground\gravacao_continua.py
 6068 | python.exe | python ground/repasse.py cam-device-pnp-usb-vid-345f-pid-2131-mi-00-6-f69
 6264 | python.exe | python ground/repasse.py cam-device-pnp-usb-vid-534d-pid-2109-mi-00-6-253
14364 | python.exe | python ground/repasse.py cam-device-pnp-usb-vid-534d-pid-2109-mi-00-6-37f
```

**Nao existe `enviar_para_vps.py`** — o unico leitor do quadro preto.

### 2) O comando do vivo do bordo TEM o blackdetect

```
7652 | ffmpeg.exe | …\ffmpeg\ffmpeg.exe … -i rtsp://127.0.0.1:8554/gravador-cam-…-f69 \
   -c:v h264_qsv … -vf blackdetect=d=2:pic_th=0.98,metadata=print:file=ground/envios/log/cam-…-1797421560.quadro-preto \
   -an -f mpegts -progress pipe:1 -nostats srt://127.0.0.1:8890?…streamid=publish:cam-…-f69
```

O preto **e' detectado e escrito** no lateral — e **ninguem le'**.

### 3) O mediamtx do bordo nao percebe o preto

`evidence/mediamtx-do-bordo-20261216.txt`: as 3 paths `cam-device-…` com `ready:true`/`online:true` e
`bytesReceived` 27.853.161 / 21.671.493 / 17.027.746 (subindo). O preto **nao derruba** a publicacao.

## Conclusao da reproducao

O caminho causal esta' fechado por medicao: no PC de captura, o preto e' detectado mas **nao ha' quem o
leia**; a unica rotina de reabertura (`_no_ar_medido`/`ausente_confirmado` do agente de ordens) depende de a
path **sumir**, e o preto mantem a path `ready`. Logo, a camera que dorme nunca e' reaberta no bordo.
