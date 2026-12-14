# 061 — o veredito da capacidade (roadmap)

**Veredito (medido, nesta rodada):** 🔵 **o teto de hoje é o BANCO e o DISCO — ~12 MB/dia por embarcação.**
Com **40.795 MB** livres: **~10 embarcações ≈ 342 dias · ~50 ≈ 68 dias · ~100 ≈ 34 dias**. Como hoje são
**4 embarcações para 2 clientes** (2 por cliente, medido), isso é ~**5 clientes por ~11 meses** (só o banco,
sem rotação). **O teto de BANDA (câmeras ao vivo simultâneas) eu NÃO sei** — a banda do plano não foi medida.

## A conta aberta (para o dono conferir)
| grandeza | medido | de onde saiu |
|---|---|---|
| banco total | 262,4 MB | `stat` do `pipeline.db` + `-wal` |
| `saude_bordo` | **235,31 MB** | `dbstat` |
| `saude_bordo` linhas | 44.756 em **22,0 dias**, **1** embarcação | `min/max(recebido_em)` |
| ritmo | **2.036 linhas/dia** · **~12 MB/dia** | conta direta |
| disco livre | **40.795 MB** (96 G, 61 %) | `statvfs` |
| CPU | **2 vCPU**, load **1,11**, **33,3 % steal** | `nproc`, `uptime`, `top` |
| RAM | 7.940 MB (3.496 livres), **swap 0** | `free` |
| vídeo | 1 stream: `mediamtx` 10,4 % CPU / 42 MB; `ffmpeg` 31,9 % | `docker stats`, `ps` |
| banda | **898,24 Mbit/s de subida · 887,54 de descida** (ping 4,87 ms) | `speedtest-cli` para um servidor próximo |

## As três contas, separadas (é o que faltava)
- **Embarcações (o que trava primeiro):** o **banco**. Sem arquivamento, cada embarcação adiciona ~12 MB/dia
  e o disco enche. **~10 embarcações aguentam ~11 meses** hoje.
- **Clientes:** o mesmo, dividido por **2 embarcações por cliente** (medido) → **~5 clientes por ~11 meses**.
- **Câmeras:** hoje são **12** cadastradas e o terra só **relé** (não reencoda). O consumo por câmera no terra é
  `mediamtx` (~42 MB, ~10 % CPU por 1 stream) + **banda**: a subida medida (**898,24 Mbit/s**) a ~1,5 Mbps por
  stream (o `-b:v 1500k` da fonte, `ground/repasse.py`) dá **~590 streams simultâneos** (ingestão **e** cada
  espectador contam 1× o bitrate). **A banda não é o que trava** — o banco (~10 embarcações) trava ~60× antes.

## Com a RETENÇÃO de 30 dias (o dono confirmou: "no máximo 30 dias")
- O `saude_bordo` é **texto/JSON** (colunas `TEXT`; `retrato` = **4,74 KB/linha**, 217,3 MB de 235,3 MB = 99,6 % da linha).
- Estado estável = **30 dias × 10,7 MB/dia = ~321 MB por embarcação** → 40.795 MB livres ÷ 321 = **~127 embarcações (~63 clientes)**.
- **`auto_vacuum` = 0 (off):** o arquivo **não encolhe** ao apagar — as linhas liberadas vão para a *freelist* e são
  **reusadas** (7 páginas hoje), então o `pipeline.db` **estabiliza no tamanho da janela** em vez de crescer sem fim.
- Com o banco fora do caminho, os próximos tetos são **CPU** (2 vCPU, **33,3 % de steal**) e **banda** (~590 streams).

