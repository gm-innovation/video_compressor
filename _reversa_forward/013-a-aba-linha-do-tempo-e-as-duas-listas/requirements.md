# Requirements: a aba "linha do tempo" inicial e as duas listas

> Identificador: `013-a-aba-linha-do-tempo-e-as-duas-listas`
> Data: `2026-12-02`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

A tela de **Gravações** do cliente tem de abrir na **aba "Linha do tempo"** — que hoje não existe — com a fita
do dia dentro dela; as outras duas abas ("Gravado do HD" e "Gravado ao Vivo") mostram **apenas as suas listas**.
O dono reportou (com print, 02/12/2026) que a tela entregue na 0.45.0 "segue no padrão antigo": duas abas, sem a
aba de linha do tempo, e as listas sem conteúdo. A medição mostra que as abas funcionam e que falta o desenho que
o dono quer, mais um defeito real: o prazo de guarda imprime **"Invalid Date"**.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `_reversa_sdd/adrs/0003-gravacao-no-terra-e-hd-no-bordo.md` | o HD é do bordo; terra guarda só o que foi pedido, por 7 dias ou até o download | 🟢 |
| `_reversa_sdd/hd/requirements.md` | catálogo do HD, pedidos, estados (`pedido`/`enviado`/`sem_resposta`) e o prazo de guarda | 🟢 |
| `_reversa_sdd/gravacoes/requirements.md` | a página de Gravações como página única (HD do bordo + o que chegou em terra) | 🟢 |
| `ground/api.py#catalogo_do_hd` (`:889-941`) | `/api/hd/catalogo` devolve, por câmera, `resumo`, `blocos`, **`indice`** (o acervo por dia) e `pedidos` | 🟢 |
| `app/app.js#desenharListaDoHd` (`:1842-1901`) | a aba "Gravado do HD" lê `S.hd.pedidos` (os trechos gravados do HD que vieram para terra) | 🟢 |
| `app/app.js#desenharLinhaDoDia` (`:941-968`) | o acervo do HD do bordo é desenhado **na fita** (aba "Linha do tempo") | 🟢 |
| `app/index.html#grav-abas` (`:95-101`) | duas abas: `data-aba="hd"` e `data-aba="vivo"` | 🟢 |
| `app/app.js#desenharAbas` (`:1804-1834`) | aba ativa em `S.abaGravacoes`; padrão `vivo` (cliente) / `hd` (observador) | 🟢 |
| `ground/api.py#em_iso` (`:602-604`) | `criado_em` é ISO-8601 **com offset** (`…+00:00`) | 🟢 |

### Evidência medida (sonda descartável `scratch/sonda-013-tela-de-gravacoes.py`, API local + Chromium)

| Fato | Como foi verificado |
|------|---------------------|
| A tela tem **2 abas** e **não** tem "Linha do tempo" | sonda: `abas = [{Gravado do HD}, {Gravado ao Vivo}]` |
| A fita vive **dentro do player** (`#hd-janela-player`) e aparece nas **duas** abas | sonda: `fita_vive_em = "hd-janela-player"`; caixa sempre visível (top 160, h 345) |
| A aba "Gravado do HD" lista os trechos gravados do HD que já vieram para terra | sonda: com 1 pedido `enviado` semeado, a linha aparece com `assistir`/`baixar` |
| **Defeito:** o prazo de guarda sai **"guarda até Invalid Date"** | sonda: texto `guarda até Invalid Date`; causa `new Date(p.criado_em + "Z")` sobre `criado_em = 2026-12-02T13:39:13+00:00` → `…+00:00Z` |
| A tela não levanta erro de página | sonda: `ERROS DE PAGINA: nenhum` |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Cliente (1..3 embarcações) | ver o que o radar de óleo gravou e trazer o trecho | abre Gravações na linha do tempo, escolhe o dia e o minuto, pede o trecho |
| Observador (Petrobras/IBAMA) | acompanhar o radar de óleo/FLIR de muitas embarcações | abre Gravações na aba "Linha do tempo"; não tem aba "Gravado ao Vivo" |
| Admin | nada configura aqui (as câmeras e o teto são do admin) | — |

## 4. Regras de negócio novas ou alteradas

