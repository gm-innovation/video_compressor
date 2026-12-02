# Actions: 012 — a tela de GRAVAÇÕES: os seis ajustes

> Identificador: `012-tela-de-gravacoes-os-seis-ajustes`
> Data: `2026-12-02`
> Roadmap: `_reversa_forward/012-tela-de-gravacoes-os-seis-ajustes/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 10 |
| Paralelizáveis (`[//]`) | 3 |
| Maior cadeia de dependência | 3 |

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Escrever a PROVA VERMELHA da rodada: o e2e que mede os seis ajustes (17 verificações) e falha no código de hoje | - | - | `tests/e2e-os-seis-ajustes-da-tela-de-gravacoes.py` | 🟢 | `[X]` |

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T002 | Marcar em VERMELHO (14 de 17 falham) e publicar a prova | T001 | - | `tests/e2e-os-seis-ajustes-da-tela-de-gravacoes.py` | 🟢 | `[X]` |
| T003 | Medir a TELA CHEIA pelo evento (`fullscreenchange`), não pela leitura síncrona — `requestFullscreen()` é assíncrono | T002 | - | `tests/e2e-os-seis-ajustes-da-tela-de-gravacoes.py` | 🟢 | `[X]` |
| T009 | A lista do HD dentro da aba, com o "guarda até" (7 dias) — RF-09 | T002 | `[//]` | `app/app.js` | 🟢 | `[X]` |

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T004 | Item 5 — as abas "Gravado do HD" e "Gravado ao Vivo" ACIMA do player, cada uma com a SUA lista | T002 | - | `app/index.html`, `app/app.js` | 🟢 | `[X]` |
| T005 | Item 1 — o seletor de câmera mostra o NOME do catálogo, não o tipo cru | T002 | `[//]` | `app/app.js` | 🟢 | `[X]` |
| T006 | Item 2 — botão NOSSO de play/pausa na barra do player | T002 | `[//]` | `app/app.js` | 🟢 | `[X]` |
| T007 | Item 4 — tela cheia da JANELA (`#hd-janela-player`): vídeo + fita + controles juntos | T004 | - | `app/app.js`, `app/index.html`, `fronts/vms.css` | 🟢 | `[X]` |
| T008 | Item 6 — sair da tela CANCELA os pedidos em voo do HD (a regra da transmissão), sem apagar o trecho | T002 | - | `ground/api.py`, `app/app.js` | 🟢 | `[X]` |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T010 | A `#hd-janela-player` como coluna flexível: a fita e o controle do vídeo têm de caber na janela (este e2e mede em 1366×768 e 1600×950) | T007 | - | `fronts/vms.css` | 🟢 | `[X]` |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T011 | Regressão inteira (`tools/regressao-0130.py`) com a prova da 012 na lista | T010 | - | `tools/regressao-0130.py` | 🟢 | `[X]` |

## Notas de execução

- **O estágio `coding` NÃO foi executado pelo agente `reversa-coding`.** A pedido do dono (*"contorne essa
  situação, preciso do claude code codando"*), a codificação saiu de um **despacho direto do Claude Code**
  (launcher `claude_openrouter.py`, modelo `anthropic/claude-sonnet-4.5`), com o briefing em
  `scratch/prompt-012.txt` e o teste vermelho como especificação. O `audit.md` registra isso.
- O briefing foi entregue **pelo stdin** (`-p` sem argumento): no Windows o `claude` passa por `cmd /c`, que
  corta o argumento na primeira quebra de linha.

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-02 | Versão inicial (retroativa, para registrar a rodada no Reversa) | Hermes |
