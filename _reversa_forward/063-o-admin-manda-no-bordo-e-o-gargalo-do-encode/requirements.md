# 063 — O admin manda no bordo (fps, bitrate, tempo, câmeras) e o gargalo do encode

**Feature:** `063-o-admin-manda-no-bordo-e-o-gargalo-do-encode`
**Dono (verbatim, 14/12/2026):** *"precisamos garantir que o que o admin definir será aplicado no bordo,
tanto fps, quanto bitrate, tempo de transmissão, qual câmera precisa gravar, etc... hoje testamos apenas
com o radar de óleo e uma câmera gravando, se colocarmos mais duas câmeras gravando e transmitindo junto
com o radar de óleo, provavelmente vai travar tudo, precisamos resolver esse gargalo"*.
**Dono (verbatim, 14/12/2026, emenda):** *"okay, vamos seguir nessa linha, mas caso haja algum problema,
precisamos poder retornar à versão anterior"*.
**Estado:** requirements (antes da primeira linha de código — regra do Reversa).
**Antecessor:** 062 (a transmissão que cai) · **próximo:** clarify → plan → to-do.

## O que foi MEDIDO (a prova de cada item — nada estimado)

| # | Item | Prova (`arquivo:linha` / medição) |
|---|---|---|
| 1 | O caminho admin→bordo existe e é único | `config_bordo` (terra) → o bordo **olha** (`ground/agente_de_ordens.py:655` `aplicar_config`) → aplica local (**`POST /api/config/aplicar`** → `ground/api.py:1823` `aplicar_config_local`) → conta o resultado (`ground/api.py:1945` `guardar_config_aplicada` → `config_aplicada_bordo`) |
| 2 | O que o admin **já** manda | `CHAVES_DE_CONFIG` (`ground/api.py:1365-1366`): `alvo_kbps`, `teto_s`, `gravacao_continua`, `transmitir`, `rotulo`, `varrer`, `hd_disco`, `hd_cota_gb`, `hd_cameras` |
| 3 | **`fps` e `resolucao` NÃO estão na lista** (o buraco do pedido) | idem: nenhum dos dois aparece em `CHAVES_DE_CONFIG`; o gravador lê `LECSOR_HD_FPS`/`LECSOR_HD_RESOLUCAO` do **ambiente** (`ground/gravacao_continua.py` → `perfil()`, padrão **30** / **1280x720**) e o envio ao vivo lê o `fps` do **pedido** (`ground/api.py:6025`) |
| 4 | O encode é **software** nos dois caminhos | `-c:v libx264` em `ground/gravacao_continua.py:1488` (gravador, `-preset veryfast`) e `ground/ingestao.py:189` (`ajuste_encode`, `PRESET_ENCODE` = `LECSOR_PRESET`, padrão `veryfast`) |
| 5 | O bordo e a CPU | Intel **Celeron N5095** (4 núcleos/4 threads, 7,8 GB RAM, Windows 11 Pro build 26300); **CPU 100%** com 3 envios + gravação e **49–76%** com 1 `ffmpeg` + 2 `python` de pé |
| 6 | O `h264_qsv` **funciona** neste bordo | o `ffmpeg` do pacote é **9.0.2** e tem `h264_qsv`; `-hwaccels` lista `qsv`; a GPU é "Intel(R) UHD Graphics" (driver 31.0.101.2140); o teste `-c:v h264_qsv` deu **`rc=0`** em 1280x720@30 e em 1920x1080→720p |
| 7 | O **ganho de CPU medido** (imagem CRUA) | 10 s capturados **direto da câmera** em `rawvideo yuv420p` 1280x720@30 (396,8 MB, sem perda de geração): libx264 = **6,61 s** de CPU × h264_qsv = **2,22 s** = **−66%** (memória 199 MB → 117 MB) |
| 8 | A qualidade no **mesmo alvo** (`-b:v 1500k`) | libx264 SSIM **0,926091** / PSNR-y **30,26** × qsv SSIM **0,907838** / PSNR-y **29,46**; tamanho: qsv **1,85 MB (1.553 kbps)** × libx264 **1,28 MB (1.070 kbps)** — o qsv é mais barato de processar e **menos eficiente em bits** |
| 9 | A **mesma câmera é codificada duas vezes** | o envio ao vivo lê o relé do gravador (`ground/ingestao.py`, `_args_fonte_viva`) e **re-codifica** (`ajuste_encode`); o `copiar` só existe no caminho de arquivo (`ground/ingestao.py:201,226`) |
| 10 | A **volta é possível** | a release **`v0.67.0`** está publicada com os 4 arquivos (`LECSOR-0.67.0-x64.exe` = **172.030.379 B**) e o instalador está em `desktop/dist/unico/`; o banco do bordo `pipeline.db` **"sobrevive a atualizar o aplicativo"** (`INSTALAR-PC-DE-CAPTURA.md:71`) e **"Desinstalar não limpa essa pasta"** (`:128`) |

## Critérios de aceite

1. **Toda chave que o admin publica é aplicada E provada** — `fps` e `resolucao` entram em `CHAVES_DE_CONFIG`
   com a faixa do produto, e o `config_aplicada_bordo` mostra a versão aplicada por máquina.
2. **O gravador obedece ao admin** em resolução/fps/bitrate (a variável de ambiente deixa de ser a fonte e
   vira só o padrão de fábrica).
3. **O envio ao vivo obedece ao admin** (fps/resolução/bitrate publicados, não o "30" fixo do pedido).
4. **O bordo tem teto de carga medido:** com radar + 2 câmeras gravando **e** transmitindo ele **não trava**;
   ao estourar o teto ele **recusa** o envio novo com o motivo — e a gravação do HD tem prioridade.
5. **O encode por hardware entra com prova** (`h264_qsv`, com fallback `libx264`), com CPU **e** qualidade
   medidas antes/depois.
6. **A volta está testada** (a emenda do dono): instalar o novo → **voltar para o 0.67.0** → o bordo volta a
   gravar e a transmitir.

## Fontes (medidas, não inventadas)

- Medições desta sessão (14/12/2026) no bordo **`DESKTOP-78DSH57`** (via Tailscale) e leitura do código do repo.
- O plano de apoio: `.hermes/plans/2026-12-14-o-admin-manda-no-bordo-e-o-gargalo-do-encode.md`.
- PassMark (14/12/2026): N5095 CPU Mark **4.000** × J5005 **3.126** — o mini PC alternativo é mais LENTO.

## Fora de escopo

- Trocar o hardware do bordo (o Beelink J5005 proposto é mais lento e tem metade do disco).
- A escolha de câmera/qualidade do lado do **cliente** (não é do bordo).
- O `bump`/release como primeiro passo: a rodada fecha com o **teste do dono** (regra de versão do Reversa).

## Esclarecimentos

### Sessão 2026-12-14

- **Q:** Qual é a faixa de `fps` e de `resolucao` que o produto deve aceitar na tela do admin?
  **R:** `fps` **1–30** e `resolucao` **640x480 / 1280x720 / 1920x1080**, padrão de fábrica **30/1280x720**
  (D1; o `bitrate` já vem do `cameras.alvo`).
- **Q:** Ao estourar o teto de carga do bordo, o que vale: recusar ou enfileirar?
  **R:** **recusar com o motivo**, com a gravação do HD na frente (D2 — decisão técnica).
- **Q:** O `h264_qsv` entra como padrão ou atrás de um interruptor do admin?
  **R:** **padrão, com fallback automático** para o `libx264` (D3 — decisão técnica).

## Lacunas

- Nenhuma aberta: as 3 dúvidas foram fechadas em `clarify.md`.
