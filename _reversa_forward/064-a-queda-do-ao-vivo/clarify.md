# 064 — Clarify (as duas dúvidas abertas)

**Dono:** Alexandre · **Data:** 14/12/2026 · **Estado:** clarify aberto — 2 perguntas, aguardando a resposta
do dono. Sem uma linha de código antes do `aprova`/`CONTINUAR` (regra do Reversa).

## D1 — Quando o vivo morre no bordo, quem reabre? (impacto: o desenho todo do P0)

Medido: o `ffmpeg` do vivo morre, o `mediamtx` fica só com as paths `gravador-…` (nenhuma `cam-…`), mas o
`ground/ordens/ligados.json` continua dizendo que a câmera está aberta — então o `agente_de_ordens._ligado()`
devolve o fluxo e o `aplicar_flag` nunca reabre (requirements, itens 7–9).

1. Como o bordo deve se comportar quando a path do vivo desaparece do `mediamtx`?
   a) **Reconciliar sozinho** — mede o `mediamtx` de tempo em tempo e, se a path sumiu, **reabre o vivo**
      (o `ligados.json` deixa de ser a palavra final).
   b) **Só reabrir quando o lado terra re-pedir** — o bordo passa a responder "não estou no ar" e o terra
      decide; o bordo não se mexe sozinho.
   c) **Os dois** — reconcilia sozinho **e** aceita o comando novo do terra (mais defensivo).
   d) Resposta livre.

## D2 — O Radar (`vid-345f`) precisa de tratamento próprio? (impacto: escopo do P0)

Medido: as ordens `iniciar` do Radar ficam `entregue` **sem** `atendida_em` (nunca são confirmadas), enquanto
as das USB (`vid-534d`) viram `atendida` com `feito: camera no ar (flag de estado)` (requirements, itens 4–5,
11); e é o Radar que mais cai.

2. O Radar é um caso à parte (captura/enlace desse dispositivo) ou é o mesmo sintoma do vivo?
   a) **É o mesmo sintoma** — tratar tudo junto (uma correção só do vivo).
   b) **É caso à parte** — o Radar precisa de um tratamento próprio (o dispositivo que nunca confirma).
   c) **Medir antes de decidir** — eu sondo o bordo (o `dshow`/o enlace do `vid-345f`) e trago a prova.
   d) Resposta livre.

## Fontes

- Medições de 14/12/2026 no bordo `DESKTOP-78DSH57` (via Tailscale) e no banco de terra
  (`/opt/pipeline/app/db/pipeline.db`); leitura do código do repo (`ground/agente_de_ordens.py`,
  `ground/api.py`, `ground/ingestao.py`).

## Respostas do dono (14/12/2026)

- **D1 — decidido:** se a queda for por um **problema interno** (sem ser o fechamento da tela nem o tempo
  esgotado), o bordo **tem que se reconectar sozinho, o mais rápido possível** — ou seja a opção **a**: o
  bordo reconcilia com o `mediamtx` e reabre; o `ligados.json` deixa de ser a palavra final.
- **D2 — medido, NÃO é caso à parte:** o Radar cai **igual à Cam1**. Prova no `agente-de-ordens.log` do bordo:
  `flag: o desejo virou LIGAR → abri a camera cam-…-345f…` (ele abre) e, logo depois,
  `aviso: nao consegui medir o fluxo 'cam-…-345f…' no mediamtx local (TimeoutError: timed out)`; e às 17:27:52
  o próprio `8085` do bordo deu `nao alcancei a API local (TimeoutError: timed out)`. O painel do bordo
  (`bordo/index.html:1140`) mostra "Transmitindo: parada" porque lê o **processo** do vivo — que não está
  rodando —, não o recado do terra.

## Estado do Reversa

- `requirements` fechado · **`clarify` fechado** (2 respostas: D1 decidida, D2 medida) · **próximo:** `plan`
  (o `roadmap.md`) → `to-do` (`actions.md`) → só então código, com o `aprova`/`CONTINUAR` do dono.
