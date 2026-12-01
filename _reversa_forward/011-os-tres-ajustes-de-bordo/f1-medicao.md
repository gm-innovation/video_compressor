# F1 — medir antes de mexer (os três ajustes de bordo)

Ferramentas: `scratch/probe0206-psi-no-tee.py` (a PSI dentro do `tee`) e o próprio `ffmpeg` do produto
(`tools/ffmpeg/ffmpeg.exe`, `9.0.2-essentials`). Saídas de bancada em `%LOCALAPPDATA%\Temp\follow-psi.txt`.

## Item 1 — a PSI do bloco: o que o `tee` aceita (e o que ele NÃO aceita)

Fonte de bancada: `testsrc2`, 1280x720, 30 s, `-b:v 800k -maxrate 800k -bufsize 2M -g 30 -pix_fmt
yuv420p`, muxer do produto.

| # | forma | banda | vs. hoje |
|---|---|---|---|
| A | `tee` **de hoje** (sem opção) — o vermelho | **907,2 kbps** | — |
| B | `tee` + `segment_format_options=pat_period=1` | **880,1 kbps** | **−27,1 kbps** |
| C | `tee` + `segment_format_options=sdt_period=1` | 905,7 kbps | −1,5 kbps |
| D | `segment` **puro** (sem relé) + `pat_period=1:sdt_period=1` | **879,6 kbps** | −27,6 kbps |
| E | `tee` + as duas opções cruas | **FALHA** | `Unknown option 'sdt_period'` |

(As mesmas duas formas valem no `segment` puro: `probe0204`, 907,6 → 879,0 / 879,6.)

**🟢 CONFIRMED — a restrição do `tee`:** dentro do `[f=segment:...]` o `:` separa opção e o escape (`\:`,
o mesmo que o produto já usa no `:` do caminho do Windows) **não devolve** o `:` para o valor. Testado em
6 formas (escapada, dupla, aspas simples, aspas duplas, vírgula, só um par): só o **par único** passa, e o
erro é sempre o segundo par virando opção do **muxer externo** (`[segment @ ...] Unknown option
'sdt_period'`). O `[f=mpegts:...]` do relé **aceita** as duas opções separadas (é outro muxer) — mas o
bloco é quem carrega o `segment`, e é ele que a tela mede.

**🟢 CONFIRMED — o ganho é quase todo da PAT/PMT:** `pat_period=1` devolve **27,1** dos **27,6 kbps**
(98,2 %); a SDT devolve 1,5. Ou seja: a limitação do `tee` custa **0,5 kbps** — não vale inventar forma
exótica.

## Item 3 — o fim da sombra: o que o disco carrega

Medido no próprio teste (`tests/test-acervo-continuo-no-bordo.py`, ffmpeg real, blocos TS com o relógio
contínuo):

| | blocos no disco | acervo | total dos MESMOS bytes |
|---|---|---|---|
| **sombra** (`apagar=False`, o estado anterior) | 160 552 B + 90 240 B | 250 792 B | **501 584 B (2×)** |
| **flip** (`apagar=True`) | 0 (saíram) | 250 792 B | **250 792 B (1×)** |

**🟢 CONFIRMED:** o acervo guarda **byte a byte** o que o bloco tinha (`pedaco_do_acervo` == o bloco, provado
no teste), então a sombra era **disco em dobro** pelo mesmo conteúdo. O anel do acervo (cota do admin ou
espaço livre − reserva) já é o que segura o disco — não existe crescimento sem limite.

**🔴 RED (o estado anterior):** o bloco fechado **ficava** no disco depois de anexado (o teste exigia isso
explicitamente) — o vermelho do desperdício, medido antes de mexer.

## Item 2 — a janela preta: o que existe hoje

`grep -c "windowsHide"` em `desktop/servidor.js`: **0** (antes) → **2** (depois). Os dois `spawn` do
arquivo são o da subida (linha ~171) e o do **reinício automático** (linha ~191) — este último é o que
mais incomoda num PC de bordo: a janela reaparece sozinha a cada queda.

## F1 — status

| item | situação |
|---|---|
| 1. a PSI dentro do `tee` (e a restrição) | 🟢 medido — e é o que definiu o código |
| 2. a janela (`windowsHide`) | 🟢 medido (0 → 2) |
| 3. o fim da sombra (o disco) | 🟢 medido (2× → 1×) |
