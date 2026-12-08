# 033 — O painel do app de captura mostra TODAS as câmeras que gravam

Reversa forward · rodada 033 · aberta em 08/12/2026.

**Entrada (dono, verbatim, 08/12/2026):** *"o dashboard do app de captura, ele mostra apenas o radar de
óleo gerando blocos no hd e apenas 1 processo ativo"* → *"então corrija isso"*.

## Defeitos (D) e requisitos (RF)

| # | Defeito medido | Requisito | Prova | Escala |
|---|---|---|---|---|
| D1 | O painel do bordo (`bordo/index.html`) escrevia *"Processos ativos: 1 de 1"* com **duas** câmeras gravando — `_processos_do_bordo` montava a lista com **um** `gravacao_continua.resumo()` (`api.py:7355`) | RF-01: `_processos_do_bordo()` percorre `cameras_de_gravacao()` e usa `resumo(nome)` por câmera — uma entrada por câmera que grava | `e2e-o-painel-do-bordo-mostra-as-duas-cameras.py` A/B (2 entradas, os blocos de cada uma) | 🟢 CONFIRMED |
| D2 | A linha *"Gravação full-time"* mostrava só o gravador do radar; a chave `gravacao` do payload era de uma câmera (`_gravacao_do_bordo`, `api.py:7385`) | RF-02: o payload ganha `gravacoes` (lista, por câmera) e a tela escreve **uma linha por câmera** (`linhaDaGravacao`); `gravacao` continua (a primeira) para não quebrar tela antiga | idem C/E | 🟢 CONFIRMED |
| D3 | O `bytes`/`blocos` do cartão "HD da gravação" eram de **uma** câmera | RF-03: o cartão soma as câmeras (`bytesGravados`) | idem E | 🟢 CONFIRMED |
| D4 | O motivo declarado importa: câmera ligada **sem o gravador de pé** não pode aparecer como gravando (lição de 27/11/2026) | RF-04: a entrada sai com `gravando: False` **medido** + a `observacao` dizendo que o desejo está ligado e o gravador não; a câmera **não sai** da lista | idem D | 🟢 CONFIRMED |
| D5 | O radar tinha **duas identidades** na lista quando o cadastro devolvia o id dele | RF-05: `_nome_interno` no `cameras_de_gravacao()` (032) é respeitado — o radar é `radar`, nunca o id | `test-a-segunda-camera-que-grava.py` (032) + idem A | 🟢 CONFIRMED |

## Medição que abriu a rodada (bordo `DESKTOP-78DSH57`, app 0.60.0, 18:14 de 08/12/2026)

- catálogo do HD: `cam-…345f…` (radar) **5 blocos / 31.938.501 B**; `cam-…534d…` (`USB Video (1)`)
  **4 blocos / 11.027.633 B** — `ligada: True`, `gravando: True` nas duas;
- painel do app: *"Processos ativos: 1 de 1"*, só o radar com blocos → o gravador estava certo, a
  **tela** lia um gravador só.

## Fora de escopo

- O gravador (a 032 já o fez gravar as duas câmeras).
- O painel do admin (a 032/Fase 3 já mostra o estado por câmera).
