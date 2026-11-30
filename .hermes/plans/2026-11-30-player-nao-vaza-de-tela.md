# Plano — 006: o player não pode vazar para fora da tela de Gravações (0.39.0)

> Pedido do dono (30/11/2026): *"quando retorno da página 'Gravações' e vou para 'Visualizar', as páginas
> são 'misturadas'"*.
> Método: Reversa. **Nada é implementado antes do "aprovado".**

## Causa (medida, não é opinião)

O player `#hd-trecho` (`app/index.html:123`) é **irmão** de `#palco`, **fora** dos contêineres de tela. O
`desenharTela()` esconde `#hd-filtro` (`app/app.js:1612`) e `#hd-linha-do-dia` (`:1615`) fora de
`gravacoes`, mas **não** esconde o `#hd-trecho`: quem o liga/desliga é só o `desenharTrecho()`, chamado
**apenas** no ramo `gravacoes` (`:1642`). Indo para Visualizar, o `desenharTrecho()` não roda → o player fica
na tela e o `<video>` continua tocando.

## Fases

### Fase 1 — A causa presa (FALHA antes da correção) · P0
- Prova de tela nova (`tests/e2e-o-player-nao-vaza-de-tela.py`) **nasce VERMELHA**: abre Gravações, toca um
  trecho, vai para Visualizar e exige o player **escondido** — hoje ele fica visível.

### Fase 2 — A correção (o player pertence a uma tela só) · P0
- `app/app.js` `desenharTela()`: `$('hd-trecho').classList.toggle('oculto', S.tela !== 'gravacoes' || !S.tocando)`
  junto do `#hd-filtro`/`#hd-linha-do-dia` (mesmo mecanismo, uma linha).
- Ao sair de Gravações, **pausar** os dois `<video>` (nada de tocar escondido) · **P0** (RF-02).
- Ao voltar, o `desenharTrecho()` do ramo `gravacoes` **retoma** o vídeo que estava aberto · **P0** (RF-03).

### Fase 3 — A prova de tela da jornada inteira · P0
- `tests/e2e-o-player-nao-vaza-de-tela.py`: Gravações com o player aberto → Visualizar (**player ausente**,
  a grade de câmeras presente) → Câmeras (idem) → voltar a Gravações (**player de volta e tocando**), sem
  erro de JavaScript.

### Fase 4 — Fechamento · P1
- Registrar na suíte (`tools/regressao-0130.py`, bloco `RODADA 0.39.0`); bump `0.39.0`; deploy na VPS;
  build; release no GitHub; nota no vault — **só com autorização explícita de push**.

## O que NÃO muda

- O **bordo** (`ground/api.py` sem diff) e o player da `005` (esta rodada é só o vazamento entre telas).
