# 069 — Quem vê o trecho do HD: cross-check do audit (T019)

Fechamento da frente **069** em 18/12/2026. Tudo abaixo foi medido com ferramenta nesta rodada; nada aqui é promessa.

## 1. O que a 069 entrega e onde está provado

| Regra | Prova | Onde |
|---|---|---|
| A lista do trecho é a da empresa; o observador só vê o pedido dele | `tests/test-069-quem-ve-o-trecho.py` seção A — exit 0 | log da rodada 18/12/2026 |
| O arquivo só sai para o dono (403 para colega, outra empresa e observador; 200 para dono e operação/admin) | mesmo teste, seção B — exit 0 | idem |
| O intervalo é de quem pediu (403 para os outros, 200 para admin) | mesmo teste, seção C — exit 0 | idem |
| A dedupe só reusa o pedido do próprio usuário | mesmo teste, seção D (T009) — exit 0 | idem |
| Os três estados da fita existem e nenhum rótulo faz dois serviços | `tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py` seção 5: `['assistir dali', 'guardar por 7 dias', 'baixar o trecho (120 min)', 'limpar']` | `app/app.js:1520/1527/1534/1542` |
| O vazio diz que assistir não guarda (é cache) | mesmo e2e, seção 5: `'arraste na fita para marcar o trecho — assistir dali nao guarda (e cache); o trecho marcado voce guarda por 7 dias ou baixa'` | `app/app.js:1505-1506` |
| O download entrega o arquivo | `GET /api/hd/baixar?id=13fd05bc8e9b91bb` → **200, 12427 bytes**, `attachment; filename="trecho-bloco-20261218-090000.mp4"` | mesmo e2e, seção 4 |

## 2. O cache do vizinho (D6) e o expurgo (D4)

- Cache: `LIMITE_DE_CACHE_POR_SESSAO=3`, `TETO_DO_CACHE_EM_BYTES=200*1024*1024` (um bloco de 1 min ≈ 11,1 MB). A linha `origem='cache'` nunca entra na lista de ninguém, nem do dono (T011/T021).
- Expurgo D4 (VPS `/opt/pipeline/ground/gravacoes/hd`): antes 40 arquivos / 0,39 GB → depois **11 arquivos / 0,10 GB** (29 arquivos apagados, 0,29 GB). Manifesto: `D4-orfaos-manifest.txt`.
- **Defeito medido no mesmo dia (registrado, não escondido)**: o join do D4 casava `basename(arquivo do disco)` × `hd_pedidos.arquivo`, mas o nome no disco tem prefixo de hash — nada casou e as **1080 linhas de `hd_pedidos` foram apagadas**. `auditoria_acesso` ficou intacta (**153.139** linhas).
- **Recuperação**: `INSERT OR IGNORE..SELECT` de 12 das 13 colunas comuns do `db/pipeline.db.bak-20261207-154059` → `hd_pedidos` voltou a **908** linhas. As ~180 de 07–18/12 não têm backup mais novo (WAL reescrito) — perda declarada.
- **Lição registrada** na skill `pipeline-video-bordo-terra` em `references/expurgo-casar-arquivo-e-pedido.md`: casar arquivo × pedido pela chave certa (sufixo/`LIKE`), **contar quantos casaram antes de agir**, tratar "órfão 100%" como sinal de join errado, e só apagar com `mtime > 24 h`.

## 3. A suíte por nome (T018) — o que existe agora

- `tools/regressao-069.sh` (criado 18/12/2026, commits `6ac42ee` e `62dcf66`): roda o runner canônico, extrai `^FAIL:`/`^ERROR:`, grava `T018-depois.txt`, compara contra `T018-baseline.txt` e escreve o `cross-check` com novas × sumidas; **aborta em código 5** (filtro que não casou) e apaga o log antes (log velho contamina o depois).
- Medido: o único nome unittest real é `TestesDoSistema.test_scripts_do_projeto` e ele roda **todos** os `tests/test-*.py` num só método; a suíte inteira **não cabe numa sessão** (11+ min sem terminar) e não há filtro por área.
- Baseline congelado: `T018-baseline.txt` com **47 nomes** (`test_scripts_do_projeto (script='test-*.py')`). O "13 falhas" citado no plano era de outra árvore — corrigido no `actions.md`.

## 4. O que segue aberto (e por quem)

- **T020 — bump/release**: só com o dono (`.reversa/active-requirements.json`).
- **T019 fecha aqui**; o `cross-check.md` é este arquivo.
- O "antes" real da suíte exigiria uma worktree pré-069 — não foi feito; o baseline é o estado congelado da suíte inteira em 18/12/2026.
