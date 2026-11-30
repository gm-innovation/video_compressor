# Requirements: Acervo do radar fora do aplicativo e gravação contínua no cliente

> Identificador: `002-acervo-do-radar-fora-do-app`
> Data: `2026-11-30`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O acervo do radar de óleo (e da FLIR) hoje mora DENTRO da pasta do aplicativo instalado no bordo
(`resources/servidor/ground/hd`) e a atualização do app apaga a pasta inteira: o fim de semana inteiro do
bordo de bancada (3.998 blocos, de 27/11 16:25 a 30/11 10:46) foi perdido hoje às 10:46:51 (app 0.30.0→0.31.0)
e de novo às 13:13 (0.31.0→0.34.0). A feature move o acervo para um lugar fixo fora do pacote (nunca tocado
pelo instalador, com migração do que já existe) e faz o catálogo carregar o acervo de verdade — não a cauda de
500 blocos (~8 h) — para o cliente ver e assistir de forma contínua, não bloco a bloco.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `_reversa_sdd/hd/requirements.md#objetivo` | grava full-time o radar em blocos de 60 s com retenção em anel e publica o catálogo ao terra | 🟢 |
| `_reversa_sdd/hd/requirements.md#requisitos-funcionais` | RF1 `bloco-AAAAMMDD-HHMMSS.mp4`; RF2 anel apaga o mais antigo; RF4 publica catálogo | 🟢 |
| `_reversa_sdd/gravacoes/requirements.md#objetivo` | o lado terra só guarda o que já chegou e apaga quando o cliente sai; a trilha fica | 🟢 |
| `_reversa_sdd/architecture.md#containers-e-comunicação` | bordo (`ground/api.py`, `agente_de_ordens`, `gravacao_continua`) e terra; transporte SRT | 🟢 |
| `_reversa_sdd/domain.md#regras-de-negócio-centrais` | o bordo não tem porta aberta; auditoria nunca é apagada; apaga-se o arquivo de vídeo | 🟢 |
| `_reversa_sdd/inventory.md#módulos` | `ground/gravacao_continua.py` é o gravador do radar no bordo | 🟢 |
| `saude_bordo` (banco de produção, medido 30/11/2026) | o bordo `DESKTOP-78DSH57` chegou a 3.998 blocos; `mais_antigo` virou 27/11 16:25 → 30/11 10:46 → 13:13 casando com 0.30.0→0.31.0→0.34.0 | 🟢 |
| `hd_pedidos` (banco de produção, medido 30/11/2026) | pedido de bloco anterior à 0.32.0 devolve `erro` com motivo "gravado sem SPS/PPS"; blocos 0.34.0 abrem (~11 MB) | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Admin (Alexandre) | não perder o acervo quando atualiza o app | instala a versão nova no bordo e o acervo continua lá, intacto |
| Cliente (armador / Petrobras / Ibama) | achar a gravação de qualquer dia do acervo | abre Gravações, escolhe o dia que existe no HD e assiste |
| Cliente | ver de forma contínua | escolhe um intervalo e o vídeo corre sem clique a cada minuto |

## 4. Regras de negócio novas ou alteradas

1. **RN-01:** o acervo do radar mora em pasta **fixa, fora da pasta do aplicativo**, definida por
   `LECSOR_HD_DIR` (padrão novo) e pela escolha do admin em `%APPDATA%\LECSOR\hd-escolha.json` — que vence o
   padrão; o padrão passa a ser `%PROGRAMDATA%\LECSOR\hd`. 🟡
   - Origem no legado: `_reversa_sdd/hd/requirements.md#objetivo` (hoje o padrão é a pasta do pacote)
   - Tipo: alterada
2. **RN-02:** instalar/atualizar o aplicativo **não apaga** o acervo — o instalador não toca a pasta do
   acervo; a escolha do disco continua sobrevivendo em `%APPDATA%`. 🟢
   - Origem no legado: comentário medido em `ground/gravacao_continua.py:376-382` (a escolha foi movida para
     fora do pacote depois da medição de 27/11/2026; o acervo ficou para trás)
   - Tipo: nova
3. **RN-03:** na primeira subida com o acervo antigo ainda dentro do pacote, o app **migra** os blocos para a
   pasta nova (nada se perde) e o `resumo()` registra a migração. 🟡
   - Tipo: nova
4. **RN-04:** o catálogo publicado ao terra passa a descrever o **acervo que existe no HD** (o dia, a
   quantidade de blocos e o intervalo), e não a cauda de 500 blocos. 🟡
   - Origem no legado: `_reversa_sdd/hd/requirements.md#requisitos-funcionais` RF4 (publica o catálogo)
   - Tipo: alterada
