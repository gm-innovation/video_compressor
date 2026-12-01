# Auditoria — 010: o acervo contínuo no bordo e mais de uma câmera

**Rodada:** 0.43.0 · **Data:** 01/12/2026 · **Método:** Reversa (forward)
**Veredito:** 🟢 **CONFIRMED** — o acervo contínuo no bordo (um arquivo por câmera, MPEG-TS append-only) e a
gravação de mais de uma câmera funcionam, medidos em bancada e no instalador; duas quebras reais do
primeiro corte (achadas pela regressão) foram consertadas e reprovadas.

## 1. O defeito (vermelho, medido ANTES da correção)

**O tempo voltava.** O mesmo trecho gravado das duas formas, medido no arquivo:

| gravação | duração | PTS | o tempo |
|---|---|---|---|
| `-reset_timestamps 1` (**R**) | **20,000 s** | 1,400 → **21,367** | **volta** ao começo a cada bloco |
| relógio contínuo (**G**) | **40,000 s** | 1,400 → **41,367** | monotônico |

E o mesmo arquivo (G) atravessa a troca de resolução (**1280x720 → 640x360**) sem quebrar — é a prova da
D-01 (*"tem que manter o mesmo arquivo"*): o container que aguenta é o **MPEG-TS append-only**.

**O preço de não fazer** (medido, 1 h de gravação): anexar o bloco **0,20 s / 330 MB / 3,3 ms** × reescrever
o arquivo inteiro **8,19 s / 10 065 MB / 136,5 ms** — **30,5× em bytes, 41× em tempo**. O índice: **0,2 µs**
lendo o TSV contra **77–79 µs** pelo nome do bloco (~**380×**); reconstruir o índice custa **~0,8 s/hora**;
o *cold-open* do lado é **133 µs**. A prova **vermelha** ficou registrada (`probe0196`–`probe0200`: um
`.mp4` contínuo com append cru **falha** — o tempo volta).

**O segundo defeito (F4, `probe0203-cameras.py`): o gravador era ÚNICO.** `gravador.pid`, `ligada.txt` e a
pasta dos blocos eram **um só** — a segunda câmera encontrava o pid da primeira de pé e **não subia nada**;
desligar uma **desligava a outra**; e o bloco das duas nasceria com o **mesmo nome no mesmo diretório**.
O que já era por câmera: `camera()`, `acervo_continuo.pasta`, o fluxo do relé e o rótulo.

🟢 **CONFIRMED** — os dois defeitos reclamados (o "arquivo que volta" e a segunda câmera impossível) foram
medidos **antes** do código.

## 2. A correção (o que foi feito)

| # | Mudança | Onde |
|---|---|---|
| 1 | O acervo contínuo: um arquivo que **cresce** por câmera (`acervo.ts`), o índice TSV por offset (`acervo.idx`) e o relógio (`estado.json`) | `ground/acervo_continuo.py` (**novo**, 255 l.) |
| 2 | O bloco de 60 s segue sendo a unidade de **compressão**: os blocos fechados são **integrados ao mesmo arquivo**; o `-reset_timestamps 1` sai | `ground/gravacao_continua.py` (`anexar_fechados`, `manter_anel`, `pedaco_do_acervo`) |
| 3 | O anel apaga **pela frente do arquivo** (a régua nova é a reserva de disco e a cota do admin) | idem (`manter_anel`) |
| 4 | A qualidade do admin vale **no acervo** e **não troca de arquivo** (D-02: vale a partir daquele momento; por câmera) | `ground/gravacao_continua.py` (`_alvo_do_cadastro`, `perfil`) + `ground/api.py` (`aplicar_config_local(..., 'alvo_kbps', ...)`) |
| 5 | A fita do cliente mostra a **emenda** (a fita não mente) | `app/app.js` (`kbpsDoBloco`/`emendasDaFaixa`/`bandaDaFaixa` + `.ldd-emenda` em `fronts/vms.css`) |
| 6 | O gravador vira **N instâncias**: `gravador-<camera>.pid`, `ligada-<camera>.txt`, `blocos/<camera>/`; a câmera "radar" fica **sem** sufixo (D-04: o bordo instalado não perde o desejo) | `ground/gravacao_continua.py` (`CAMERA_PADRAO`, `cameras_de_gravacao`, `pasta_dos_blocos`) |
| 7 | O dispositivo de vídeo é resolvido **por câmera** (por `id`/`tipo`/`rótulo`; sem nome, o radar do cadastro) | `ground/api.py` (`dispositivo_do_radar(camera)`) |
| 8 | O bordo publica **um catálogo por câmera** (com uma só, o POST é o de sempre) | `ground/agente_de_ordens.py` (`publicar_catalogo`) |
| 9 | A tela de Gravações escolhe a câmera — a chave é o **TIPO** (o nome da instalação), **não** o `camera_id` | `app/app.js` (`chaveDaCamera`/`cameraDoHd`/`catalogosDaCamera`/`catalogosDoHd`) + `#hd-camera` em `app/index.html` + `fronts/vms.css` |

