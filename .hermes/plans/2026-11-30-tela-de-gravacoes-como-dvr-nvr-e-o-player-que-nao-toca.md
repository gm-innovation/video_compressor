# Plano — "Gravações" como app de DVR/NVR (e o player que não toca)

**Status:** aguardando aprovação
**Data:** 30/11/2026 · **Versão alvo:** 0.32.0 · **Repo:** `lecsor-pipeline-video`
**Pedido (verbatim):** *"essa tela de gravações não é o que buscamos, e o player nem funciona. o que
precisamos é de algo como um app de dvr ou nvr"*

**Método (padrão do projeto):** o trabalho segue o **Reversa**. Este plano é o artefato do estágio
`/reversa-plan`; o `requirements` vive em `_reversa_forward/001-dvr-do-radar-e-flir/requirements.md`, a
execução usa **prova vermelha antes da correção** (SPEC ↔ CODE ↔ TEST) e os **dois portões de
aprovação**.

**Goal / escopo:** a página "Gravações" passa a ser um **DVR/NVR** — **apenas do radar de óleo e da
câmera FLIR** (decisão do dono, 30/11/2026: câmera comum **não** entra nesse acervo) — escolher o dia,
ver a **linha do tempo** do que existe, clicar no horário e **tocar** (gravado a bordo e gravado em
terra), com seek, velocidade, "ir ao vivo" e download do intervalo — e o player passa a **mostrar
imagem** (hoje ele não abre bloco nenhum).

---

## 1. Evidência (medida, não relatada)

| # | Fato medido | Como foi medido |
|---|---|---|
| **E1** | O bloco gravado pelo bordo tem o **`avcC` VAZIO** (8 bytes, sem SPS/PPS) → **nenhum** decodificador abre o arquivo (navegador, `ffprobe`, VLC) | `xxd` do bloco real em `/opt/pipeline/app/ground/gravacoes/hd/`: `ftyp`(28) → `moov`(708); o `avcC` em `0x1fc` é `00 00 00 08 61 76 63 43` (caixa de 8 bytes, payload zero) |
| **E2** | **Reproduzido na bancada** com o ffmpeg do produto, mesma linha de comando: **A** (tee, sem `-flags +global_header`) → `avcC` vazio, decode **FALHOU**; **B** (com `-flags +global_header`) → `avcC` de 53 B com SPS/PPS (`0164001effe1001a6764001e…`), decode **OK** | `bancada-avcc2.sh` + `bancada-avcc-check.py` (o produto já tem `tools/ffmpeg/ffmpeg.exe`) |
| **E3** | O "trecho" que chega em terra é um **pedaço cortado** de um bloco que ainda estava sendo gravado: **2 621 468 B** contra **11 136 572 B** que o catálogo do bordo diz ter (4,2×) | banco real: `hd_pedidos` (pedido criado **10:51:15**) × `hd_catalogo` (bloco **10:51:00–10:52:00**) |
| **E4** | O player abre **preto** com a duração certa (0:14) — a duração vem do `mvhd`; não há quadro para decodificar | print do dono (30/11/2026) + o arquivo do pedido `6d66a8abb9ddc068` não abre em `ffprobe` (`could not find codec parameters`) |
| **E5** | O "ver" **não toca o acervo: toca um download**. `GET /api/hd/tocar` (`ground/api.py:4083`) só serve o arquivo que o pedido já trouxe; `POST /api/hd/pedir` cria o pedido e o bordo manda o bloco inteiro | leitura do código + o fluxo dos prints ("pedir" → esperar → "ver") |

**Causa-raiz (1 linha):** o gravador do bordo usa o muxer **`tee`** (para também alimentar o relé do ao
vivo, 0.29.0) e o `tee` **não pede o cabeçalho global ao encoder** — então o SPS/PPS não entra no `avcC`
e o mp4 sai ilegível. "O player não funciona" é, na origem, **um mp4 sem faixa decodificável**.

**O que a tela é hoje (medido no código):** uma **tabela** por bloco de 1 minuto (bordo) + uma tabela do
gravado em terra; "ver" abre um painel com uma fita estreita (`app/app.js:891` `trechosDoCatalogo`,
`:904` `pedidoDoTrecho`, `:932` a faixa com "agora", `:1007` `tocarTrecho`). Não há grade de câmeras, não
há linha do tempo de 24 h, e o que toca é o arquivo de **um** pedido — não o acervo.

