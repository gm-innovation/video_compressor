# 28/12/2026 — o disco que lota com a cota "respeitada" e o vivo que não sobe (MEDIDO)

Fonte: Muse, via SSH na máquina `DESKTOP-78DSH57` (app de bordo **v0.74.0**) + medição desta bancada por
`arquivo:linha` no `main` (`e572a10`). Nada aqui é relato: cada linha traz o instrumento.

## 1. A cota vale POR CÂMERA (causa do disco cheio)

| medido | instrumento |
|---|---|
| Painel admin: **45,4 GB de 50 GB**; cota de 50 GB configurada desde 17/12 (`hd-escolha.json`, `cota_gb: 50.0`) | leitura da máquina (Muse) |
| `ground/hd` com **95,82 GB** de MP4: pasta plana do radar **45,3 GB** + `blocos/cam-…37f` **50,54 GB** | leitura da máquina (Muse) |
| `resumo()` soma só a câmera corrente e calcula `cota_usada_pct` sobre ela | `ground/gravacao_continua.py:1301-1305` e `:1325` |
| `manter_anel()` compara `sum(b["bytes"] for b in blocos())` (câmera corrente) com `cota_bytes()` | `ground/gravacao_continua.py:1428-1432` |
| As câmeras gravam em pastas DIFERENTES (plana para o radar, `blocos/<cam>` para as outras) | `pasta_dos_blocos()` `ground/gravacao_continua.py:950-960` |

→ Duas câmeras de 50 GB somam 95,82 GB com a cota "respeitada" na tela de cada uma.

## 2. O acervo abandonado na troca de pasta (75,74 GB fora da cota)

| medido | instrumento |
|---|---|
| **85,74 GB / 8.974 arquivos** de 30/11 a 07/12 em `AppData/Local/LECSOR/hd`, de antes da troca de pasta em 17/12 — fora da cota, fora do painel, sem expurgo e sem alerta | leitura da máquina (Muse) |
| A única pasta migrada é a do PACOTE (`RAIZ/ground/hd`, o padrão até a 0.34.0) | `PASTA_ANTIGA_DO_ACERVO = RAIZ/"ground"/"hd"` `:715`; `migrar_acervo_antigo()` `:741-786`; chamada em `:1599` |
| A pasta padrão de 0.34.0 em diante é `%LOCALAPPDATA%\LECSOR\hd` e **não** tem migração/expurgo/alerta | `_pasta_do_acervo()` `:699-712`; grep por acervo antigo/`LECSOR/hd`: só `:741`/`:1599` |

## 3. Disco cheio: o anel não reage e o gravador fragmenta

| medido | instrumento |
|---|---|
| `manter_anel()` só apaga quando `uso.free < reserva_bytes()` (512 MB) **ou** acima da cota — a cota é da câmera, então para o radar ele **retorna sem apagar** | `:1402-1445` (`:1426-1432`); `reserva_bytes()` `:1585-1589` |
| O laço reergue o ffmpeg **sem freio**: `if proc is None or proc.poll() is not None: manter_anel(); proc = gravar()` com espera fixa de 2 s | `:1615-1623`, `:1632` |
| **24.012 fragmentos < 100 KB** entre 26 e 28/12 (fragmento a cada poucos segundos), log cheio de I/O error no muxer `tee`/SRT, ffmpeg morto e gravação parada **sem alerta claro** | leitura da máquina (Muse) + o laço acima |
| O `tee` põe o bloco do HD como PRIMEIRO destino e o relé SRT como segundo, **sem `onfail`** | `especificacao_do_tee()` `:1470-1493` |

## 4. `/api/bordo` fora do tempo de tela — **medido com acervo grande simulado**

Contagem de varreduras (código): `_resumo_do_bordo` (`api.py:9957-10025`) chama `_processos_do_bordo`
(`:9722-9786`, que chama `_gravacoes_do_bordo` — uma `resumo()` por câmera, `:9792-9821`), `_gravacao_do_bordo`
(`:9835-9840`, `resumo()` do radar) e `_gravacoes_do_bordo` **de novo** (`:10020`).

