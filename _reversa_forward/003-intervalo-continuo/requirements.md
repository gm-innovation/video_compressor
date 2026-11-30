# Requisitos: O intervalo contínuo (baixar o período em UM arquivo)

> Identificador: `003-intervalo-continuo`
> Data: `2026-11-30` · Rodada: **0.36.0**
> Origem: fala do dono, com a tela de gravações do cliente aberta (30/11/2026)
> Pipeline: `requirements` → `clarify` → `plan` → `to-do` → `coding` → `audit` → `sync`

## 1. O que foi dito (verbatim)

> *"no cliente, gravações, não quero por blocos, preciso que seja contínuo, e onde estão as gravações
> anteriores? ficou o final de semana inteiro gravando e não posso ver nada"*

O **"onde estão as anteriores"** já foi resolvido pela feature `002` (acervo fora do aplicativo + índice
por dia, publicado na **0.35.0**). Esta feature trata o **"não quero por blocos, preciso que seja
contínuo"**.

## 2. Problema (medido)

O acervo do bordo é feito de **blocos de 60 s** (`LECSOR_BLOCO_SEGUNDOS = 60`). Na tela do cliente, cada
minuto da fita é UM pedido ao bordo (`POST /api/hd/pedir`) e cada trecho é UM MP4 de ~60 s. Para ver
10 minutos, o cliente precisa de **10 pedidos** e recebe **10 arquivos**. A fala do dono é o oposto disso:
ele quer **pedir o período e receber UM arquivo**.

Medido no banco real (`hd_pedidos`, bordo `DESKTOP-78DSH57`) e no código:
- `ground/api.py` — já existem `pedir_trecho_do_hd` / `guardar_trecho_do_hd` / `/api/hd/pedir` (um bloco
  por pedido) e `hd_dir()`; **não existe** nada que peça um intervalo nem que junte trechos.
- O catálogo que o bordo publica já lista **todos** os blocos do dia (com o `indice` da `002`), o que
  permite ao terra saber quais blocos caem em `[de, de+minutos)` **sem** pedir nada ao bordo.

## 3. Objetivo

O cliente escolhe **um minuto de início e uma duração** (5/10/15/30/60 min) na tela de Gravações e recebe
**UM arquivo** com o período inteiro — e, enquanto os trechos não chegam, a tela diz **quantos minutos
já chegaram** ("3 de 10").

## 4. Requisitos funcionais

| ID | Requisito | Verificação |
|----|-----------|-------------|
| RF-01 | O terra calcula, a partir do **catálogo** que já tem, quais blocos caem em `[de, de+minutos)` | `_blocos_do_intervalo()` · prova 1 |
| RF-02 | O terra pede cada bloco do intervalo ao bordo pelo **canal que já existe** (`hd_pedidos`) | `pedir_trecho_do_hd` · prova 2 |
| RF-03 | Quando **todos** os trechos chegam, o terra os **junta num MP4 só** e o cliente baixa UM arquivo | `_juntar_intervalo()` · prova 2 (ffprobe) |
| RF-04 | **Faltando** um trecho, o intervalo **diz** o que faltou — nunca vira um arquivo furado em silêncio | prova 3 |
| RF-05 | A tela acompanha sozinha ("N de M minutos chegaram") até o arquivo ficar pronto | `atualizarIntervalo()` · e2e §9 |
| RF-06 | O intervalo tem **teto** (`INTERVALO_MAX_MINUTOS = 120`) e o limite é dito | prova 4 |
| RF-07 | **Nenhuma porta nova em campo**: o bordo é acionado pelo mesmo canal de pedidos | auditoria do canal · prova 2 |
| RF-08 | Reprocessar o mesmo intervalo **não repede** os blocos já pedidos (`idempotente`) | `intervalo_do_hd` · prova 2 (2ª chamada) |

## 5. Requisitos não funcionais

| ID | Requisito |
|----|-----------|
| RN-01 | O terra **nunca** abre conexão para o bordo (a regra do produto é preservada: o bordo consulta a fila) |
| RN-02 | A junção é feita **no terra** (`ffmpeg -f concat -c copy`), sem recodificar (rápido, sem perda) |
| RN-03 | O arquivo juntado fica em `hd_dir()/intervalos/<chave>.mp4`, com cache por `chave` |
| RN-04 | A `chave` (`camera_id|de|minutos`) é estável — repetir a chamada reaproveita o mesmo arquivo |
| RN-05 | Credencial de câmera nunca circula: o intervalo usa dia/hora/arquivo — nenhum IP ou senha |
| RN-06 | O bordo **não** muda em nada: continua entregando um bloco por pedido (fila atual) |

## 6. Fora de escopo (declarado)

| Item | Por quê |
|------|---------|
| **Gravar** o vídeo contínuo num arquivo único no bordo | o bloco de 60 s continua sendo a unidade de gravação; "contínuo" aqui é a **leitura** (o cliente vê o período sem fatiar) |
| Miniaturas na fita | herdado da `001`/`002` (Fase 4 P2) |
| Lista de blocos de um dia **antigo** sob demanda | herdado da `002` (B-01) |
| Recuperar os 3.998 blocos apagados em 30/11/2026 | os arquivos não existem mais |

## 7. Dúvidas abertas

| ID | Dúvida | Fechamento |
|----|--------|------------|
| D-01 | O intervalo começa no minuto da **hora cheia** ou no **primeiro bloco gravado** da hora? | **FECHADA (derivada do código):** no primeiro bloco gravado — é o que a fita mostra; a hora cheia cairia num buraco quando a gravação começa depois |
| D-02 | O intervalo deve **esperar** todos os trechos chegarem, ou entregar o que já chegou? | **FECHADA:** espera e **diz** a conta ("N de M"); o arquivo só nasce com o período completo (RF-04) |
| D-03 | Junta **no bordo** ou **no terra**? | **FECHADA:** no terra — o bordo não pode receber ordem (RN-01) e a junção é `-c copy` (barata) |
| D-04 | Qual o teto de um intervalo? | **FECHADA:** 120 minutos (RF-06) |

## 8. Rastreabilidade

- Fala do dono → `RF-01..RF-08` → `roadmap.md` (D-01..D-06) → `actions.md` (A-01..A-12) → provas
  `tests/test-intervalo-continuo.py` + `tests/e2e-pagina-unica-de-gravacoes.py` §9 → regressão
  `RODADA 0.36.0`.