---

## 2. O que "app de DVR/NVR" quer dizer aqui (Definição de Pronto)

1. **Câmeras do DVR: só o radar de óleo e a FLIR** — câmera comum **não** entra neste acervo (decisão do
   dono, 30/11/2026).
2. **Linha do tempo contínua de 24 h** do dia escolhido: barra cheia onde há gravação, **buraco onde não
   há**, e o "agora" marcado — desenhada do catálogo, sem baixar vídeo.
3. **Tocar em qualquer ponto** da linha (seek por hora), com play/pause, **velocidade**, quadro a quadro
   e **"ir ao vivo"**.
4. **Baixar o intervalo** (o "exportar" do DVR) — substitui o "pedir" atual, que fica fora do caminho do
   "ver".
5. **O terra não abre conexão para o bordo** (regra do dono): quem puxa é o bordo — o DVR precisa disso
   para funcionar atrás da VPN/Starlink.

---

## 3. Arquitetura proposta

- **Bordo (grava):** o gravador passa a escrever **HLS/fMP4** — `init.mp4` (com o `avcC` de verdade) +
  um segmento `.m4s` por minuto + `index.m3u8`, mantendo o relé do ao vivo no `tee`. O "bloco" deixa de
  ser um mp4 solto com o índice quebrado; o **playlist é a linha do tempo**.
- **Bordo → terra (puxa, não empurra):** o **túnel de leitura**. O bordo já pergunta ao terra
  (`/api/estado-desejado`); a resposta passa a poder trazer **pedidos de leitura** (arquivo, deslocamento,
  tamanho) e o bordo devolve os bytes. É o mesmo canal que já existe — o terra continua sem alcançar o PC.
- **Terra (guarda e serve):** cache dos segmentos + `GET /api/hd/playlist.m3u8` e `GET /api/hd/seg/<nome>`
  com **Range**. Segmento recente: pré-buscado (toque instantâneo). Segmento antigo: buscado na hora.
- **Tela (toca):** a página vira DVR — grade + linha do tempo + player (hls.js no Chromium/Edge, nativo
  no Safari), com o filtro de data/hora e os atalhos que já existem (últimos 30 min / 2 h / hoje / ontem)
  virando a navegação do dia.

---

## 4. Fases

### Fase 1 — O gravador do bordo volta a produzir arquivo tocável  · **P0**
- **P0** — `-flags +global_header` no comando do gravador (`ground/gravacao_continua.py`): nas **duas**
  variantes (`comando_do_gravador()` com o relé e o `_subir_gravador()` sem relé). É a correção provada em
  **E2**; sem ela nada mais importa.
- **P0** — Prova nova `tests/test-bloco-do-bordo-toca.py`: monta a **mesma** linha de comando do app
  (importando `gravacao_continua.comando_do_gravador()`), roda o ffmpeg do produto sobre um vídeo
  sintético e **exige** `avcC` com SPS/PPS **e** decodificar 5 quadros. **Falha no código de hoje
  (vermelho) e passa depois** — é a prova vermelha do Reversa.
- **P1** — O bloco passa a ser **HLS/fMP4** (`init.mp4` + `seg-AAAAMMDD-HHMMSS.m4s` + `index.m3u8`),
  preservando o relé. O catálogo publica o **playlist**, não só o nome do bloco.
- **Aceite:** `tests/test-bloco-do-bordo-toca.py` verde; o `index.m3u8` + `init.mp4` + 1 segmento tocam
  num `<video>` real (Playwright, `channel="chrome"`), medido (não por print).

### Fase 2 — O trecho deixa de chegar cortado  · **P0**
- **P0** — `ground/agente_de_ordens.py:470` (`read_bytes()` do bloco): o bordo **só envia bloco fechado**.
  Bloco em gravação (o da hora) é respondido como *"em gravação"* — nunca como arquivo.
- **P0** — O terra valida o que recebeu antes de marcar `enviado` (`ground/api.py` rota
  `/api/hd/trecho` + `guardar_trecho_do_hd`): tamanho declarado batendo **e** o arquivo abrindo; senão
  `parcial`/`erro` **com o motivo escrito**, e a tela mostra o motivo.
