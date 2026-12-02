# Audit — 013: a tela de Gravações igual ao mockup congelado

> Feature `013-a-aba-linha-do-tempo-e-as-duas-listas` · rodada **0.46.0** · 02/12/2026
> Veredito: 🟢 **CONFIRMED** no que foi medido · 🔴 **GAP** na prova de campo (o app de captura está congelado)

## 1. O que foi medido (e onde)

| Medida | Onde | Resultado |
|--------|------|-----------|
| A prova da rodada | `tests/e2e-a-tela-de-gravacoes-igual-ao-mockup.py` | **44/44** — e a **VERMELHA**, com 17 falhas, está commitada em `b60c8f2` |
| A regressão inteira | `tools/regressao-0130.py` | **TUDO VERDE (89 provas)** — a rodada anterior fechou com 88; a prova da 013 entrou na lista |
| As 3 provas que mediam o contrato da 012 | `e2e-os-seis-ajustes-da-tela-de-gravacoes.py`, `e2e-pagina-unica-de-gravacoes.py`, `e2e-trecho-que-chega-depois.py`, `e2e-tela-do-radar-hd-do-cliente.py` | **rc=0** (as 4 rodadas direto, depois do ajuste) |
| O defeito do prazo | a prova da 013 exige data no formato `dd/mm/aaaa` no texto da lista | 🟢 sai `02/12/2026 13:46` onde antes saía **`guarda até Invalid Date`** |
| O contrato preservado | `data-guarda` na lista do HD e o `<a href="/api/hd/baixar?id=…">` no cabeçalho | 🟢 as duas provas antigas seguem medindo os dois |

## 2. O que mudou de contrato (e por quê)

As 3 provas antigas não foram "consertadas" para passar: elas **mediam um contrato que o dono mudou** em
02/12/2026. Cada ajuste está comentado no lugar:

1. A aba **inicial** passou a ser a "Linha do tempo" (*"falta a aba de linha do tempo que é a inicial da tela
   de gravações"*) → a prova da 012 clica na aba "Gravado ao Vivo" antes de medir o bloco do cliente.
2. A lista do cliente virou o **cartão da aba "Gravado ao Vivo"** (*"lista de gravações também, da mesma forma
   que a aba 'Gravado do HD'"*) → o título medido passou de "Suas gravações" para "Gravado ao Vivo".
3. A frase do trecho pronto passou a ser a **linha do mockup** → a prova do "trecho que chega depois" mede
   `/guardado no lado terra/` no lugar de `/trecho completo em terra/`.

## 3. GAP (não medido — e dito como GAP)

- **A prova de campo no PC de captura** (`DESKTOP-78DSH57`, com `LECSOR_ACERVO=1`) continua pendente. O bordo
  **não foi tocado** nesta rodada: a rodada é de tela do terra, e o app de captura segue congelado até a ida
  presencial (build novo + pendrive).
- A **miniatura do bloco na fita** (B-03) e o re-encode dos blocos 4:2:2 antigos seguem fora de escopo.

## 4. Veredito

🟢 **CONFIRMED**: o front da tela de Gravações está igual ao desenho congelado (as 3 abas, os cartões com as
duas listas, o cabeçalho e a barra do player e o prazo em data válida), medido por 44 checagens próprias e pela
regressão inteira em 89 provas verdes — com 🔴 **GAP** honesto na prova de campo do app de captura, que esta
rodada não toca.
