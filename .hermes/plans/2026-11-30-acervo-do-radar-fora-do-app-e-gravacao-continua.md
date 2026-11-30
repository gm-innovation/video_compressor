# Plano — o acervo do radar não pode se perder e a tela de Gravações precisa ser contínua

**Data:** 30/11/2026 · **Rodada proposta:** 0.35.0 · **Repo:** `lecsor-pipeline-video` (branch `main`)
**Estado:** AGUARDANDO APROVAÇÃO (nada implementado)
**Reversa (método padrão, ordem do dono):** as D1–D4 abaixo foram levadas para o pipeline forward —
feature `002-acervo-do-radar-fora-do-app`, estágio `requirements` (3 `[DÚVIDA]`), artefato em
`_reversa_forward/002-acervo-do-radar-fora-do-app/requirements.md`. Este arquivo passa a ser o apontador
do gate `.hermes/plans`, não o plano final.

---

## 1. O que o dono pediu (verbatim)

> "no cliente, gravações, não quero por blocos, preciso que seja contínuo, e onde estão as gravações anteriores?
> ficou o final de semana inteiro gravando e não posso ver nada"

Dois pedidos: **(a)** a gravação/acervo tem de ser contínua (não em blocos de 1 minuto) e **(b)** onde estão as
gravações anteriores.

## 2. O que foi MEDIDO (30/11/2026, banco real da VPS, `saude_bordo` e `hd_pedidos`)

| # | Medida | Valor medido |
|---|--------|--------------|
| M1 | O fim de semana FOI gravado | o bordo chegou a **3.998 blocos**, de **27/11 16:25:10** a **30/11 10:46** (≈ 66 h) |
| M2 | O acervo foi **APAGADO às 10:46:51 de hoje** | `blocos 3.998 → 3`, `mais_antigo 27/11T16:25 → 30/11T10:46` — junto com a subida do app **0.30.0 → 0.31.0** |
| M3 | Foi **apagado de novo às 13:13:07 de hoje** | `blocos 148 → 2`, `mais_antigo 10:46 → 13:13` — junto com a subida do app **0.31.0 → 0.34.0** |
| M4 | Onde o bordo grava | `C:\Users\HAVOX\AppData\Local\Programs\LECSOR\resources\servidor\ground\hd` — **DENTRO da pasta do aplicativo** |
| M5 | O disco do bordo | 254 GB, 206 GB livres (não foi o anel de disco, `manter_anel`) |
| M6 | Os blocos de hoje 13:12:51→13:21 abrem | pedidos `enviado`, ~11,2 MB cada (o app do bordo já é 0.34.0) |
| M7 | Os blocos das 11:00/11:29/11:30 NÃO abrem | o terra já responde: *"o bloco foi gravado sem SPS/PPS (versao anterior a 0.32.0): o player nao abre"* |
| M8 | O catálogo que a tela do cliente lê | no máximo **500 blocos** por câmera (~8 h): bordo `blocos()[-500:]` (`agente_de_ordens.py:443`) e terra `[-500:]` (`api.py:859`) |

**Resposta à pergunta "onde estão as gravações anteriores?":** elas existiram (3.998 blocos, o fim de semana
inteiro) e **foram apagadas pela instalação do app no bordo, hoje às 10:46:51** — e de novo às 13:13.

## 3. A causa-raiz (uma só, e é nossa)

**C1 — o acervo mora dentro da pasta do aplicativo.** Sem escolha de disco, o padrão de `diretorio()`
(`ground/gravacao_continua.py:384-392`) é `RAIZ/ground/hd` = `resources\servidor\ground\hd`. O instalador
NSIS (electron-builder) **roda o desinstalador anterior e apaga `$INSTDIR`** a cada instalação/atualização —
leva o acervo junto. O mesmo mecanismo já tinha sido medido em **27/11/2026** para a *escolha* do disco
(comentário em `gravacao_continua.py:376-382`: *"a ATUALIZACAO a apagaria"*); a escolha foi movida para
`%APPDATA%\LECSOR\hd-escolha.json`, mas **o acervo ficou para trás**.