1. **RN-01:** a tela de Gravações abre na aba **"Linha do tempo"**, e ela é a **primeira** da barra; a ordem é
   `Linha do tempo` · `Gravado do HD` · `Gravado ao Vivo`. 🟢
   - Origem: dono, 02/12/2026 (verbatim): *"falta a aba de linha do tempo que é a inicial da tela de gravações"*.
   - Tipo: alterada (hoje a tela abre em `hd`/`vivo`, com a fita fora das abas).
2. **RN-02:** a fita do dia (`#hd-linha-do-dia`) é o conteúdo da aba **"Linha do tempo"** e aparece **só** nela;
   nas outras duas abas o que existe é a lista de cada uma. 🟢
   - Origem: dono, 02/12/2026 (verbatim): *"é lógico! nas outras abas são as listas"*.
   - Tipo: alterada.
3. **RN-03:** a aba **"Gravado do HD"** lista **só os trechos gravados do HD** (os que foram trazidos do HD do
   bordo para terra), com o prazo de guarda de 7 dias ou até o download. O acervo do HD do bordo **não** entra
   nessa aba. 🟢
   - Origem: dono, 02/12/2026 (verbatim): *"a" só o que foi gravado do hd*.
   - Tipo: mantida (é o comportamento de hoje) — a mudança é a aba virar a lista de verdade, com o prazo válido.
4. **RN-04:** a aba **"Gravado ao Vivo"** é a **lista das gravações ao vivo**, no mesmo padrão da lista do HD, e
   mantém a regra J5 — *"ao final da gravação, precisa avisar ao cliente para ele fazer o download, quando ele
   desligar o sistema ou sair da tela os arquivos serão apagados"*. 🟢
   - Origem: dono, 02/12/2026 (verbatim): *"lista de gravações também, da mesma forma que a aba 'Gravado do HD',
     os nomes das abas são auto explicativos"* + a regra J5. Tipo: mantida.
5. **RN-05:** o prazo de guarda do trecho em terra aparece como **data válida** (7 dias a partir da criação). 🟢
   - Origem: defeito medido na sonda. Tipo: corrigida.

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | a barra de abas tem 3 abas, na ordem Linha do tempo · Gravado do HD · Gravado ao Vivo | Must | `#grav-abas button` = 3, na ordem, com "Linha do tempo" em primeiro | 🟢 |
| RF-02 | ao abrir Gravações, a aba ativa é "Linha do tempo" (cliente e observador) | Must | `[data-aba="linha"]` com `class="aba on"` logo após entrar na tela | 🟢 |
| RF-03 | a fita do dia aparece **só** na aba "Linha do tempo" | Must | com `hd`/`vivo` ativa, `#hd-linha-do-dia` oculta; na `linha`, visível | 🟢 |
| RF-04 | a aba "Gravado do HD" lista os trechos gravados do HD (trazidos para terra), com `assistir`/`baixar`; sem nenhum, mostra o motivo e onde pedir | Must | com pedido `enviado` semeado, a linha aparece; sem pedido, a aba diz que não há trecho e como pedir | 🟢 |
| RF-05 | o prazo de guarda é uma data válida | Must | o texto do item casa `guarda até \d{2}/\d{2}/\d{4}` | 🟢 |
| RF-06 | a aba "Gravado ao Vivo" é uma lista no padrão da do HD e mantém a regra J5 | Must | a lista tem as colunas "Quando/Câmera/Quem/Durou/Tamanho/Estado/Gravação" e o aviso da regra | 🟢 |
| RF-07 | a fita continua selecionando o dia/hora e pedindo o trecho, agora dentro da aba "Linha do tempo" | Must | clicar um bloco da fita segue gerando `hd_pedidos` (a prova da 012 continua verde) | 🟢 |
| RF-08 | o observador não vê a aba "Gravado ao Vivo" | Must | com papel `observador`, o botão `[data-aba="vivo"]` fica `hidden` | 🟢 |
| RF-09 | a barra de abas leva a nota "os trechos ficam no terra 7 dias ou até o download" à direita | Must | o texto existe na barra de abas | 🟢 |
| RF-10 | o cabeçalho do player tem pausa, "baixar o trecho (N min)", "tela cheia" e "← voltar para a lista"; o título é `Reprodução do trecho · dd/mm/aaaa hh:mm:ss` | Must | os 4 controles existem e o título não tem o sufixo do arquivo | 🟢 |
| RF-11 | o player tem barra própria: `−10 s`, fita de progresso, `+10 s`, `atual / total`, volume | Must | os 5 elementos existem e a barra mostra dois tempos | 🟢 |
| RF-12 | a linha abaixo do player é única: "trecho marcado na fita A → B · N min" + "X MB — guardado no lado terra" + "o streaming só se mantém enquanto você está acompanhando" | Must | os três textos existem na mesma linha | 🟢 |
| RF-13 | as duas listas são os cartões do mockup, com as colunas da tabela do mockup (embarcação, câmera, trecho/quando, duração, tamanho, guarda até) | Must | a lista do HD tem as 6 colunas e a do ao vivo as 5; cada uma no cartão com o cabeçalho | 🟢 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Desempenho | trocar de aba não refaz `/api/hd/catalogo` | a aba só mostra/esconde o que já está em `S.hd` (`app/app.js:2584`) | 🟢 |
| Observabilidade | a escolha da aba continua em `S.abaGravacoes` (estado do app, sem segredo) | `app/app.js:1815` | 🟢 |
| Segurança | IP e senha de câmera continuam fora do terra; nada novo é pedido ao bordo | regra do dono (25/11/2026) | 🟢 |

