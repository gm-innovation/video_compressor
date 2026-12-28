# 074 — a comparação da suíte com a base, ARQUIVADA

Ordem do dono (28/12/2026): *"o gate pede a suíte rodada, não perfeita: o certo é rodar, comparar as falhas
com a base e publicar com esse registro"* e *"a comparação ainda não está publicada no GitHub — pede para
registrar esse resultado na evidência da 074 junto com o próximo commit, para a release sair com a
comparação arquivada, não só relatada"*.

## O que foi medido
- Suíte do repositório (`tests/suite.py`, `Ran 1 test in 2354.907s`): **FAILED (failures=20)** — nenhum dos
  20 é da área da 074 (`test-090`/`091`/`092`/`093`/`063` passam).
- Cada um dos 20 rodou na **árvore** e na **base `829634e`** (worktree), comandos idênticos, log em
  `$LOCALAPPDATA/Temp/074-compara-base.log` e a lista em `074-vermelhos.txt`. Resultado: **19 vermelhos
  IGUAIS na árvore e na base** e **1 instável**.

### Os 19 vermelhos iguais na árvore e na base (`arvore=1 base=1`)
`test-083-o-pacote-instalado-cura-o-d8` · `test-a-embarcacao-e-o-endereco` ·
`test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo` · `test-app-no-celular` · `test-a-verdade-do-no-ar` ·
`test-bordo-sem-login-e-autonomo` · `test-camera-desativar` · `test-config-endereco` ·
`test-gravacao-continua-do-radar` · `test-instalador-plug-and-play` · `test-licenca-de-ativacao` ·
`test-o-bordo-envia-para-o-endereco-da-chave` · `test-o-botao-ligar-todas-a-carteira` ·
`test-o-dez-segundos-atravessa-o-bloco` · `test-o-endereco-do-terra-por-embarcacao-e-por-empresa` ·
`test-ponte-do-lado-terra` · `test-radar-por-embarcacao` · `test-tela-sem-piscar-e-varredura` ·
`test-transmissao-a-pedido`.

Leitura HONESTA (palavras do dono): *"Vermelho igual na base prova que não foi a 074, não prova que está
tudo bem"*. São **dívida pré-existente** e cada um precisa, em algum momento, do diagnóstico combinado
(base, ambiente ou defeito real), um a um com evidência própria. Fica registrado como item aberto.

### O instável: `test-stand-by-do-captura.py`
- Comparação: `arvore=0 base=1` na varredura automática; depois, **rodada 1 verde nas duas (rc=0)** e
  **rodada 2 vermelha nas duas (rc=1)** — o mesmo binário, as mesmas máquinas, resultados diferentes.
- **Sequencial, sozinho: 4 de 4 verdes**, ~63 s cada.
- **Com 3 cópias ao mesmo tempo, vermelho nas três**, com a falha NOMEADA na saída (a prova sempre nomeou —
  o extrator anterior procurou "FALHA" e o texto é "FALHOU"):
  - `medir a prontidao nao abre camera (ffmpeg antes=2 depois=1)` / `(ffmpeg antes=0 depois=1)`;
  - `depois da ativacao o fluxo esta' no ar com ffmpeg rodando (estado='pronta', processos=0, ...)`.
- **Causa medida**: `ffmpeg_do_fluxo()` procura o nome do fluxo na lista de processos ffmpeg da **máquina
  inteira** (`pgrep -af ffmpeg`) e o nome era FIXO (`vivo-standby-1901`) — duas cópias contavam os processos
  uma da outra. `tests/suite.py` roda os scripts **em série** (`subprocess.run`, linha 47), então o vermelho
  na suíte aconteceu com a máquina compartilhada com outras provas rodando ao mesmo tempo: era **ambiente
  da prova**, e o defeito era da **própria prova** (não isolava a execução).
- **Conserto**: o nome do fluxo passa a ser único por execução (`vivo-standby-<pid>-<carimbo>`), então duas
  cópias nunca contam o ffmpeg uma da outra. Com a máquina livre a prova segue verde; a instabilidade por
  CARGA continua sendo ambiente e fica registrada assim.

## O que este commit publica
A comparação (19 iguais + 1 instável, com a causa nomeada) e o conserto do isolamento da prova instável.
A dívida dos 19 vermelhos pré-existentes fica ABERTA, registrada no `actions.md`, para diagnóstico um a um.
