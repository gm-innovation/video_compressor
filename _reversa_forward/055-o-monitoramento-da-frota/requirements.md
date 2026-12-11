# 055 — requirements

> Feature: `055-o-monitoramento-da-frota`
> Data: `2026-12-11`
> Estágio: `requirements` (respostas do dono registradas — dúvidas encerradas)
> Confidência: 🟢 CONFIRMADO · 🟡 INFERIDO · 🔴 LACUNA

## 1. Pedido (dono, verbatim, 11/12/2026, com 2 prints: o sidebar e a tela de hoje)

> *"'Monitoramento (frota)' deve vir antes de 'Empresas e configuração', o monitoramento deve ser a tela
> inicial do app admin. preciso que a tela de monitoramento seja simples de entender e preciso de todos os
> alertas em tempo real, qualquer erro ou problema que aconteça eu preciso saber antes do cliente, preciso de
> informações claras de tudo que está acontecendo e por quê. preciso saber por exemplo quantas vezes a tela
> ficou preta e o nosso sistema conseguiu corrigir"*

## 1.b Respostas do dono (verbatim, 11/12/2026 — fecham o `clarify`)

> **D1:** *"você sabe o que é tela preta, o nosso código reinicia o encode quando detecta tela preta"*
> **D2:** *"por enquanto alerta na tela"*
> **D3:** *"a questão não é redução de blocos, o que eu quero é um dashboard completo que eu consiga bater o
> olho e saber como estão funcionando, o que está okay, o que não está funcionando, o que precisa ser
> corrigido, o que é problema do sistema, o que é problema de equipamento, o que é problema de internet
> (cliente)"*
> **D4:** *"preciso poder colapsar o side bar e deixar o dashboard em tela inteira, para eu deixar um monitor
> dedicado a ele"*
> **D5:** *"dois problemas com a atualização: o topo fica se movendo de acordo com o andamento do cronômetro e
> informação de mudanças ou sem mudança, isso é chato, não quero que fique esse sobe e desce de tela, outra
> coisa é que toda vez que atualiza, remonta a tela toda, precisa alterar apenas o que mudou na atualização,
> não remontar a tela toda"*

## 2. O estado atual, MEDIDO (fato | arquivo:linha)

| # | fato | onde |
|---|---|---|
| E1 | O 1º item do grupo **Configuração** é "Empresas e configuração" e nasce **ativo**; Monitoramento vem **depois** | `admin/index.html:118-121` |
| E2 | A tela inicial é `A.tela: 'empresas'` — o admin **abre em Empresas** | `admin/admin.js:3` |
| E3 | `despacho` roteia as telas (`empresas: telaEmpresas, frota: telaFrota, …`) | `admin/admin.js:418` |
| E4 | A tela de hoje (`telaFrota`) tem **7 blocos**: veredito, 5 KPI, câmeras/embarcação, distribuição, disponibilidade 7d, conexões, embarcações+alertas | `admin/admin.js:2975-3128` |
| E5 | Refresh **por relógio** (15 s telas / 60 s saúde) — **sem push**; e o `atualizar()` **redesenha a tela toda** (`desenharTela`) | `admin/admin.js:103,109,179` |
| E6 | O cabeçalho mostra **cronômetro** ("08:11:47") **e** "atualizado 08:11:36" na **mesma faixa** do título — é o que "sobe e desce" | `telaFrota` (topo) `admin/admin.js:2975-3000` |
| E7 | Dados de `GET /api/frota-resumo` → `resumo_da_frota()`; alerta **derivado no servidor** | `ground/api.py:2278,5244,2347` |
| E8 | **Já existe detecção de tela preta** (feature 023): `blackdetect` grava um arquivo lateral `.quadro-preto`; `quadro_preto()` decide (`SEM_PRETO_S=2`) e o bordo **reabre a câmera sozinho** ("reabrindo sozinho") | `ground/ingestao.py:242,264`, `ground/enviar_para_vps.py:40,60,125-128` |
| E9 | O `board/agent.py` também **reinicia o encode que cai** (watchdog de processo, conta `reinicios`) | `board/agent.py:106-121` |
| E10 | A contagem de auto-correção **não** está exposta em nenhuma tela (só nos logs/laterais) | (ausência confirmada) |