## 7. Critérios de Aceitação

```gherkin
Cenário: a tela abre na linha do tempo
  Dado um cliente com o HD do bordo publicando acervo
  Quando ele entra na tela de Gravações
  Então a primeira aba é "Linha do tempo" e ela está ativa
  E a fita do dia está visível

Cenário: as outras abas são listas
  Dado que a tela está na aba "Linha do tempo"
  Quando ele clica em "Gravado ao Vivo"
  Então a fita do dia fica oculta e a lista das gravações ao vivo aparece

Cenário: a lista do HD com prazo válido
  Dado um cliente com um trecho do HD já trazido para terra
  Quando ele abre a aba "Gravado do HD"
  Então ele vê a linha com data, tamanho e "guarda até" em formato dd/mm/aaaa
  E pode assistir e baixar

Cenário negativo: sem trecho nenhum
  Dado um cliente que nunca pediu trecho do HD
  Quando ele abre a aba "Gravado do HD"
  Então a lista diz que não há trecho e como pedir (nada de tela vazia e muda)
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01, RF-02, RF-03 | Must | é o pedido literal do dono ("a aba de linha do tempo que é a inicial") |
| RF-04, RF-05 | Must | é o "não tem nada dentro delas" + o defeito medido do prazo |
| RF-06, RF-08 | Must | a aba ao vivo é lista como a do HD e o observador não a tem (regra vigente) |
| RF-07 | Must | a fita é o caminho para pedir o trecho; não pode ser perdida na mudança |

## 9. Esclarecimentos

Sessão de dúvidas de 02/12/2026 (respostas do dono, verbatim):

> **D-01** (a fita fica só na aba "Linha do tempo" ou continua nas 3 abas?): *"é lógico! nas outras abas são as
> listas"* → a fita fica **só** na aba "Linha do tempo"; as outras duas abas mostram as suas listas.
>
> **D-02** (o que a aba "Gravado do HD" lista: só o que já veio para terra, só o acervo do bordo, ou os dois?):
> *"a" só o que foi gravado do hd* → só os trechos **gravados do HD** (trazidos para terra). O acervo do HD do
> bordo **não** entra na aba (ele é o conteúdo da fita, na aba "Linha do tempo").
>
> **D-03** (a aba "Gravado ao Vivo" muda a regra J5?): *"lista de gravações também, da mesma forma que a aba
> 'Gravado do HD', os nomes das abas são auto explicativos"* → a aba é a **lista das gravações ao vivo**, no
> mesmo padrão da lista do HD, e a regra J5 continua.

## 10. Lacunas

- n/a (as três dúvidas foram respondidas pelo dono em 02/12/2026).

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-02 | Versão inicial gerada a partir do print e do pedido do dono + medição da sonda | reversa-requirements (Hermes) |
| 2026-12-02 | `/reversa-clarify`: D-01, D-02 e D-03 respondidas pelo dono; RN-02/RN-03/RN-04 fechadas; RF-08 acrescentado | reversa-clarify (Hermes) |
| 2026-12-02 | O dono congela o front: *"tem que ser esse front!"* com `mockup-hd-player-1366x768.png` (o mockup da 012) → §12 (o front alvo) e RN-06 | reversa-plan (Hermes) |

## 12. O front alvo (mockup congelado)

O dono, em 02/12/2026, mandou a imagem `mockup-hd-player-1366x768.png` com *"tem que ser esse front!"*. A imagem
é **byte a byte** o mockup aprovado da rodada 012 (`sha256:640461c5…` conferido). Ele e as outras duas visões
ficam copiados nesta pasta como o **desenho congelado**:

- **visão 1** — `mockup-1366x768.png`: a aba "Gravado do HD" com a lista em cartão (sem player, sem fita).
- **visão 2** — `mockup-hd-player-1366x768.png`: o player aberto, com a linha do tempo **abaixo** dele.
- **visão 3** — `mockup-ao-vivo-1366x768.png`: a aba "Gravado ao Vivo" com a lista em cartão.
- `mockup.html`: as três visões no HTML.

### Divergências medidas entre o app de hoje e o mockup (sonda `scratch/sonda-013-tela-de-gravacoes.py`)

| # | O mockup pede | O app entrega hoje | Como foi verificado |
|---|---------------|--------------------|---------------------|
| 1 | aba **"Linha do tempo"** como primeira e inicial; a fita é o conteúdo dela | só 2 abas ("Gravado do HD"/"Gravado ao Vivo"); a fita vive dentro da janela do player e aparece nas duas | sonda: `abas=[HD, Vivo]`, `fita_vive_em="hd-janela-player"` |
| 2 | a nota *"os trechos ficam no terra 7 dias ou até o download"* à direita das abas | ausente | sonda (a barra só tem os 2 botões) |
| 3 | cabeçalho do player: **pausa**, *"baixar o trecho (N min)"*, *"tela cheia"*, *"← voltar para a lista"* | `Reprodução do trecho · 02/12/2026 10:48:38-radar-01` + `▶` + `⛶` + `voltar` | sonda (texto do `#hd-janela-player`) |
| 4 | barra de reprodução própria: `−10 s`, fita de progresso, `+10 s`, `tempo atual / total`, volume | não existe | screenshot da sonda: entre a área de vídeo e a linha do trecho não há barra |
| 5 | uma linha: *"trecho marcado na fita A → B · N min"* \| *"X MB — guardado no lado terra"* \| *"o streaming só se mantém enquanto você está acompanhando"* | "trecho completo em terra · 0,3 MB — guardado no lado terra" + botão "baixar" solto | sonda |
| 6 | lista do HD em **cartão**: cabeçalho *"Gravado do HD · os trechos que você tirou do HD do barco"*, botão *"escolher outro trecho no HD"* e tabela `EMBARCAÇÃO / CÂMERA / TRECHO / DURAÇÃO / TAMANHO / GUARDA ATÉ` | lista simples (quando / tamanho / guarda até / assistir / baixar) | sonda (texto de `#grav-lista-hd`) |
| 7 | lista do ao vivo em **cartão** com a nota da regra e a tabela `EMBARCAÇÃO / CÂMERA / QUANDO / DURAÇÃO / TAMANHO` | "Suas gravações · o que você gravou no ao vivo" + tabela `Quando / Câmera / Quem / Durou / Tamanho / Estado / Gravação` | print do dono |
| 8 | "GUARDA ATÉ" com data (ex.: `09/12 07:52`) | `guarda até Invalid Date` | sonda (defeito medido) |
| 9 | título do player com a data/hora (`… · 02/12/2026 07:49:08`) | `… · 02/12/2026 10:48:38-radar-01` (sufixo do arquivo) | sonda |

### Regra nova

6. **RN-06:** o front da tela de Gravações é o **mockup congelado** desta pasta (as três visões) — divergência
   entre o app e o mockup é defeito. 🟢
   - Origem: dono, 02/12/2026 (verbatim): *"tem que ser esse front!"*.
   - Tipo: nova.