Medição (bancada, acervo simulado com 24.012 blocos na pasta plana do radar + 1.200 em `blocos/cam-37f`, 2 câmeras
ligadas, disco local rápido — sem o I/O error da máquina real). `prova/probe-api-bordo-custo.py`:

| medição | número (mínimo de 3 execuções) |
|---|---|
| `blocos('radar')` (glob + `stat` de 24.012 arquivos) | **1,97 s** |
| `blocos('cam-37f')` | 0,086 s |
| `indice('radar')` | 1,85 s |
| `resumo('radar')` — chama `blocos()` **4 vezes** (direta, dentro de `indice()`, e em `bloco_ilegivel()`/`trechos_do_acervo()`) | **4,41 s** |
| `resumo('cam-37f')` | 2,20 s |
| **`_processos_do_bordo` + `_gravacao_do_bordo` + `_gravacoes_do_bordo` = UMA requisição `/api/bordo`** | **11,86 s** (3 `resumo()` · 12 `blocos()`) |

→ Na máquina do incidente, com disco a 99,6% de uso e I/O error, o painel fica em "conferindo…" porque cada
consulta custa ≥ 11,86 s (medido aqui em disco rápido). Meta do dono: **< 2 s**.

## 5. "Sem medidas de saúde ainda" — já corrigido no `main`, a bancada está velha

| medido | instrumento |
|---|---|
| `v0.74.0` (tag, 17/12/2026, `a25f5b8`) | `git log -1 v0.74.0` |
| `bordo/index.html` de `v0.74.0` **não** tem `idadeTexto` | `git show v0.74.0:bordo/index.html | grep -c idadeTexto` = **0** |
| `_resumo_do_bordo` de `v0.74.0` **não** usa `classificar_saude` (as ocorrências do arquivo estão todas fora dele) | `git show v0.74.0:ground/api.py` (corpo da função) |
| No `main` o `_resumo_do_bordo` classifica a medida com `classificar_saude(saude, 0.0)` | `ground/api.py:9970-9985` |
| Prova em teste já verde (D14) | `tests/test-088-d14-a-saude-nasce-sai-e-a-tela-conta.py` |

→ Item **já resolvido em código e prova** no `main`; falta só a bancada receber a versão nova. **Nada de código novo
para este item** (RN-06).

## 6. A divergência de ID (IDLO) — declarada no bordo, ninguém filtra a grade do terra

| medido | instrumento |
|---|---|
| O agente declara a divergência e para de chamar a API local no TTL de 600 s | `agente_de_ordens.py:392-430` (`_declarar_divergencia`, `DIVERGENCIAS_DE_ID`, `TTL_DIVERGENCIA_S = 600.0` `:401`) |
| O estado contado ao terra carrega `divergencia: true` | `:538-560`, `:613-614` |
| A lista `publicadas` nasce na varredura | `varredura_do_bordo.py:138,194,213` |
| Ela aparece **no front do bordo** ("Publicadas em terra") | `bordo/index.html:464-465` e `:514` |
| **Nenhum** consumidor no lado terra filtra a grade por ela | grep por `publicadas` em `ground/*.py`, `bordo/index.html`: só `api.py:7228,8194,9911-9925,10005,10450` (o painel do próprio bordo) — nada no front/grade do terra |

→ A grade segue pedindo `cam-01`, `cam-02` e `cam-device-pnp-usb-vid-0408-pid-403d-mi-00-7-210` (webcam do
notebook) que não existem neste bordo; o bordo publica `…534d…37f`, `…534d…253`, `…345f…f69`, `…0001…251`;
`ligados.json` fica `{}` e a tela do terra fica em "conectando…" com o timer de 15:00 correndo.
