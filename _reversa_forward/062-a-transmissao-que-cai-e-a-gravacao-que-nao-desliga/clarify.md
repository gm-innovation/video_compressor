# 062 — Clarify (as respostas do dono)

**Dono:** Alexandre · **Data:** 14/12/2026 · **Estado:** clarify fechado, pronto para o `plan`.

## D1 — Quando a transmissão deve parar? (dono, verbatim)

> *"são as duas coisas, se sair da tela por mais de 60s desliga a transmissão, e se bater o tempo
> determinado, também para a transmissão"*

**Decidido:** as DUAS regras valem, e a que chegar primeiro encerra:

1. **Sair da tela de câmeras por mais de 60 s** → encerra (mantém o `SEGUNDOS_SEM_BATIMENTO = 60`,
   `ground/api.py:617`).
2. **Bater o tempo determinado** → encerra (`transmissoes.segundos_max = 900` nas câmeras da bancada).

O que isto trava para o desenho (Fase 3 do plano):

- O motivo mostrado na tela tem de dizer **QUAL** das duas regras disparou (e, quando for queda, o motivo
  real do `transmissoes.motivo` — "a tela do cliente foi fechada" / "o cliente saiu do sistema" / `sem_sinal`),
  nunca o genérico "parada (ninguém assistindo)".
- O `termina_em` (o teto) continua sendo o `criada_em + segundos_max`.
- **Não** é "tela aberta = sessão infinita": a ordem de 24/11/2026 permanece.

## D2 — Gravação e envio da mesma câmera (dono, verbatim)

> *"cara, estava funcionando gravação e transmissão ao mesmo tempo, só quero que volte a funcionar e resolva a
> quebra"*

**Decidido:** gravação e transmissão **voltam a operar ao mesmo tempo** na mesma câmera — é regressão, não
requisito novo. O alvo da Fase 4 é **restaurar** a operação simultânea e eliminar a disputa pelo `dshow`
(`ground/gravacao_continua.py:1474-1490` × o envio), que hoje derruba o envio com
*"a câmera não abriu: pode estar em uso por outro envio"*.

→ **Dúvida de implementação a medir na Fase 1:** o que mudou (o que introduziu a quebra). Não é D de dono.

## D3 — "No ar" pelo quadro ou pela prontidão do mediamtx? (dono, verbatim)

> *"como eu vou saber? só sei o que te enviei"*

**Decidido:** o dono **não decide isto** — é escolha técnica, e sai do que for medido no desenho da Fase 3.

## Estado do Reversa

- `requirements` fechado · `clarify` fechado por este arquivo · **próximo:** `plan` (o `.hermes/plans/`
  vigente) → `to-do` → só então código, com o "aprovado" explícito do dono.