- **P1** — A fita/painel do trecho não oferece "ver" para pedido parcial.
- **Aceite:** prova de servidor que entrega um arquivo cortado e exige que o pedido **não** fique
  `enviado`; a tela mostra o motivo em vez do player preto.

### Fase 3 — O túnel de leitura do bordo (a base do DVR)  · **P1**
- **P0** — O terra responde ao `/api/estado-desejado` do bordo com a **fila de leituras** e o bordo
  devolve os bytes (mesmo canal, mesmo token de ingestão); nada de porta aberta no bordo.
- **P1** — Cache em disco no terra + `Range` em `/api/hd/seg/…`; pré-busca dos segmentos recentes.
- **P2** — Medição de consumo de Starlink por clique (para o dono ver o custo de banda).
- **Aceite:** prova de ponta a ponta com bordo **simulado** (a bancada já sobe um bordo falso): o
  navegador pede o segmento e recebe os **bytes exatos**, com o teste conferindo o hash.

### Fase 4 — A tela vira DVR/NVR  · **P1**
- **P0** — Linha do tempo de 24 h desenhada do catálogo (existe / buraco / agora), clicável, com o dia no
  calendário; o player com play, pause, velocidade, quadro a quadro e **ir ao vivo**.
- **P1** — Grade só com **radar de óleo e FLIR** trocando pelo clique (câmera comum fora); a mesma tela
  serve o observador (Petrobras/IBAMA) com a coluna Embarcação.
- **P1** — "Baixar o intervalo" (exportar) no lugar do "pedir" no caminho do "ver".
- **P2** — Fita com miniaturas (quadro a cada N min) para achar o trecho sem tocar.
- **Aceite:** prova de navegador real medindo os seletores da linha do tempo, o seek por clique e o
  quadro **na tela** (não pode existir caminho "NÃO MEDIDO").

### Fase 5 — A metade de baixo da mesma página (gravado em terra)  · **P2**
- **P1** — **J5** (regra do dono: *"a gravação fica até o cliente sair; ao sair, apaga e avisa"*):
  `_executar_saida` fecha a sessão sem apagar nem auditar `gravacoes_apagadas`/`cliente_saiu_da_tela`
  — corrigir e reabrir J5/J10.
