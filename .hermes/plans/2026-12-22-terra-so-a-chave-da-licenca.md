# Terra — só a chave da licença (rodada 073, Bloco B)

> **Pedido 3 (D7) — o FRONT PROPRIO do terra (dono, 22/12/2026):** plano do Reversa atualizado em
> `_reversa_forward/073-instalador-do-terra-windows/` — `requirements.md` **D7** + aceite **C16..C24**,
> `clarify.md` **RN-13..RN-17**, `roadmap.md` (Pedido 3, fases P0/P1/P2), `actions.md` **T054..T067**, `plan.html`.
> **Status: CHECKPOINT do dono ABERTO** — aguarda o `aprovado` e a **liberacao de gate dos caminhos novos**
> (o front e as provas novas nao estao no `allowedPaths` medido); **nenhuma linha de codigo escrita**.

**Status:** **APROVADO pelo dono em 22/12/2026** (*"Aprovado. D1: /admin na própria máquina com sessão local
dispensada, não /app. Login de acesso remoto inalterado. Prossiga do T014."*). D1 fechada (RN-07/RN-08);
`coding` em andamento desde o T014 (prova vermelha medida).

- **Reversa:** `_reversa_forward/073-instalador-do-terra-windows/` — `requirements.md` (D2 + aceite),
  `clarify.md`, `roadmap.md` (§10 = critério de pronto), `actions.md` (T012…T026).
- **Round:** 0.80.0 (o bump sai do Bloco B).
- **Pedido (verbatim):** *"Corrija o app terra para pedir SÓ a chave da licença. Chame o Reversa antes de qualquer
  código."* / *"ele deveria receber apenas a chave da licença!"*
- **Bloco A desta rodada (feito):** o instalador do terra no Windows + release v0.79.0 (id 492845930), com o
  conserto do D1 (o `.exe` subia sem abrir janela).

## O que o Bloco B entrega

1. Primeira abertura do app terra pede **só a chave** (sem e-mail, senha ou IP digitado).
2. A chave valida no **diretório**, resolve a **identidade do terra**, grava localmente (atômico + backup) e o
   terra **anuncia o próprio endereço**.
3. Chave inválida ou de outra identidade: **recusa com erro claro, nada gravado, auditoria**.
4. Ativado, abre o **painel do terra** sem pedir credencial de ativação (acesso remoto não muda).
5. **Trocar chave** no painel do terra validando antes de substituir (como no bordo na v0.78.0).
6. Isolamento da **070** intacto: nunca adota bordo de outra embarcação; **pendente explícito**.

## Dúvida que fecha o desenho (D1 do `clarify.md`)

Qual tela é "o painel do terra" que abre sem credencial depois de ativado — proposta técnica: **`/admin` na
própria máquina** com a sessão local dispensada (`self._local()` já existe), **não** `/abrir` — e o login de
**acesso remoto não muda**. A palavra do dono fecha a dúvida e libera o T014.
