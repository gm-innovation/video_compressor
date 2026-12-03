# Plano — a agulha e a seleção da fita (feature 019 / rodada 0.52.0)

**Dono (03/12/2026, verbatim, com o print da fita):** *"a seleção de localização da agulha não está precisa,
eu clico em uma posição e a agulha fica ao lado, não onde eu cliquei, da mesma forma que a seleção do recorte
do vídeo, tentei várias vezes, o tamanho da tela fica variando quando tento fazer a seleção, o que atrapalha"*

Requisitos em `_reversa_forward/019-a-agulha-e-a-selecao-da-fita/requirements.md`. **As três causas foram
medidas** (sondas 022/023/024), não supostas.

---

## Causa raiz (medida no ar, 03/12/2026)

**CR-1 — o clique arredonda a agulha ao minuto inteiro.** `app/app.js` l. 1481 (`S.cursor = Math.round(a.base)`);
no arrasto, l. 1453 (idem). Mas `agulhaDoVideo` (l. 1798) usa o minuto **fracionário** — o `S.cursor` é
fracionário quando o vídeo anda e inteiro quando o cliente clica. Com o zoom padrão de **20 min** num campo de
1084 px, **1 min = 54,2 px**: a agulha cai até **~27 px ao lado** do dedo (108 px no zoom de 5 min — medido na
sonda 023: clique em x=791 → agulha em x=899). O dono **já pediu o segundo** em 01/12/2026.

**CR-2 — o recorte arredonda as duas bordas ao minuto.** `S.selecao = { de: Math.round(a.min), ate:
Math.round(a.max) }` (l. 1452/1468) → a faixa não começa nem termina onde o dedo passou.

**CR-3 — a fita desce 475 px quando o trecho abre.** Medido (sonda 024): `#ldd-trilha` `top 154 → 629 (+475)`
logo depois de um clique; largura/altura não mudam — é o **player abrindo ACIMA e empurrando a fita**. O
arrasto seguinte cai fora da trilha (sonda 023: `alvo: "estado-trecho"`, `naTrilha: false`) e **não marca
nada**. É o *"tentei várias vezes… o que atrapalha"*.

---

## Fases (prioridade dentro de cada fase)

### Fase 1 — a agulha cai onde o cliente clica (P0)
- **P0** O clique leva a agulha ao **ponto clicado, no segundo**: o `Math.round` sai do cursor (clique l. 1481 e
  arrasto l. 1453). `S.cursor` passa a ser fracionário como já é no `agulhaDoVideo`; o `pos()` já desenha em `%`.
- **P0** O balão continua `hh:mm:ss` (`hhmmss` já aceita fração). **P1** o rótulo ganha o mesmo formato no
  `title` da fita.
- **P0** O `Math.round` **fica** onde é a medida certa (o índice do bloco `blocoDoCursor`, os rótulos da régua,
  os limites do pedido) — só o cursor e a seleção ficam fracionários.

### Fase 2 — o recorte começa e termina onde o dedo passou (P0)
- **P0** `S.selecao = { de, ate }` **fracionários** (sem `Math.round`): a faixa `#ldd-selecao` desenhada em `%`
  começa em `de` e termina em `ate` com precisão de segundo.
- **P0** A regra que **não** muda: o **bordo manda blocos de 60 s**. A marcação no segundo é o que o cliente vê;
  o arquivo que o terra junta continua sendo o dos blocos que **cobrem** a marcação — o `pedirIntervalo` passa a
  derivar os blocos da marcação fracionária (início pelo bloco que contém `de`, fim pelo que contém `ate`) em vez
  de minutos já arredondados. Nada muda no protocolo do bordo.
- **P1** O rótulo do trecho marcado (`assistir o trecho (N min)`) mostra a duração com segundos quando < 1 min.

### Fase 3 — a fita firme: o gesto nunca cai fora da trilha (P0)
- **P0** Abrir o trecho **não move a fita**: o palco do player passa a ter **altura reservada** (o cartão existe
  desde o início, com o estado vazio "escolha um trecho na fita"; o vídeo aparece dentro dele). Assim abrir o
  trecho **não** empurra a fita e o `top` da `#ldd-trilha` fica **igual** antes e depois (delta = 0).
- **P0** Alternativa se a altura reservada não couber (o dono cobrou espaço para o player na 017): a fita e a
  barra de ações ficam **fixas na base** da tela de Gravações (não descem com o player). **Decisão D-1 abaixo.**
- **P1** Durante o arrasto, nada na tela muda de tamanho: nenhum pedido, nenhuma barra nova nasce no meio do gesto.

### Fase 4 — a prova (P0)
- **P0** Prova nova `tests/e2e-a-agulha-e-a-selecao-da-fita.py`, **vermelha antes** e verde depois:
  1. **a agulha no clique**: para x em 10/30/50/70/90 % do campo, a **agulha desenhada fica a ≤ 4 px** do x
     clicado — no zoom de **20 min** e no de **1 min** (1366×768 e 1920×1080);
  2. **o recorte no arrasto**: as bordas da `#ldd-selecao` a **≤ 4 px** de x1 e x2 (hoje nem marca);
  3. **a fita firme**: o `top` da `#ldd-trilha` é o mesmo antes e depois de um clique que abre o trecho
     (delta = 0 px) e o arrasto seguinte **marca** a seleção;
  4. **o que já funciona não regride**: a agulha ainda acompanha o vídeo e o `hh:mm:ss` anda (feature 007).
- **P0** A **regressão inteira (94 provas)** fecha verde; nenhuma prova antiga é afrouxada.
- **P0** O mesmo defeito preso à SPEC↔CODE↔TEST: a prova aponta para as linhas que causavam (l. 1452/1453/1481)
  e para as que passam a valer.

### Fase 5 — a publicação e a conferência do dono (P0)
- **P0** Bump para **0.52.0**, deploy na VPS, build do exe e `bash tools/publicar-releases.sh` (release
  `v0.52.0`), com o sha256 local == digest do asset.
- **P0** O dono abre a tela de Gravações, clica na fita e arrasta o recorte — a conferência dele fecha a rodada.

---

## Decisão (D-1) — como manter a fita firme

- **(A) RECOMENDADA:** o cartão do player tem **altura reservada** desde o início (com o estado vazio quando não
  há trecho). Abrir o trecho **não muda o layout**; a fita fica no mesmo lugar. Mantém o espaço do player que a
  017 conquistou e é a menor mudança.
- **(B)** A fita e a barra de ações ficam **fixas na base** (sticky). O player cresce sem mover a fita, mas a
  fita deixa de acompanhar o cartão em telas baixas.

**Padrão = (A)**; se o dono preferir (B), é uma linha de CSS.

---

## O que NÃO muda
- O app de captura **segue congelado** (só o lado terra muda).
- A janela congelada no `pointerdown` (`S.janelaIni`, prova 015) continua — é ela que segura a fita durante o
  arrasto.
- O protocolo do bordo (blocos de 60 s) e a regra do DVR ("clique = levar o cursor e assistir dali") ficam
  iguais.
- A banda do HD e o "ninguém acompanhando" da 0.51.0 (018) não são tocados.
