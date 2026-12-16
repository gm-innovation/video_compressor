# Reproducao - BUG-20261216-REEN

- **Commit base:** `dfd8f0c` (main, 0.72.0 publicada) - o codigo do `ligar_camera` nao mudou desde a 0.8.0.
- **Ambiente:** PC de captura do bordo (HAVOX), Windows, app LECSOR 0.72.0, placa de captura USB
  `VID_534D&PID_2109` (Cam2, instancia `253C6A30`).
- **Comando/observacao:** varredura do bordo as 12:03 atualizou `config_local.dispositivo` da Cam2 para
  `...MI_00\6&253C6A30&1&0000`; `iniciar` (o ligar) continuou abrindo `...&0`.
- **Taxa medida (Muse):** o ligar abriu o seletor antigo e falhou em **toda** tentativa
  (`I/O error` / `Error opening input files`), ate o teto de 5 reaberturas em 10 min e o cooldown.
- **Classificacao:** deterministica (a reenumeracao e' o gatilho; o ligar nao confere a existencia).
- **`reproduced_in_lab: false`** - a medicao foi a do caminho causal no PC de captura, feita pelo Muse
  (relatorio de 16/12/2026, medido entre 11:24 e 12:11 -03), nao em bancada.

## Caminho causal (codigo)

1. `ground/ingestao.py:914` - le a `ingestoes` mais recente da camera (`ult`).
2. `ground/ingestao.py:930` - `fonte = d.get("fonte")` (a fonte herdada).
3. `ground/ingestao.py:937` - o cadastro so e consultado se a fonte herdada **nao** for
   `dshow:`/`live:camera`.
4. `ground/ingestao.py:947` - `disp` sai de `d.get("dispositivo")` (o seletor velho) ou da propria
   `fonte`.
5. Nenhum ponto compara `disp` com `listar_dispositivos()` (1047) nem com o cadastro atual.

## Medicao de campo no bordo (2026-12-16 13:25 -03, leitura `mode=ro` no `pipeline.db`)

Leitura direta do banco do bordo (`C:\Users\HAVOX\AppData\Roaming\LECSOR\pipeline.db`), sem escrita:

- **Cadastro (`config_local`, chave `dispositivo`)** - Cam2 `...6&253C6A30**&1**&0000`, Cam1 `...6&37F61AD5**&0**&0000`,
  Radar `...6&F6953F7&0&0000` (todos reescritos pela varredura em `2026-12-16T16:24:24Z` = 13:24:24 -03).
- **Ultimo envio (`ingestoes`, id desc)** - a divergencia fica visivel no historico: os envios de
  **11:59 a 12:02** da Cam2 gravaram a fonte `...6&253C6A30**&0**&0000` (seletor HERDADO), enquanto o
  cadastro da mesma camera ja apontava o mesmo dispositivo pela instancia **`&1`**. Ou seja, o ligar
  reusou a fonte velha depois da reenumeracao da placa, exatamente o caminho do `ground/ingestao.py:947`.
- **Estado atual (13:25) -** as tres cameras estao com ingestao `estado=no_ar` (vivo de pe) criada as
  13:19; a Cam2 (id 728) e a Cam1 (id 729) ja subiram na instancia `&1`/`&0` do cadastro.
- **Ressalva de fechamento -** o bordo ainda roda a **0.72.0**; falta instalar a 0.73.0 e repetir a
  ligacao pos-reenumeracao para assinar o aceite de campo (path ready + YAVG normal).
