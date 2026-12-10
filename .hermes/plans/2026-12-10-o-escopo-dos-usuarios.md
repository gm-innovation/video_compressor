# 051 — a área de usuários: papel legível, empresa escolhida e o escopo na linha

**Status:** aprovado (10/12/2026 — o dono respondeu *"prossiga"*); implementado e provado no mesmo dia (rodada 051)

## 1. O pedido (dono, verbatim, 10/12/2026)

> *"precisamos trabalhar agora na área de usuários, está meio bagunçado, não sei qual papel é utilizado para
> cada tipo de usuário, não consigo diferenciar por empresa, embarcação ou total"*

Três queixas, três perguntas que a tela hoje **não responde**:

| pergunta do dono | a tela responde? |
|---|---|
| "qual papel é utilizado para cada tipo de usuário" | **não** — o papel é um campo de TEXTO LIVRE e a legenda está num parágrafo |
| "diferenciar por empresa" | **não** — a coluna "Cliente" mostra o **id cru** (`petrobras`) e fica **vazia** em admin/operador/técnico/observador |
| "diferenciar por embarcação ou total" | **não** — não existe coluna de escopo; "todas as da empresa" e "2 de 4" são **linhas idênticas** |

## 2. O que foi medido (sonda `scratch/mede-051-usuarios.py`, navegador real 1440×900, útil 1188 px)

Carteira semeada como a real: **2 empresas** (Petrobras 4 embarcações, Shell 1), **7 usuários** — um de cada
papel, um cliente sem vínculo (todas) e um cliente com **2** embarcações concedidas.

| # | medido | consequência |
|---|---|---|
| M1 | os **4 campos** do cadastro são `INPUT[text]` de **281 px** — inclusive **papel** e **cliente** | o papel aceita qualquer string (o erro só aparece no 422 da API); a empresa exige **decorar o id** |
| M2 | rótulo do papel tem **77 caracteres** e quebra em 2 linhas (*"Papel (cliente \| operador \| admin \| tecnico \| observador)"*) | a regra está escrita no rótulo, não onde se escolhe |
| M3 | a tabela tem **9 colunas** em 1186 px (E-mail · Nome · Papel · Cliente · Ativo · Credencial · Sessões · Criado · Ação) | nenhuma coluna diz **onde a pessoa enxerga** |
| M4 | `cliente@petrobras.test` (todas) e `operacao@petrobras.test` (**2 de 4**) → **linhas visualmente idênticas** | é exatamente a queixa "não consigo diferenciar por embarcação ou total" |
| M5 | coluna "Cliente" = `petrobras` / `shell` (id) e **vazia** em 4 das 7 linhas | "por empresa" não é legível e "total" não é dito em lugar nenhum |
| M6 | a linha do **observador** também tem o botão "escopo de acesso", que abre **só um recado** (sem caixas) | botão que promete o que não entrega |
| M7 | o escopo abre num painel **abaixo da tabela** (y=711; a tabela termina em **710**) com **311 px** e caixas de **1154 px** de largura | perde-se a linha de vista; o alvo do clique não é o que se edita |
| M8 | "Credencial: não verificado" em **todas** as 7 linhas; "Sessões: 0" em 6 | duas colunas de ruído |

Nada disso é opinião: são as posições, tipos de campo e textos que a sonda imprimiu.

## 3. A regra que a tela tem de mostrar (já existe no servidor — não se inventa nada)

O modelo atual (`ground/api.py:163-175`, `pode_ver_embarcacao`, `db/schema-fase4.sql`, `db/schema-fase6.sql`):

