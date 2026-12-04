# Plano — feature 022: a agulha volta ao INICIO no `ate` marcado (rodada 0.55.0)

## O pedido (dono, 03/12/2026)

> "quando a agulha chega ao final do trecho marcado, ela deveria retornar ao início do trecho, mas ela passa
> alguns segundos e somente depois retorna ao início do trecho" (1 imagem)

## O defeito (medido — sonda 031f, VPS ao vivo)

O retorno ao começo do trecho (o ciclo D-1) é disparado pelo `aoTerminarSlot`, que só roda quando o **BLOCO**
termina. O `ate` marcado na fita quase nunca cai na borda de um bloco de 60 s, então o player tocava **além do
trecho** até o fim do último bloco:

- `ate` marcado = **11:48:49** (dentro do bloco de 11:48);
- minuto máximo da agulha = **11:48:59,85** → **10,6 s** de vídeo além do fim do trecho.

O botão da fita confirma o `ate` fracionário: `minutos = ceil(ate) - floor(de)` ("4 min" no print do dono).

## A correção

`pararNoAte(slot)` — chamada pelo `agulhaDoVideo()` (que o `animarAgulha` roda a cada quadro): no **último
bloco do trecho**, ao alcançar o `ate` marcado, faz o ciclo D-1 **na hora** (o `<video>` troca para o
**primeiro bloco** do trecho e busca o `de`). Corre **antes** da bandeira da agulha do usuário (021) — o fim
do trecho manda. Sem trecho marcado, sai cedo (nada muda).

## Fases

- **F1 (P0)** — `pararNoAte` + o gancho no `agulhaDoVideo`; prova `tests/e2e-o-fim-do-trecho-no-ate.py`
  (VERMELHA contra a 0.54.0: sobra de 10,0 s e sem retorno; VERDE com o fix).
- **F2 (P0)** — regressão 97 → **98 provas**; deploy na VPS.
- **F3 (P1)** — bump 0.55.0, release, vault.

## O que NÃO muda

O app de captura segue congelado; o bordo continua mandando blocos de 60 s; o ciclo D-1 (020), o player só no
trecho, a agulha onde o dono clica (021), a agulha/recorte da fita (019), a janela congelada do arrasto (015)
e a banda do HD (018) seguem valendo.