5. **RN-05:** o cliente assiste de forma **contínua** (o intervalo escolhido corre em sequência) e o download
   de um intervalo sai como **um** arquivo contínuo — não bloco a bloco. 🟡
   - Tipo: nova

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | O acervo do radar é gravado em pasta fixa fora do pacote (`%PROGRAMDATA%\LECSOR\hd` por padrão) | Must | a pasta do app é substituída e os blocos continuam no lugar | 🟡 |
| RF-02 | A escolha do admin (`LECSOR_HD_DIR` / `hd-escolha.json`) vence o padrão, como hoje | Must | trocar o disco escolhido muda a pasta de gravação sem reiniciar o app | 🟢 |
| RF-03 | Atualizar o app não apaga nenhum bloco do acervo | Must | instalar a versão nova mantém a contagem de blocos do HD igual | 🟡 |
| RF-04 | O app migra o acervo que estiver na pasta antiga do pacote na primeira subida | Should | os blocos antigos passam a aparecer na pasta nova e nenhum se perde | 🟡 |
| RF-05 | O catálogo publicado leva o acervo real do HD (dias e blocos), não a cauda de 500 | Must | o cliente vê e escolhe um dia que está no HD, mesmo com mais de 500 blocos | 🟡 |
| RF-06 | O cliente assiste o intervalo escolhido de forma contínua (sem clique a cada minuto) | Must | escolhido um intervalo, o vídeo corre do começo ao fim | 🟡 |
| RF-07 | O download de um intervalo gera um arquivo contínuo no terra | Should | o arquivo baixado toca do começo ao fim sem emenda visível | 🔴 |
| RF-08 | A tela mostra de quando o acervo começa ("o HD tem gravação de X até agora") | Should | o buraco entre o que o cliente pediu e o que existe fica explícito na tela | 🟡 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Desempenho | A migração do acervo não para a gravação nem bloqueia a API do bordo | RF1/RF2 de `_reversa_sdd/hd/requirements.md` exigem gravação sem parada | 🟡 |
| Armazenamento | O acervo é retido até o anel (disco cheio/cota), como hoje | NFR de `_reversa_sdd/hd/requirements.md#requisitos-nao-funcionais` | 🟢 |
| Segurança | A pasta do acervo não expõe IP nem credencial de câmera | `_reversa_sdd/domain.md#regras-de-negócio-centrais` | 🟢 |
| Observabilidade | O resumo do HD no catálogo diz se migrou e onde o acervo começa | mesma trilha do `bloco_ilegivel` entregue na 0.34.0 | 🟡 |

## 7. Critérios de Aceitação

```gherkin
Cenário: atualização do app preserva o acervo
  Dado um bordo com blocos gravados na pasta do acervo
  Quando o aplicativo é atualizado para uma versão nova
  Então todos os blocos anteriores continuam no lugar e continuam abrindo

Cenário: o cliente vê o acervo inteiro
  Dado um HD com blocos de mais de um dia
  Quando o cliente abre Gravações
  Então escolhe o dia que existe no HD e o player abre aquele bloco

Cenário: assistir contínuo
  Dado um intervalo com vários blocos
  Quando o cliente pede para assistir o intervalo
  Então o vídeo corre em sequência, sem clique a cada minuto

Cenário: bloco que não abre (negativo)
  Dado um bloco gravado antes da 0.32.0, sem SPS/PPS
  Quando o cliente pede o bloco
  Então a tela diz por que não abre e não mente oferecendo "pedir de novo"
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RN-01, RN-02 / RF-01, RF-03 | Must | é a perda de dado que o dono sofreu hoje |
| RN-04 / RF-05 | Must | sem isso o fim de semana nunca aparece, mesmo estando no HD |
| RN-05 / RF-06 | Must | pedido explícito do dono ("não quero por blocos") |
| RN-03 / RF-04 | Should | recupera quem tem acervo na pasta antiga |
| RF-07, RF-08 | Should | melhora a leitura, não bloqueia a entrega |

## 9. Esclarecimentos

Sessão de dúvidas de 30/11/2026 — o dono respondeu **"prossiga"** (as três recomendações valem).

| # | Pergunta | Resposta | Onde ficou |
|---|----------|----------|-----------|
| D1 | O padrão do acervo é fixo fora do app ou o admin é obrigado a escolher um disco? | **fixo, sem escolha obrigatória** — a escolha do admin continua vencendo quando existe | `gravacao_continua._pasta_do_acervo()` |
| D2 | O catálogo leva o acervo inteiro ou um índice por dia? | **índice por dia** (`indice`), com a lista dos blocos recentes ao lado | `gravacao_continua.indice()` + `api.guardar_catalogo_do_hd()` |
| D3 | A retenção continua só o anel? | **sim — o anel (disco cheio/cota) continua sendo a única regra**; prazo por cima fica para outra rodada | `gravacao_continua.manter_anel()` |

**Nota de implementação (D1):** o padrão ficou na pasta do **usuário** (`%LOCALAPPDATA%\LECSOR\hd`), não em
`%PROGRAMDATA%` — é a mesma base do `LECSOR_BANCO` e do `LECSOR_HD_CONFIG`, que a atualização já não toca, e
é sempre gravável pelo usuário que roda o app (instalação por usuário, `...\AppData\Local\Programs\LECSOR`).
A exigência da RN-01 (fora da pasta do aplicativo) é medida por `acervo_fora_do_aplicativo()`.

## 10. Lacunas

Nenhuma lacuna aberta nesta rodada (as três dúvidas acima foram fechadas em 30/11/2026).

Fica declarado, para outra rodada, o que **não** entrou:

- 🔴 A lista de blocos de um dia ANTIGO sob demanda: o índice diz o dia e a contagem, mas os minutos daquele
  dia saem da janela de blocos publicada e voltariam por um tipo novo de pedido ao bordo.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-11-30 | Versão inicial gerada por `/reversa-requirements` | reversa |
