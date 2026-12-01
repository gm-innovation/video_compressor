# Plano — acervo contínuo no bordo + gravação de mais de uma câmera

**Data:** 01/12/2026 · **Origem:** decisão do dono (01/12/2026), depois da conversa sobre blocos × arquivo contínuo
**Método obrigatório:** Reversa (requirements → clarify → plan → to-do → coding → audit → sync) — nada de código antes
do "aprovado" deste arquivo
**Status:** ⏳ aguardando o "aprovado" do plano (nada implementado) · **D-01, D-02, D-03 e D-04 fechadas pelo dono em
01/12/2026** (D-01: o acervo contínuo **mantém o mesmo arquivo** → container TS append-only).

## 1. O pedido do dono (verbatim)

> "a divisão por blocos é apenas para a compressão, depois de comprimido, o armazenamento e streaming pode ser um
> arquivo contínuo, mas à medida que mais blocos são comprimidos, os blocos precisam ser integrados ao restante do
> arquivo, isso seria possível?"

> "sim, só não podemos esquecer de que a **qualidade pode ser alterada de acordo com a definição do admin** e também
> podemos precisar **gravar outras câmeras além do radar de óleo**"

Ou seja: **O1** — o bloco continua sendo a unidade de compressão; o que se pede é que o **armazenamento e o streaming
sejam contínuos** (um arquivo que cresce). **C1** — o admin define a qualidade, e ela **pode mudar com o gravador de
pé**. **C2** — hoje grava-se **uma** câmera (o radar); amanhã podem ser **várias**.

**Decisões do dono (01/12/2026, verbatim):** *"quando a resolução muda, alterar a resolução apenas a partir desse
momento"* · *"câmeras e teto definidos sempre pelo admin"* · *"o acervo que já foi gravado? não muda nada, altera a
partir da nova versão apenas"* → fecham as decisões D-02, D-03 e D-04 (abaixo).

## 2. O que já existe (medido no código, 01/12/2026)

| Fato | Onde | Consequência |
|---|---|---|
| O bloco é **fragmented MP4** (`frag_keyframe+empty_moov+default_base_moof`) | `ground/gravacao_continua.py:1017` | já é `moof+mdat` — **anexável**; integrar = append de bytes (O(1)), não reescrever o arquivo (O(n²)) |
| O bloco **reinicia o relógio** (`-reset_timestamps 1`) | `:1019` | um append cru faz o tempo voltar ao zero a cada minuto — é o que estoura hoje |
| O gravador **já tem um tee para `[f=mpegts]`** (o relay) | `:969` | o mesmo processo ffmpeg já produz TS — base pronta para o caminho TS |
| O gravador é de **UMA** câmera/dispositivo | `LECSOR_HD_DISPOSITIVO`/`LECSOR_HD_CAMERA` (`:45-48`, `:690`, `:716-720`) | C2 exige N gravadores, N acervos, N fitas |
| A qualidade é **do ambiente, lida ao subir** | `LECSOR_HD_BITRATE` (1500k), `LECSOR_HD_RESOLUCAO` (1280x720), `LECSOR_HD_FPS` (30) (`:731-733`) | **mudar a qualidade = reiniciar o gravador** (novo processo = novos parâmetros) |
| O admin define a qualidade **por câmera** | `ground/api.py:1198-1200` (`alvo_kbps e' por camera`) | a base de C1+C2 já é por câmera no lado terra |
| A junção já existe, **no terra**, no download | feature 003 (0.36.0), `ffmpeg -f concat -c copy`, teto 120 min | a ideia está provada; falta ser no bordo, em tempo real |
| O disco já se auto-limita (anel: sai o bloco mais antigo) | `:925-931` (reserva + `cota_bytes()`) | com arquivo único, **o anel muda de régua** (não se apaga "um bloco", apaga-se um trecho) |

## 3. O problema em uma frase

Hoje o arquivo contínuo **não existe no bordo**: o que existe são N blocos independentes e a junção sob demanda no
terra; e dois fatos do produto (C1 — a qualidade muda com o gravador de pé; C2 — mais de uma câmera) **mudam o
desenho**, porque **mudança de parâmetro de vídeo em arquivo único é o ponto sensível do formato**.

## 4. O ponto técnico que decide o desenho (e que muda com C1)

