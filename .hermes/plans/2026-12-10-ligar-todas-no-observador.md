# Plano — 053: ligar todas as transmissões no Observador

**Status:** aprovado com emenda (10/12/2026). O dono respondeu: *"só precisa deixar claro que o
observador só enxerga as imagens do radar de óleo e câmera flir"* — a emenda virou requisito da Fase 1
(o subtítulo, o chip da conta e o título dos botões dizem isso na tela; e o SERVIDOR ganhou a checagem
de tipo no `/iniciar`, que antes não existia porque o observador nem chegava lá). Implementado e provado
no mesmo dia (rodada 053).
**Pedido (verbatim, 10/12/2026, com print da tela do observador):** *"na área do observador é onde é mais
importante poder ligar todas as transmissões ao mesmo tempo"*.
**Dono:** Alexandre · **Alvo:** `ground/api.py` (uma regra) + `app/app.js` + `app/index.html` + 1 teste.

## O que já existe (medido no código, não deduzido)

| # | medido | onde |
|---|---|---|
| M1 | o servidor **recusa** o observador: `/api/transmissao/iniciar` devolve **403** ("quem inicia a transmissão é o cliente — ou a operação") | `ground/api.py:6568-6572` |
| M2 | e um **teste exige** esse 403 | `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py:223` |
| M3 | os botões **"▶ Ligar todas" / "⏹ Desligar todas"** existem desde a rodada 043, mas só para `papel === 'cliente'`; o `abrirObservador()` os **esconde** | `app/index.html:73-74` · `app/app.js:90-92` e `:124` |
| M4 | o **▶ de cada quadro** o observador **vê** e clica — e leva o 403 com alerta: a tela já convida uma ação que o servidor recusa | `app/app.js:2883` (sem checagem de papel) |
| M5 | "ligar todas" do cliente usa `GET /api/cameras` **sem filtro** = a carteira inteira; no observador isso é **a frota toda** (escopo `todas_as_empresas`) — no print, **5 embarcações** marcadas no seletor | `app/app.js:3124` · `ground/api.py:5194` |
| M6 | o batimento de 10 s já sustenta a sessão de qualquer papel (sem plateia o bordo para) | `app/app.js:3520` |

## A decisão que muda uma regra escrita

O observador (tipo 4 — Petrobras/IBAMA) é **"só leitura"** desde 19/11/2026: nota
`20-runbooks/2026-11-19-escopos-de-cliente-varredura-e-observador-0.9.0.md` — *"o radar de óleo de todas as
embarcações, de todas as empresas — só leitura"* e *"`abrirObservador()`: sem transmissão … sem botão de
operação"*. O pedido de hoje **muda isso**: o observador passa a **operar** (pedir transmissão).

**Recomendação:** aceitar, com o limite que já existe — quem decide o que ele alcança é o `pode_ver_camera` +
`pode_o_observador_ver`, que o prendem a **radar de óleo e FLIR**. Ele nunca pede uma câmera comum, nunca
cadastra, nunca vê analytics/HD. A auditoria passa a registrar `pedido do observador <email>`.

## As fases

**Fase 1 — P0 — o observador pode pedir transmissão (é o pedido)**
- `ground/api.py`: o `observador` entra na mesma lista do cliente/operação no `/api/transmissao/iniciar`
  (`eh_operacao` continua sendo só admin/operador/técnico; o observador é um terceiro caso, `quem='observador'`).
  O resto da rota **não muda**: `pode_ver_camera` (que para ele já é radar/FLIR), o stand-by da operação, o
  `ja_aberta`, o teto por câmera, a ordem para o bordo.
- `app/app.js`: o `abrirObservador()` **não** esconde mais os dois botões; o `:90-92` passa a mostrar para
  cliente **e** observador.
- `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py`: a checagem do 403 vira **duas** — o
  observador **pede** e recebe **201** numa câmera de radar; e continua **403** numa câmera comum (o limite
  dele é de TIPO, não de papel).
- prova: teste novo `tests/e2e-ligar-todas-no-observador.py` — entra como observador, clica "ligar todas",
  conta os pedidos que o servidor aceitou e o resumo do botão.

**Fase 2 — P1 — o botão certo para ele**
- "ligar todas" no observador cobre **as embarcações marcadas no seletor** (no print: as 5), **não** a frota
  do mundo: o rótulo diz o número — *"▶ Ligar as 5 embarcações (N câmeras)"* — e sem nada marcado ele não faz
  nada (a tela já avisa). O cliente continua com a carteira inteira, como na 043.
- "⏹ Desligar todas" junto (encerra **só** as sessões dele, como já faz).
- em **série**, uma por vez, com o resumo *"N no ar · N já estavam · N falharam"*.

**Fase 3 — P2 — freio de mão (só se o dono quiser)**
- um teto por clique (ex.: 12 pedidos), porque "a frota inteira" num clique pode afogar o bordo; hoje o
  cliente tem poucas câmeras e o observador pode ter muitas.

## O que NÃO muda

Nada de cadastro, analytics, HD/gravações ou alertas para o observador; nada muda para o cliente, o operador
ou o admin; nenhum campo de banco; a regra de ouro continua (*"o bordo propõe, o admin decide"*; sem plateia o
bordo não transmite). Sem bump de versão (a `VERSION` segue 0.66.0 até o dono testar).

## Risco assumido (dito com todas as letras)

1. O observador deixa de ser "só leitura" — uma regra de 19/11/2026 muda, e com ela o teste que a protegia.
2. Um clique do observador pode pedir **dezenas** de transmissões ao mesmo tempo (a frota das 5 embarcações
   marcadas). A Fase 2 limita ao que está marcado; a Fase 3, ao número.
