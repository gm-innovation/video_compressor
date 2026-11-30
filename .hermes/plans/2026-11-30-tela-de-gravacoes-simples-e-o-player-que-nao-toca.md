# Plano — a tela de Gravações simples (só a linha do tempo) e o player que ainda não toca

**Pedido do dono (30/11/2026, com a tela aberta):** *"isso está muito confuso, não precisa também dessa
lista no bloco abaixo 'Gravado a bordo...', e o player continua não funcionando"*.

**Rodada:** 0.34.0 · **Repo:** `lecsor-pipeline-video` · **Método:** Reversa (prova vermelha antes)

---

## 1. O que eu já medi (sem chute) — antes de propor qualquer coisa

**1.1 A tela tem TRÊS navegações para a mesma coisa** (medido no `app/index.html` e no `app/app.js`):

| # | O que é | Onde |
|---|---------|------|
| a | a barra de filtro `de … até …` + os atalhos (`últimos 30 min`, `últimas 2 h`, `hoje`, `ontem`) + o texto `81 trecho(s) · 833.0 MB · de … até …` | `#hd-filtro` (`index.html:75-98`) |
| b | a **linha do tempo** nova (dia + minutos) | `#hd-linha-do-dia` |
| c | a **tabela** "Gravado a bordo · Radar de óleo (HD)" — a lista que o dono mandou tirar | `blocoDoHd()` → `blocosEmPalco()` (`app.js:1328-1340`) |

A (c) é o que o dono apontou; (a) é o que sobra de redundante (o dia já se escolhe na linha do tempo, e o
"de/até" não diz nada novo).

**1.2 O player não toca por causa do ARQUIVO — e o arquivo NÃO tem conserto.** Medido nos 5 trechos que o
lado terra recebeu e ainda estão em disco na VPS
(`/opt/pipeline/app/ground/gravacoes/hd/`):

```
193f193b47243eb0-bloco-20261130-104800.mp4   3.407.900 B   avcC: 8 bytes (VAZIA)   ffprobe: "No start code is found"
51e5d44874d8012d-bloco-20261130-104630.mp4     278.246 B   avcC: 8 bytes (VAZIA)   ffprobe: "No start code is found"
6d66a8abb9ddc068-bloco-20261130-105100.mp4   2.621.468 B   avcC: 8 bytes (VAZIA)   ffprobe: "No start code is found"
94f7269e453cec7d-bloco-20261130-104635.mp4   4.671.599 B   avcC: 8 bytes (VAZIA)   ffprobe: "No start code is found"
fcd2b6241fede502-bloco-20261130-104625.mp4     201.347 B   avcC: 8 bytes (VAZIA)   ffprobe: "No start code is found"
```

O próprio `api._trecho_inteiro()` do 0.33.0, rodado nesses arquivos na VPS, responde o mesmo que a tela
mostrou ao dono: *"o bloco foi gravado sem SPS/PPS (versão anterior a 0.32.0): o player não abre"*. **A
recusa está certa.**

**1.3 Por que o bloco continua sem SPS/PPS se a correção saiu na 0.32.0:** a correção é no **app de captura**
(`-flags +global_header`), e o app **instalado no PC de captura é anterior**. Medido:

- o catálogo que o bordo publica traz o diretório `C:\Users\HAVOX\AppData\Local\Programs\LECSOR\resources\servidor\ground\hd`
  — é um app **instalado** (`Programs\LECSOR`), de 30/11 10:46 até agora, 84 blocos;
- `C:\Users\EngenhariaGoogleMari\AppData\Local\Programs\LECSOR\resources\servidor\` (a instalação desta
  máquina) tem **0** ocorrências de `global_header` e `VERSION` vazio → instalação velha.

**1.4 O trecho ANTIGO é irrecuperável (tentado, não é opinião):** o `ffmpeg` extrai o H.264 cru com
`-bsf:v h264_mp4toannexb` e o resultado **não decodifica** (`non-existing PPS 34 referenced` / `no frame!`);
o remux não gera arquivo (`moov atom not found`). Isto é: **o SPS/PPS não está no arquivo em lugar nenhum.**
Não há o que o lado terra (nem o bordo) remende. O que existe de errado está dentro do arquivo já gravado.

---

## 2. Fase 1 — a tela vira UM caminho só (o DVR/NVR)  · **P0**  · *a que dói menos e resolve o "confuso"*

**P0 — tirar a barra `de … até …` inteira** (`#hd-filtro`), menos o **dia**: fica **um seletor de dia** no
cabeçalho da linha do tempo (`‹ 30/11/2026 ›`, com o campo de data nativo quando o operador quiser pular
longe). Saem: os 6 campos `de/até`, os 4 atalhos e o texto `81 trecho(s) · 833.0 MB · de … até …` (essa
informação passa para o cabeçalho da linha do tempo, em uma linha).

**P1 — o cabeçalho da linha do tempo já diz tudo**: `30/11/2026 · 84 minutos gravados · gravando agora`.

**P2 —** atalhos de dia (`hoje`, `ontem`) só como dois botões no cabeçalho, se o dono quiser (hoje eu
deixaria fora: um calendário basta).

**Aceite:** abrir "Gravações" mostra **uma** navegação (o dia + a hora + os minutos) e **um** player.
Nada de "de/até", nada de lista.

