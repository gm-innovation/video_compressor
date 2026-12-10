# 051 — actions (arquivo por arquivo)

## `ground/api.py` — a leitura do escopo (`GET /api/usuarios`)

O `SELECT` ganhou `cl.nome AS empresa_nome` (LEFT JOIN `clientes`), e duas subconsultas de contagem:
`concedidas` (vínculos em `usuario_embarcacoes`) e `total_da_empresa` (`embarcacoes` do `cliente_id`). Logo
depois, um laço derivado da **mesma** `PAPEIS_VE_TUDO`/`pode_ver_embarcacao` preenche `escopo`:
`todas_as_empresas` · `bordo` · `todas_as_embarcacoes_da_empresa` · `uma_embarcacao_da_empresa` ·
`algumas_embarcacoes_da_empresa`. Nenhuma rota de escrita mudou.

## `admin/admin.js` — a tela (substituiu `telaUsuarios` + `abrirEscopo`; backup em `scratch/backup-051-telaUsuarios.js`)

| peça | onde |
|---|---|
| `PAPEIS` (5 papéis com enxerga/opera/configura) e `papelInfo()` | antes de `telaUsuarios` |
| `selecao(pai,id,rotulo,opcoes,valor)` — o `<select>` com rótulo | idem |
| `textoDoEscopo(l)` e `celulaDoEscopo(l)` — a coluna "Onde enxerga" | idem |
| `telaUsuarios(t)` — 3 números, cartões de papel, cadastro com selects, filtros, tabela | a função da tela |
| `montarTabelaUsuarios(alvo)` — 7 colunas, `tr.usuario[data-uid]`, filtros, ação por linha | nova |
| `abrirDetalheDoUsuario(u,tr,n)` — o detalhe dentro da linha | nova |
| a frase *"Quem cadastra usuários é o administrador. Não existe cadastro pelo próprio usuário."* | mantida no recado (contrato de `tests/test-app-unico-por-papel.py`) |
| `SUBS.usuarios` — o subtítulo da tela explica total/empresa/embarcação | `const SUBS` |

Saiu: o painel `#escopo-de-acesso` no fim da página, o botão "escopo de acesso" e a coluna com o id do cliente.

## `fronts/admin.css`

`#tela select` (o admin não carrega `fronts/estilo.css`, então o select nascia **branco**),
`#tela input[type=checkbox]` (o `vms.css` põe `input{width:100%}` — a caixa de marcar virava um bloco enorme e
empurrava o texto para o fim da linha), `.papeis`/`.papel-card`/`.papel-resumo`, `.linha-acao-simples`,
`.filtros-usuarios`, `.escopo-cel`/`.escopo-topo`/`.escopo-sub`, `.papel-tag`,
`.tabela-usuarios tr.usuario` (hover, `.aberta`), `tr.linha-detalhe`, `.detalhe-escopo`, `.detalhe-cab`,
`.detalhe-empresa`, `.ck-todas`, `.grade-emb-ck`, `.ck-emb`.

## `tests/e2e-o-escopo-dos-usuarios.py` (NOVO, 31 checagens)

Banco próprio, servidor e Chromium de verdade, carteira semeada: 2 empresas (Petrobras 4 embarcações, Shell 1),
7 usuários (um de cada papel; `cli-1` sem vínculo; `cli-2` com 2 concedidas), `admin` logado.

## Artefatos

- `.hermes/plans/2026-12-10-o-escopo-dos-usuarios.md` → **Status: aprovado**.
- `scratch/mede-051-usuarios.py` (sonda), `scratch/mede-051-antes.txt` (medição do código ANTIGO),
  `scratch/mede-051-final.txt`, `scratch/mede-051-usuarios.png`, `scratch/mede-051-escopo.png`,
  `scratch/run-051-verde.txt`, `scratch/run-051-vermelho.txt`, `scratch/reg051-*.txt`.
- `scratch/deploy-051/{publica,aplica,verifica}.sh`, `scratch/commit-051.txt`, `scratch/reversa-051.py`.
