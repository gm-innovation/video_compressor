# 027 — a janela de console que abre e fecha no PC de captura

- **R-A.** Nenhum processo do sistema abre janela de console no Windows: o esconderijo é aplicado **uma vez**, no `subprocess.Popen` de cada processo (`ground/sem_janela.py`), e vale para os **45** pontos de `ground/` — ffmpeg/ffprobe inclusive.
- **R-B.** Fora do Windows (a VPS) **nada muda**: `os.name != "nt"` → o módulo não toca no `subprocess`.
- **R-C.** O app não pode abrir janela nem ao subir o serviço: `desktop/servidor.js` — o `spawnSync` de `temAnalise` passa a usar `windowsHide: true` (os outros dois `spawn` do arquivo já usavam).
- **R-D.** Nada de bump/release antes do teste do dono (a 0.59.0 segue sem subir).

Fonte: dono, 07/12/2026 — *"a última versão está causando um problema, o terminal fica abrindo e fechando… desinstalei o app e parou."*

Medição (bancada, 07/12/2026): em `ground/` há **45** chamadas `subprocess.Popen/run/check_output/check_call/call` e **1 só** escondia a janela (`creationflags=CREATE_NO_WINDOW`, `ground/gravacao.py:189`); `ground/saude_do_bordo.py:319` roda `subprocess.run([ffmpeg, "-version"])` sem `creationflags`, e a saúde do bordo é medida em cadência; `desktop/servidor.js:138` usava `spawnSync` **sem** `windowsHide`.

Prova: `tests/test-ffmpeg-sem-janela-no-bordo.py` — vermelha antes (17 módulos sem o import), verde depois.