- **P2** — A tabela "Gravado em terra" passa a tocar no **mesmo player** (hoje ela diz "Nenhuma gravação
  ainda" porque nada escreve).
- **Aceite:** prova de que a saída do cliente apaga a gravação dele e registra a auditoria, e de que sobra
  o de quem ficou.

### Fase 6 — Prova, documentação e publicação  · **P1**
- **P0** — **E2E de atualização** (instalar 0.32.0 por cima de uma instalação anterior) + regressão
  completa verde; `unittest` OK.
- **P1** — Documentação no padrão do **Reversa/SDD** (o que foi revertido: a fita do trecho, o
  baixar-e-tocar) e a nota no vault.
- **P1** — Bump 0.32.0, release com o instalador, deploy do terra na VPS, push autorizado.
- **Aceite:** regressão verde, E2E de atualização verde, VPS na versão nova, release publicada.

---

## 5. Decisões para o dono (uma linha cada)

- **D1 — O player toca também o gravado em terra, ou só o bordo nesta rodada?**
  → *recomendo:* **os dois no mesmo player**, com o bordo na frente.
- **D2 — Quais câmeras entram no DVR?**
  → *decidido pelo dono (30/11/2026):* **só radar de óleo e FLIR**; câmera comum fica fora.
- **D3 — O "pedir" atual vira "baixar o intervalo" (exportar) e sai do caminho do "ver"?**
  → *recomendo:* **sim**.
- **D4 — A J5 (gravar em terra até o cliente sair) entra nesta rodada?**
  → *recomendo:* **sim** (Fase 5), senão a metade de baixo da página continua sem função.
- **D5 — Segmento de 1 minuto (como hoje) ou 10 s?**
  → *recomendo:* **1 min no bordo** (é o que o HD já grava) e **10 s em terra** (o vivo), para o seek
  ficar fino sem encher o Starlink.

---

## Status da execução (30/11/2026 — rodada 0.32.0)

| Fase | Estado | Prova |
|------|--------|-------|
| 1 — gravador produz bloco tocável | **FEITA** (`-flags +global_header` nas duas variantes do comando) | `tests/test-bloco-do-bordo-toca.py` — 7/7 verde, com **controle** sem a flag reproduzindo o defeito |
| 2 — trecho não chega cortado | **FEITA** (bloco aberto não é acervo + validação no terra) | `tests/test-trecho-cortado-nao-vira-historico.py` — 9/9 verde |
| 3 — túnel de leitura do bordo | **A FAZER** (rodada seguinte) | — |
| 4 — tela DVR/NVR (linha do tempo) | **A FAZER** (rodada seguinte) | — |
| 5 — gravado em terra (J5) | **A FAZER** | — |
| 6 — prova, docs e publicação | **EM CURSO** (regressão + release 0.32.0) | `tools/regressao-0130.py` |

### Status da execução (30/11/2026 — rodada 0.33.0): a tela DVR/NVR e a J5

| Fase | Estado | Prova |
|------|--------|-------|
| 4 — tela DVR/NVR · **P0** linha do tempo 24 h | **FEITA** (`#hd-linha-do-dia`: 24 barras de hora com preenchimento proporcional + "agora"; 60 minutos da hora escolhida; minuto gravado clica → `/api/hd/pedir` → player; buraco não clica; esconde fora de Gravações) | `tests/e2e-dvr-linha-do-tempo.py` — **16/16 verde** no Chromium |
| 4 — Grade só radar+FLIR · **P1** / "baixar intervalo" · **P1** / miniaturas · **P2** | **A FAZER** | — |
| 3 — túnel de leitura (Range/cache em terra) | **A FAZER** (o clique usa a rota de sempre, `/api/hd/pedir`) | — |
| 5 — **P1** J5: sair da tela apaga o gravado em terra | **FEITA** (o ramo `tipo == "encerrar"` de `_executar_saida` agora apaga o arquivo, marca `gravacoes.apagada_em` e audita `cliente_saiu_da_tela` + `gravacoes_apagadas`) | `tests/test-j5-saida-da-tela-apaga-o-gravado.py` — **5/5 verde**, e **4/5 falham** com a correção fora (prova vermelha medida) |
| 5 — **P2** tabela "gravado em terra" no mesmo player | **A FAZER** | — |
| 6 — prova, docs e publicação | **EM CURSO** (regressão + release 0.33.0) | `tools/regressao-0130.py` |

**O que o dono ganha nesta rodada:** a tela de Gravações deixou de ser uma tabela e virou **DVR/NVR** —
o dia inteiro numa régua (vê-se o buraco, não só o que existe, e a hora de agora está marcada) e os
minutos da hora escolhida, em que **clicar no minuto gravado toca aquele trecho** e clicar no buraco não
faz nada. E a regra que ele escreveu (J5: *"quando ele desligar o sistema ou sair da tela os arquivos
serão apagados"*) passou a valer também no caminho do "encerrar", que era por onde o arquivo escapava.

**O que o cliente já ganha nesta rodada:** o "ver" de um bloco **fechado** passa a abrir imagem (antes não
abria nenhum); o bloco do minuto corrente responde *"bloco ainda em gravacao"* em vez de entregar um
arquivo cortado; trecho cortado ou sem SPS/PPS não vira "pronto em terra".

**O que ainda falta para o DVR:** a linha do tempo do dia e o seek sem pedido (Fases 3 e 4) — é o que
transforma a tela num NVR de verdade.

## 6. Riscos e limites (declarados)

- **A correção da Fase 1 foi medida na bancada**, com o ffmpeg do produto e a mesma linha de comando; a
  confirmação **no PC de captura real** (DESKTOP-78DSH57) só vem com a instalação — a bancada não tem o
  dispositivo `dshow`.
- **O terra não alcança o bordo:** o DVR só mostra o acervo **enquanto o bordo estiver vivo e puxando**;
  bordo desligado = só o que já está em terra.
- **Banda:** buscar um segmento de 1 min (~10 MB) custa ~10 MB de Starlink por clique; a Fase 3 mede.
- **Limites antigos que continuam:** `ffmpeg` recebe a URL com credencial na linha de comando (D1);
  J2/J8 (fps de bancada abaixo do piso); telas de analytics sem dado.
- **Regra dura:** *sem medida, não é OK* — o player só é declarado OK com o quadro medido na tela.
