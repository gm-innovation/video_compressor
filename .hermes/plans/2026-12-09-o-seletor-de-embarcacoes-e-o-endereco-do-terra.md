# Rodada 045 — o seletor de embarcações por tipo de cliente e o endereço do lado terra

**Status:** AGUARDANDO APROVAÇÃO (o dono aprova ou corrige — nada é codado antes)
**Data:** 09/12/2026 · **Antecessora:** 044 (`619e548`)

---

## 1. O que o dono pediu (verbatim)

> "de acordo com os tipos de clientes, precisamos corrigir esse seletor de embarcações, se é cliente
> que pode ver apenas uma embarcação, nem precisa de seletor, se pode ver várias embarcações, precisa
> poder selecionar uma, mais de uma ou todas as embarcações, o mesmo vale para o que pode acessar todas
> as embarcações da empresa e para o que pode acessar todas as embarcações de todas as empresas, sendo
> por padrão iniciar já todos selecionados."

> "agora no app admin, quando vou cadastrar uma embarcação, posso inserir o endereço terra, mas não
> consigo editar depois de criada, e também preciso poder definir se o endereço vai ser por embarcação
> ou por empresa"

---

## 2. O que existe hoje (medido, não suposto)

| O quê | Onde | Como está |
|---|---|---|
| Seletor | `app/index.html:62` | `<select id="embarcacao">` — **uma só** escolha |
| População | `app/app.js:94-100` | lista as embarcações do escopo e **abre na primeira** |
| Uso | `app/app.js:152` e `2842` | `?embarcacao=<id>` (grade e transmissão) |
| Os 4 tipos | `ground/api.py:617` (`escopo_do_cliente`) | `uma_…` / `algumas_…` / `todas_as_embarcacoes_da_empresa` / `todas_as_empresas` |
| `/api/embarcacoes` | `ground/api.py:4353` | devolve só o que o cliente pode ver |
| `/api/cameras` | `ground/api.py:4994` | **sem** `embarcacao` = todas as visíveis; **com** = só a de um id |
| Endereço do terra | `ground/api.py:3078` (`embarcacoes.terra_url`) | existe na embarcação |
| Editar o endereço | `admin/admin.js:3167` + `ground/api.py:5904` | **o campo JÁ existe** no "editar embarcação" e a API aceita |
| Empresa (cliente) | tabela `clientes` (medido na VPS) | só `id`, `nome`, `ativo` — **não tem endereço** |

**Achado do "não consigo editar":** o campo está no formulário de edição desde a rodada 030, e a API
grava. O que **não** existe é o endereço **visível no cartão** — o cartão só mostra uma nota quando o
endereço está preenchido (`admin.js:3157`). Com o endereço vazio, o dono não vê nem o valor nem onde
mexer. É isto que a Fase 2 corrige.

---

## 3. Comportamento alvo

### Parte A — o seletor de embarcações (app do cliente)

- **A1** — **Uma** embarcação no escopo → o seletor **desaparece**; fica o nome dela como texto fixo.
- **A2** — **Mais de uma** → o seletor vira **múltipla escolha** (lista com caixas de marcar) + "Todas"/"Nenhuma".
- **A3** — Abre com **TODAS** marcadas.
- **A4** — A grade mostra a **união** das câmeras das embarcações marcadas; **cada quadro diz de qual embarcação é**.
- **A5** — Vale igual para os 4 tipos (incluído o observador, que vê todas as empresas).
- **A6** — No servidor, `/api/cameras` e `/api/transmissao` passam a aceitar `embarcacao=a,b,c` (lista).
  Sem o parâmetro, continua = todas as visíveis (o que já existe hoje).

### Parte B — o endereço do lado terra (admin)

- **B1** — O endereço aparece **no cartão da embarcação**: o valor efetivo e **de onde ele vem**
  ("desta embarcação" / "da empresa" / "a nossa VPS"), com o "editar embarcação" ao lado.
- **B2** — A **empresa** ganha "Endereço do lado terra (por empresa)".
- **B3** — Regra de resolução: **embarcação → empresa → o padrão da instalação (a nossa VPS)**.
  É assim que "por embarcação" e "por empresa" convivem: na empresa vale para todas as embarcações dela;
  na embarcação manda só ali (e vence a da empresa).
- **B4** — Uma função só, `endereco_do_terra(embarcacao)`, é o que a **chave** leva para o bordo
  (`api.py:7786-7805`, `1980`, `3774`, `5189` passam a usá-la).

---

## 4. Fases (P0 = sem isso não vale; P1 = importante; P2 = acabamento)

### Fase 1 — o seletor (Parte A)
- **P0** A1 + A2 + A3 (esconder com uma só; virar múltiplo; abrir com todas) · A5 (os 4 tipos).
- **P0** A4 (a grade com a união) + A6 (o servidor aceita a lista).
- **P1** o nome da embarcação no quadro (para não confundir duas câmeras iguais de barcos diferentes).
- **P2** o botão-resumo ("3 de 3 embarcações").

### Fase 2 — o endereço do terra (Parte B)
- **P0** B1 (endereço visível e editável no cartão).
- **P0** B2 + B3 (coluna em `clientes` + a resolução `endereco_do_terra`).
- **P1** B4 (a chave usando a mesma função).
- **P2** os rótulos do cadastro ("vazio = o da empresa; sem os dois, a nossa VPS").

### Fase 3 — prova e publicação
- **P0** Reversa `requirements → clarify → plan → to-do` fechados **antes** do código.
- **P0** prova vermelha antes do verde + a regressão da 042/043 verde.
- **P0** deploy na VPS + **o teste do dono** (sem release novo — regra da casa).
- **P1** nota no vault (`20-runbooks/`).

---

## 5. Arquivos previstos

- `app/index.html` · `app/app.js` · `fronts/vms.css` — o seletor (Parte A).
- `ground/api.py` — `/api/cameras`, `/api/transmissao`, `/api/clientes`, a coluna `clientes.terra_url`,
  `endereco_do_terra()` (Partes A e B).
- `admin/admin.js` — o cartão da embarcação, o cartão da empresa, o cadastro (Parte B).
- `tests/` — a prova de cada parte + a regressão.

## 6. Riscos

- **O seletor múltiplo mexe na grade e na transmissão** (rodadas 042/043). Mitigação: os testes dessas
  rodadas têm de seguir verdes — se algum cair, a rodada para.
- **Coluna nova em `clientes`** — migração idempotente (como o `terra_url` da embarcação, `api.py:3078`).
- **Nada muda na regra de ouro:** o bordo só envia; o terra nunca abre conexão; IP/senha de câmera
  continuam só no app de captura; o sistema não usa LLM.

## 7. Duas confirmações (o resto eu já decidi)

1. **A grade com várias embarcações**: proponho mostrar as câmeras de **todas as marcadas juntas**, numa
   grade só, com o nome da embarcação em cada quadro. (Se você quiser **uma embarcação por vez**, me diga.)
2. **O endereço "por empresa"**: proponho a **herança** (empresa é o padrão; a embarcação que tiver o dela
   vence). (Se você quiser uma **trava explícita** "por empresa / por embarcação", me diga.)

---

**Aprova ou corrige?** Só depois do seu "aprovado" eu começo pela Reversa.
