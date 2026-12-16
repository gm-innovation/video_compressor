# 066 — roadmap (o plano por fases)

**Estágio:** `plan`. **Antecessor:** 065 (pausada). **Regra do Reversa:** nenhuma linha de código antes do
**"aprovado"** do dono. **Sem bump/release:** a rodada fecha com o teste do dono.

## Fase 1 — a SUÍTE da tela rodada INTEIRA, contra a instalação real

- **P0** Rodar as 22 provas de tela (`tests/e2e-*` da área de Gravações/HD/player/fita/agulha) e os 8 unit
  dedicados, contra `/app` na VPS `:8085`, no papel **cliente** (D1).
- **P0** Emitir o mapa **verde/vermelho por prova** e classificar **cada vermelho**: *da rodada* (muda com o
  `git stash`) ou *pré-existente* (idêntico no `HEAD` `d3a1de5..cd5fb6a`) — comparação **linha a linha**, não por
  contagem (a lição dos avulsos: contagem igual esconde troca de nome).
- **P1** Medir e fechar a **D2** (o custo real dos pedidos de HD no ambiente de produção): nº de pedidos, o
  `estado` de cada um, e o consumo medido no bordo.
- **P2** Registrar na rodada o tempo de cada prova e as que estouram o limite (a suíte já estourou 420 s antes).

## Fase 2 — a MEDIÇÃO funcional dos cinco blocos da emenda, no papel cliente

- **P0** **Seleção do trecho**: o clique e o arraste marcam no **segundo** (não no minuto) — provar com o clique
  em segundo ímpar e a leitura de `S.cursor`/`minutosDaSelecao` (`app/app.js:1201/:1458/:1535`).
- **P0** **O download**: o link só sai com o arquivo **em terra**; sem ele, 404 "trecho não está pronto em terra"
  (`app/app.js:637/:2295/:2496`; `ground/api.py:5356/:5371/:7641`).
- **P0** **A agulha**: cai ONDE se clica e **não é sobrescrita** pelo desenho do vídeo (`app/app.js:1413/:1310/:1545`).
- **P0** **O início da reprodução**: o play puxa do bordo pelo `/api/hd/tocar` e o player **se recupera** do erro
  (`app/app.js:1753/:1659/:902`).
- **P1** **O fim do trecho (o `até`)**: fecha no `até` certo e o marcador do "agora" não invade (`app/app.js:1444-1483/:1462`).
- **P2** A varredura visual (tela cheia, caber na tela, o piscar) — como sintoma, não como prova principal.

**Blocos que a Fase 2 passou a ter de medir (revisão do Muse, 16/12/2026):**

- **P0** **Troca de embarcação/câmera/dia/zoom sem perder a seleção e o player** (o estado tem de sobreviver à troca).
- **P0** **Dia/fuso e meia-noite**: o bloco que cruza a virada do dia e o fuso do dono (`test-o-fuso-do-bloco-e-do-dono.py`).
- **P0** **Pedido em erro / expirado / repetido**: os três estados do `/api/hd/pedir` (não só o caminho feliz).
- **P1** **Download parcial** e **bloco ilegível**: o que a tela faz quando o arquivo não fecha / não abre.
- **P1** **Isolamento de permissão no PEDIDO** (não só na lista): o cliente não pode pedir bloco de embarcação que não é dele.
- **P1** **Refresh no meio do download**: o link do trecho sobrevive ao recarregar a tela.
- **P1** O **custo real do pedido** medido junto (= T003: nº de pedidos, `estado` de cada um, consumo no bordo).

## Fase 3 — o RELATÓRIO

- **P0** `_reversa_forward/066-*/audit/cross-check.md`: cada achado com **ID, severidade e evidência**
  (`arquivo:linha` ou medição de runtime); achado que afirma **causa de runtime sem medição de runtime** entra
  marcado como **INFERÊNCIA** (a lição da 065: a inferência do A001 foi refutada pela medição).
- **P1** Cruzar o achado com o que a suíte JÁ cobria: o que passou verde e mesmo assim é defeito é **lacuna de prova**.
- **P2** Anexar os artefatos brutos (logs, JSON do `/v3/paths/list`, capturas) em `audit/`.

## Fase 4 — as CORREÇÕES

**Defeitos CONFIRMADOS** (medidos em 15/12/2026: repetiram vermelho na re-rodada — não é flake; fonte
`scratch/066/fase1-vermelhos.txt` + `audit/cross-check.md`; reclassificados pela revisão do Muse de 16/12):

