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

## 5. Dúvidas que precisam da sua resposta (o plano itera até fechar)

| ID | Dúvida | Opções |
|----|--------|--------|
| **D-01** | **Qual modelo é o alvo?** | **(a)** o **híbrido** (recomendo: régua de 24 h + zoom do DVR + trilha contínua com trecho marcável); (b) igual ao modelo 1 (trilha simples); (c) igual ao DVR de 4 câmeras (com faixas por tipo); (d) igual ao SIM Play (com lista de arquivos) |
| **D-02** | **Faixas por tipo** (gravado / alarme / movimento) ou **uma faixa só** (gravado)? | hoje só existe "gravado" no catálogo — as outras duas exigiriam o bordo medir evento |
| **D-03** | **Zoom**: fixo num período (ex.: 24 h) ou com os 4 níveis (24h/2h/1h/30m)? | |
| **D-04** | Clicar na trilha = **assistir** ou **marcar trecho**? E o arraste marca sempre? | |
| **D-05** | A **lista de arquivos** (painel do SIM Play) volta? | ela já foi removida em 0.34.0 a pedido ("não precisa dessa lista") |
| **D-06** | O escopo continua **radar de óleo + FLIR** (a visão DVR/NVR), ou vale para toda câmera? | a regra atual do produto é só radar/FLIR |
| **D-07** | A grade de horas/minutos de hoje **sai por completo** ou fica escondida como recurso? | trocar sem volta muda o treino do cliente |

## 6. Fora de escopo (provisório, até as dúvidas fecharem)

- Reproduzir áudio, "redução de ruído" e IVS (é função do NVR do cliente, não do nosso produto).
- Editar/apagar gravação pela linha do tempo (a regra J5 e a trilha imutável não mudam).

## 7. Prova (quando implementar)

- `tests/e2e-*.py` de tela: a barra contínua aparece com a régua, o cursor anda por clique e por arraste,
  o trecho marcado gera o "baixar" e o zoom troca os rótulos — sem erro de javascript.
- Prova de bancada: com um catálogo com buraco (dois trechos), a faixa **não** pinta o intervalo vazio.
