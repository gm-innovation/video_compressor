# 025 — auditoria (SPEC <-> CODE <-> TEST)

| Regra | SPEC | CODE | TEST | Escala |
|---|---|---|---|---|
| R-A | volta ao `de` no ciclo | `voltarAoInicioDoTrecho()` chamada no `aoTerminarSlot` quando `voltaAoInicio` | prova 025, casos A e B (`minDoVideo` e `S.cursor` dentro de 0,1 min do `de`) | CONFIRMED |
| R-B | 1 bloco e 2+ blocos | `voltaAoInicio` = `lim0.primeiro.arquivo === proximo.arquivo` (cobre o mesmo-bloco) | prova 025 A e B | CONFIRMED |
| R-C | nunca passa do `ate` | `pararNoAte()` inalterada | prova 025: `agulha MAX` <= `ate` + 0,08 nos dois casos | CONFIRMED |
| R-D | re-render no meio nao arrasta | o seek mora SO' no `aoTerminarSlot` (a volta do ciclo); o `usarSlot` voltou ao original | prova 020/022 na regressao (101/101) | CONFIRMED |

Medicao da prova 025 (VPS/desktop, Chromium): **vermelha** sem o conserto (A: `de`=904,70, agulha 904,87, video parado em 60 s; B: idem); **verde** com ele (A: 906,7018; B: 909,6015, video tocando).
