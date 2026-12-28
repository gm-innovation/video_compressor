# 074 F3 — o gravador com freio: 24.012 fragmentos e o ffmpeg morto calado

## Medido (Muse, bancada, 28/12/2026)
- **24.012 blocozinhos menores que 100 KB** na pasta plana do radar entre 26 e 28/12; o log do gravador
  cheio de `I/O error` no muxer `tee`/SRT e o **ffmpeg morto sem alerta**.
- Causa: o laco de `rodar()` (`ground/gravacao_continua.py`) reerguia o ffmpeg **sem espera nenhuma** — cada
  subida doente deixava um fragmento, e o morrer nao aparecia na tela nem no admin.

## Conserto (074/F3)
- **Freio com backoff**: morreu antes de `VIDA_MINIMA_DO_GRAVADOR_S=30 s` = subida doente → conta a
  tentativa e espera `ESPERAS_DO_FREIO = 2/5/15/30/60/120 s` (respeitando o desejo da tela durante a espera).
- **Erro NOMEADO**: `_erro_nomeado_no_log()` le' o rabo do `log/gravador.log` e nomeia o motivo real (disco
  cheio, `I/O error`, `Connection refused`, HTTP 4xx, dispositivo ocupado, sem permissao) — nada de "morreu
  calado".
- **Estado na tela e no admin**: `estado_do_gravador()` (no ar / em FREIO com tentativa, motivo e espera)
  publicado no `/api/bordo` (`"gravador"`) e desenhado no painel do bordo (`data-gravador`).
- **`tee` com `onfail=ignore` no ramo do RELE'**: a falha do mediamtx/SRT **nao mata a gravacao local**.

## Prova A/B (test-093)
- **Base `829634e`**: espera entre subidas **0,05 s e 0,05 s** (sem freio), sem `estado_do_gravador`, sem
  motivo nomeado, sem `onfail=ignore`, sem `data-gravador` → **VERMELHO**.
- **Arvore**: espera **0,46 s → 0,85 s** (backoff crescente), estado `freio` com tentativa 2 e motivo
  `disco cheio: nao ha' espaco para gravar` (lido do log), tee com dois destinos e `onfail=ignore` no rele',
  painel e `/api/bordo` declarando → **VERDE**.

## Pendente de maquina
Aceite na bancada (proxima release validada pelo GitHub): com disco cheio ou SRT recusando, **nada de
milhares de fragmentos** e o motivo **na tela**. Nada aqui esta' provado na maquina ainda.