🟢 As causas-raiz foram corrigidas, **não contornadas**: o `-reset_timestamps 1` **não existe mais** no
caminho do acervo (verificado no arquivo que a VPS serve) e o estado do gravador **deixou de ser único**.

## 3. A prova (verde, MEDIDA)

- `tests/test-acervo-continuo-anexa.py` — **22/22**: anexar/integrar, o índice por offset, o recorte, o
  relógio, o `ja_entrou` e o bloco fechado.
- `tests/test-acervo-continuo-no-bordo.py` — **25 provas**: o acervo ligado ao gravador, o anel, o
  `pedaco_do_acervo`, o `acervo_ligado` e a **sombra** (a rodada **não** apaga os blocos — ver §6).
- `tests/test-alvo-do-admin-na-gravacao.py` — **15**: o alvo do admin por câmera.
- `tests/test-qualidade-na-fita.py` — **8**: a **emenda** na fita (medida: **1 emenda em 11:00**, de 1500
  para 800 kbps).
- `tests/test-gravador-com-mais-de-uma-camera.py` — **32** (seções A–G): o gravador por câmera (subir,
  estado, leitores, resumo).
- `tests/test-dispositivo-por-camera.py` — **11**; `tests/test-catalogo-por-camera.py` — **10** (mede o
  agente de verdade, com o bordo dobrado: **quantos** catálogos sobem, com **que** câmera e com **que**
  conteúdo); `tests/test-camera-na-fita.py` — **13** (recorta as funções **reais** do `app.js` e roda no
  Node, com os casos do observador).
- As provas de player da 005–009 seguem verdes (a emenda contínua, o player que não vaza de tela, o trecho
  sem bytes, a agulha de segundo a segundo, a tela que cabe).

## 4. Rede de caracterização (o que estava funcionando e continua)

- **A regressão inteira** (`tools/regressao-0130.py`) — **TUDO VERDE (86 provas)**, `EXIT=0` (medido em 01/12/2026), com as 8 provas novas do F1–F4 **e** o teste do PC de captura autônomo dentro da lista (85 → 86, ver §4b).
- **Nenhuma prova das rodadas 0.22.0–0.42.0 regrediu** — as que tocam o caminho mexido (o gravador, o
  relé, o disco, a cota, o dispositivo do radar, a fila de ordens, a fita) foram rodadas **antes e depois**.
- **O que a regressão pegou (e por que isso é bom):** as duas quebras reais do primeiro corte da tela —
  (a) o agrupamento pelo `camera_id` fazia o **observador perder embarcação** (o
  `e2e-observador-do-radar` travou esperando as **duas** na conta do dia) e (b) a escolha da câmera tinha
  entrado na assinatura da tela, então o ciclo do timer **remontava a tela de trabalho**
  (`test-tela-sem-piscar-e-varredura` mediu os cartões perdendo a marca). Conserto: a chave é o **tipo** e
  catálogo **sem** o tipo (bordo antigo) **não inventa filtro** — a tela fica a de sempre. As três provas
  voltaram **verdes** (medidas, neste turno).

