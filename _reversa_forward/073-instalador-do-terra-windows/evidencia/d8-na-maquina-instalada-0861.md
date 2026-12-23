# D8 na máquina instalada — vermelho e verde (23/12/2026)

Medição de entrada (dono/Muse, SSH, 09:32, na 0.86.0 **instalada** em `DESKTOP-83326N1`):

| medido | valor |
|---|---|
| `/api/saude.sou_o_lado_terra` | `false` |
| `/api/saude.papel` | "esta maquina envia o cadastro para o lado terra" |
| `/api/saude.anuncio.de_pe` | `false`, `faltando=["token de ingestão"]`, `token=false` |
| `licenca.json.endereco` | `http://10.10.100.63:8085` (nada escutava ali) |

Causa, por arquivo:linha (medida em `C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video`):

1. `ground/repasse.py:94` — `sou_o_lado_terra()` respondia por **endereço**: comparava o endereço
   **gravado** com o próprio IP:porta. `ferramentas.eh_esta_maquina()` exige IP **e** porta; com o
   endereço gravado noutra porta (`8085` x `8765`) dava `False` → o TERRA se declarava **BORDO**:
   `de_pe=false` + "falta token de ingestão" + a frase errada na tela. O **papel** (`LECSOR_PAPEL=terra`,
   gravado em `desktop/configuracao.js:41` e repassado em `desktop/servidor.js:112`) era ignorado.
2. `ground/api.py` (`_assentar_no_terra`) — gravava `"endereco": lic["endereco"]`, o **eco** de quem
   VALIDOU a chave, e não o endereço que **esta máquina** mede. É a origem do "8085 fantasma" e da sua
   sobrevivência a re-ativações.
3. Instalação **já ativada** não tinha quem provisionasse o token: `_assentar_no_terra` só roda na
   ativação — a do dono ativou quando a rota `POST /api/diretorio/token` ainda não existia no lado terra.
4. `ground/licenca.py:524` (`pedir_ao_terra`) falava com o `base_do_terra()`, que **começa** pelo endereço
   gravado → o pedido do token ia para o fantasma.

Correções (commit `63b4bab`, `origin/main`):

- `ground/repasse.py` — o **papel manda**: `LECSOR_PAPEL=terra` ⇒ `sou_o_lado_terra()` verdadeiro; a
  comparação de endereço passa a ser apoio.
- `ground/api.py` (`_assentar_no_terra`) — `"endereco"` passa a ser `endereco_anunciavel()` (o medido).
- `ground/api.py` — nova `retomar_o_terra_no_boot()` (chamada em `principal()`): instalado já ativado
  provisiona o token que falta pela chave (aqui, se eu for o diretório; senão peço a ele), corrige o
  endereço guardado que não é onde escuta e **só então** anuncia — medindo a escuta antes (TCP +
  `/api/saude`). Best-effort, em segundo plano, com rastro na auditoria.
- `ground/api.py` + `ground/licenca.py` — `endereco_do_diretorio()` e `pedir_ao_terra(..., base=)`: quem
  precisa do lado terra/diretório fala com o **diretório** (RN-22), nunca com o endereço gravado de si.
- `base_do_lado_terra()` vira função de módulo (o boot precisa da mesma resposta fora do `Handler`).

## Vermelho → verde

**Vermelho (base `365c048`, o mesmo `.py` de prova no worktree)** — `tests/test-082-...cura-no-boot.py`:
`RESULTADO: 9 falha(s) — VERMELHO`, e as falhas são exatamente o medido no dono:
`sou_o_lado_terra=False`; token 0 caracteres; endereço fantasma mantido; `8085 x 59884`; anúncio `''`;
`de_pe=False, faltando=['token de ingestão','embarcação']`; entrega HTTP **401**; front `sem_sinal`; sem
último sinal.

**Verde (com as correções)** — o mesmo arquivo: tudo passou (12 verificações): `sou_o_lado_terra=True`,
endereço `8085` → `http://10.10.100.59:59976` (onde escuta), anúncio no lado terra com a mesma porta,
`de_pe=True faltando=[]`, entrega 200, front `conectado` com último sinal.

**Verde no PACOTE INSTALADO** (`scratch/prova-instalada-082.py`, rodado em 23/12 09:5x): o `.exe` real do
pacote 0.86.1 (`desktop/dist/terra/win-unpacked/LECSOR-Terra.exe`, com md5 do código empacotado **igual**
ao do repo) contra um lado terra local, com a licença do dono (endereço fantasma `10.10.100.63:8085` e sem
token):

```
OK sou_o_lado_terra=True
OK papel='esta máquina é o lado terra: o cadastro daqui já é o que as telas leem'
OK de_pe=True faltando=[] token=True
...  endereco guardado: 'http://10.10.100.59:8765' (antes 'http://10.10.100.63:8085')
OK o endereço guardado deixou de ser o 8085 fantasma e aponta a porta do app (8765)
OK token guardado (43 caracteres)
OK o bordo entrega COM o token no endereço anunciado (HTTP 200)
RESULTADO: tudo passou
```

