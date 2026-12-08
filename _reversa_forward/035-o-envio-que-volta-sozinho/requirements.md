# 035 — O envio que caiu com o reinício volta sozinho — **e a câmera gravada não transmite**

Reversa forward · rodada 035 · aberta em 08/12/2026 · requirements **revisado em 08/12/2026** depois da medição do
bordo (o defeito real não é o reinício: é o **conflito de dispositivo** que o dono apontou).

**Entrada (dono, verbatim):** *"a cam 1 não transmite mais no player de transmissão ao vivo, e na tela de gravações
o funcionamento da agulha na fita está instável, às vezes funciona, às vezes não"* (2 prints) · *"o usb video 1
parou de transmitir quando começou a gravar no hd, talvez esteja em conflito"* · *"o problema persiste"* (print de
08/12 17:12) · *"você não está utilizando o reversa para corrigir o problema"*.

## 1. Contexto e objetivo

O bordo do PC de captura reinicia (instalação/update do app) e os envios ao vivo morrem. A 035 começou corrigindo **a
retomada** (o que caiu volta sozinho). A medição do bordo em 08/12 17:26 mostrou que a retomada **está de pé e
funcionando** (0.63.0, 2 dos 4 fluxos de volta) e que a `USB Video (1)` continua fora **por outro motivo**, agora
medido: **a câmera está ocupada pelo gravador do HD**.

## 2. Medições (produção — 08/12/2026)

| Fonte | Medida |
|---|---|
| `saude_bordo` (id 40734, 17:26) | `maquina` DESKTOP-78DSH57 · `versao_app` **0.63.0** · `agente.laco_vivo` true, 371 rodadas |
| `saude_bordo.banco` | `cameras` 5 · `ingestoes_no_ar` 2 · **`envios_mortos` 29** · `erros_24h` 12 |
| `saude_bordo.envios_mortos[0]` | ingestão **457** · `rotulo` **USB Video (1)** · `camera_id` `…vid-534d-pid-2109-mi-00-6-**37f**` · **`motivo`: "a camera nao abriu: pode estar em uso por outro envio ou desconectada — mande parar o outro envio e ligue de novo"** · `quando` 17:12:16 |
| `saude_bordo.individual` | no ar só **Radar (454)** e **USB Video (2) (458)** — a USB Video (1) **não tem fluxo vivo** |
| `config_aplicada_bordo` | `hd_cameras` = `…-37f` (**USB Video (1)**) + `…-f69` (**Radar**) · `gravacao_continua` 1 · `transmitir` 1 |
| `saude_bordo.mediamtx` | `ativo` true · **`caminhos` 2** |
| `ingestoes` (lado terra) | 192 **USB Video (1)** `erro` (nunca mediu) · 193 USB Video (2) `no_ar` · 196 Radar `no_ar` · 197 AFN-USB `parado` desde 26/11 |

**Conclusão medida:** a `USB Video (1)` é **gravada** (`hd_cameras`, `gravando_medido` 1) e o envio ao vivo dela
**morre ao abrir a câmera** com o motivo "pode estar em uso". Não é o reinício (a retomada da 035 rodou): é o
**conflito de dispositivo**.

## 3. Defeitos (D) e requisitos (RF)

