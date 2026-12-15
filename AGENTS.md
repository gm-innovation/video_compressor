# Reversa

> Framework de Engenharia Reversa instalado neste projeto.

## REGRA DE OURO (dono, 07/12/2026) — "tudo passa pelo reversa antes de qualquer coisa"

**Nenhum pedido de mudança neste repo começa sem o pipeline forward do Reversa**, seja plano, spec ou código:
`requirements → clarify → plan → to-do` fecham **antes da primeira linha de código**; `coding` só depois;
`audit` só **depois de medir**. Vale para o dono, para qualquer sessão e para qualquer agente (inclusive
codificação terceirizada: o briefing SAI dos artefatos do Reversa). O plano do Hermes
(`.hermes/plans/<data>-<slug>.md`) é o **apontador**, não substitui o artefato em `_reversa_forward/<NNN>-<slug>/`.

## Como usar

Use o fluxo adequado no chat:

- `reversa` — descobrir e documentar um sistema existente
- `reversa-new` — criar PRD e specs para um projeto novo
- `reversa-forward` — implementar ou evoluir código a partir das specs
- `reversa-migrate` — planejar a migração de um sistema legado
- `reversa-docs` — gerar o mini-site visual da documentação
- `impeccable` — design de front-end: criticar, auditar e polir interfaces (Impeccable, Apache 2.0)
- `reversa-agents-help` — consultar o catálogo completo de agentes

## Comportamento ao ativar

Quando o usuário digitar `reversa` sozinho em uma mensagem:

1. Ative o skill `reversa` disponível em `.agents/skills/reversa/SKILL.md`
2. Leia o SKILL.md na íntegra e siga exatamente as instruções do Reversa

## Regra não-negociável

Por padrão, nunca apague, modifique ou sobrescreva arquivos pré-existentes do projeto legado:
o Reversa escreve apenas em `.reversa/`, `_reversa_sdd/`, `_reversa_docs/`, `_reversa_forward/`, `_reversa_bugs/` e `_reversa_refactor/`.
A única exceção é a política configurável abaixo, controlada exclusivamente pelo usuário.

Antes de criar, modificar ou apagar qualquer arquivo fora das pastas próprias do Reversa, leia `.reversa/reversa-config.json` e obedeça ao resultado:

- Arquivo ausente, JSON inválido ou campo com tipo errado: trate como `allowLegacyEdits: false` (falha segura, nenhuma escrita fora das pastas do Reversa).
- `allowLegacyEdits: false`: recuse a escrita, informando o caminho recusado, o estado atual da config e o que o usuário deve editar para liberar.
- `allowLegacyEdits: true` com `allowedPaths` não vazio: escreva apenas em caminhos que casem com algum glob da lista (globs relativos à raiz do projeto, com `/`, suportando `*` e `**`).
- `allowLegacyEdits: true` com `allowedPaths` vazio ou ausente: projeto liberado; avise uma vez por sessão que a liberação é irrestrita.

Nunca crie nem edite `.reversa/reversa-config.json` por iniciativa própria: pedido na conversa não é liberação implícita, alterações nesse arquivo são ato exclusivo do usuário.

## REGRA PERMANENTE (dono, 15/12/2026) — apps vivos e legado descontinuado

**Válida para TODAS as sessões, TODOS os perfis, antes de qualquer ação no repo.**

### Apps VIVOS (os únicos que existem)

| App | Função | Onde |
|-----|--------|------|
| **bordo/board** (captura) | PC de captura autônomo: comprime câmeras, publica SRT, watchdog | `board/agent.py`, `bordo/` (painel informativo local) |
| **ground** (terra) | Recepção, distribuição, API, VPS | `ground/` (API + mediamtx + agentes) |

### WEB (via VPS :8085, não são apps instaláveis)

| Rota | Quem usa |
|------|----------|
| `/admin` | Operação/administração |
| `/app` | Cliente |

### LEGADO DESCONTINUADO — não abrir, não ler para decidir, não testar, não corrigir, não citar como app atual

- `desktop/` — Electron (main.js, servidor.js, package.json, configuração.js, construção de instaladores)
- `entrada/` — tela de login único
- `portal/` — front do operador (Enviar vídeo)

**A regra é permanente:** as pastas acima são referência histórica. O produto hoje é bordo (captura) + ground (terra) + web /admin e /app na VPS.
