# 074 Fase 8 — release 0.89.0 publicada e lado terra da VPS em 0.89.0 (28/12/2026)

## Ordem seguida (regra do dono): codigo -> provas verdes -> commit no `main` -> build -> verificacao no pacote -> release -> deploy

## 1. Codigo e provas
- Commits: `11ab798` (registro do aceite + Fase 8), `c0d0fe6` (o plano aprovado ganha a Fase 8), **`fc9c6f3`**
  (o conserto: `ground/gravacao_continua.py`, `desktop/package.json`, `bordo/index.html`, provas novas). Commit
  e push SEMPRE separados (regra do gate). `origin/main` = `fc9c6f3`.
- Provas novas, **vermelho antes e verde depois** (medido nesta maquina):
  `tests/test-097-o-instalador-nao-apaga-as-gravacoes.py` **10 falhas -> verde**;
  `tests/test-098-o-encoder-e-a-atencao-na-tela-do-bordo.py` **13 falhas -> verde** (a funcao `motivosDaAtencao`
  roda de verdade no node: `sinal em atencao -> ['disco_pct: libere espaco na pasta de gravacao']`, `tudo ok ->
  []`, `sem medida -> ['sem medida de saude desta maquina: psutil ausente']`).
- Sintaxe do front: `node --check` no bloco `<script>` de `bordo/index.html` -> **rc=0**.

## 2. Build (4 artefatos, EXIT=0)
| artefato | bytes | sha256 (local == publicado) |
|---|---|---|
| `LECSOR-0.89.0-x64.exe` (bordo) | 172.119.382 | `a5723adb182fa4fe28cf64bf9974ad551cfb22432edcb2bf78d2d812d8622750` |
| `LECSOR-Terra-0.89.0-x64.exe` | 172.119.167 | `e43517748d05e79517e3770b5de085af2af860a612f1c2d00a49cc97fe2d59de` |
| `lecsor-terra-0.89.0-linux-amd64.tar.gz` | 182.394.444 | `1255150e1d3a3edebb03b160ec7162862b4f31da326c9d8e374120d861c1da40` |
| `lecsor-terra-0.89.0-windows.zip` | 138.719.335 | `63b5ccf91d44bc83d30b1a3f665c9467519632dc7ce6fe5a0f8455a7fd37dc3d` |

Verificacao DENTRO do pacote (nao no relatorio do build):
- bordo (`desktop/dist/unico/win-unpacked/resources/servidor/`): `VERSION` = **0.89.0**;
  `ground/gravacao_continua.py` com `_dentro_da_instalacao` (2) e `rglob` (2);
  `bordo/index.html` com `motivosDaAtencao` (4), `encLinha` (**0**) e `semMotivo` (2);
  **nenhuma** pasta `hd`, nenhum `*.mp4`, `*.db` ou `*.log`.
- terra (`dist/terra-linux-amd64/…/servidor/` e o zip do Windows): `VERSION` 0.89.0, `gravacao_continua.py`
  com `_dentro_da_instalacao`, zip com **238 arquivos** e **0 proibidos**; `tar.gz` sem `/hd/`, `*.mp4` ou `*.db`.

## 3. Release no GitHub
- **v0.89.0 — id 501134948**, `draft: false`, `prerelease: false`, **`latest`** (conferido por API), 4 assets
  `state: uploaded` com **`digest` sha256 IGUAL ao hash local** (tabela acima).
- `PUBLICACAO_rc=0` / `EXIT=0` no log do publicador.

## 4. Deploy do lado terra na VPS (187.127.60.250)
- 6 arquivos de `git archive HEAD` (`fc9c6f3`): `VERSION`, `bordo/index.html`, `ground/gravacao_continua.py`,
  `tests/test-097…`, `tests/test-098…`, `tests/test-acervo-fora-do-app.py`.
- Backup por arquivo em `/opt/pipeline/app/backup.antes-089/`, `py_compile` **OK**, `chown 4096:4096`,
  `systemctl restart pipeline-api.service` -> **`active`**.
- **Prova (http na fonte, no arquivo SERVIDO, porta 8085):** `/api/saude` **200** com `versao: "0.89.0"`;
  `/api/bordo` **200**; `/bordo` **200**, 88.854 B, sha256 **`f215c684f076053acd84783aae71929d49741941dd41b97ae2dec2e7ef90611d`**
  = **IDENTICO** ao local; no disco do VPS: `_dentro_da_instalacao` 2 e `motivosDaAtencao` 4, `encLinha` 0.

## 5. Suite — o que a rodada encontrou e o que consertou
- **Regressao REAL achada agora, de `9f9431e` (F5 2a metade da 074)**: `tests/test-062-a-transmissao-que-cai-e-a-gravacao-que-nao-desliga.py`
  procurava o corpo de `const ligar = () => {` em `admin/admin.js`, e a assinatura virou `const ligar = (medido) => {`
  (a janela so' escreve "conectando…" com a medida do mediamtx) — a prova quebrava com `IndexError` desde
  entao. **A prova foi atualizada** para a assinatura vigente (com a antiga como reserva) e voltou a **rc=0**.
  A comparacao da suite arquivada na Fase 6 nao pegou isto porque rodou em `93a52ca`, ANTES de `9f9431e`.
- `tests/test-acervo-fora-do-app.py` (prova anterior a 074/RN-02) chamava a migracao sem a decisao declarada e
  falhava 3 provas **igual na base `c16542b`** (verificado em worktree); a prova passou a DECLARAR a decisao
  (`LECSOR_MIGRAR_ACERVO_ANTIGO=1`) e ficou verde — o produto nao mudou.
- Suite da area (subconjunto pelo MESMO runner) verde: `test-088/090/091/092/093/095/096/097/098`
  (`LECSOR_SUITE_APENAS`, `Ran 1 test in 70.347s`, **OK**, rc=0) e, **rodados UM A UM com a maquina ociosa**,
  os 16 primeiros da suite por ordem alfabetica (`test-062`, `063`, `064`, `065`, `069` x3, `070`, `079`,
  `080` x6): **16 de 16 rc=0** (log `f8-iniciais.log`).
- **Leitura honesta**: a varredura da suite inteira feita ENQUANTO o build, o publicador e as provas rodavam
  ao mesmo tempo deu 15 vermelhos nesses mesmos scripts — com a maquina ociosa eles passam. E' o mesmo efeito
  ja' registrado na Fase 6 ("com 3 copias ao mesmo tempo, vermelho nas tres"): concorrencia nao e' defeito do
  codigo. O unico vermelho REAL foi o `test-062` acima, corrigido.

## 6. O que continua aberto
- **Aceite na bancada (dono)**: instalar a **0.89.0** POR CIMA da 0.88.0 numa bancada **COM blocos** e medir os
  MESMOS blocos (datas e tamanhos) depois; prova de tela no pacote instalado (encoder no card e o motivo da
  atencao) — RN-15/T111/T112.
- **D-074-1** (19 vermelhos pre-existentes) e **D15** (token por embarcacao) — fora desta fase, por ordem do dono.