| papel | enxerga | opera? | configura? |
|---|---|---|---|
| `cliente` | a **própria empresa**: todas as embarcações dela (`cliente_id`), **ou** só as concedidas em `usuario_embarcacoes` | sim (transmissão, ao vivo) | não |
| `operador` | **todas as empresas e todas as embarcações** (`PAPEIS_VE_TUDO`) | sim | não (`PAPEL_CONFIGURA` = admin) |
| `admin` | **todas** | sim | **sim** (cadastro, empresa, embarcação, câmera, usuário) |
| `tecnico` | a conta do **PC de captura** (a bordo; "Enviar vídeo") | a bancada | não |
| `observador` | **todas as empresas**, e **só** radar de óleo + FLIR; **somente leitura** | **não** | **não** |

São **três naturezas de escopo**: **total** (admin/operador/observador), **por empresa** (cliente sem vínculo) e
**por embarcação** (cliente com vínculo). É o vocabulário que falta na tela.

## 4. O desenho proposto

### Fase 1 — P0 — o cadastro guiado (fim do campo de texto)

- **Papel**: `<select>` com os cinco, cada opção escrita como o dono fala — *"cliente — vê uma empresa (ou só
  algumas embarcações dela)"*, *"operador — vê tudo e opera, não configura"*, *"administrador — vê tudo, opera e
  configura"*, *"técnico — a conta do PC de captura (bordo)"*, *"observador — vê todas as empresas, só radar/FLIR,
  só leitura"*.
- **Empresa**: `<select>` com os **nomes** das empresas (`A.clientes`, que a tela já carrega). Aparece **só** com
  papel `cliente` e passa a ser **obrigatório**; diz "vai enxergar todas as embarcações desta empresa — dá para
  limitar depois, na linha".
- Papéis que veem tudo mostram, no lugar do select, a frase do escopo: *"enxerga todas as empresas"*.
- O parágrafo explicativo gigante sai; o que ele diz vai para os cartões da Fase 4.

### Fase 2 — P0 — a coluna "Onde enxerga" (a resposta à queixa principal)

Uma coluna nova na tabela, com **três formas** e um selo:

| linha | texto da coluna |
|---|---|
| admin / operador | **Todas as empresas** · selo `total` |
| observador | **Todas as empresas** · selo `leitura` · "só radar de óleo e FLIR" |
| cliente sem vínculo | **Petrobras** · selo `todas as embarcações` |
| cliente com vínculo | **Petrobras** · selo `2 de 4 embarcações` (e os nomes no detalhe) |
| técnico | **PC de captura (bordo)** · selo `bancada` |

Para isso o `GET /api/usuarios` passa a devolver, por linha: `empresa_nome`, `escopo`
(`total` | `todas_as_empresas` | `todas_as_embarcacoes_da_empresa` | `algumas_embarcacoes` | `bordo`),
`concedidas` e `total_da_empresa` — **uma consulta só**, sem N+1. A coluna "Cliente" (id cru) sai; a "Credencial"
passa a aparecer **só** quando verificada (`ok`) ou falha (hoje é "não verificado" em 100% das linhas).

### Fase 3 — P1 — o escopo abre NA PRÓPRIA LINHA

- O botão "escopo de acesso" sai da coluna Ação e o **clique na linha** (ou num `▸`) abre uma **linha de detalhe
  logo abaixo daquela linha** — não o painel no fim da página (M7).
- Dentro: a empresa, a lista de embarcações dela com caixas, **"todas as embarcações desta empresa"** como caixa
  mestra, e o botão "Salvar escopo". Marcado = concedido; nada marcado = todas (a regra de hoje, **escrita ali**).
- No **observador** a linha de detalhe diz o que ele vê e **não** oferece caixas (fim do M6); em admin/operador/
  técnico a linha de detalhe explica em uma frase ("enxerga todas; o escopo por embarcação é só do papel cliente")
  em vez de um botão que não faz nada.

### Fase 4 — P1 — os cinco papéis como cartões (a legenda onde se escolhe)

Cinco `.papel-card` acima do cadastro: nome, "onde enxerga", "opera?", "configura?". O cartão do papel escolhido
no select fica destacado; é a legenda saindo do parágrafo e virando a própria ajuda do campo.

