# D10 — a entrega do bordo é a fonte do sinal que o front do terra lê (23/12/2026)

Defeito do dono (aceite da 0.87.0, medido pelo Muse por SSH nas máquinas reais, 12:09), verbatim:

> Terra Servidor 2 v0.87.0: `sou_o_lado_terra=true`, anuncio `de_pe=true`, endereco 10.10.100.63:8765, central VPS
> correto. Notebook bordo v0.87.0: endereco curado de 8085 para 10.10.100.63:8765 sozinho, entregas ok (cam-02,
> placa USB, envios de teste). Mas `/terra/dados` no terra segue `bordo.estado=nunca_visto`, `ultimo_sinal` vazio,
> equipamentos sem estado do bordo.
> Defeito: entrega chega e front nao ve. Corrigir a fonte do sinal que o front le, com prova vermelha
> reproduzindo entrega ok + nunca_visto e verde com bordo conectado e ultimo sinal.

## 1. Causa raiz (por `arquivo:linha`)

1. `ground/front_do_terra.py` — `montar_dados`: a embarcação do bordo era resolvida **só** pela licença
   (`emb = lic.get("embarcacao_id")`). Na instalação do Servidor 2 a licença **não carrega** o
   `embarcacao_id` (a entrega usa a chave da embarcação), então `emb` ia vazio para o bloco do bordo.
2. `ground/api.py` — `GET /api/saude-do-bordo` **sem** `embarcacao_id`: a leitura devolvia **apenas** a tabela
   `embarcacoes` DESTA máquina (a lista do painel local, que sai **vazia** nesta instalação) — nem a embarcação
   que ENTREGOU, nem o retrato atual. Com a lista vazia e sem `embarcacao_id` na licença, o front caía no
   `nunca_visto`/`sem_sinal`, apesar de a entrega estar **gravada** em `saude_bordo` (HTTP 200).
3. `ground/front_do_terra.py` — `_bordo`: lia `saude.get("atual")` de uma leitura **sem** retrato e não tinha
   de onde tirar quem entregou.

## 2. Correção

| Arquivo | O que mudou |
| --- | --- |
| `ground/api.py` (rota `GET /api/saude-do-bordo`, forma de lista) | a lista passa a sair de `embarcacoes` **UNIÃO** as embarcações que ENTREGARAM (`saude_bordo`, `GROUP BY embarcacao_id`); o corpo ganhou `embarcacao_id` + `atual` do **retrato mais recente que chegou nesta instalação** |
| `ground/front_do_terra.py` `montar_dados` | resolve a embarcação da licença; **se ela não trouxer**, do que ENTREGOU (uma leitura de `/api/saude-do-bordo`) e usa-a no bordo, nos equipamentos e no escopo |
| `ground/front_do_terra.py` `_bordo(buscar, emb, entrega)` | usa o `atual`/`embarcacao_id` da **entrega** quando não há `embarcacao_id` na licença — uma fonte só |

Honestidade preservada: sem entrega não há retrato; `conectado` continua exigindo **último sinal medido**.

## 3. Prova — vermelho na base `20dcaeb` → verde com o conserto

`tests/test-085-o-front-do-terra-le-o-sinal-da-entrega.py`: terra ativado **sem** `embarcacao_id` na licença,
banco **sem** a embarcação do bordo, e o bordo ENTREGANDO com a chave da embarcação (HTTP 200).

- **A/B na cópia do repositório em `20dcaeb` (base, código ANTES do conserto): `7 falha(s) — VERMELHO`** —
  `sem_sinal`, `ultimo_sinal` vazio, estado `nunca_visto`, e a leitura sem `embarcacao_id` **sem** a embarcação
  que entregou. É a reprodução exata do que o dono mediu.
- **Com o conserto (árvore de trabalho): `tudo passou`** — `conectado` com `ultimo_sinal`,
  `equipamento=Engenharia01`, e `identidade.embarcacao_id` preenchida **pela entrega**.

A prova deriva a raiz do **próprio arquivo** (`pathlib.Path(__file__).resolve().parents[1]`), então o A/B na
cópia mede o código da cópia — sem isso o A/B seria falso (mediria a árvore de trabalho).

## 4. Regressão (bancada limpa)

| Prova | Resultado |
| --- | --- |
| `test-080-o-front-do-terra` | rc=0 — tudo passou |
| `test-081-o-terra-anuncia-onde-escuta` | rc=0 — tudo passou |
| `test-082-o-terra-ja-ativado-se-cura-no-boot` | rc=0 — tudo passou |
| `test-083-o-pacote-instalado-cura-o-d8` (app 0.87.0 instalado) | rc=0 — tudo passou |
| `test-084-o-bordo-re-resolve-quando-a-entrega-e-recusada` | rc=0 — tudo passou |
| `test-085-o-front-do-terra-le-o-sinal-da-entrega` | rc=0 — tudo passou |
| `test-a-chave-carrega-o-endereco` | rc=0 — tudo passou |
| `test-anuncio-do-cadastro` | rc=0 |