## 3. Personas e cenários

| Persona | Objetivo | Cenário-chave |
|---|---|---|
| **Admin/operação LECSOR** | Bater o olho e saber **o que está ok, o que não está e de quem é o problema** | Monitor dedicado só com o dashboard em tela cheia |
| **Admin** em plantão | Distinguir **problema do sistema × do equipamento × da internet do cliente** | O alerta diz a **categoria**, não só "fora do limiar" |
| **Admin** | Saber **primeiro** que algo quebrou | Alerta na tela em tempo real, antes do cliente reclamar |

## 4. Regras de negócio (novas ou alteradas)

1. **RN-01:** "Monitoramento (frota)" **antes** de "Empresas e configuração" **e** é a **tela inicial** do admin. 🟢
2. **RN-02:** a tela é um **dashboard COMPLETO** (não reduzir blocos): de relance mostra o que está **ok**, o que
   **não está funcionando**, o que **precisa de correção** — mantendo os números de hoje acessíveis. 🟢
3. **RN-03:** **toda** ocorrência é **classificada por CAUSA**: **sistema · equipamento · internet (cliente)** —
   é o que separa "nosso problema" de "problema do cliente". 🟢
4. **RN-04:** os alertas chegam **em tempo real** (push; alvo ≤ 5 s) e cada um diz **o porquê** (sinal, valor,
   limiar, categoria e ação). 🟢
5. **RN-05 (D1 — encerra a dúvida):** **"tela preta" é a câmera mandando quadro preto** e o **código já a
   detecta e corrige** (reabre o encode/câmera — E8/E9). O dashboard **conta** "caiu X · corrigida sozinha Y
   (Z%)", com a origem (bordo/encode × câmera reaberta). Fonte = o evento real (`blackdetect`/reabertura). 🟢
6. **RN-06 (D4):** o **sidebar colapsa** e o dashboard vai a **tela cheia**, para um **monitor dedicado**. 🟢
7. **RN-07 (D5a):** o **topo não se move** — o andamento do cronômetro/status **não** pode fazer a tela "subir e
   descer"; o cabeçalho tem altura/chão estáveis. 🟢
8. **RN-08 (D5b):** a atualização é **incremental** — muda **só o que mudou** (não remonta a tela toda). 🟢
9. **RN-09 (D2):** por ora **só alerta na tela**; aviso fora do app fica como melhoria nomeada. 🟢
10. **RN-10:** nada muda na visibilidade do observador/cliente (053/054). 🟢

## 5. Requisitos funcionais

| ID | Requisito | Prioridade | Critério de aceite | Conf. |
|----|-----------|------------|--------------------|-------|
| RF-01 | Monitoramento **antes** de "Empresas e configuração" no sidebar | Must | O 1º item do grupo Configuração é Monitoramento | 🟢 |
| RF-02 | Monitoramento é a **tela inicial** | Must | Ao abrir o admin, a tela desenhada é `frota`, sem clique | 🟢 |
| RF-03 | **Dashboard completo** de bater o olho (ok · não-funciona · a corrigir) | Must | Há o veredito + a situação por embarcação, sem perder os números de hoje | 🟢 |
| RF-04 | **Classificação por causa**: sistema · equipamento · internet (cliente) | Must | Todo alerta/estado traz **uma** dessas categorias (ou "indeterminado") | 🟢 |
| RF-05 | **Alertas em tempo real** (fluxo, ≤ 5 s) | Must | Evento novo aparece **sem recarregar** em ≤ 5 s | 🟢 |
| RF-06 | Alerta com **causa e ação** ("o porquê") | Must | Todo alerta exibe sinal + valor + limiar + categoria + ação | 🟢 |
| RF-07 | Contagem de **auto-correção da tela preta** | Must | Mostra "caiu X · corrigida Y (Z%)" (hoje/7 dias), do evento real (E8/E9) | 🟢 |
| RF-08 | **Colapsar o sidebar** | Must | Um controle recolhe/expande o menu; o estado permanece | 🟢 |
| RF-09 | **Tela cheia** do dashboard | Must | Um controle põe o dashboard em tela inteira (monitor dedicado) | 🟢 |
| RF-10 | **Topo estável** (sem sobe-e-desce) | Must | O cronômetro/status não move o layout ao longo do tempo | 🟢 |
| RF-11 | **Atualização incremental** | Must | Ao atualizar, só o que mudou é redesenhado (nó preservado quando o valor não muda) | 🟢 |
| RF-12 | Marcar alerta como **ciente** | Should | "ciente" atenua/registra quem/quando | 🟡 |
| RF-13 | Aviso **fora do app** no crítico | Won't (por ora) | D2: fica como melhoria nomeada | 🟢 |

