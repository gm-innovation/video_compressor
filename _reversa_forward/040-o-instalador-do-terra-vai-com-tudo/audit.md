# 040 — audit (o instalador do terra vai com tudo)

**Pergunta do dono (09/12/2026):** *"está tudo pronto para instalarmos o app terra em qualquer vps,
servidor ou NAS?"* — e a ordem: *"o instalador já deve ir com tudo que for necessário, da mesma forma que
o app de captura, não podemos depender do que o cliente tem… ele já leva empacotado tudo que precisa"*.

## O que a medição mostrou ANTES (a resposta à pergunta)

| Lado | Python | ffmpeg/ffprobe | mediamtx | arquiteturas | systemd |
|---|---|---|---|---|---|
| **Bordo** (Windows) | embutido | embutido | embutido | x64 | — |
| **Terra Linux** (o publicado) | ❌ exigia `python3 ≥ 3.10` **do cliente** | ❌ usava o do `PATH` | embutido | **só amd64** | **exigia** |
| **Terra Windows** | embutido | ❌ | embutido | x64 | — |

Ou seja: **não** estava pronto — dependia do que o cliente tem. É o que a 040 corrige.

## A prova (medida na VPS, `scratch/prova-040b.sh`, 7 passos)

Pacote `lecsor-terra-0.66.0-linux-amd64.tar.gz` (**187.920.002 B**), extraído em `/tmp`, instalado em modo
ensaio; tudo rodado com o **ambiente do cliente ZERADO**:

1. o instalador roda (`--ensaio`) e usa o Python **do pacote** (3.12.16); 🟢
2. o `ambiente` grava `LECSOR_FFMPEG`/`LECSOR_FFPROBE` apontando para o ffmpeg **do pacote**; 🟢
3. `env -i <pacote>/python/bin/python3 -c "import psutil"` → **`python 3.12.16 | psutil 7.2.2`** (sem
   ambiente nenhum); 🟢 **CONFIRMED**
4. `env -i <pacote>/tools/ffmpeg/ffmpeg -version` → **`ffmpeg 7.0.2-static`** (idem ffprobe); 🟢 **CONFIRMED**
5. o código do `main` veio dentro do pacote (`nomeDoCatalogo`=2, `blocoAnteriorDe`=2,
   `fecharOTrechoDoDia`=5); 🟢
6. **a API sobe com o Python do pacote num `PATH` VAZIO** — `GET /api/saude` →
   `{"ok": true, "python": "3.12.16", ...}`; 🟢 **CONFIRMED** (é a prova de que o cliente não instala nada);
7. sem systemd: `iniciar-api.sh` (37), `iniciar-tls.sh` (25) e `lecsor-terra.sh` (104 linhas) vieram no
   pacote e o `lecsor-terra.sh status` responde. 🟢

**arm64** (não roda nesta VPS amd64 — conferido pela ELF): `python3.12` = **AARCH64**,
`ffmpeg`/`ffprobe` = **AARCH64** (51 MB), `mediamtx` = **AARCH64**; no amd64 os três são **x86-64**. 🟢

**Pacote do Windows** reempacotado com o ffmpeg embutido: 61,5 MB → **137 MB** (`ffmpeg.exe`+`ffprobe.exe`). 🟢

## Escala

- 🟢 **CONFIRMED** — 7/7 passos da prova com o ambiente zerado; a API responde pelo Python do pacote;
  as três arquiteturas conferidas; o `tests/test-o-instalador-do-terra.py` **verde** (A–E).
- 🟡 **INFERRED** — que o pacote **arm64** instale numa máquina arm64 de verdade (não há uma à mão): a
  arquitetura dos binários está conferida, o caminho de instalação é o mesmo do amd64.
- 🔴 **GAP** — o ffmpeg do pacote é **7.0.2-static** (johnvansickle); o do bordo (o build do Windows) é
  outro. Não é defeito (o pacote é autossuficiente), mas as versões não são idênticas — anotado.

## Dois defeitos medidos e corrigidos DENTRO da prova

- **D1 — exec recursivo infinito.** O lançador `python3.12` sobrescrevia o binário e chamava a si mesmo
  (a prova travou 420 s; a VPS a load ~3,3). 🟢 corrigido — o `python3.12` voltou a ser o binário.
- **D2 — o lançador dependia do `PATH`.** Usava `dirname` (programa externo): com `PATH` enxuto,
  `dirname: not found` / `exec: /python3.12: not found`. 🟢 corrigido — diretório resolvido em shell puro.

## O que NÃO muda

O **app de captura (bordo)** não muda uma linha. O lado terra **não ganha** nada que o bordo precise.

## Publicação

**Sem versão nova** (a regra do dono: não empacotar antes do teste dele). O release **v0.66.0 já existente**
teve os assets do lado terra **trocados**: sai o tar.gz antigo (52 MB, sem Python/ffmpeg) e o .zip do
Windows (61,5 MB, sem ffmpeg); entram o amd64 novo (188 MB), o **arm64 novo** (162 MB) e o .zip novo
(144 MB). O `.exe` do bordo fica intocado (não mudou).

## Lacunas declaradas

- 🟡 o terra arm64 não foi instalado numa máquina arm64 real (só a arquitetura foi conferida).
- 🔴 pendências herdadas: **038/039** aguardam o teste do dono (deployadas na VPS, sem release);
  1 vermelho pré-existente e flaky (`tests/e2e-dashboard-de-verdade-e-card-compacto.py`).
