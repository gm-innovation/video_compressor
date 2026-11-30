# Requisitos: A linha do tempo do cliente vira um DVR/NVR de verdade

> Identificador: `004-linha-do-tempo-dvr-nvr`
> Data: `2026-11-30` · Rodada proposta: **0.37.0** · Repo: `lecsor-pipeline-video`
> Origem: fala do dono + 3 modelos de referência enviados em 30/11/2026
> Pipeline: `requirements` → `clarify` → `plan` → `to-do` → `coding` → `audit` → `sync`
> **Estado: ESPERANDO AS [DÚVIDA] ABAIXO. Nada implementado.**

## 1. O que o dono disse (verbatim)

> *"te enviei alguns modelos de linha do tempo, a que temos hoje não é o que quero"*

Com 3 imagens: **(1)** um DVR de 4 câmeras (régua de 0–24 h + barra de trechos em verde + faixas de
evento + zoom 24h/2h/1h/30m); **(2)** um player de nuvem moderno (uma trilha contínua, trecho gravado em
azul, cursor rosa, escala de horas e o botão "Baixar trecho"); **(3)** o **Intelbras SIM Play** (régua com
faixa verde do trecho + marcador amarelo da posição + controles de reprodução e uma lista de arquivos).

## 2. O que existe hoje (medido no código)

`app/index.html` (bloco `#hd-linha-do-dia`) + `app/app.js` (`desenharLinhaDoDia()`):

| Peça atual | O que é |
|------------|---------|
| `#ldd-horas` | **24 botões** (um por hora) — quadrados |
| `#ldd-minutos` | **60 botões** (um por minuto da hora escolhida) — quadradinhos |
| `#ldd-intervalo` | a faixa do intervalo contínuo (0.36.0) |

Ou seja: **uma grade de botões**, não uma barra. O buraco aparece como "quadradinho desabilitado" e o
tempo não tem escala contínua — é exatamente o que o dono rejeitou.

## 3. O que os modelos mostram (o alvo)

1. **Trilha contínua** com o trecho gravado desenhado **como faixa colorida**, não como células.
2. **Régua de horas** de verdade (0–24 h, e o zoom 24h/2h/1h/30m no canto).
3. **Cursor (playhead)** visível, com o horário dele escrito.
4. **Clique/arraste para navegar** — e arrastar **marca um trecho** (assistir e/ou baixar).
5. **Faixas por tipo** (no DVR clássico: *Regular / Alarme / Movimento*).
6. No modelo 3 (NVR): **lista de arquivos** ao lado e controles de reprodução.

## 4. Requisitos funcionais (propostos)

| ID | Requisito |
|----|-----------|
| RF-01 | A linha do tempo passa a ser uma **barra contínua com régua de horas** (não uma grade de botões) |
| RF-02 | O **trecho gravado** é desenhado como faixa sobre o **catálogo real do bordo**; onde não há gravação, a faixa fica **vazia** (o buraco é a ausência, não um quadradinho cinza) |
| RF-03 | **Cursor** com o horário, movido por clique e por arraste em qualquer ponto da barra |
| RF-04 | **Zoom** da régua (24 h / 2 h / 1 h / 30 m), com a régua trocando os rótulos |
| RF-05 | **Marcar um trecho** arrastando (início/fim) e, com ele, **assistir** e/ou **baixar** — o download reusa o "intervalo contínuo" já entregue na 0.36.0 |
| RF-06 | Marca do **"agora"** e um atalho "ir para agora" |
| RF-07 | A régua é **por dia** (o seletor de dia continua) e diz o total gravado no dia |
| RF-08 | O que não existe no catálogo **nunca** aparece como gravado (nada inventado) |
| **RF-09** | **A faixa é CONTÍNUA: os blocos de 60 s não aparecem como emendas.** O bordo grava em blocos, mas a régua desenha o trecho como uma faixa só — um vão só aparece quando a gravação **realmente parou**, não a cada bloco |

## 5. Decisões (o dono respondeu em 30/11/2026)

| ID | Dúvida | Fechado |
|----|--------|---------|
| **D-01** | Qual modelo? | **O 3 — o híbrido** (palavras do dono: *"modelo 3"*): régua de 24 h + zoom + **trilha contínua com o trecho marcável** |
| **D-02** | Faixas por tipo ou uma faixa só? | **Uma faixa só (gravado)** — e, por RF-09, contínua. Faixas de alarme/movimento ficam fora (o bordo não mede evento) |
| **D-03** | Zoom | **Os 4 níveis (24h/2h/1h/30m)**, como no DVR de referência; 24 h é o padrão |
| **D-04** | Clicar na trilha | **Clique = levar o cursor** (e assistir dali); **arrastar = marcar o trecho** (assistir e/ou baixar) |
| **D-05** | A lista de arquivos volta? | **Não** — o dono já mandou tirar na 0.34.0 e não voltou atrás |
| **D-06** | Escopo | **Radar de óleo + FLIR** (a visão DVR/NVR) — a regra do produto não muda |
| **D-07** | A grade de horas/minutos | **Sai de vez** (é exatamente o que o dono rejeitou) |
| **D-08** | Vão de bloco por falha curta | A faixa **não** abre um vão quando um bloco isolado falha (senão a "divisão dos blocos" reaparece): só abre vão com falha real e prolongada — o valor fica em `FAIXA_TOLERANCIA_SEGUNDOS`, provado em teste |

> **Palavras do dono (30/11/2026):** *"modelo 3, mas a gravação deve ser contínua, mesmo que seja gravado
> em blocos, na linha do tempo não deve ter a divisão dos blocos"*.

## 6. Fora de escopo (provisório, até as dúvidas fecharem)

- Reproduzir áudio, "redução de ruído" e IVS (é função do NVR do cliente, não do nosso produto).
- Editar/apagar gravação pela linha do tempo (a regra J5 e a trilha imutável não mudam).

## 7. Prova (quando implementar)

- `tests/e2e-*.py` de tela: a barra contínua aparece com a régua, o cursor anda por clique e por arraste,
  o trecho marcado gera o "baixar" e o zoom troca os rótulos — sem erro de javascript.
- Prova de bancada: com um catálogo com buraco (dois trechos), a faixa **não** pinta o intervalo vazio.
