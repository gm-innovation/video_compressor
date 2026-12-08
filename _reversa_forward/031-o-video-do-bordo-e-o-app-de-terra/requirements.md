# Requirements: o vídeo do bordo que não chega e o app de terra que não existe

> Identificador: `031-o-video-do-bordo-e-o-app-de-terra`
> Data: `2026-12-08`
> Pasta da extração reversa: `_reversa_sdd/`
> Plano do dono: `.hermes/plans/2026-12-08-o-video-do-bordo-e-o-app-de-terra.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O dono configurou o bordo (teto 15 min, cota 50 GB, gravam `USB Video (1)` + `Radar de Óleo`) e perguntou se
"isso realmente está funcionando". **A configuração está aplicada** (v4/v1 no `config_bordo`) e o bordo está
vivo (app 0.59.0, `estado: ok`) — mas **nenhuma câmera está no ar** (`no ar: 0`) e as **25 ingestões** voltam
todas com `estado: erro` e o processo morto. Duas falhas se somam: (a) **o medidor mente** — `ingestoes_no_ar`
conta `erro` como "no ar" (`saude_do_bordo.py:389`) e a queda não deixa motivo (`ingestao.py:1561`); (b) **não há
destino nem ponta** — o `Lado terra` está vazio, o app de terra **Linux nunca foi compilado** e **nenhum**
pacote de terra está publicado (a release v0.59.0 só tem o `.exe` do bordo). A rodada entrega: o medidor
honesto, o motivo da queda e **o app de terra publicado**, para o bordo entregar em VPS, servidor local ou NAS.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `ground/saude_do_bordo.py:389` | `ingestoes_no_ar`: `SELECT count(*) FROM ingestoes WHERE estado NOT IN ('parado','fim')` — **`erro` conta como no ar** | 🟢 |
| `ground/saude_do_bordo.py:168` | `_individual()`: mesma régua, uma linha por ingestão não-terminal (lista as 25 mortas) | 🟢 |
| `ground/saude_do_bordo.py:184` | `processo: NoSuchProcess` — o ffmpeg do fluxo já morreu; a linha continua listada | 🟢 |
| `ground/saude_do_bordo.py:392` | `erros_24h`: `erro != ''` — **hoje 0**, prova de que a queda não grava motivo | 🟢 |
| `ground/ingestao.py:1546-1564` | `limpar_vivos_mortos()`: `COALESCE(erro,'o envio caiu quando o servico foi reiniciado')` — **`erro=''` escapa** | 🟢 |
| `ground/ingestao.py:600-610` | o 'parado' recado não pode ser sobrescrito por 'erro' (corrida real já vista) | 🟢 |
| `ground/agente_de_ordens.py:128-140` | `base_do_lado_terra()`: o destino vem da **CHAVE** (`licenca.base_do_terra()`), não do cadastro | 🟢 |
| `ground/api.py:3915-3930` | `_base_do_lado_terra()` no bordo: `LECSOR_LADO_TERRA_API` (chave antiga); vazio = encaminhamento desligado | 🟢 |
| `admin/admin.js:3132-3143` | o campo **`Lado terra`** da embarcação ("vazio = o da instalação") e a nota do cartão | 🟢 |
| `db/schema-vinculo-terra.sql:11` | `terra_url` = "o endereço público do terra do cliente (como ele se vê)" | 🟢 |
| `desktop/construir-instalador-terra.sh:22` | o pacote Linux sai em `dist/terra-linux-<arq>/lecsor-terra-<versão>-linux-<arq>.tar.gz` | 🟢 |
| `desktop/construir-instalador-terra-windows.sh:19` | o pacote Windows sai em `dist/terra-windows/lecsor-terra-<versão>-windows.zip` | 🟢 |
| `docs/instalacao-terra.md:1-70` | instala-se em **servidor, VPS ou NAS Linux do cliente**; `/opt/lecsor-terra/app`, `/ambiente`, `/tls`; API na **8085** | 🟢 |
| `tools/publicar-releases.sh:1-11` | publicação **só** por este script (o `.py` direto dá 403) | 🟢 |

## 3. Fatos medidos (08/12/2026 — banco da VPS + API do GitHub)

| Fato | Valor medido |
|---|---|
| `config_bordo` (embarcação `bancada`) | `hd_cameras` v4 = `USB Video (1)` + `Radar de Óleo` · `hd_cota_gb` v4 = 50 · `teto_s` v1 = 900 s · `gravacao_continua` = 1 |
| Última saúde do bordo | `DESKTOP-78DSH57` · app **0.59.0** · `estado: ok` · 08/12 14:46:42Z · `mediamtx` ativo · `ffmpeg` 9.0.2 · `disco do radar` 112,7 GB livres |
| `individual` | **25** linhas, **todas** `estado: "erro"`, processo morto; **2** medem (1.566,6 e 1.579,8 kbps / 30,0 e 29,9 fps) |
| `banco` | `cameras 5` · `ingestoes_no_ar 25` · `erros_24h 0` · `ultima_saida 2026-12-08T11:14:00-03:00` |
| `varredura` | `nenhuma varredura desde que o sistema subiu` |
| `embarcacoes.terra_url` (`bancada`) | **`''`** (vazio) |
| Pacotes de terra | Windows ✅ `dist/terra-windows/lecsor-terra-0.59.0-windows.zip` (64.547.089 B) · Linux ❌ (`dist/terra-linux-*` inexistente) |
| Release `v0.59.0` | **1** asset: `LECSOR-0.59.0-x64.exe` |

## 4. Requisitos

- **RF-01 (P0)** — `ingestoes_no_ar` e `_individual` contam como "no ar" **apenas** `no_ar`/`no ar`/`iniciando`.
  Linha em `erro` aparece **como erro, com motivo**. — 🟢 CONFIRMADO
- **RF-02 (P0)** — A queda do envio **grava motivo** mesmo com `erro` vazio (`NULLIF`) e o `erros_24h` reflete
  isso. — 🟢 CONFIRMADO
- **RF-03 (P0)** — O painel do admin separa **`no ar`** de **`ativas`** e mostra **`envios mortos: N`**. — 🟡 INFERIDO (o dono já pediu o painel sem mentira na 029; o nome do rótulo é decisão)
- **RF-04 (P0)** — O **pacote de terra Linux** é compilado e **ambos** (Linux e Windows) são publicados na
  release, junto do `.exe` do bordo. — 🟢 CONFIRMADO
- **RF-05 (P0)** — O **destino do bordo** é preenchido no `Lado terra` e **viaja na chave**; com a chave nova o
  envio sobe e o painel passa a marcar as câmeras no ar. — 🟢 CONFIRMADO
- **RF-06 (P1)** — O doc do terra diz **de onde baixar** o pacote e quais os **três** lugares válidos (VPS,
  servidor local, NAS; Linux com systemd, ou Windows). — 🟢 CONFIRMADO
- **RF-07 (P1)** — O painel mostra **qual destino está ativo** (instalação × chave). — 🟢 CONFIRMADO
- **RF-08 (P1)** — O "refazer varredura" roda de ponta a ponta e **só acrescenta**. — 🟢 CONFIRMADO

## 5. Lacunas (🔴 — só o dono ou o bordo respondem)

- **L1** — **Por que o ffmpeg do envio morre?** O log está no PC de captura; nesta máquina não há prova. Enquanto
  não for lido, a causa é 🟡 INFERIDO.
- **L2** — O destino do piloto é a **nossa VPS** ou uma **máquina do cliente**? (D1 do plano)
- **L3** — O `teto_s` de 15 min é para **cortar** o envio sozinho no bordo — o comportamento esperado é "para de
  enviar" ou "avisa na tela"? (comportamento atual: corta)

## 6. Fora de escopo

- Rotação de credenciais (adiada por ordem do dono, 07/12/2026).
- Qualquer mudança na 029/030 já publicadas — esta rodada é **aditiva**.
- Bump de versão: proibido até o dono testar (regra de 07/12/2026).
