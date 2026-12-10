# 051 — requirements (o pedido, verbatim, e o que foi medido)

## O pedido (dono, 10/12/2026)

> *"precisamos trabalhar agora na área de usuários, está meio bagunçado, não sei qual papel é utilizado para
> cada tipo de usuário, não consigo diferenciar por empresa, embarcação ou total"*

Aprovado com **"prossiga"**. Antes disso, o plano foi escrito (`.hermes/plans/2026-12-10-o-escopo-dos-usuarios.md`)
e a tela foi **medida** — nada foi desenhado no escuro.

## As três perguntas do dono e o que a tela respondia

| pergunta | antes | depois |
|---|---|---|
| "qual papel é utilizado para cada tipo de usuário" | papel era `INPUT[text]`; a legenda num parágrafo de 77 caracteres no rótulo | `<select>` de 5 + **cartões** com "enxerga / opera / configura" + a linha de resumo do papel escolhido |
| "diferenciar por empresa" | coluna "Cliente" com o **id cru** (`petrobras`) e **vazia** em 4 das 7 linhas | coluna **"Onde enxerga"** com o **nome** da empresa (`Petrobras`) |
| "diferenciar por embarcação ou total" | não existia coluna de escopo: "todas as da empresa" e "2 de 4" eram **linhas idênticas** | selos `total` · `todas as embarcações` · **`2 de 4`** · `bancada` |

## A medição (sonda `scratch/mede-051-usuarios.py`, navegador real 1440×900, útil 1224 px)

Carteira semeada como a real: 2 empresas (Petrobras 4 embarcações, Shell 1), 7 usuários — um de cada papel, um
cliente sem vínculo (todas) e um cliente com **2** embarcações concedidas.

| # | medido ANTES | medido DEPOIS |
|---|---|---|
| M1 | 4 campos `INPUT[text]` de **281 px** — inclusive papel e cliente | papel e empresa são `SELECT` de 281 px (5 opções cada) |
| M2 | rótulo do papel com **77 caracteres**, quebrando em 2 linhas | 5 cartões + `papel-resumo` de 1 linha |
| M3 | tabela de **9 colunas**, nenhuma dizendo onde a pessoa enxerga | **7 colunas**, com **"Onde enxerga"** |
| M4 | `cliente@` (todas) e `operacao@` (2 de 4) — **linhas idênticas** | `Petrobras · todas as embarcações` × `Petrobras · 2 de 4` |
| M5 | "Cliente" = id cru, vazio em 4 linhas | nome da empresa; `Todas as empresas` nos que veem tudo |
| M6 | observador tinha botão "escopo de acesso" que abria só um recado | detalhe da linha explica somente leitura, **sem caixa** |
| M7 | escopo num painel **abaixo da tabela** (y=711; tabela terminava em **710**), caixas de **1154 px** | detalhe **entre a linha e a próxima** (y_det = y_linha + 57), 194 px, caixas em grade |
| M8 | "Credencial: não verificado" em 7/7 linhas | a coluna só existe quando há credencial medida |

## A regra que a tela passou a MOSTRAR (não mudou — já era a do servidor)

| papel | enxerga | opera | configura |
|---|---|---|---|
| `cliente` | a própria empresa: todas as embarcações dela, ou só as concedidas | sim | não |
| `operador` | todas as empresas (total) | sim | não |
| `admin` | todas as empresas (total) | sim | sim |
| `tecnico` | a conta do PC de captura (bordo) | a bancada | não |
| `observador` | todas as empresas, só radar de óleo e FLIR | **não** (leitura) | não |

Fonte: `ground/api.py` (`PAPEIS_VE_TUDO`, `PAPEL_ADMIN`, `PAPEL_CONFIGURA`, `pode_ver_embarcacao`),
`db/schema-fase4.sql`, `db/schema-fase6.sql` (`usuario_embarcacoes`).

## Fora de escopo (declarado)

- nenhum papel novo e nenhuma regra de autorização nova;
- nada de senha, de bordo, de transmissão ou de banco (só campos de leitura no `GET /api/usuarios`);
- sem release/bump (`VERSION` segue 0.66.0 — regra do dono).
