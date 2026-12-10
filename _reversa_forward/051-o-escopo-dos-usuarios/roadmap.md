# 051 — roadmap (contrato → código → prova)

## Contrato

1. **A área de usuários responde às três perguntas do dono**: qual é o papel (e o que ele faz), de qual empresa é
   o cliente, e se o acesso é **total**, **por empresa** ou **por embarcação**.
2. **Nada é digitado onde dá para escolher**: papel e empresa são `<select>`; cliente sem empresa é recusado na
   tela.
3. **O escopo abre onde se lê**: o detalhe nasce logo abaixo da linha clicada, não num painel no fim da página.
4. **A regra de autorização não muda**: `pode_ver_embarcacao`, `PAPEIS_VE_TUDO`, `PAPEL_ADMIN`,
   `PAPEL_CONFIGURA` intactos. A rodada é vocabulário e leitura.
5. **Sem release**: `VERSION` segue 0.66.0.

## Código (o que cada peça faz)

### `ground/api.py` — a LEITURA do escopo

- `GET /api/usuarios` passa a trazer, por linha, `empresa_nome` (join com `clientes`), `concedidas`
  (`count` em `usuario_embarcacoes`) e `total_da_empresa` (`count` em `embarcacoes` da empresa) — **uma
  consulta**, sem N+1.
- e o campo **`escopo`**, derivado da MESMA regra do `pode_ver_embarcacao`:
  `todas_as_empresas` (operador/admin/observador), `bordo` (técnico), `todas_as_embarcacoes_da_empresa`
  (cliente sem vínculo), `uma_embarcacao_da_empresa`, `algumas_embarcacoes_da_empresa`.
- nada de escrita nova; `POST /api/usuarios` e `/embarcacoes` seguem como estavam.

### `admin/admin.js` — a tela

| peça | o que faz |
|---|---|
| `PAPEIS` | os cinco papéis com `enxerga`, `opera`, `configura` (legenda única, usada nos cartões e no resumo) |
| `selecao(pai,id,rotulo,opcoes,valor)` | `<select>` com rótulo — irmão do `campo()`, que só faz `<input>` |
| `textoDoEscopo(l)` | traduz `escopo`+`empresa_nome`+`concedidas`+`total` em **principal + selo + subtítulo** |
| `celulaDoEscopo(l)` | a célula da coluna "Onde enxerga" |
| `telaUsuarios(t)` | 3 números da carteira · cartões de papel · cadastro com selects · filtros · tabela |
| `montarTabelaUsuarios(alvo)` | 7 colunas, linhas `tr.usuario[data-uid]`, clique abre o detalhe, filtros por empresa/papel |
| `abrirDetalheDoUsuario(u,tr,n)` | insere `tr.linha-detalhe` **depois da linha**; cliente = caixas da empresa + caixa mestra + salvar; observador = só leitura sem caixa; admin/operador/técnico = a frase que explica |

O painel antigo `#escopo-de-acesso` e o botão "escopo de acesso" **saíram** (eram M6/M7 da medição).

### `fronts/admin.css` — o desenho

`.papeis`/`.papel-card`/`.papel-resumo`, `#tela select` (o admin não carrega `fronts/estilo.css`, então o select
nascia **branco**), `#tela input[type=checkbox]` (o `vms.css` põe `input{width:100%}` e a caixa de marcar virava
um bloco enorme), `.escopo-cel`/`.escopo-topo`/`.escopo-sub`, `.filtros-usuarios`, `.tabela-usuarios tr.usuario`,
`tr.linha-detalhe`, `.detalhe-escopo`, `.ck-todas`, `.grade-emb-ck`.

## Prova

`tests/e2e-o-escopo-dos-usuarios.py` — API de verdade (banco próprio), Chromium de verdade, carteira de 2 empresas
/ 5 embarcações / 7 usuários. **31 checagens** em 6 grupos (A cadastro guiado · A2 recusa sem empresa · B coluna
"Onde enxerga" · C detalhe na linha · C2 observador · D salvar · E filtros e números · F estouro e JS).

**Prova vermelha**: `git stash` de `admin/admin.js` + `ground/api.py` + `fronts/admin.css` → a sonda mede os 4
campos como `INPUT[text]` e a tabela de 9 colunas, e o teste falha nomeando as quatro primeiras checagens
(`run-051-vermelho.txt`).