### Fase 5 — P2 — leitura da carteira

- Contagens no topo: **usuários**, **por papel**, **por empresa** (quantos clientes cada uma tem).
- Filtro por empresa e por papel na tabela (a carteira real já tem 30+ usuários em 9 áreas).
- Ordenar por empresa → papel (hoje é `ORDER BY papel, email`).

## 5. O que NÃO muda

- **Nenhum papel novo, nenhuma regra de permissão nova**: `pode_ver_embarcacao`, `PAPEIS_VE_TUDO`, `PAPEL_ADMIN`,
  `PAPEL_CONFIGURA` ficam como estão. A rodada é **vocabulário e leitura**, não autorização.
- Nada de senha, nada do bordo, nada de transmissão.
- A API ganha **campos de leitura** em `GET /api/usuarios` e um `GET /api/usuarios/<id>/embarcacoes` que já existe
  (o observador continua devolvendo `escopo: todas_as_empresas`).

## 6. As provas (o que o teste vai medir, não descrever)

`tests/e2e-o-escopo-dos-usuarios.py` — navegador real, banco próprio, carteira semeada (2 empresas / 5
embarcações / 7 usuários):

1. o campo do papel é `SELECT` com **5** opções e **0** `option` vazia;
2. o campo da empresa é `SELECT` com os **nomes** (Petrobras, Shell Brasil) e **não existe** em papel que vê tudo;
3. criar um cliente **sem escolher empresa** é recusado na tela (antes de ir à API);
4. a tabela **não tem** coluna de id de cliente e **tem** a coluna "Onde enxerga";
5. `admin` → "todas as empresas"; `observador` → "todas as empresas" + "leitura"; `cliente@` → "todas as
   embarcações" de **Petrobras**; `operacao@` → **"2 de 4"** de Petrobras; `tecnico@` → bordo;
6. as duas linhas de cliente **não são mais idênticas** (o texto difere no número);
7. "escopo de acesso" abre **dentro da linha** (y do detalhe entre o topo da linha e o topo da linha seguinte) e a
   tabela **não** cresce um painel no fim da página;
8. o detalhe do observador **não** tem checkbox e diz só leitura;
9. marcar 1 embarcação e salvar → a linha passa a dizer "1 de 4" (ida e volta com a API);
10. **0** texto estourando em todas as células (a mesma varredura da 050).

**Prova vermelha**: `git stash` de `admin/admin.js` + `ground/api.py` → as checagens 1, 2, 3, 4, 6 e 7 falham e a
sonda mede os 4 campos como texto e as duas linhas como idênticas (o defeito original).

## 7. Fases, prioridade e risco

| fase | prioridade | risco | por que nessa ordem |
|---|---|---|---|
| 1 — cadastro guiado | **P0** | baixo (só a tela) | é onde nasce o usuário errado (id digitado à mão) |
| 2 — coluna "Onde enxerga" | **P0** | baixo (campo de leitura na API) | é a queixa literal do dono |
| 3 — escopo na linha | **P1** | médio (reescreve `abrirEscopo`) | resolve o M7 sem tocar na regra |
| 4 — cartões dos papéis | **P1** | baixo (tela) | a legenda passa a morar onde se escolhe |
| 5 — contagens e filtro | **P2** | baixo (tela) | conforto; a carteira é de 30+ usuários |

Sem release e sem bump (regra do dono: só depois do teste dele).

## 8. O que preciso do dono

Só o **"aprovado"** — ou o que muda no desenho. Em especial:
1. o nome da coluna nova: **"Onde enxerga"** (ou "Escopo", "Acesso")?
2. o cliente **sem** vínculo deve aparecer como **"todas as embarcações"** (comportamento de hoje) ou o desenho
   deve **obrigar** a marcar embarcação a cada cliente novo?
3. os cinco cartões de papel são **P1** — se quiser, entram junto com a Fase 1.