| ID | Defeito (a saída da própria prova) | Prio | O que a correção tem de fechar |
|---|---|---|---|
| **A003** | `tests/e2e-gravacoes-por-embarcacao.py` — *"C. a nota do dia lista as embarcacoes somadas [nenhum minuto gravado neste dia · o HD do barco tem 9 bloco(s)]"* + *"D. a faixa diz o nome da embarcacao escolhida [[]]"* (repetiu, 59 s) | **P1** | **CONFIRMADO 16/12/2026 — prova podre por DATA FIXA, NÃO defeito de produto, e JÁ CONSERTADA no `tests/`:** a sonda instrumentada (`probe_a003.py`) leu, com **12 blocos no catálogo**, `dia`=`diaEscolhido`=**2026-12-16** (hoje) e a fita com **0 faixa em C, D e G** — a checagem G não lê a fita (lê `S.hd.catalogos`+nomes, `tests/e2e-gravacoes-por-embarcacao.py:346-349`), então verde dela não contradiz nada. O fixture publica `inicio="2026-12-10T…Z"` **fixo** (`:156`, escrito na rodada 054, quando 10/12 era hoje) e a tela filtra pelo dia do campo (`app/app.js:1252`/`:1060`) → `blocosDoDia(hoje)` = 0. **Conserto feito** (`import datetime` + `hoje = datetime.date.today().isoformat()`) e a prova de verdade saiu de **3 falhas de 30** para **30 checagens ok**; EM ABERTO só se o produto deveria pular para o dia do acervo quando hoje está vazio (fixture traz `indice: []`) |
| **A005** | `tests/e2e-tela-cheia-e-pausa.py` — *"a CONTAGEM aparece no destaque; e ela ANDA"* (repetiu, 11 s) | **P1** | **defeito de verdade** (a regra é do dono, de 25/11 — não é regra congelada): o contador do destaque tem de aparecer e andar com o tick |

**A004 — leitura INVERTIDA, e há prova congelada (entra na sonda, não no patch):** o texto *"a gravacao continua
encheu o HD (0 bloco(s)) sem ninguem pedir"* é a **frase de SUCESSO** da prova — ela exige **≥2 blocos em 90 s**
(`tests/e2e-hd-do-radar-cliente-pede-trecho.py:203`, `exigir(espera(lambda: len(list(hd.glob("bloco-*.mp4"))) >= 2, 90.0), ...)`)
e falhou com **0**. **Não há medição de consumo sem pedido** — nem no terra, nem na tela — e o HD **não** encheu no
harness. Causa provável de **prova congelada:** a prova usa `LECSOR_HD_CAMERA=radar-01` (`:185`/`:197`) e lê
`bloco-*.mp4` na **raiz** do HD (`:203`), mas `pasta_dos_blocos()` (`ground/gravacao_continua.py:950-959`) só grava na
pasta **plana** para a câmera interna **`radar`** (`CAMERA_PADRAO`, `:77`) — `radar-01` vai para `blocos/radar-01/`.
O glob lê **0 para sempre**, mesmo gravando. **MEDIDO em 16/12/2026 (~15:26) — CONFIRMADO:** a prova rodou, o
catálogo do cliente viu **16 blocos** e os arquivos nasceram em `hd/blocos/radar-01/bloco-*.mp4` (17 arquivos), com a
**raiz do HD vazia**. **A004 é prova congelada** — o conserto é no `tests/` (o glob/prova), **não** no produto
(`audit/A004-sonda-20261216.txt`).

**Também na sonda (sem patch antes):** **A001** (`e2e-a-agulha-onde-eu-clico`) é **prova congelada** medida (a sonda
de 15/12 deu `clique B esperado=1070.000 | cursor depois=1070.000` — o app já move a agulha e abre o bloco clicado);
**A002** (`e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho`) é a gêmea de A001 e entra na mesma sonda. **A006** era
flake do driver (`VERDE` na re-rodada).

- **P0** Cada defeito acima corrigido na mesma rodada, com a **prova vermelha antes** (o código
  antigo rodando a prova) e a suíte comparada contra o `HEAD`.
- **P0** O gate do Reversa — **medido em 16/12/2026:** `.reversa/reversa-config.json` tem
  **`allowLegacyEdits: true`** (no working tree E em `origin/main` — o texto anterior deste roadmap dizia
  `false`, estava errado) e o `allowedPaths` lista **5 caminhos** (`ground/agente_de_ordens.py`,
  `ground/ingestao.py` e os 3 testes dos bugs). **`app/app.js` e `ground/gravacao_continua.py` NÃO estão na
  lista** — a liberação é do dono; sem ela nada é aplicado (a lição da 064).
- **P1** Correção cirúrgica: patch mínimo e revisável, sem reescrever o que funciona.
- **P2** O que não for defeito (comportamento querido) vira nota no relatório, **não** vira patch.

## Fase 5 — o RE-TESTE e o fechamento

- **P0** A suíte da Fase 1 rodada de novo **inteira**: nenhum verde de antes pode virar vermelho.
- **P0** O **teste do dono** no `/app` — é ele que fecha a rodada (regra de versão do Reversa); sem release antes.
- **P1** A comparação do mapa antes × depois, prova por prova.
- **P2** O sync para `_reversa_sdd/addenda/066-*.md` e o registro dos achados que sobrarem.
