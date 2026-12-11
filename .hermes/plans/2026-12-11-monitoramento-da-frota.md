# Plano — 055: o Monitoramento (frota) vira a porta de entrada, completo e em tempo real

**Status:** AGUARDANDO APROVAÇÃO (dono) — Reversa no estágio `plan`.
**Artefato que MANDA:** `_reversa_forward/055-o-monitoramento-da-frota/requirements.md` (fonte da verdade; este
arquivo é o apontador do gate + o resumo em fases).
**Pedido (verbatim, 11/12/2026, 2 prints):**

> *"'Monitoramento (frota)' deve vir antes de 'Empresas e configuração', o monitoramento deve ser a tela
> inicial do app admin … um dashboard completo que eu consiga bater o olho e saber como estão funcionando, o
> que está okay, o que não está funcionando, o que precisa ser corrigido, o que é problema do sistema, o que é
> problema de equipamento, o que é problema de internet (cliente) … alertas em tempo real … quantas vezes a
> tela ficou preta e o nosso sistema conseguiu corrigir"*

**Respostas do dono (verbatim, 11/12/2026):** D1 *"o nosso código reinicia o encode quando detecta tela
preta"* · D2 *"por enquanto alerta na tela"* · D3 *"dashboard completo… problema do sistema / equipamento /
internet (cliente)"* · D4 *"colapsar o side bar e deixar o dashboard em tela inteira"* · D5 *"o topo fica se
movendo… precisa alterar apenas o que mudou na atualização, não remontar a tela toda"*.

**Alvo:** `admin/index.html` + `admin/admin.js` (sidebar, `A.tela`, `despacho`, `telaFrota`, canal de eventos)
+ `ground/api.py` (`resumo_da_frota`/stream + contagem de auto-correção) + `fronts/admin.css` + testes.
**Não** toca permissão (limite do observador 053/054 intacto).

## O estado atual, MEDIDO (fato | arquivo:linha)

| # | fato | onde |
|---|---|---|
| E1 | "Empresas e configuração" nasce **ativo e acima** de Monitoramento | `admin/index.html:118-121` |
| E2 | `A.tela: 'empresas'` → o admin **abre em Empresas** | `admin/admin.js:3` |
| E3 | `atualizar()` **redesenha a tela toda** a cada ciclo | `admin/admin.js:179` |
| E4 | Refresh por relógio (15 s / 60 s), **sem push** | `admin/admin.js:103,109` |
| E5 | Cabeçalho com **cronômetro + "atualizado HH:MM:SS"** na faixa do título → o "sobe e desce" | `telaFrota` (topo) |
| E6 | **Já existe** detecção de tela preta (feature 023): `blackdetect` + reabertura automática (`SEM_PRETO_S=2`) | `ground/ingestao.py:242,264`, `ground/enviar_para_vps.py:40,60,125-128` |
| E7 | O `board/agent.py` também reinicia o encode caído (conta `reinicios`) | `board/agent.py:106-121` |

## As fases (prioridade dentro de cada uma)

**Fase 1 — P0 — ordem e tela inicial** (RF-01, RF-02)
- Mover "Monitoramento (frota)" para antes de "Empresas e configuração"; `A.tela` default = `'frota'`; trocar o
  `on` do HTML. Prova: abre no Monitoramento sem clique; 1º item do grupo é o Monitoramento.

**Fase 2 — P0 — monitor dedicado** (RF-08, RF-09 · D4)
- **Sidebar colapsável** (estado lembrado) e **botão de tela cheia** do dashboard.

**Fase 3 — P0 — as duas chatices da atualização** (RF-10, RF-11 · D5)
- **Topo estável** (cronômetro/status não deslocam o layout).
- **Atualização incremental**: só o nó que mudou é redesenhado (nada de remontar a tela toda).

**Fase 4 — P0 — dashboard completo com classificação de causa** (RF-03, RF-04 · D3)
- De relance: o que está **ok**, o que **não funciona**, o que **precisa de correção**.
- Cada estado/ocorrência marcado com a **causa**: **sistema · equipamento · internet (cliente)** (ou "indeterminado").
- Mantém os números de hoje acessíveis (não é redução de blocos — é organização por causa).

**Fase 5 — P0 — alertas em tempo real, com causa e ação** (RF-05, RF-06, RF-12 · D2)
- Fluxo **push** (SSE) no lugar do relógio; cada alerta com sinal + valor + limiar + **categoria** + **ação**;
  "ciente" para o plantão. **Só na tela** (aviso fora do app fica para depois).

**Fase 6 — P1 — a contagem da "tela preta corrigida"** (RF-07 · D1)
- "caiu X · corrigida sozinha Y (Z%)" (hoje/7 dias), da detecção real (`blackdetect` → reabertura, E6/E7),
  separando a origem (bordo/encode × câmera reaberta). "0" só quando de fato houve zero.

## O que NÃO muda

A visibilidade do observador (só radar de óleo e FLIR — 053/054) fica **intacta**; nada muda no que o bordo
publica; **sem bump/release** — a `VERSION` segue 0.66.0 até o seu teste.

## Próximo passo

Reversa avança `to-do` (`actions.md`) e então começa o código — cada correção fecha com prova vermelha antes da
correção, deploy na VPS e o número medido na tela. Aguardando **aprovado**.