## 6. Requisitos não funcionais

| Tipo | Requisito | Evidência / justificativa | Conf. |
|------|-----------|---------------------------|-------|
| Desempenho | Push de alerta ≤ **5 s** (hoje 15-30 s — E5) | E5 | 🟢 |
| Desempenho | Atualização **sem remontar** a tela (E5/D5) | E5 | 🟢 |
| UX | Topo sem deslocamento — altura de cabeçalho estável (E6/D5) | E6 | 🟢 |
| Observabilidade | Todo número **medido**; sem medição = "não medido", nunca 0 | `admin/admin.js:2770` | 🟢 |
| Escopo | A visibilidade do observador/cliente (053/054) intacta | `pode_ver_camera` | 🟢 |

## 7. Critérios de aceitação

```gherkin
Cenário: entrada e tela inicial
  Dado o admin autenticado
  Quando abro o app admin
  Então a tela inicial é "Monitoramento (frota)"
  E no sidebar ele aparece antes de "Empresas e configuração"

Cenário: classificação por causa
  Dado um evento de falha
  Quando ele aparece no dashboard
  Então traz a categoria (sistema, equipamento ou internet do cliente)

Cenário: tela preta corrigida
  Dado um bordo que mandou quadro preto e foi reaberto sozinho
  Quando abro o monitoramento
  Então vejo "caiu X · corrigida Y" da janela escolhida, do evento real

Cenário: topo estável e atualização incremental
  Dado o dashboard aberto por alguns minutos
  Quando o cronômetro anda e a atualização roda
  Então o topo não sobe/desce e só o que mudou é redesenhado

Cenário: monitor dedicado
  Dado que quero um monitor só para o dashboard
  Quando colapso o sidebar e ponho em tela cheia
  Então o dashboard ocupa a tela inteira

Cenário: nada quebrou fora do escopo
  Dado um observador e um cliente
  Quando uso o app como antes
  Então a visibilidade (radar de óleo + FLIR) continua como na 054
```

## 8. MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01, RF-02 | Must | Pedido literal, risco baixo |
| RF-03, RF-04 | Must | "dashboard completo" + separar sistema/equipamento/internet é o núcleo da D3 |
| RF-05, RF-06 | Must | "antes do cliente" + "por quê" |
| RF-07 | Must | O dono citou o número ("tela preta corrigida") |
| RF-08, RF-09 | Must | D4 (monitor dedicado) |
| RF-10, RF-11 | Must | D5 (as duas chatices da atualização) |
| RF-12 | Should | Ajuda o plantão |
| RF-13 | Won't | D2: fora do app fica para depois |

## 9. Esclarecimentos

Respostas verbatim do dono em **§1.b**. Fecham o estágio `clarify`: D1 encerrada (tela preta = quadro preto já
detectado/reaberto), D2 = só na tela, D3 = dashboard completo com classificação de causa, e surgem **D4**
(sidebar colapsável + tela cheia) e **D5** (topo estável + atualização incremental) como requisitos.

## 10. Lacunas

> Nenhuma `[DÚVIDA]` pendente. (As 3 do documento inicial foram respondidas em §1.b.)

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-11 | Versão inicial gerada a partir do pedido do dono (2 prints) | reversa |
| 2026-12-11 | Dúvidas D1-D3 respondidas pelo dono; abertos D4/D5 como requisitos | reversa |