## 4b. O furo de processo que o fecho pegou (e o conserto)

`tests/test-bordo-sem-login-e-autonomo.py` — o teste do **PC de captura sem login** (o pedido de 23/11/2026)
— estava com **3 provas vermelhas desde antes da 0.42.0** e **fora da lista** do `regressao-0130.py`:
vermelho que ninguém vê, escondendo contrato velho por várias rodadas.

- **A causa foi provada no lugar certo:** o teste roda **igual na árvore inteira da 0.42.0** (`702d3b7`) —
  um `git stash` de um arquivo só **não** valia como prova, porque o resto da rodada continua na árvore.
- **O produto estava certo nas três.** (1 e 2) O painel do bordo mede o "gravando" pelo **bloco mais novo**,
  não pelo desejo (dono, 27/11/2026: o HD passou dias com 0 blocos e a tela escrevia "radar — gravando"); a
  bancada do teste é que não tinha gravador de pé nem bloco recente. (3) O texto do `desktop/configuracao.js`
  mudou no **P3** (dono, 26/11/2026: *"o app precisa sempre ligar automaticamente junto com o computador"*) e
  a prova cobrava a redação antiga.
- **O conserto** (`9cf1732`): as expectativas foram alinhadas ao contrato vigente — e a prova do "gravando"
  ficou **mais forte** (monta o gravador de verdade: bloco de agora + `gravador.pid` com pid **vivo** e hora
  de criação, a mesma checagem do supervisor) — e o teste **entrou na lista** (85 → 86 provas).
- **A lição** ficou na skill do projeto (`references/regressao-da-suite-e-bancada.md`): prova fora da lista
  apodrece em silêncio; "pré-existente" se prova no **release anterior inteiro**, nunca com `git stash` de um
  arquivo.

## 5. Fechamento

- **Commits:** o núcleo e as fases no `main` — `9ce465c` (F1/F2) → `8817ace` → `d206be6` → `95a9cb4` (F3)
  → `16a1a17` (F3b) → `d9e2368` (a prova vermelha do F4) → `98c431c` (F4 itens 1–3) → `2a0c5b7`/`c12550d`
  (o dispositivo) → `9353d4b` (os leitores) → `b769a80`/`72f0718` (estado/resumo) → `530b78d` (o catálogo
  por câmera) → `baa6e6a` (a tela) → `f967ac1` (a chave = o tipo) → `a01ef74` (o bump 0.43.0) → `899c542` (esta auditoria) → `9cf1732` (o teste do PC de captura autônomo alinhado e dentro da lista).
- **Deploy terra:** VPS `187.127.60.250:8085` em **0.43.0** — backup `backup.antes-0430` por arquivo
  (o `ground/acervo_continuo.py` era **novo**), cópia com fim de linha **LF**, `py_compile OK`, `chown
  4096:4096`, `pipeline-api.service` **active**, `VERSION` = **0.43.0**, `/api/saude`, `/api/bordo` e
  `/bordo` = **200** e os **símbolos novos conferidos no código publicado** (`chaveDaCamera` ×4,
  `cameras_de_gravacao` ×2, `acervo_continuo` ×3, `def dispositivo_do_radar(camera` ×1,
  `publicar_catalogo` ×1, `defs` do `acervo_continuo.py` ×17).
- **Instalador (prova de bancada no pacote):** `desktop/dist/unico/LECSOR-0.43.0-x64.exe` —
  **171 937 907 B**, sha256 `4c8859cdf1330f86d8c5aefa846d0e97685d4133d30aa9f4a14073081952dbe8`; no
  `resources/servidor/` do pacote: `VERSION` = **0.43.0**, `chaveDaCamera` ×4 no `app.js`,
  `cameras_de_gravacao` ×2 no `gravacao_continua.py` e o `acervo_continuo.py` presente (11 315 B).