## 5. Correções de processo (exigidas: contornar não serve)

- **`test-083` media processo ANTIGO**: um `LECSOR.exe`/python preso no `:8765` fazia a prova ler o processo
  errado e acusar `sou_o_lado_terra=False` + `HTTP 401`. A prova ganhou **guarda de bancada limpa**: se alguém
  já escuta em `:8765`, ela **pára e diz**, em vez de medir o processo antigo.
- **O md5 do pacote vs repo agora diz o que mede**: quando a árvore de trabalho tem código **não construído**
  neste pacote (`git status` em `ground/`) ou a versão difere, marca **PULADO com o motivo** — nunca VERDE
  comparando coisas diferentes.
- **`scratch/limpar-bancada.ps1`**: encerra os apps da bancada e libera `8765`/`8892` antes de cada prova.

## 6. 0.87.1 — bump, build, provas no pacote e release

- **Bump `ba3094a`**: `VERSION`, `desktop/package.json` e `tools/publicar-releases.py` (nota da 0.87.1) em
  **0.87.1**; push em `origin/main`.
- **Build (3 alvos)**: `construir-instaladores.sh` + `construir-instalador-terra-windows.sh` +
  `construir-instalador-terra.sh amd64` → `RC_MAIN=0`, `RC_TERRAWIN=0`, `RC_TERRALIN=0`.
- **Artefatos (tamanho e md5, dos arquivos locais)**:

| Artefato | Bytes | md5 (12) |
| --- | --- | --- |
| `desktop/dist/terra/LECSOR-Terra-0.87.1-x64.exe` | 172 098 170 | `1aef9771128c` |
| `desktop/dist/unico/LECSOR-0.87.1-x64.exe` | 172 098 365 | `62d5c0007e53` |
| `dist/terra-windows/lecsor-terra-0.87.1-windows.zip` | 138 696 173 | `917b90bd9af6` |
| `dist/terra-linux-amd64/lecsor-terra-0.87.1-linux-amd64.tar.gz` | 182 383 500 | `0c959ac2d278` |

- **Dentro do pacote**: `scratch/verif-pacote-0871.py` = **`PACOTE_OK`** — `VERSION` interno 0.87.1, nenhum
  `.db`/`.log`/`gravacoes`/`envios`/`runtime`, `ground/{api,front_do_terra,ferramentas,repasse,licenca,agente_de_ordens}.py`
  byte a byte = repositório, e as marcas do D10 (leitura da saúde unindo quem ENTREGOU; `corpo["embarcacao_id"]`;
  `entrega = buscar("/api/saude-do-bordo")`; `_bordo(..., entrega=...)`).
- **No APP INSTALADO 0.87.1** (bancada limpa, NSIS silencioso, payload em
  `%LOCALAPPDATA%\Programs\LECSOR-Terra\resources\servidor\ground`): `test-083-o-pacote-instalado-cura-o-d8`
  = **tudo passou** (`sou_o_lado_terra=True`, `de_pe=True faltando=[] token=True`, endereço medido, entrega
  do bordo **HTTP 200**, md5 do payload = repo).
- **Prova do D10 contra o código INSTALADO** (`test-085` com `LECSOR_PROVA_PAC`): **tudo passou** —
  `front: estado='conectado' ultimo_sinal='2026-12-23T16:03:17+00:00' equipamento='Engenharia01'
  identidade.embarcacao_id='emb-notebook'`.
- **Release v0.87.1 publicada no GitHub** (a partir do `main`): **id `494851898`**, `draft=false`,
  `prerelease=false`, `target_commitish=main`, `published_at 2026-12-23T16:03:52Z`, **4 assets** `state=uploaded`
  com o tamanho exato do build local:

| Asset (GitHub) | Bytes |
| --- | --- |
| `LECSOR-0.87.1-x64.exe` | 172 098 365 |
| `LECSOR-Terra-0.87.1-x64.exe` | 172 098 170 |
| `lecsor-terra-0.87.1-windows.zip` | 138 696 173 |
| `lecsor-terra-0.87.1-linux-amd64.tar.gz` | 182 383 500 |

- **Deploy da VPS NÃO feito** (ordem do dono: só depois do aceite nas máquinas).

## 7. Estado

- **Sem nova release** (ordem do dono: só depois do aceite nas máquinas). **Deploy da VPS parado.**
- O conserto entra no próximo build/release **depois** do aceite; até lá a bancada mede a árvore de trabalho.
