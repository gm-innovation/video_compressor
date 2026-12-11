# 059 — roteiro (as fases, com a prioridade dentro de cada uma)

**Feature:** `059-o-dashboard-do-bordo` · **Antecessor:** 058 · **Ordem do Reversa:** requirements →
clarify → plan → to-do → **coding** → audit → sync.

## Fase 1 — A MEDIDA que ainda não existe: a internet do mês (P0)

- [x] `ground/consumo_de_rede.py`: livro-diário (`saude/consumo-da-rede.json`) com o **delta** dos
      contadores de rede de cada rodada, por dia; `acumulado` desde a instalação; **reset de contador não
      vira número negativo**; falha nunca derruba a captura.
- [x] `registrar_consumo(retrato)` chamado na MESMA rodada que já guarda o ponto da saúde
      (`ground/agente_de_ordens.py:enviar_saude`), em `try/except` como o histórico.
- [x] `resumo()` publica: mês, subido/recebido, média por dia, série de dias, hoje e o acumulado.
- [x] `tests/test-consumo-de-rede-no-mes.py`: dia a dia, reset de contador, virada de mês, soma e média.

## Fase 2 — O dado chega à página (P0)

- [x] `ground/api.py`: o retrato do bordo (`/api/bordo`) leva **`internet`** (o `resumo()` do livro).

## Fase 3 — A TELA (P0)

- [x] Barra de cima **em uma linha** (sai o parágrafo explicativo; fica o selo, o "atualizado" e os botões).
- [x] Primeira dobra com **quatro números**: gravado no total · gravando agora · transmitindo agora ·
      internet no mês.
- [x] **Tabela de câmeras** com "gravando" e "transmitindo" em **colunas separadas** + bitrate, fps e o
      **gravado no total** (blocos · desde) por câmera.
- [x] Cartão **"Internet desta máquina no mês"**: número, média por dia, hoje, acumulado e a **série dia a
      dia**; o que não foi medido diz "não medido" com o motivo.
- [x] Cartão **"Acervo desta máquina"**: tamanho por câmera, o total, e a nota do cliente (baixa e os
      arquivos são apagados ao sair).
- [x] A parede de cartões vira **um detalhe dobrado** (licença, varredura, configuração, processos,
      câmeras de IP, saúde fina) — a primeira dobra é o dashboard.
- [x] `tests/test-dashboard-do-bordo-o-que-grava-e-o-que-transmite.py`: as marcas e as colunas na página.

## Fase 4 — A prova visual (P0)

- [x] Renderizar a **página REAL** (`bordo/index.html`) com o Playwright e um `/api/bordo` de exemplo
      (rota interceptada) → PNG → ler a imagem antes de mostrar.

## Fase 5 — Fecho (P1)

- [x] `audit.md` com o estado de cada critério (🟢/🟡/🔴) e o veredito — 🟢 CONFIRMED.
- [ ] Verificar que o bordo **recebe** isto num instalador novo (bump/release **só depois** do teste do dono).

## Pendências declaradas

- O **consumo do mês só existe a partir da instalação desta versão**: o passado não foi medido (o bordo
  guardava apenas o acumulado desde a instalação) — a tela diz isso, não inventa.
- A série por dia começa com um ponto no dia da instalação (não há 30 dias de histórico).
