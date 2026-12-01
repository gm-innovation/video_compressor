# F1 — medir antes de mexer (P0)

Sonda: `probe0200-continuo.py` (scratch) · fonte real `bloco-422.mp4` (1280x720, o mesmo das sondas de bitrate).
Encode do produto (`-b:v 800k -maxrate 800k -bufsize 1M -g 30 -pix_fmt yuv420p`), 20 s por parte, `.ts`.
Saída: `%LOCALAPPDATA%\Temp\f1-probe0200.txt` · arquivos em `%LOCALAPPDATA%\Temp\f1-continuo-d2e3wx9n\`.

## Item 1 + 4 — a troca de resolução no mesmo arquivo (D-01)

Duas partes: **1280x720** e depois **640x360** (o admin baixou a definição com o gravador de pé).

| | **R — `cat` cru** (cada bloco começa em zero) | **G — relógio contínuo** (bloco novo com `-output_ts_offset`) |
|---|---|---|
| duração do arquivo | **20,000 s** (metade do vídeo) | **40,000 s** |
| pts | 1,400 → 21,367, **volta no tempo** | 1,400 → 41,367, **monotônico** |
| resoluções no arquivo | 1280x720 → 640x360 | 1280x720 → 640x360 |
| decodifica | inteiro (o ffmpeg é tolerante) | inteiro, **sem erro** |

## O que isso prova

1. **🟢 CONFIRMED — o mesmo arquivo atravessa a troca de resolução.** No caminho **G** o TS mantém as duas
   resoluções no mesmo arquivo (o decodificador vê `1280x720 → 640x360`), com o relógio monotônico e o arquivo
   inteiro decodificando sem erro. A D-01 ("manter o mesmo arquivo") é alcançável.
2. **🔴 RED — a prova vermelha do `cat` cru.** Sem o relógio contínuo o arquivo **mente**: o `ffprobe` reporta
   **20 s** (a segunda metade fica fora da linha do tempo, é justamente o "onde estão as gravações anteriores?" que o
   dono reclamou) e os pts **voltam no tempo** (21,367 → 0 no bloco 2). É o defeito que a feature conserta, medido
   antes do código.
3. **O culpado é o `-reset_timestamps 1`** (`ground/gravacao_continua.py:1019`), exatamente o que o plano apontava: o
   anexo em si é O(1) e válido; é o relógio reiniciando a cada bloco que estoura o arquivo.

**Não medido ainda nesta sonda:** o *player* do cliente (o `<video>` do navegador, via `MediaSource`/faixa da fita) —
aqui quem reconfigurou foi o decodificador do ffmpeg. O teste no navegador entra junto com a F2, sobre o arquivo G
que a sondagem produziu.

## Consequência para o desenho (F2/F3)

- O anexo tem de **manter o relógio contínuo** (o equivalente ao `-output_ts_offset` medido, ou reescrever os
  timestamps do bloco na hora de anexar) — sem isso a D-01 vira a R, não a G.
- O container é o **TS append-only** (D-01), então o que a F2 anexa é bytes de TS; a resolução pode mudar dentro do
  mesmo arquivo **desde que o relógio não volte** (D-02 respeitada: nada reescrito para trás).
- PSI continua valendo: `-pat_period 1 -sdt_period 1` devolve ~29 dos ~76 kbps de custo do TS sobre o MP4.

## Item 2 — o custo de IO: anexar contra reescrever (P0)

Sonda `probe0201-io-indice.py`: 1 h de gravação em 60 blocos (o bloco real, a mesma base nos dois modos).

| modo | tempo total | bytes escritos | por bloco |
|---|---|---|---|
| **ANEXO** (escreve só o bloco novo) | **0,20 s** | 330 MB | **3,3 ms** |
| **REESCRITA** (copia o arquivo inteiro) | **8,19 s** | 10 065 MB | **136,5 ms** |

**🟢 CONFIRMED:** anexar custa **30,5× menos bytes** e **41× menos tempo** que reescrever — a premissa do plano
(o anexo é O(1)) está medida. Reescrever 1 h de acervo são ~10 GB de IO por hora de gravação; anexar são 330 MB.

## Item 3 — o índice e a busca por minuto (P1)

Sonda `probe0202-indice-warm.py` (cache quente; a 1ª leitura do sidecar, fria, dá 133 µs — é abertura, não índice):

| caminho | custo por consulta |
|---|---|
| buscar o minuto 42 na memória (índice novo) | **0,1–0,2 µs** |
| seek por offset + ler 188 B | **0,2 µs** |
| achar o bloco pelo nome hoje (`hoje-042.ts`) | **77–79 µs** |
| reler o sidecar inteiro (60 linhas) | 72–75 µs *(é leitura de partida, uma vez)* |

**🟢 CONFIRMED:** o índice por offset é **~380× mais barato** na consulta que o nome-do-bloco de hoje, e o seek não
custa nada. Reconstruir o índice do zero (se o sidecar sumir) custa **~0,8 s por hora** de acervo — barato o
bastante para não precisar de plano B.

## F1 — status

| item | situação |
|---|---|
| 1. a troca de resolução no mesmo arquivo | 🟢 medido (o caminho G) |
| 4. a prova vermelha do `cat` cru | 🔴 registrada (20 s de duração, o tempo volta) |
| 2. o custo de IO do anexo | 🟢 medido (30,5× menos bytes) |
| 3. o índice e a busca por minuto | 🟢 medido (~380× mais barato) |

Falta só o teste no **navegador** (o player do cliente reconfigurando na emenda), que entra na F2 sobre o arquivo G.
