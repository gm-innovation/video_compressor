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

## Fase 3 — o RELATÓRIO

- **P0** `_reversa_forward/066-*/audit/cross-check.md`: cada achado com **ID, severidade e evidência**
  (`arquivo:linha` ou medição de runtime); achado que afirma **causa de runtime sem medição de runtime** entra
  marcado como **INFERÊNCIA** (a lição da 065: a inferência do A001 foi refutada pela medição).
- **P1** Cruzar o achado com o que a suíte JÁ cobria: o que passou verde e mesmo assim é defeito é **lacuna de prova**.
- **P2** Anexar os artefatos brutos (logs, JSON do `/v3/paths/list`, capturas) em `audit/`.

## Fase 4 — as CORREÇÕES

**Defeitos CONFIRMADOS** (medidos em 15/12/2026: repetiram vermelho na re-rodada — não é flake; fonte
`scratch/066/fase1-vermelhos.txt` + `audit/cross-check.md`):

| ID | Defeito (a saída da própria prova) | Prio | O que a correção tem de fechar |
|---|---|---|---|
| **A004** | `tests/e2e-hd-do-radar-cliente-pede-trecho.py` — *"a gravacao continua encheu o HD (0 bloco(s)) sem ninguem pedir"* (repetiu, 95 s) | **P0** | o HD do cliente não pode ser consumido **sem pedido**; provar pelo caminho do pedido (`/api/hd/pedir`) e pelo `e2e-...-cliente-pede-trecho.py` verde |
| **A003** | `tests/e2e-gravacoes-por-embarcacao.py` — *"C. a nota do dia lista as embarcacoes somadas"* + *"D. a faixa diz o nome da embarcacao escolhida [[]]"* (repetiu, 59 s) | **P1** | a nota do dia e o nome da embarcação na faixa saem com o dado da embarcação escolhida |
| **A005** | `tests/e2e-tela-cheia-e-pausa.py` — *"a CONTAGEM aparece no destaque; e ela ANDA"* (repetiu, 11 s) | **P1** | o contador do destaque aparece e acompanha o tick (não fica congelado) |

**NÃO viraram defeito — medir antes do patch:** **A001** (`e2e-a-agulha-onde-eu-clico`) é **prova congelada** (a
sonda de 15/12 provou que o app já move a agulha e abre o bloco clicado, como o dono pediu); **A002**
(`e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho`) é a gêmea de A001 e a **mesma regra congelada** — entra na
sonda funcional da Fase 2 antes de virar patch. **A006** era flake do driver (`VERDE` na re-rodada).

- **P0** Cada defeito acima corrigido na mesma rodada, com a **prova vermelha antes** (o código
  antigo rodando a prova) e a suíte comparada contra o `HEAD`.
- **P0** O gate do Reversa: `ground/`, `tests/` e `app/` estão fora das pastas Reversa
  (`allowLegacyEdits: false`) — a liberação é do dono; sem ela nada é aplicado (a lição da 064).
- **P1** Correção cirúrgica: patch mínimo e revisável, sem reescrever o que funciona.
- **P2** O que não for defeito (comportamento querido) vira nota no relatório, **não** vira patch.

## Fase 5 — o RE-TESTE e o fechamento

- **P0** A suíte da Fase 1 rodada de novo **inteira**: nenhum verde de antes pode virar vermelho.
- **P0** O **teste do dono** no `/app` — é ele que fecha a rodada (regra de versão do Reversa); sem release antes.
- **P1** A comparação do mapa antes × depois, prova por prova.
- **P2** O sync para `_reversa_sdd/addenda/066-*.md` e o registro dos achados que sobrarem.
