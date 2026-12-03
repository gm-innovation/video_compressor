# Roadmap — a agulha e a seleção da fita (feature 019 / rodada 0.52.0)

Pipeline Reversa: `requirements` → `clarify` → `plan` → `to-do` → `coding` → `audit` → `sync`.
Duas rodadas de portão: (1) o plano aprovado pelo dono (*"prossiga"*, 03/12/2026); (2) a prova e o audit.

Medições que abriram a rodada (tela real, 03/12/2026):

| # | Medida | Antes (0.51.0) | Alvo | Depois (0.52.0) |
|---|--------|----------------|------|-----------------|
| 1 | agulha × clique (1366×768, zoom 20) | **22,4 px** | ≤ 4 px | **0,8 px** |
| 2 | agulha × clique (1920×1080, zoom 5) | **148,0 px** | ≤ 4 px | **0,8 px** |
| 3 | borda da faixa (1920×1080, zoom 5) | **146,4 px** | ≤ 4 px | **0,6 px** |
| 4 | `top` da fita ao abrir o trecho | **+475 px** (medido na sonda 024) | 0 px | **0,0 px** |
| 5 | arrasto com o trecho aberto | **não marca** (`S.selecao=None`) | marca | marca |

## Fase 1 — a agulha no clique (P0) ✅
- **P0** O clique leva a agulha ao ponto clicado **no segundo**: `S.cursor = a.base` (era `Math.round`).
- **P0** O bloco apontado passa a ser o do `Math.floor(c)` (o bloco de início `m` cobre `[m, m+1)`) — o
  `Math.round` pulava para o bloco seguinte quando o clique caía na segunda metade do minuto.
- **P0** O balão segue `hh:mm:ss` (`hhmmss` já aceitava a fração).

## Fase 2 — o recorte no segundo (P0) ✅
- **P0** `S.selecao = { de, ate }` fracionários (o `Math.round` sai do `pointermove` e do `soltar`).
- **P0** O limiar de "moveu" deixa de ser **1 minuto** (54 px no zoom de 20) e passa a **4 px** de dedo — era o
  que fazia um arrasto curto "não funcionar".
- **P0** `minutosDaSelecao` cobre a marcação pelo **bloco**: `ceil(ate) − floor(de)` (o bordo segue com blocos
  de 60 s; o protocolo não muda).
- **P0** O rótulo do trecho sai no segundo (`hhmmss`), não no `hhmm` arredondado.

## Fase 3 — a fita firme (P0) ✅
- **P0** O palco do player **sempre** ocupa o lugar dele (`montarVazio()`); o `desenharTela()` deixa de esconder
  o `#hd-trecho` sem trecho. A fita não sobe nem desce — o gesto de seleção nunca cai fora da trilha.
- **P0** CSS: `#hd-trecho` sem o `:not(.oculto)` (o palco vale sempre); a caixa vazia `.duplo-video.vazio`
  centraliza a instrução; `#hd-trecho .vazio-trecho` formata o texto.

## Fase 4 — a prova (P0) ✅
- **P0** `tests/e2e-a-agulha-e-a-selecao-da-fita.py` — **18 falhas** contra o código da 0.51.0
  (`scratch/019-vermelho.log`) → **TUDO VERDE** depois (`scratch/019-verde.log`). Listada em
  `tools/regressao-0130.py` (94 → 95 provas).
- **P0** Regressão inteira verde (95 provas) — nenhuma prova antiga afrouxada.
- **P0** Defeito preso à SPEC↔CODE↔TEST: a prova aponta as linhas que causavam (`Math.round` do cursor e da
  seleção) e as que passam a valer.

## Fase 5 — publicação (P0) ⏳
- **P0** Bump 0.51.0 → **0.52.0**; deploy na VPS; build do exe; `bash tools/publicar-releases.sh` (release
  `v0.52.0`), sha256 local == digest do asset.
- **P0** Audit + sync + nota no vault.

## O que NÃO mudou (rede de caracterização)
- A agulha do vídeo (`agulhaDoVideo`) continua fracionária — a 007 não foi tocada.
- A janela congelada no `pointerdown` (`S.janelaIni`, prova 015) continua.
- O protocolo do bordo (blocos de 60 s) é o mesmo; nada muda no app de captura (congelado).
- A banda do HD e o "ninguém acompanhando" da 0.51.0 (018) seguem valendo.
