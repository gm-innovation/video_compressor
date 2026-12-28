# 074 Fase 6 — release 0.88.0 publicada e lado terra da VPS em 0.88.0 (28/12/2026)

## Ordem seguida (regra do dono): codigo -> provas verdes -> commit no `main` -> build -> verificacao no pacote -> release -> deploy

## 1. Commit e push
- Bump `f5637ea` — `VERSION` e `desktop/package.json` em **0.88.0**, nota da release e `VERSOES_PUBLICADAS` no
  publicador. Commit e push separados (regra do gate), push `dc8c348..f5637ea`.
- Provas do turno: subconjunto da suite pelo runner (`LECSOR_SUITE_APENAS`, `python -m unittest discover -s
  tests -p suite.py`) **OK, rc=0** em 102 s, mais os testes da area (`test-088`, `test-090`…`test-096`) verdes.

## 2. Build (4 artefatos, EXIT=0)
| artefato | bytes | sha256 (local == publicado) |
|---|---|---|
| `LECSOR-0.88.0-x64.exe` (bordo, app unico) | 172.118.107 | `4bfed84748c5f196f7da49758dcb6c6fab936080219bab9b9882afee6dbf99c5` |
| `LECSOR-Terra-0.88.0-x64.exe` | 172.117.887 | `24188884593b6fe7ead8bf18e4ac9bd17bf3e9a9e88b0447f6e73abc4dba3d00` |
| `lecsor-terra-0.88.0-linux-amd64.tar.gz` | 182.410.369 | `7bf77c5107c3c37f09b70c09302e6382230cfb127238dc6a9d1ac07d0a411f01` |
| `lecsor-terra-0.88.0-windows.zip` | 138.718.764 | `699289cdae8a049ac8ca0ba41fc80781261da8839b5845230214c81125aae712` |

Verificacao DENTRO do pacote (nao no relatorio do build): `ground/gravacao_continua.py` do bordo empacotado com
**14** marcas da 074 (`total_gravado`, `acervo_abandonado`, `ESPERAS_DO_FREIO`, `SEGUNDOS_DE_CACHE_DO_ACERVO`),
`ground/api.py` com `_divergencia_de_id_do_bordo`/`_gravador_do_bordo`, tar.gz e zip com `VERSION` = **0.88.0** e
**0** arquivo proibido (`*.db`, `*.log`, `gravacoes/`, `envios/`).

## 3. Release no GitHub
- Publicada por `bash tools/publicar-releases.sh` (credencial do GCM; o `.py` com o PAT do arquivo falharia com
  403 ao CRIAR release).
- **v0.88.0 — id 501035701**, `draft: false`, `prerelease: false`, **`latest`**, 4 assets `state: uploaded` e
  **`digest` sha256 igual ao hash local** (lido da API do GitHub).
- Efeito colateral registrado (honestidade): o publicador passou pelas versoes antigas e, seguindo a regra dele
  de "mesmo nome e tamanho diferente = pacote reconstruido", **trocou** o asset `lecsor-terra-0.87.3-windows.zip`
  (o do ar tinha 138.705.806 B, o local 138.710.986 B). As outras 3 da 0.87.3 ficaram como estavam (mesmo
  tamanho) e as demais releases nao foram tocadas.

## 4. Deploy do lado terra na VPS (187.127.60.250)
- 17 arquivos de codigo de `git archive HEAD` (a conferencia e' contra os **bytes enviados**, nunca contra o
  blob do git, que e' LF e acusaria DIFERENTE em tudo por engano): `VERSION`, `admin/admin.js`,
  `bordo/index.html`, `ground/{api,gravacao_continua,ingestao,agente_de_ordens,saude_do_bordo}.py`, `tests/*`.
- Backup por arquivo em `/opt/pipeline/app/backup.antes-088/` (com guarda `[ -f ]` — arquivo novo nao aborta o
  deploy), `py_compile` OK, `chown 4096:4096`, `systemctl restart pipeline-api.service`.
- **Prova (http na fonte, no arquivo SERVIDO):** `/api/saude` **200** com `versao: "0.88.0"`; `/api/bordo` **200**;
  `/bordo` **200** (`/bordo/` 404, como ja' era); `admin/admin.js` servido **IDENTICO** ao local; `/bordo`
  (86.565 B) **IDENTICO** ao local; `ground/*.py` no disco do VPS **IDENTICOS** aos locais (`api`,
  `gravacao_continua`, `ingestao`, `agente_de_ordens`, `saude_do_bordo`); simbolos novos presentes
  (`_divergencia_de_id_do_bordo` 2, `SEGUNDOS_DE_CACHE_DO_ACERVO` 6, `SONDAGENS_DA_SONDA` 7, `ligar = (medido)`
  1); servico `active`; `VERSION` 0.88.0.

## 5. O que continua aberto
- **Aceite na bancada (dono)**: a bancada segue na **0.74.0** e agora tem release validada para instalar pelo
  GitHub (bordo `LECSOR-0.88.0-x64.exe`). O aceite pede as duas cameras gravando e transmitindo, painel sem
  "conferindo..." eterno e cota total conferindo com o disco.
- **D-074-1**: os 19 vermelhos pre-existentes seguem como divida a diagnosticar um a um, com evidencia.
- **Servidor 2 fora do ar** segue item separado, sem ninguem ter tocado la.
