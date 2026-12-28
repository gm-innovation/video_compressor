# 074 — adendo do QuickSync (aprovado pelo Alexandre, 28/12/2026): a sonda derrubava o teto

## Medido (Muse, no PC de captura `DESKTOP-78DSH57`, 28/12 10:41)
- A sonda do `h264_qsv` estourou **timeout na subida do app** (sob carga) e o resultado ficou **cacheado pelo
  processo inteiro**: `ground/ingestao.py:221-248` (`_qsv_ok`, "Sonda o `h264_qsv` UMA vez por processo"),
  **sem retry** e **sem a tela declarar** que o encoder caiu.
- Com isso o bordo caiu para encode por software e o teto foi para **2** (`MAX_ENVIOS_SOFTWARE`,
  `ground/ingestao.py:211,214-218`), **recusando a Cam1** com Radar e Cam2 no ar (`ao_vivo:1405-1410`) e a
  **CPU em 100%** por software.
- Rodando a MESMA sonda a mão agora: **passa em 890 ms** (720p em 857 ms), GPU Intel UHD Graphics, driver
  **31.0.101.2140** OK. Ou seja: **o QuickSync funciona** — quem falhou foi a sonda.

## Conserto (074/F7)
- `ground/ingestao.py`: a sonda faz **retry com espera** (`SONDAGENS_DA_SONDA=3`, backoff 0,5/1,5 s) —
  **timeout não é resposta**; só declara indisponível com **erro real e repetido**, **nomeado no log**
  (`_qsv_motivo`/`_qsv_ultimo_erro`).
- **Re-sonda antes de recusar envio por teto**: `resondar_antes_de_recusar()` é chamada dentro do `ao_vivo`
  **antes** do retorno de recusa — o teto do software só vale se o hardware realmente não subiu.
- **Declaração**: `estado_do_encode()` (encoder vigente, motivo da queda, teto vigente, nº de sondagens) vai
  no `/api/bordo` (`"encode"`) e o painel do bordo mostra a linha (`data-encoder`); a **recusa por teto**
  passou a dizer o encoder vigente, o motivo e o teto — *"'teto de 2' nunca aparece sem explicação"*.
- **Não** se resolve por `LECSOR_MAX_ENVIOS=6`: isso só levanta o teto **com encode por software e CPU a
  100%**. O conserto é a sonda e a declaração, não o número.

## Prova (A/B, test-092)
- **Vermelho na base**: sonda que estoura timeout na 1ª tentativa e passaria na 2ª → **1 tentativa**, teto
  **2** (`o teto NAO caiu por causa do timeout (veio 2 …)`), sem `estado_do_encode`.
- **Verde na árvore**: 2 tentativas → QuickSync vigente, **teto 6**, `max_envios()=6`; 3 erros reais repetidos
  → software com motivo nomeado e teto 2; a recusa por teto declara encoder/motivo/teto; `/api/bordo` publica
  `encode` e o painel marca `data-encoder`.
- `test-063` (encode/teto) **sem quebra** (verde na árvore e na base).

## Pendente de máquina
Aceite na bancada: **Cam1, Cam2 e Radar transmitindo ao mesmo tempo junto com a gravação, sem recusa por
teto** — na próxima release validada instalada pelo GitHub. **Nada aqui está provado na máquina ainda.**