- **MP4/fMP4:** o `moov` fixa os parâmetros da trilha (resolução, SPS/PPS). Um append **com o mesmo perfil** é
  seguro; **mudar a resolução no meio** exige `moov` novo — quer dizer **arquivo novo** (ou uma trilha nova, que
  nenhum player do cliente toca sozinho).
- **MPEG-TS:** não tem índice nem `moov` globais. O `-c copy` de um trecho com SPS/PPS novos é **válido**, o player
  reconfigura, e o arquivo aguenta **truncamento por queda de energia**. Custo: poucos por cento a mais de bytes.
- Ou seja: **C1 (mudar a resolução com o gravador de pé) empurra para o TS ou obriga a fechar o arquivo a cada
  mudança de parâmetro** — é a decisão D-02, e ela tem de ser medida, não decidida no papel.

## 5. Alternativas (a medir em bancada antes de escolher)

| # | Desenho | Como o arquivo cresce | C1 (a qualidade muda) | C2 (mais câmeras) | Custo |
|---|---|---|---|---|---|
| **A** | **fMP4 append com relógio contínuo** (tira-se o `-reset_timestamps`; acerta-se o tempo do fragmento no append) | append de bytes | **só bitrate** — a resolução mudando exige arquivo novo | 1 arquivo por câmera | baixo (o container de hoje) |
| **B** | **MPEG-TS append-only** (o tee que já existe passa a gravar em arquivo) | append de bytes | **qualquer parâmetro** (inclusive resolução) | 1 arquivo por câmera | baixo + poucos % de bytes |
| **C** | Bloco continua sendo o arquivo; a junção só no terra (hoje) | — | — | — | é o estado atual (não atende O1) |

**Decidido pelo dono (01/12/2026):** o acervo contínuo tem de manter **o mesmo arquivo** → container **B (TS
append-only)**; o **A (fMP4)** sai de cena, porque a troca de resolução obriga a fechar o arquivo. Custo aceito e
medido: ~76 kbps a mais no mesmo vídeo (892,0 no TS contra 816,7 no MP4 a 800 kbps), dos quais ~29 kbps voltam com a
PSI em cadência padrão (863,2 kbps medidos com `-pat_period 1 -sdt_period 1`).

## 6. Fases (com prioridade dentro de cada fase)

**F1 — Medir antes de mexer (P0).**
1. Sonda de bancada: gravar 10 min no caminho escolhido (TS append-only) com **mudança de resolução no meio**
   (1280x720 → 640x360) e medir, no **mesmo arquivo**: toca inteiro? o tempo **não volta**? o player do cliente
   **reconfigura** sozinho? (é a prova da D-01, não mais uma escolha) [P0]
2. Sonda de **IO**: medir o custo real do append por bloco contra reescrever o arquivo inteiro, em 1 h de gravação. [P0]
3. Sonda de **índice**: medir a busca por minuto em arquivo único contra o nome-do-bloco de hoje. [P1]
4. Prova **vermelha** registrada: um `.mp4` contínuo com append cru **falha** (o tempo volta) — é o defeito que a
   feature conserta, medido antes do código. [P0]

**F2 — O acervo contínuo no bordo (P0), só com F1 medida.**
1. O gravador passa a escrever **um arquivo que cresce** na pasta do acervo, mantendo o bloco como unidade de
   compressão interna. [P0]
2. O índice (tempo → offset) passa a ser **lado a lado** do arquivo, para a fita e o trecho continuarem funcionando
   como hoje. [P0]
3. O **anel** (o que sai quando aperta) passa a apagar **pela frente do arquivo**, não "um bloco": a régua nova usa a
   reserva de disco e a cota do admin, que já existem (`:925-931`). [P0]
4. A junção no terra continua existindo como **rede de segurança** (a 003 não sai). [P1]

**F3 — A qualidade do admin com o gravador de pé (P1, é o C1).**
1. Trocar bitrate/resolução/fps pelo admin **passa a ser aplicado sem perder o acervo e sem trocar de arquivo**: a nova
   sessão integra no **mesmo** arquivo TS (D-01), e a troca vale **só a partir desse momento** (D-02) — nada é
   transcodado e nada é reescrito para trás. [P1]
