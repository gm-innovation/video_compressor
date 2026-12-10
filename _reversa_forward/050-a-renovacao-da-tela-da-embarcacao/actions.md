# 050 — actions (arquivo por arquivo)

## `admin/admin.js`

| o que | onde |
|---|---|
| `blocoDaEmbarcacao(nome, titulo, conta)` — a `section.bloco-emb` com `header > h3` | antes de `cartaoCompletoDaEmbarcacao` |
| `linhaDeAcao(rotulo, controles, explicacao)` — as colunas fixas | idem |
| `faixaDaGravacao(emb)` — os 3 números em GB | idem |
| cabeçalho novo (`.cab-emb`, `.cab-id`, `.meta`, `.cab-acoes`) + `.zona-form` | início de `cartaoCompletoDaEmbarcacao` |
| "editar embarcação" movido para `acoesDoTopo`; o form abre em `zonaDoForm` | bloco do admin |
| varredura e gravação contínua → `linhaDeAcao` (+ chips e `<details>` do estado) | bloco do admin |
| painel do HD e ações → `secGravacao.corpo` | fim do bloco do admin |
| resumo do cartão → `.meta` do cabeçalho (saiu a nota solta) | cabeçalho |
| `painelDeSaude` → `secSaude.corpo`; `fichaLicenca` (+ nota do lado terra) → `secLicenca.corpo` | fim da função |
| grade de câmeras → `secCameras.corpo`; botão "expandir todos"/"recolher todos" | cabeçalho da seção |
| `abrirPlayerAoVivo(c, emb)` — o `<dialog>` do player | antes de `cartaoDaCamera` |
| `cartaoDaCamera` → `<details class="cartao-camera cam">` com `summary.cam-topo` + `.cam-corpo` | função inteira |
| guarda de clique no `summary` (input/button/select não alternam) | `cartaoDaCamera` |
| `recarregarCartao` e `recarregarCartaoDaEmbarcacao` preservam `open` | as duas funções |

## `fronts/admin.css`

Bloco novo no fim do arquivo, comentado com o pedido verbatim: `.cab-emb`, `.cab-id`, `.bloco-emb`,
`.linha-acao`, `.chips`, `details.resumo`, `.numeros/.num-card/.barra`, `details.cam.cartao-camera`,
`summary.cam-topo`, `.cam-corpo`, `button.acao.sec|.perigo|.sec-mini`, `dialog.janela-ao-vivo`.

## `tests/e2e-a-renovacao-da-tela-da-embarcacao.py` (NOVO)

34 checagens em 9 grupos (A estrutura · B estouro · C linhas de ação · D GB · E câmeras recolhidas ·
F expandir · G player · H editar · I JS). Banco próprio, servidor de verdade, Chromium de verdade.
Semeia 1 empresa / 1 embarcação com foto, retrato de saúde (bytes 3 GB, cota 50 GB, disco 800/1000 GB)
e 5 câmeras.

## Testes de regressão adaptados (um clique a mais / leitura no lugar certo, sem afrouxar)

- `tests/e2e-os-cartoes-em-coluna-e-a-foto-da-embarcacao.py` (048) — "form abaixo do cabeçalho",
  "foto no cabeçalho à esquerda do nome", "foto quadrada de 96 px".
- `tests/e2e-admin-unificado.py` — resumo na `.meta`; texto do ajuste via `textContent`; abre a câmera
  antes do `select_option`.
- `tests/e2e-saude-do-bordo-no-admin.py` — abre a tela da embarcação antes das checagens do painel do HD;
  "a cota não se repete" agora olha a seção de saúde (0) e a de gravação (1–2).

## Artefatos

- `.hermes/plans/2026-12-10-a-renovacao-da-tela-da-embarcacao.md` → **Status: aprovado**.
- `scratch/mede-050-detalhe.py`, `scratch/mede-050-secoes.py` (sondas), `scratch/tira-050.py` (capturas).
- `scratch/deploy-050/{publica,aplica,verifica}.sh`, `scratch/commit-050.txt`, `scratch/reversa-050.py`.
- `scratch/backup-050/` (cópia dos 2 arquivos antes das provas).