- **Release:** `v0.43.0` id **465331528** (*latest*) — `LECSOR-0.43.0-x64.exe` **171 937 907 B**, sha256 `4c8859cdf1330f86d8c5aefa846d0e97685d4133d30aa9f4a14073081952dbe8` — tamanho, digest e "é o latest" conferidos contra o arquivo local (`TAMANHO BATE: True`, `DIGEST BATE: True`, `E' O LATEST: True`).
- **Vault:** runbook + bullet no `origin/master` — commits **`64a91e9`** (a nota e o bullet) e **`75023c6`** (o adendo do fecho, com o número final da regressão) (`20-runbooks/2026-12-01-o-acervo-continuo-no-bordo-e-mais-de-uma-camera-0.43.0.md`, **7 702 B** no remoto por `git cat-file -s origin/master:…`) e o bullet no `index.md` (`git grep -c` no remoto = **1**).

## 6. Escala (o que é 🟢, o que é 🟡 e o que é 🔴)

| Item | Escala |
|---|---|
| O arquivo que "voltava" (o defeito reclamado) | 🟢 medido antes e depois (20,000 s → 40,000 s; o PTS volta → monotônico) |
| O mesmo arquivo atravessar a troca de resolução (D-01) | 🟢 medido (1280x720 → 640x360 num arquivo só) |
| O custo de IO do append × a reescrita | 🟢 medido (0,20 s × 8,19 s; 330 MB × 10 065 MB) |
| A segunda câmera gravar (o defeito do F4) | 🟢 medido (`probe0203` vermelho → seções A–G verdes) |
| A qualidade do admin no acervo, sem trocar de arquivo (D-02) | 🟢 medido (a emenda na fita: 1500 → 800 kbps) |
| O observador ver o radar de várias embarcações (o tipo, não o `camera_id`) | 🟢 medido (a prova nova + o `e2e-observador-do-radar` verde) |
| A **sombra** (o acervo entra e os blocos **continuam** no disco) | 🔴 **GAP conhecido** — é a escolha desta rodada (a segurança do caminho antigo); **custa disco em dobro** até o flip do `apagar=True`. Decisão do dono, pré-congelamento |
| O anel do acervo apagar de fato pela frente | 🟡 o código está no lugar e provado; ligado à sombra do item acima |
| O `-pat_period 1 -sdt_period 1` (−29 kbps medidos: 892,0 → 863,2 kbps a 800 kbps) | 🔴 **GAP conhecido** — medido e **não** implementado |
| O `windowsHide` nos `spawn` do `desktop/servidor.js` | 🔴 **GAP conhecido** — fix de 2 linhas, não aplicado (a janela de terminal no PC de bordo) |
| Miniaturas na fita (B-03) e a analítica do gravado | 🔴 fora de escopo (dito no plano) |

## 7. Limites honestos

- **O acervo nasce DESLIGADO** (`LECSOR_ACERVO=1` liga): sem a variável o bordo segue como na 0.42.0. A
  prova mede o caminho ligado; o instalado do cliente só o usa quando o admin o ligar.
- **A sombra custa disco**: enquanto os blocos não são apagados, o mesmo vídeo ocupa a pasta dos blocos
  **e** o acervo. O anel do acervo respeita a cota do admin, mas o total é o dobro — é o item a decidir
  **antes do congelamento** do app de bordo.
- **A prova é de bancada** (e do pacote montado); a régua final é o campo — instalar no PC de captura
  (**DESKTOP-78DSH57**) e ver o radar gravando de verdade. O app **não se auto-atualiza**: atualizar o
  bordo exige pendrive na embarcação.
- **A revisão de bitrate** pedida pelo dono está **explicada e não implementada**: os ~100 kbps a mais são o
  **container** — a 800 kbps, TS **892,0** = encoder **815,5** + TS 17,4 + stuffing 25,8 + PSI 33,3; MP4
  **816,7**. Zero pacote NULL.