| # | Defeito medido | Requisito | Prova | Escala |
|---|---|---|---|---|
| D1 | O bordo reinicia e o `limpar_vivos_mortos()` (`ground/ingestao.py`) encontra o ffmpeg morto: marcava parado e **não religava** | RF-01: o fluxo que estava `no_ar`/`iniciando` é **retomado** na subida pela receita da própria linha | `tests/test-o-envio-que-volta-sozinho.py` (16 provas) | 🟢 CONFIRMED — **publicada na 0.63.0** |
| D2 | O que o usuário **parou na mão** não pode voltar sozinho | RF-02: a passada só olha `no_ar`/`iniciando`; `parar()` grava `parado` | idem (provas C/E) | 🟢 CONFIRMED — 0.63.0 |
| D3 | Linha sem receita de retomada não derruba as outras | RF-03: `fonte` fora dos formatos do `ao_vivo` só avisa no log | idem (prova E) | 🟢 CONFIRMED — 0.63.0 |
| **D4** | **A câmera que o gravador segura não pode ser transmitida ao vivo.** O relé (`ground/gravacao_continua.py`: `fluxo_do_relay`/`url_do_relay`/`dono_da_camera`, `:129`–`:183`) é **SINGULAR**: compara o que se pede com **a câmera do processo** (`camera_id()`), não com a lista de câmeras gravadas. Com **duas** câmeras no `hd_cameras` (feature 032), a segunda (`…-37f`, USB Video (1)) **não é reconhecida como do gravador** → `_rele_do_gravador()` devolve `""` (`ground/ingestao.py:1221` e `:1351`) → o vivo **abre o `dshow` direto** → **dispositivo ocupado** → o envio morre com o motivo medido em `envios_mortos[0]` | **RF-04:** o relé é **por câmera** — cada câmera gravada publica o próprio caminho (`gravador-<fluxo>`) e `dono_da_camera(alvo)` reconhece **qualquer** câmera de `cameras_de_gravacao()`; o vivo lê o relé **daquela** câmera em vez de abrir o dispositivo | prova nova A/B (o vivo da 2ª câmera lê o relé) | 🔴 **GAP** |
| D5 | **A agulha da fita** ("às vezes funciona, às vezes não") | RF-05 (**P0, não medido**): sonda no navegador real (padrão da 025) com 10+ cliques/arrastes antes de tocar no código | — | 🔴 **GAP** (a sonda parou no login do app) |

## 4. O que NÃO é o caso (medido, para não repetir a suspeita)

- **Não é o reinício/a retomada** (D1): o bordo roda **0.63.0**, o agente está vivo (371 rodadas) e **2 dos 4** fluxos
  voltaram. A retomada funcionou; a `USB Video (1)` cai por D4.
- **Não é o `AFN-USB`** (id 197): `parado` desde 26/11 sem erro — câmera fora, estado normal.
- **Não é o "ao vivo" segurando a câmera** (`_camera_em_uso`): quem segura é o **gravador do HD**, dono legítimo do
  dispositivo (`dono_da_camera` existe para isso — só não olha **todas** as câmeras gravadas).

## 5. Escopo

**P0** D4 (código do bordo: `ground/gravacao_continua.py` + o ramo do relé em `ground/ingestao.py`). **P0** D5 é
medição. **P1** o pacote (0.64.0) — é código do bordo: só vale no PC de captura com o app novo.
D1–D3 **já publicados** na 0.63.0 (registrados aqui como fechados).

## 6. Fora de escopo

O nome dos blocos/gravador (032), o painel do bordo (033), o trecho por câmera (034) e a agulha antes de medida (D5).

## 7. Esclarecimentos

### Sessão 2026-12-08

- **Q:** O vivo deve transmitir uma câmera que o gravador está gravando? **R:** Sim — é o caso de uso (ver ao vivo a
  `USB Video (1)` **e** tê-la no HD). Por isso o relé existe (27/11/2026): **um** encode, dois destinos.
- **Q:** Quando o gravador **não** estiver de pé para aquela câmera, o vivo abre o dispositivo? **R:** Sim — sem
  gravador não há relé; a regra atual já faz isso (`dono_da_camera` exige o gravador de pé) e passa a valer **por câmera**.
- **Q:** O "parado" do usuário continua valendo? **R:** Sim (RF-02): o vivo nunca retoma sozinho uma câmera que o
  usuário parou na mão.

## 8. Lacunas

- A **linha do log do ffmpeg** da tentativa que morreu (17:12:16) não foi colhida; o motivo está medido **pelo bordo**
  (`envios_mortos[0]`). Se a prova A/B do relé não bastar, pedir o log no PC de captura.
- RF-05 (a agulha) segue sem medição: a sonda no navegador real parou no login do app.
