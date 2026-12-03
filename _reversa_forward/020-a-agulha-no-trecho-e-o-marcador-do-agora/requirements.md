# 020 — a agulha no trecho e o marcador do "agora" (requirements)

**Rodada:** 0.53.0 · **Data:** 03/12/2026 · **Origem:** devolutiva do dono sobre a 0.52.0 NO AR.

## Palavras do dono (verbatim)

> *"quando eu seleciono um trecho, a agulha precisa ir para esse trecho e ficar mostrando só esse trecho no
> player"*

> *"como o marcador amarelo mostra o momento atual se não está em sincronia com o horário do computador e está
> 1 minuto antes do final da gravação?"*

Anexos: três recortes da fita (o trecho marcado com o botão "baixar o trecho (4 min)"; o marcador amarelo a
meio caminho de dois minutos da régua; e o cabeçalho da fita dizendo `08:18 → 13:28 · 310 bloco(s)` com o
relógio do Windows em **13:27**).

## O que está MEDIDO

### R-A — a agulha e o player no trecho (medido por LEITURA do código, 0.52.0)

| # | onde | o que se mediu |
|---|---|---|
| A1 | `app.js` `aoTerminarSlot()` (l. 1799) | termina um bloco e vai para `proximoBlocoDe(S.tocando.arquivo)` — **sem consultar a `S.selecao`**: o player **vaza** para os blocos seguintes ao trecho marcado |
| A2 | `app.js` `proximoBlocoDe()` (l. 1567) | devolve o próximo do **catálogo** inteiro (não do trecho) |
| A3 | `app.js` `desenharTrecho()` (l. 1959, 1993) | a pré-busca (`preBuscar`) e a ordem do próximo bloco também usam o `proximoBlocoDe`, sem o teto do trecho |
| A4 | `app.js` o ARRASTO (o ramo que abre o trecho) | o `S.cursor` vai para `S.selecao.de` (o começo) — hoje **só o arraste** faz isso, e o `S.tocando` **não** é reaberto no `de` (o player fica no bloco do `blocoDoCursor`) |

### R-B — o marcador do "agora" (sonda 025, tela real, 03/12/2026 — MEDIDO)

| # | o que | Medida | Resultado |
|---|---|---|---|
| B1 | o marcador **anda** com o relógio? | `#ldd-agora` amostrado a cada 3 s por 45 s | **NÃO**: ficou em **814,01** enquanto o relógio andou **0,70 min** — o marcador andou **0,00 min** 🔴 |
| B2 | a defasagem do marcador | `relógio − marcador` na 1ª e na última amostra | **0,42 min → 1,17 min** (cresce com o tempo) 🔴 |
| B3 | onde o marcador nasce | `S.agoraMin` | **814** = `getHours()*60 + getMinutes()` — o **minuto cheio**, sem os segundos 🔴 |
| B4 | o marcador contra o fim da gravação | último bloco 13:34 (+1 min = o fim), o marcador em 13:34 | **1 min antes do fim da gravação** — exatamente o que o dono viu 🔴 |
| B5 | quando o marcador é reescrito | `desenharLinhaDoDia()` | só quando a **tela é redesenhada** (o `agoraMin` é lido uma vez dentro dele) — daí B1 🔴 |

**Causa raiz de B:** o "agora" é calculado **uma vez por redesenho da fita** e no **minuto cheio**
(`getHours()*60 + getMinutes()`). Sem um tique por tempo, o marcador congela até o próximo redesenho e nasce
até 59 s atrás do relógio — e, como o acervo termina no bloco do minuto corrente, ele aparece "1 minuto antes
do final da gravação".

## Requisitos

**R1 (P0) — a agulha vai para o trecho.** Ao marcar o trecho (arraste na fita), a **agulha** (o `S.cursor`)
vai para o **começo do trecho** (`S.selecao.de`) e a fita **mostra o trecho marcado na janela** (o arraste
pode ter acabado com a janela centrada longe dele).

**R2 (P0) — o player mostra SÓ o trecho.** Ao tocar um trecho marcado, o player **para no fim do trecho**
(`S.selecao.ate`): o `aoTerminarSlot` não avança para um bloco **depois** do `ate`, e a pré-busca/ordem do
próximo bloco respeitam o mesmo teto. Sem marcação, o comportamento de hoje (tocar o acervo em sequência)
continua.

**R3 (P0) — o marcador do "agora" anda no relógio.** O `#ldd-agora` passa a ser posicionado no **agora com
segundos** e a ser **atualizado por tempo** (um tique), de forma que: (a) ele ande sozinho (a prova mede o
`left` mudando em ~10 s); (b) a defasagem contra o relógio fique **≤ 1 s**; (c) ele fique no agora (e não "1
minuto antes do final da gravação"). Ele continua só no dia de hoje e só dentro da janela visível.

**R4 (P0) — a prova.** Uma prova e2e (`tests/e2e-a-agulha-no-trecho-e-o-marcador-do-agora.py`) que mede, na
tela real: (a) o marcador andando (o `left` muda entre duas amostras e a defasagem ≤ 1 s);
(b) a agulha no começo do trecho depois do arraste; (c) o player **parando no fim do trecho** (o `S.tocando`
não avança para além do `ate` depois de um bloco terminado). Vermelha contra a 0.52.0, verde depois.

**R5 (P1) — o rótulo do trecho no cabeçalho.** O cabeçalho da fita diz `08:18 → 13:28 · 310 bloco(s)` (o acervo
do dia); ao marcar, o cliente precisa ler **o trecho dele** sem confundir com o acervo — o rótulo do trecho
(o `#ldd-intervalo`) já existe e fica; conferir que ele **não** some quando a fita é redesenhada.

## Fora de escopo (declarado)

* O app de captura (congelado até a ida presencial) — nada muda no bordo.
* A emenda entre blocos (`.ldd-emenda`, o limiar de 35%) e a qualidade por bloco já entregues.
* O "loop" do trecho (tocar de novo do `de` ao chegar no `ate`) — decidir com o dono se R2 para ou repete.
