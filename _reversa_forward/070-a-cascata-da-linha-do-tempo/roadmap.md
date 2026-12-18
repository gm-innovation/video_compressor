# 070 — roadmap

## 1. Pedido

Selecionar, na "Linha do tempo", **empresa → embarcação → câmera/radar**, com a fita obedecendo aos três níveis.

## 2. Estado medido

Ver `requirements.md` (tabela "Estado atual, MEDIDO"): a cascata já está no `main` (`351dbe9`), com prova verde e vermelho medido em `b14eae0`.

## 3. Fases

### Fase 1 — P0 · os três níveis existem e filtram
- **P0** `#hd-empresa` na faixa do dia (`app/index.html:120-128`) + `preencherSeletorDeEmpresa()`/`empresasDoHd()`.
- **P0** Nível 2: `embarcacoesDaEmpresa()`, `embarcacaoDaVez()`, `embarcacaoEscolhida()` — a embarcação só vale dentro da empresa.
- **P0** Nível 3: `daEmbarcacaoEscolhida()` recortando `preencherSeletorDeCamera()` e `catalogosDoHd()`.
- **P1** Árvore do observador mostrando só a empresa escolhida.

### Fase 2 — P0 · a fita obedece aos três níveis
- **P0** `desenharLinhaDoDia()` não desenha sem a escolha completa e diz na nota o que falta escolher.

### Fase 3 — P0 · a prova (não a olho)
- **P0** `tests/e2e-a-cascata-da-linha-do-tempo.py`: 11 checagens por DOM, incluindo **trocar empresa e ver embarcações E câmeras trocarem**.
- **P0** Vermelho em `b14eae0` (worktree): `hd-empresa` = 0 e `ReferenceError: empresasDoHd is not defined`.

### Fase 4 — P1 · entrega na ordem do dono
- **P1** Commit no `main` **primeiro** (`351dbe9`), deploy **depois**, a partir do `main`; nada de fita viva à frente do repo.
- **P1** Sem bump/release nesta rodada (o pacote sai depois do teste do dono).

## 10. Critério de pronto

- [x] MEDIDO 18/12/2026 — os três níveis existem e filtram (prova verde, 11 checagens, `tests/e2e-a-cascata-da-linha-do-tempo.py`).
- [x] MEDIDO 18/12/2026 — a fita não desenha com a escolha incompleta e diz o que falta (`#ldd-conta`, 0 faixas).
- [x] MEDIDO 18/12/2026 — vermelho no código antigo (`b14eae0`).
- [x] MEDIDO 18/12/2026 — commit no `main` antes do deploy (`351dbe9`, `origin/main` = `351dbe9`).
- [x] MEDIDO 18/12/2026 — deploy no VPS **a partir do `main`** (`git show 351dbe9:app/…` → scp): `app.js` 229.255 B (`empresaDoHd` ×9) e `index.html` 13.791 B (`hd-empresa` ×2) em `/opt/pipeline/app/app/`, backups `.antes-070`; o `:8085` serve os mesmos contadores.
- [ ] ABERTO — aceite do dono na tela (`:8085`).
