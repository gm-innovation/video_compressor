# 027 — ações

## Notas de execução
- O plano aprovado pelo dono é `.hermes/plans/2026-12-07-janela-de-console-ffmpeg-no-bordo.md`; este diretório é o artefato do Reversa.
- O `coding` saiu **fora** do agente `reversa-coding` (o dono autorizou com "aprovado"); a prova **vermelha** foi rodada antes de fechar (`scratch/janela-vermelho.log`, com o `git stash` do conserto).

- [x] R-A — `ground/sem_janela.py` (novo): `esconder()` troca o `subprocess.Popen` do processo por um que injeta `creationflags=CREATE_NO_WINDOW` + `startupinfo` com `SW_HIDE`; idempotente (`MARCA = "_lecsor_sem_janela"`) e o que o chamador já passou manda (`setdefault`). O próprio import aplica.
- [x] R-A — `import sem_janela` nos **17** módulos de `ground/` que chamam `subprocess` (api, ingestão, saúde, gravação contínua, repasse, processos, ferramentas, qualidade, radar, trecho, etapas, acervo, produção, gerar-relatorio, medir-fundo-roi, medir-hd-4k, gravacao). Onde faltava o caminho no `sys.path`, entrou a guarda de 3 linhas.
- [x] R-B — `esconder()` começa com `if os.name != "nt": return False` (a VPS não muda).
- [x] R-C — `desktop/servidor.js` (`temAnalise`): `spawnSync(..., { windowsHide: true })`.
- [x] Prova — `tests/test-ffmpeg-sem-janela-no-bordo.py`: a varredura estática (todo módulo com `subprocess` carrega o `sem_janela`), o comportamento num intérprete novo (as flags vão para o `Popen` no Windows e nada muda fora dele) e o `windowsHide` do `servidor.js`. Entrou na rede (`tools/regressao-0130.py`, 106 provas).
