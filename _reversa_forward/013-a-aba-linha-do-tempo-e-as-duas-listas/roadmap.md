# Roadmap — 013: a tela de Gravações igual ao mockup congelado

> Feature: `013-a-aba-linha-do-tempo-e-as-duas-listas`
> Rodada: **0.46.0** · Data: `2026-12-02`
> Front alvo: `mockup.html` + `mockup-1366x768.png` + `mockup-hd-player-1366x768.png` (sha256 `640461c5…`, o
> mockup da 012 que o dono mandou de volta dizendo *"tem que ser esse front!"*) + `mockup-ao-vivo-1366x768.png`
> Plano: `.hermes/plans/2026-12-02-tela-de-gravacoes-igual-ao-mockup.md`

## 1. Objetivo

Fazer a tela de Gravações do cliente **ser** o mockup aprovado: as três abas ("Linha do tempo" **inicial**, com a
fita; "Gravado do HD" e "Gravado ao Vivo" como **listas**), o cartão + a tabela de cada lista, o cabeçalho do
player com os controles do desenho, a barra de reprodução própria e a linha única do trecho marcado — e o prazo
de guarda em **data válida** (hoje sai `guarda até Invalid Date`).

## 2. As palavras do dono (verbatim)

- *"a tela de gravação segue no padrão antigo, só tem as duas abas de gravado do hd e gravado ao vivo, mas não
  tem nada dentro delas e falta a aba de linha do tempo que é a inicial da tela de gravações"*
- *"é lógico! nas outras abas são as listas"* · *"a" só o que foi gravado do hd* · *"lista de gravações também,
  da mesma forma que a aba 'Gravado do HD', os nomes das abas são auto explicativos"* · **"tem que ser esse
  front!"**

## 3. Fases

### Fase 1 — a aba "Linha do tempo" (P0)
- Três abas na ordem **Linha do tempo · Gravado do HD · Gravado ao Vivo**; a inicial é a "Linha do tempo".
- A janela do player/fita (`#hd-janela-player`) é o conteúdo dela: nas outras duas abas ela sai de cena (com um
  trecho aberto ela volta, por cima).
- A nota *"os trechos ficam no terra 7 dias ou até o download"* à direita da barra de abas.

### Fase 2 — as duas listas como os cartões do mockup (P0)
- HD: cartão com o cabeçalho *"Gravado do HD · os trechos que você tirou do HD do barco"*, o botão *"escolher
  outro trecho no HD"* (leva à fita) e a tabela `embarcação / câmera / trecho / duração / tamanho / guarda até`
  + `assistir`/`baixar`. **Sem** o acervo do HD do bordo (decisão "a" do dono).
- Ao Vivo: cartão com o cabeçalho, a nota da regra J5 e a tabela `embarcação / câmera / quando / duração / tamanho`
  + `baixar`.
- Sem trecho: o cartão diz o motivo e onde se pede.

### Fase 3 — a janela do player do mockup (P0)
- Cabeçalho: `Reprodução do trecho · dd/mm/aaaa hh:mm:ss` (sem o sufixo do arquivo), pausa, `baixar o trecho
  (N min)`, tela cheia e `← voltar para a lista`.
- Barra de reprodução própria: `−10 s`, a fita de progresso, `+10 s`, `atual / total` e volume.
- A linha única: `trecho marcado na fita A → B · N min` · `X MB — guardado no lado terra` · `o streaming só se
  mantém enquanto você está acompanhando`.

### Fase 4 — o prazo de guarda válido (P0)
- `Date.parse(criado_em)` (o valor já vem com offset) → `guarda até dd/mm/aaaa hh:mm`.

## 4. Provas

- `tests/e2e-a-tela-de-gravacoes-igual-ao-mockup.py` — a prova da rodada (**44 checagens**): as 3 abas e a
  inicial, a fita só na aba dela, os cartões/tabelas das duas listas, o botão "escolher outro trecho no HD", o
  prazo em data válida, o cabeçalho do player (4 controles + título sem o nome do arquivo), a barra própria
  (5 controles) e a linha única. **Vermelha** em `b60c8f2` (17 falhas).
- `tools/regressao-0130.py` — a prova entrou na lista; a rodada fecha com a regressão inteira verde.

## 5. O que NÃO muda

- O lado bordo (o app de captura segue congelado), o admin, o cadastro de câmeras, o teto, a regra J5, a
  segurança das credenciais e a API (`ground/api.py` não foi tocado nesta rodada).

## 10. Checklist de fecho

- [X] `requirements.md` (com o §12: o front alvo e as 9 divergências medidas)
- [X] `clarify` (D-01, D-02, D-03 respondidas pelo dono em 02/12/2026)
- [X] plano em `.hermes/plans/2026-12-02-tela-de-gravacoes-igual-ao-mockup.md`
- [X] prova vermelha ANTES do código (`b60c8f2`, 17 falhas)
- [X] `coding` (Claude? não: feito aqui — `app/index.html`, `app/app.js`, `fronts/vms.css`)
- [X] Regressão inteira **TUDO VERDE (89 provas)** na 0.46.0 — a prova da 013 entrou na lista do `tools/regressao-0130.py`
- [X] `audit.md` fechado depois da medida (🟢 CONFIRMED no que foi medido; 🔴 GAP na prova de campo, que a rodada não toca)
- [X] bump 0.46.0 + release **`v0.46.0` (id 466419034)** + deploy na VPS (`active`, os marcadores da rodada no código publicado) + a nota no vault (**`cffcc71`**)

**A rodada 013 está FECHADA: tudo verde e publicado.**

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-02 | Rodada aberta a partir do print + do mockup devolvido pelo dono | Hermes |
| 2026-12-02 | Implementação (as 4 fases) + prova da rodada em 44/44 | Hermes |
| 2026-12-02 | Regressão 89/89 verde, audit fechado, 0.46.0 publicada (release id 466419034) e a nota no vault (`cffcc71`) | Hermes |
