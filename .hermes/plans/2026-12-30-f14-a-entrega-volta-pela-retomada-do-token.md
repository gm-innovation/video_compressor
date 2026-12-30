# Plano — F14 (075): a entrega volta pela retomada do token na troca

**Data:** 30/12/2026 · **Ordem:** medição do dono (11:23–11:30, duas telas) — *"pareamento fechou, entrega
não"* — e `aprovado` dado em seguida.

## Defeito (medido, antes de código)

Terra do Servidor 2 em v0.103.0 com a troca **ACEITA**, mas o bordo sem sinal e **nenhuma entrega medida**. O
processo do terra guardava o token de ingestão da embarcação **ANTIGA** (ele estava de pé desde antes da
troca); `_token_do_bordo` (`ground/api.py:5807`) usava esse token como `esperado`, e o token **correto** do
bordo era recusado para sempre (401 → retoma → mesmo token → 401). `_trocar_licenca` (`ground/api.py:11013`)
não retomava o token da embarcação nova; o descarte (D15/RN-33) só rodava no boot. A bancada → VPS é **outra
causa no ponto de falha** (bordo 0.95.0 **sem retomada**; recusas desde 29/12 18:53:29), mesma raiz (token ×
embarcação).

## Correção (uma frente, sem tocar no que já funciona)

1. `ground/api.py` `_trocar_licenca`: no ramo **aceito**, `retomar_token_da_licenca(lic)` (RN-61), com a
   resposta declarando a `fonte` e a auditoria `token_de_ingestao_retomado` — best-effort.
2. `ground/api.py` `_token_do_bordo`: a regra do descarte vale **a cada entrega** (RN-63) — token de outra
   embarcação nunca é o esperado; sem token desta embarcação, retoma pela chave ali mesmo.
3. `ground/api.py` `/api/saude-do-bordo`: a recusa **nomeia** a causa (RN-62), via `_motivo_do_token`.
4. Sem valor de token em tela, log, auditoria ou memória.

## Prova

`tests/test-097-a-troca-retoma-o-token-na-hora.py` com o **estado real** (o terra de pé com o token da
embarcação antiga; a troca na tela; o bordo entregando com o token da embarcação nova). **Vermelho** em
`8b962c7` (11 falhas — a foto do dono reproduzida) e **verde** no conserto (retomada + auditoria; entrega
aceita e MEDIDA; token antigo recusado com as duas embarcações nomeadas).

## Portões (dono)

Commit sozinho, push sozinho, release pelo GitHub só validada, **deploy só com `aprovado`**. Aceite (§3.8) só
na máquina do dono, com sinal contínuo ≥ 5 min e foto das duas telas nos dois pareamentos.