Regressão: as 9 provas de 073 + `test-081` seguem `rc=0` (mesma rodada).

Falta: **aceite do dono no Servidor 2** (bordo de teste com a chave do terra pareando, front
BORDO CONECTADO) e, só depois, `release 0.86.1` (T081).

## Prova NA MAQUINA INSTALADA (literal) — 23/12/2026

Instalado o **próprio instalador** (`desktop/dist/terra/LECSOR-Terra-0.86.1-x64.exe`, NSIS, em silêncio
`/S`; registro em `HKCU\...\Uninstall\e4bfcd8d-…`) → o app ficou em
`C:\Users\EngenhariaGoogleMari\AppData\Local\Programs\LECSOR-Terra\LECSOR-Terra.exe`, com o payload
em `...\LECSOR-Terra\resources\servidor\ground\` (md5 dos três `.py` **igual** ao repo:
`api.py 9139d82d82aa`, `repasse.py 33ff00fde5c5`, `licenca.py 06cb7db592b5`).

A mesma prova `test-083`/`prova-instalada-082.py`, agora apontada para o app **instalado**, contra um lado
terra local e com a licença do dono (endereço fantasma `10.10.100.63:8085`, sem token):

```
OK o app instalado subiu e responde em 127.0.0.1:8765
OK sou_o_lado_terra=True
OK papel='esta máquina é o lado terra: o cadastro daqui já é o que as telas leem'
OK de_pe=True faltando=[] token=True
OK endereco guardado: 'http://10.10.100.59:8765' (antes 'http://10.10.100.63:8085') — sem o 8085 fantasma
OK token guardado (43 caracteres)
OK o bordo entrega COM o token no endereco anunciado (HTTP 200)
RESULTADO: tudo passou
```

Nota de bancada: a primeira tentativa usou `/D=<caminho>` por MSYS e o NSIS gravou o caminho com as
barras comidas (`C:UsersEngenharia…LECSOR-Terra-0861`), que passou a ser lembrado em
`HKCU\Software\e4bfcd8d-1993-5299-a5d9-301e19f9fcc2\InstallLocation`; os dois ramos de registro foram
removidos e a instalação limpa foi refeita sem `/D`, no destino padrão. Nada disso é defeito do produto.

## Release 0.86.1 publicada e deploy na VPS (23/12/2026, autorizado pelo dono: "prossiga com release e deploy")

Ordem cumprida: código → provas verdes → **commit no `main`** (`63b4bab`, `548d8c2`, `e886052`, `d1271aa`)
→ build dos 4 pacotes (`RC_MAIN=0`, `RC_TERRA_LINUX=0`, `RC_TERRA_WIN=0`) → verificação DENTRO do pacote
(`verif-pacote-0861.py`: `PACOTE_OK`) → **release** → **deploy**.

**Release v0.86.1 (id `494645539`, não é rascunho) — 4 assets, conferidos NA FONTE (API do GitHub):**

| asset | tamanho | envio |
|---|---|---|
| `LECSOR-0.86.1-x64.exe` | 172,1 MB | 201 em 145 s |
| `LECSOR-Terra-0.86.1-x64.exe` | 172,1 MB | 201 em 146 s |
| `lecsor-terra-0.86.1-linux-amd64.tar.gz` | 182,4 MB | 201 em 166 s |
| `lecsor-terra-0.86.1-windows.zip` | 138,7 MB | 201 em 80 s |

**Deploy na VPS `187.127.60.250`** (`deploy-0861.sh`, `tar VERSION ground/*.py` = 36 `.py`):
backup `/opt/pipeline/backup.antes-0861` → cópia para `/opt/pipeline/app` → `py_compile` OK →
`pipeline-api` **active** → `/admin` `/app` `/api/saude` = **200** → `POST /api/diretorio/token` = **403**
(era 404) → **`VERSION no ar: 0.86.1`**.

Prova de que o código NO AR é o corrigido (md5 **igual** ao repositório, medido por SSH):

```
9139d82d82aa8ee09d1450f81cb07d1e  /opt/pipeline/app/ground/api.py
33ff00fde5c51f8d30ee5c6c7506d5e2  /opt/pipeline/app/ground/repasse.py
06cb7db592b5da5bfbe454f9930c7157  /opt/pipeline/app/ground/licenca.py
```
marcas vivas no arquivo servido: `retomar_o_terra_no_boot` ×3, `endereco_do_diretorio` ×4,
`"endereco": endereco_anunciavel()` ×1, `LECSOR_PAPEL` ×2 em `repasse.py`.

Nota de bancada: o `deploy-0861.sh` chegou com CRLF e o `bash` da VPS recusou (`syntax error near
unexpected token`) — corrigido com `sed -i 's/\r$//'`; o script local foi ajustado depois.