Prova da data: `saude_bordo` (bordo `DESKTOP-78DSH57`, acervo `mais_antigo`):
`27/11 13:20 → 16:25 → 30/11 10:46 → 13:13` — **cada troca casa com uma troca de versão do app**.

**C2 — a tela só vê a cauda.** O catálogo publicado carrega no máximo 500 blocos (~8 h) e a lista é cortada
em dois pontos (bordo e terra). O acervo do fim de semana (>3.900 blocos) nunca caberia.

## 4. As fases (proposta)

### Fase 1 (P0) — o acervo não pode morar dentro do aplicativo
- O padrão de `diretorio()` passa a ser um lugar **FIXO, fora do pacote**: `%PROGRAMDATA%\LECSOR\hd`
  (mesma ideia de `LECSOR_BANCO`/`LECSOR_HD_CONFIG`, que já moram em `%APPDATA%` — `desktop/main.js:32,36`).
- A escolha do admin (`LECSOR_HD_DIR` / `hd-escolha.json`) continua **vence** o padrão.
- **Migração na primeira subida**: se houver acervo na pasta antiga do pacote, ele é movido para a pasta nova
  (nada se perde) — e o `resumo()` diz que migrou.
- O instalador **não toca** nessa pasta.
- **P1 (junto):** a tela de Gravações do cliente mostra "o acervo começa em X" (o buraco fica explícito).

### Fase 2 (P0) — o cliente vê o acervo INTEIRO
- O bordo publica o acervo **completo** (ou um **índice por dia**: data + nº de blocos + primeiro/último), não
  a cauda de 500; o terra guarda o índice inteiro (`api.py:859` deixa de cortar em 500 / 200.000 chars).
- A linha do tempo passa a navegar **por dia** com o que existe de verdade no HD (hoje o seletor de dia só
  mostra o que está na cauda).
- **Prova:** um acervo de 2 dias no bordo → a tela do cliente mostra os blocos do 1º dia.

### Fase 3 (P1) — a gravação CONTÍNUA na tela (o pedido "não quero por blocos")
- O player do cliente **encadeia** os blocos do intervalo (ao terminar o minuto, puxa o próximo) — a tela
  deixa de depender de clique-a-clique para assistir.
- **Baixar o intervalo** gera **um** arquivo contínuo (o terra junta os blocos do intervalo pedido).
- **Prova:** o cliente escolhe 10 minutos e o `<video>` toca os 10 sem clique.

### Fase 4 (P2) — o cliente entende o buraco e o bordo avisa
- O catálogo leva `acervo_comeca_em`; a tela escreve "o HD tem gravação de X até agora".
- Se o bordo ficar sem gravar (ou apagar bloco), o código do motivo sobe no catálogo (hoje o `bloco_ilegivel`
  já subiu na 0.34.0 — a mesma ideia).

## 5. Decisões que preciso fechar com o dono

- **D1.** O acervo vai para `%PROGRAMDATA%\LECSOR\hd` como padrão (**recomendo**) ou o admin é obrigado a
  escolher um disco na primeira subida?
- **D2.** O catálogo leva o acervo **inteiro** (mais pesado, some navegação) ou um **índice por dia** com a
  lista do dia sob demanda (**recomendo**)?
- **D3.** "Contínuo" = o player **encadeando os blocos** na própria tela de Gravações (**recomendo**) ou uma
  tela nova "assistir"?
- **D4.** Retenção: o que sai é só o **anel** (disco cheio/cota) ou o dono quer um **prazo** (ex.: 30 dias) por
  cima do anel?

## 6. O que este plano NÃO faz

- Não mexe na regra J5 ("só mantém na VPS o que for gravado; ao sair da tela, o gravado em terra é apagado").
- Não muda o escopo do DVR/NVR (só radar de óleo + FLIR).
- Não conserta os blocos gravados antes da 0.32.0 (sem SPS/PPS não tem conserto — já medido).
- Não recupera os 3.998 blocos apagados hoje: **os arquivos não existem mais.**
