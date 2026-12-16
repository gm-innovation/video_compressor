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
