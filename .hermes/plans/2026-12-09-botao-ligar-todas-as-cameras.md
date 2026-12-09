# Plano — botão "Ligar todas as câmeras" na tela "Transmissões ao vivo" (rodada 043)

**Status: APROVADO E EXECUTADO** (as decisões A/B/C/D seguiram a recomendação; o Reversa da rodada ficou em
`_reversa_forward/043-o-botao-ligar-todas-as-cameras/`).

## O pedido (dono, verbatim, 09/12/2026)

> *"preciso de um botão no app do cliente 'Transmissões ao vivo' para ligar todas as câmeras de uma vez,
> para não precisar ligar cada uma individualmente"*

## O que foi medido (no código, hoje)

| # | O que | Medido | Onde |
|---|---|---|---|
| 1 | A tela "Transmissões ao vivo" é a `visualizar`; o cabeçalho dela (`#controles`) tem Automático / 2×2 / 3×3 / 4×4 / Análises / Destacar / Tela cheia | `#controles` só aparece em `S.tela === 'visualizar'` | `app/index.html:61-70`; `app/app.js:2574` |
| 2 | Cada câmera tem o ▶ **Iniciar transmissão** no próprio quadro (um pedido por câmera) | `pedirTransmissao(c.id, bIni)` → `POST /api/transmissao/iniciar {camera_id}` | `app/app.js:2710,2763-2776,2963-2973` |
| 3 | A grade carrega as câmeras da **embarcação escolhida** no seletor `#embarcacao` | `S.cameras` = `GET /api/cameras?embarcacao=<id>` | `app/app.js:145-152,3204` |
| 4 | A grade é **paginada** | `S.pagina`, `#paginacao` | `app/app.js:156,755` |
| 5 | "Quem está vendo" é a sessão; o "estou aqui" mantém as sessões vivas (batimento de 60 s) | `S.minhas` → `/batimento` de cada uma | `app/app.js:2851,3008-3014` |
| 6 | O servidor **já aceita** um pedido por câmera, sem limite de quantidade | rota `POST /api/transmissao/iniciar` (uma por `camera_id`) | `ground/api.py:6266` |

| 7 | O CLIENTE tem **4 escopos** de acesso, e o próprio servidor diz qual é o dele | `escopo_do_cliente(u)`: `uma_embarcacao_da_empresa` · `algumas_embarcacoes_da_empresa` · `todas_as_embarcacoes_da_empresa` · `todas_as_empresas` | `ground/api.py:617-635` |
| 8 | O observador (tipo 4) vê **todas as embarcações de todas as empresas**, e **só o radar de óleo e a FLIR** | `pode_o_observador_ver` = tipo `radar` \| `flir`; o `/api/cameras` já filtra | `ground/api.py:500-505,4979` |
| 9 | **`GET /api/cameras` SEM o parâmetro `embarcacao` devolve TODAS as câmeras do escopo do cliente** (já filtradas pelo observador) | a rota filtra por `pode_ver_camera` e, no observador, por `pode_o_observador_ver` | `ground/api.py:4968-4979` |

**Conclusão:** falta só a **ação de grupo** no cliente — o servidor já atende câmera a câmera, e já sabe
listar **todas as câmeras do escopo** de uma vez (`GET /api/cameras` sem filtro). O botão tem de cobrir o
**escopo inteiro do cliente** (não só a embarcação escolhida no seletor da grade), porque os quatro tipos
veem, além de uma embarcação, várias ou todas — e no tipo 4, só radar e FLIR.

## O escopo do cliente (os 4 tipos) e o que o botão liga

| Tipo | `escopo_do_cliente` | Embarcações que vê | Câmeras que o botão liga |
|---|---|---|---|
| 1 | `uma_embarcacao_da_empresa` | a concessão (1) | as câmeras dessa embarcação |
| 2 | `algumas_embarcacoes_da_empresa` | as concessões (2+) | as câmeras de cada concedida |
| 3 | `todas_as_embarcacoes_da_empresa` | todas as do `cliente_id` | todas as câmeras da empresa |
| 4 (observador) | `todas_as_empresas` | todas, de todas as empresas | **só o radar de óleo e a FLIR** (se houver) |

## Fase 1 — o botão no cabeçalho (P0)

- **T1.1** `app/index.html` (`#controles`): um botão **"▶ Ligar todas"** ao lado do seletor `#embarcacao`.
- **T1.2** `app/app.js`: ao clicar, busca **`GET /api/cameras` sem o parâmetro `embarcacao`** — que já
  devolve **todas as câmeras do escopo do cliente** (tipo 1..4; no observador, **só radar e FLIR**) — e chama
  `pedirTransmissao(c.id)` **uma vez por câmera, em série** (uma de cada vez, para não afogar o servidor nem
  o bordo). Assim o **tipo** do cliente não muda o código: quem manda no que aparece é o servidor.
- **T1.3** **Pula** as que o cliente **já está vendo** (`sessaoDaCamera(c.id).minha`) e as que **não estão
  liberadas**; o botão diz o progresso ("ligando 2 de 5…") e, no fim, um resumo curto ("5 no ar · 1 pulada").

## Fase 2 — desligar todas (P0)

- **T2.1** Um segundo botão **"⏹ Desligar todas"**: encerra **as minhas** sessões (`S.minhas`) na
  embarcação escolhida, uma por uma (`POST /api/transmissao/<id>/encerrar`). As sessões de **outro**
  cliente **não** são tocadas (a regra de corte por sessão já existe).

## Fase 3 — a prova (P0)

- **T3.1** Novo `tests/e2e-ligam-todas-as-cameras.py` (Playwright, navegador de verdade): com N câmeras na
  embarcação, **um clique** deixa **N sessões minhas** abertas e o servidor registra **N ordens** de
  iniciar; o "Desligar todas" encerra as **N**; e uma câmera que **já estava no ar** não gera pedido
  repetido.
- **T3.2** Rever os testes que contam os botões do quadro (`_btIc('iniciar', ...)`) para o novo botão de
  grupo não os afetar.

## Decisões que precisam do "aprovado" (com a minha recomendação)

- **A) O botão liga as câmeras de QUEM?** — **Recomendado:** **todo o escopo do cliente** (via `GET
  /api/cameras` sem filtro): tipo 1 = a embarcação dele; tipos 2 e 3 = as várias/todas da empresa; tipo 4
  (observador) = **só o radar de óleo e a FLIR de todas as empresas**. O **seletor `#embarcacao` continua
  trocando o que a GRADE mostra**, mas o botão cobre o escopo inteiro (é o pedido: "ligar todas de uma vez").
- **B) Tem também o "Desligar todas"?** — **Recomendado:** **sim** (senão o desligar continua câmera a
  câmera).
- **C) Onde fica?** — **Recomendado:** no cabeçalho (`#controles`), ao lado do seletor de embarcação, para
  não mexer na grade de cada quadro.
- **D) Entra na conta do batimento de 60 s?** — **Recomendado:** como qualquer sessão: cada uma bate ponto
  enquanto a tela estiver aberta e morre sozinha ao sair/desligar (a regra da rodada 042).

## Riscos e o que NÃO muda

- **Não muda:** o pedido por câmera, o teto (por câmera, vazio = sem limite), o batimento, o corte por
  sessão, a gravação e a ordem no bordo (uma por câmera — o bordo já recebe uma de cada vez).
- **Risco:** muitas câmeras de uma vez = muitas ordens no bordo e muitas sessões abertas; a mitigação é o
  **envio em série** com progresso (T1.3). Sem número inventado de câmeras: a tela mostra o que existe.