## 3. Fase 2 — a lista "Gravado a bordo" sai  · **P0**  · *o pedido direto do dono*

**P0 —** a tela de Gravações deixa de montar `blocoDoHd()` (a tabela) em `blocosEmPalco()` — a linha do
tempo passa a ser **o** conteúdo. O que a tabela mostrava que ainda importa (bloco com o horário, tamanho)
já está na faixa: os minutos gravados têm `title` com o arquivo e o tamanho.

**P1 —** a tabela "Gravado em terra" (`blocoDeTerra()`) **FICA**: o dono respondeu que esta tela mostra
*"apenas gravações feitas pelo cliente"* (30/11/2026). Ela passa a se chamar só **"Suas gravações"** (as
que o cliente fez no ao vivo) e vai **abaixo** do player, com o título e a origem explícitos — separando
de vez o acervo do radar (a faixa, em cima) do que o próprio cliente gravou (a lista, embaixo).

**P2 —** o vazio: sem nada gravado, a faixa diz o motivo (o `motivo` que o bordo publica, ex.: *"nenhuma
câmera está marcada como 'radar de óleo'"*) em vez de uma tabela vazia.

**Aceite:** nenhuma `<table>` na tela de Gravações; a faixa e o player são a tela.

## 4. Fase 3 — o player  · **P0** (o conserto real) + **P1** (o aviso) + **P2** (o remendo)

**P0 — o bordo tem de estar com o app corrigido.** Os blocos que estão no disco do bordo nasceram sem
SPS/PPS e **não têm conserto** (§1.4). A entrega é: **instalar o instalador novo no PC de captura** e
conferir, com um bloco **novo**, que o player toca. Enquanto isso não acontece, o player **não tem como
funcionar** — e é isso que a tela está dizendo.
- *Como provar que passou a funcionar:* um bloco gravado **depois** da instalação, com o `avcC` > 8 bytes,
  tocando na tela (a prova que já existe: `tests/e2e-dvr-linha-do-tempo.py` + `tests/test-bloco-do-bordo-toca.py`).

**P1 — o BORDO avisa sozinho que está gravando bloco ilegível** (é o que faltou para o dono não descobrir
pela tela do cliente). Ao FECHAR cada bloco, o bordo confere o `avcC` do arquivo que acabou de gravar; se
estiver vazio (8 bytes), publica na saúde dele: *"estou gravando blocos que não abrem (app de captura
desatualizado) — atualize o instalador"*. O admin vê isso no painel **antes** do cliente.
- *Reversa:* prova vermelha com um bloco sem SPS/PPS gerado na bancada (o controle do
  `tests/test-bloco-do-bordo-toca.py` já produz um) → o aviso tem de aparecer; com o bloco bom, não.

**P2 — o terra não deixa o cliente num beco:** hoje o erro é uma tarja vermelha e o botão "pedir de novo"
(que vai falhar de novo). Passa a dizer o que fazer: *"este trecho é anterior à correção; os próximos já
tocam"* — e o "pedir de novo" só aparece enquanto houver chance real (bloco novo).

**Aceite:** com o app novo no bordo, o minuto gravado abre e toca; com app velho, a tela **explica** e o
admin é avisado no painel.

## 5. Fase 4 — prova, documentação e publicação  · **P1**

- **P0 —** regressão verde com uma prova de tela nova: em "Gravações" **não existe** `<table>`, existe a
  faixa, e o player abre um bloco **bom** (a prova monta um bloco bom de verdade, do jeito que o app monta).
- **P1 —** a prova de tela do 0.33.0 (`tests/e2e-dvr-linha-do-tempo.py`) cobre o dia/hora/minuto e continua
  verde; ajustar o que a Fase 1 tirou.
- **P1 —** nota no vault + `references/` da skill do pipeline; E2E de atualização verde.
- **P2 —** bump, instalador, release, deploy do terra e push.

---

## 6. Decisões FECHADAS com o dono (30/11/2026)

- **D1 — o seletor de dia na faixa substitui a barra `de/até`.** → **SIM.** *(dono: "Sim, sai a barra de/até inteira")*
- **D2 — a tabela "Gravado em terra".** → **FICA, e esta tela mostra "apenas gravações feitas pelo
  cliente"** (dono). Traduzido para a tela: sai a lista **"Gravado a bordo"** (Fase 2 P0) e fica a lista do
  que o cliente gravou, abaixo do player, com o nome explícito **"Suas gravações"** (Fase 2 P1).
- **D3 — os blocos antigos sem SPS/PPS.** → o dono confirmou o que a medição achou: *"ainda não instalei a
  versão nova no PC de captura, pode ser isso"*. **A entrega é instalar o instalador novo no PC de captura;
  os blocos já gravados estão perdidos (§1.4).**
- **D4 — o bordo avisa sozinho.** → **SIM**, entra nesta rodada (Fase 3 P1).

## 6.1 O que falta para o dono dizer "aprovado"

Nada de conteúdo em aberto — o plano está fechado nas 4 decisões. **Aguardando só o "aprovado".**

---

## 7. O que este plano NÃO faz

- não conserta bloco antigo (não há como — §1.4);
- não mexe em câmera comum (o DVR/NVR é só radar de óleo + FLIR, decisão do dono);
- não muda o canal terra↔bordo (o bordo continua só enviando).