## A CONTA DE CPU (medida: `scratch/medir-cpu.py` na VPS)
| custo | medido |
|---|---|
| API por requisição | **10,43 ms de CPU** (600 GET em 27,79 s; 6,26 s de CPU) |
| API parada (1 embarcação) | **6,07 % de um core** (1,82 s em 30 s) |
| `mediamtx` por stream | **~5,1 % de um core** (5 amostras: 4,43 / 4,64 / 4,69 / 5,17 / 6,42 %) · 42 MB |
| host | 2 vCPU · idle 66,8 % · **steal 12,2 %** (varia: 12,2 % e 33,3 % em duas medições) |
| CPU efetiva | 2 × (1 − 0,122) = **1,76 core** |

- **Por embarcação:** 2.036 requisições/dia × 10,43 ms = **21,2 s de CPU/dia = 0,025 % de um core** →
  **100 embarcações = 2,5 % de um core**. A API **não** é o que trava.
- **Por stream:** 1,76 core ÷ 5,45 % = **~32 streams simultâneos** (na KVM 2 de hoje). O **CPU trava o vídeo** — e trava
  **antes da banda** (~590 streams) e **muito antes** do banco (com 30 dias: ~127 embarcações).
- **O custo do ESPECTADOR (medido, `scratch/medir-leitor3.py`):** base **5,45 %** (0 leitores) → **6,90 %** com **3** leitores
  RTSP = **+1,45 % / 3 = ~0,48 % de um core por tela que assiste**. O "stream" da conta é o **fluxo publicado**
  no mediamtx da VPS (entrada/relé, bordo→VPS com 0 leitores); a **tela** de quem assiste é este **+0,48 %**.
- **Não medido:** se o custo por espectador é o mesmo em **WebRTC/HLS** (medi em RTSP) e o comportamento com centenas de telas.

## Quanto isso dá por plano (specs oficiais Hostinger + o custo medido)
- Custo medido: **5,45 % de um core por stream publicado** → **18,3 streams por core** (+ **0,48 % por tela**).
- Specs oficiais (hostinger.com, 11/12/2026; todas com **1 Gbps** e AMD EPYC): CPU/RAM.

| plano | vCPU / RAM | sem steal (0 %) | com o steal medido (12,2 %) | com o steal da 1ª medição (33,3 %) |
|---|---|---|---|---|
| **KVM 2** (o de hoje) | 2 / 8 GB | 37 | **32 (medido)** | 24 |
| **KVM 4** | 4 / 16 GB | 73 | **~64** | 49 |
| **KVM 8** | 8 / 32 GB | 147 | **~129** | 98 |

*(contagem de **streams publicados** com 0 espectadores; cada **tela** que assiste soma ~0,48 % de um core)*

- **A banda não trava nenhum deles:** 1 Gbps medido em 898 Mbit/s ≈ ~590 streams (`-b:v 1500k`).
- **A RAM não trava:** 42 MB por stream (`mediamtx`) contra 8/16/32 GB.
- **O steal é do HOST, não do plano** — medi 12,2 % e 33,3 % na KVM 2; **não sei** o steal de um host KVM 4/8 sem medir lá.

## Fases (o que fazer quando o dono mandar — nada disto sem "aprovado")
### Fase 1 — o arquivamento do `saude_bordo` (P0)
- **P0** rotina de retenção/compactação do `saude_bordo` (é 90 % do banco) — é o que levanta o teto de ~10.
- **P1** medir de novo depois da rotina (o mesmo teste, para ver o teto novo).
### Fase 2 — medir a banda (P0)
- **P0** medir a banda real de saída do link (é o teto das câmeras) — hoje não medida.
- **P1** medir N câmeras ao vivo simultâneas e o custo por espectador.
### Fase 3 — a folga de CPU (P1)
- **P1** medir com o host dedicado (hoje há **33,3 % de steal** e o Hermes divide a máquina).
- **P2** verificar o plano KVM 8 (o dono já o tem no radar).

## Limites declarados
- Números **deste** host agora. Outro host/hora = medir de novo.
- A projeção assume o ritmo atual (1 embarcação, 22 dias) — **não** testei 10 nem 100 no ar; a conta é a
  regra de três sobre o que foi medido, e está aberta acima para o dono conferir.