2. A tela do cliente mostra a **emenda** (qual trecho está em cada faixa) — a fita não pode mentir. [P1]
3. A ordem de qualidade **por câmera** (`alvo_kbps`, `api.py:1198`) passa a valer para o acervo, não só para o envio. [P2]

**F4 — Mais de uma câmera (P1, é o C2).**
1. O gravador vira **N instâncias** (uma por dispositivo), cada uma com o seu acervo, o seu índice e a sua fita. [P0]
2. **Quais** câmeras gravam e **o teto** são sempre do admin (D-03) — o produto não fixa 2, 4 ou 8; o radar de óleo
   deixa de ser o único e o `LECSOR_HD_CAMERA` deixa de ser um valor único. [P1]
3. O disco e a cota continuam sendo **do PC** (não da câmera) — a soma das gravações respeita a cota. [P1]
4. A tela de gravações do cliente ganha **seleção de câmera** sem virar uma tela nova (é a tela nova da 009). [P2]

**F5 — Prova e publicação (P0 no fim).**
1. Regressão completa verde, prova nova e prova de bancada no instalador. [P0]
2. Release + deploy + vault, como nas rodadas anteriores. [P0]

## 7. Decisões

**Fechadas pelo dono (01/12/2026):**

- **D-01 (resolvida).** *"D-01 tem que manter o mesmo arquivo"* → o container é o **MPEG-TS append-only** (B); o fMP4
  fica fora porque a troca de resolução obrigaria a fechar o arquivo. A F1 deixa de escolher e passa a **provar** que
  o mesmo arquivo TS atravessa a troca de resolução (toca inteiro, o tempo não volta, o cliente reconfigura).
- **D-02 (resolvida).** A **resolução muda só a partir do momento da troca** — nada é transcodado, nada é reescrito
  para trás; o vídeo novo vale de onde a mudança aconteceu em diante.
- **D-03 (resolvida).** **Quais câmeras e o teto são sempre do admin** — o produto não fixa 2, 4 ou 8: o admin
  escolhe quais câmeras gravam e o teto.
- **D-04 (resolvida).** O **acervo já gravado não muda**: nenhuma conversão retroativa dos blocos antigos — vale só a
  partir da versão nova.

**Sem decisão aberta:** as quatro estão fechadas — a F1 só **prova** (mede) antes de codar.

## 8. Fora de escopo (não entra nesta feature)

- Miniaturas/filmstrip na fita (B-03, aparência).
- Transcrição/analítica do vídeo gravado.
- Mudar o "gravação só até o cliente sair" (J5) — a regra do lado terra continua como está.

## 9. Risco de não fazer

O bordo vai para o campo **congelado** (a decisão desta conversa): o que não entrar agora **não entra em campo** — uma
atualização exigiria ir à embarcação com pendrive. Ou seja, C1 e C2 têm de estar no desenho **antes** do
congelamento, ou ficam de fora por tempo indeterminado.

## 10. O que a prova tem de medir (para a feature não virar promessa)

1. O arquivo de 1 h **toca inteiro** no player do cliente e **não trava** na emenda. [P0]
2. A agulha e a fita **não pulam** ao cruzar a emenda. [P0]
3. Com a qualidade trocada no meio, o arquivo **continua tocável** e a emenda aparece. [P0]
4. Duas câmeras gravando ao mesmo tempo: **duas** fitas, **dois** acervos, **uma** cota de disco. [P0]
5. O custo: bytes/hora e IO do append medidos contra o estado de hoje. [P1]


## 8. Mudança de escopo registrada — a tela do cliente (01/12/2026, F4 item 4)

A tela de Gravações ganhou o **seletor de câmera** (`#hd-camera`, dentro do `#hd-filtro`) — é o item 4 do
plano (*"seleção de câmera sem virar uma tela nova"*), aprovado com as demais decisões (D-01…D-04).

Consequência para uma prova do dono: o `tests/e2e-play-do-trecho-e-seletor-sem-digitar.py` cobra *"nada de
LISTAS"* na tela de Gravações. A regra é sobre a escolha do **DIA** (nada de lista de hora/minuto — isso
mora na linha do tempo); o seletor de câmera é outro elemento e fica **escondido** quando há uma câmera só
(todo bordo instalado hoje). A prova passou a contar só os selects que **não** são o de câmera e ganhou uma
verificação nova de que ele está escondido com uma câmera — nenhuma verificação foi afrouxada.
