# 074 F4 — o `/api/bordo` em tempo de tela (e o radar que nao ligou por isso)

## Medido (28/12/2026)
- **Maquina real**: `/api/bordo` estourou **90 s**. **Acervo simulado**: **11,86 s**, porque CADA requisicao
  varria a pasta de blocos varias vezes — **3 `resumo()` por requisicao e 4 `blocos()` por `resumo`**.
- Deixou de ser so' de tela: as **09:47 o RADAR nao ligou** — "ligar a camera estourou timeout na API
  local" (dono). A mesma rota derrubou comando de verdade.

## Conserto (074/F4)
- **UMA varredura por janela**: `SEGUNDOS_DE_CACHE_DO_ACERVO = 5,0`; `blocos()` e `total_gravado()` leem do
  cache de 5 s (`estatisticas_do_acervo()` conta as varreduras); `limpar_cache_do_acervo()` invalida quando
  o anel apaga (e a gravacao, quando passa a chamar).
- **Uma leitura de diretorio**: `blocos()` trocou **dois `glob`** por **um `os.scandir`** — com 24.012 blocos
  os dois globs varriam a pasta duas vezes, e o `entry.stat()` do scandir vem do proprio directory read.

## Prova A/B (test-094, com o acervo GRANDE de verdade: 24.012 fragmentos + 2.400 blocos)
| | 1a requisicao | 2a requisicao | varreduras |
|---|---|---|---|
| base `829634e` | **13,15 s** | **22,39 s** | 12 por requisicao (sem cache) |
| arvore | **0,94 s** | **0,02 s** | 2 (uma por camera, na mesma janela) |
- Meta do dono (**< 2 s**) batida na bancada com o acervo atual; a conta do total continua igual (26.412
  blocos) e o anel invalida o cache (26.412 -> 26.362 depois de apagar 50).
- Regressoes da area sem quebra: `test-090`, `test-091`, `test-092`, `test-093`, `test-088`, `test-085`,
  `test-086`, `test-063` — verdes.

## Pendente de maquina
O aceite e' na bancada (proxima release validada instalada pelo GitHub): `/api/bordo` em **menos de 2 s**
medido NA MAQUINA com o acervo real, e o radar voltando a ligar sem timeout.
