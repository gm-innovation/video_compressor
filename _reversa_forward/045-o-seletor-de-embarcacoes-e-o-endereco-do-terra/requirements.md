# 045 — o seletor de embarcações por tipo de cliente e o endereço do lado terra (requirements)

**Dono (09/12/2026, verbatim):** *"de acordo com os tipos de clientes, precisamos corrigir esse seletor de
embarcações, se é cliente que pode ver apenas uma embarcação, nem precisa de seletor, se pode ver várias
embarcações, precisa poder selecionar uma, mais de uma ou todas as embarcações, o mesmo vale para o que
pode acessar todas as embarcações da empresa e para o que pode acessar todas as embarcações de todas as
empresas, sendo por padrão iniciar já todos selecionados."* · *"agora no app admin, quando vou cadastrar uma
embarcação, posso inserir o endereço terra, mas não consigo editar depois de criada, e também preciso poder
definir se o endereço vai ser por embarcação ou por empresa"* · *"prossiga"*.

**Escala:** 🟢 CONFIRMED (medida no código de verdade, 09/12/2026) · 🟡 INFERRED · 🔴 GAP.

## O que a medição mostrou (working tree `619e548`, 09/12/2026)

| # | O que | Medido | Onde | Escala |
|---|---|---|---|---|
| 1 | O seletor é um `<select>` de **uma só** escolha, populado com todas as embarcações do escopo | `<select class="pil" id="embarcacao">` | `app/index.html:62` | 🟢 |
| 2 | Ele abre **na primeira** embarcação e guarda **um** id | `S.embarcacaoId = S.embarcacoes[0].id` | `app/app.js:94-100, 127-138` | 🟢 |
| 3 | A grade e a transmissão consultam por **um** id | `?embarcacao=` | `app/app.js:152, 2842` | 🟢 |
| 4 | Os 4 tipos de cliente já existem no servidor e o app já mostra o rótulo | `escopo_do_cliente`; `TIPOS_DE_CLIENTE` | `ground/api.py:617`; `app/app.js:76-81` | 🟢 |
| 5 | `/api/embarcacoes` devolve exatamente o escopo do cliente (vínculo explícito ou a empresa) | — | `ground/api.py:4353-4373` | 🟢 |
| 6 | `/api/cameras` **sem** `embarcacao` devolve **todas** as câmeras visíveis; **com** `embarcacao=X`, só a de X | `AND embarcacao_id=?` | `ground/api.py:4994-4999` | 🟢 |
| 7 | A permissão de cada câmera é conferida no Python (`pode_ver_camera`) **depois** do SQL | — | `ground/api.py:5000-5005` | 🟢 |
| 8 | O inscrito pede a transmissão **só pelo `camera_id`** — o servidor resolve a embarcação da câmera | `JSON.stringify({ camera_id: cameraId })` | `app/app.js:2968` | 🟢 |
| 9 | A saída da tela avisa **uma** embarcação | `{ embarcacao_id: S.embarcacaoId }` | `app/app.js:3241` | 🟢 |
| 10 | O endereço do terra mora em `embarcacoes.terra_url` e é gravado no cadastro | `INSERT … terra_url` | `ground/api.py:3078, 5850-5855` | 🟢 |
| 11 | O **"editar embarcação" JÁ tem** o campo e a API **já aceita** | `{ chave: 'terra_url' … }`; `if "terra_url" in d` | `admin/admin.js:3167`; `ground/api.py:5904-5907` | 🟢 |
| 12 | O cartão **não mostra** o endereço quando ele está vazio (só há nota quando preenchido) | `if (emb.terra_url) { notaDe(…) }` | `admin/admin.js:3157-3160` | 🟢 |
| 13 | A **empresa** não tem endereço nenhum | `PRAGMA table_info(clientes)` = `id`, `nome`, `ativo` (VPS, 09/12/2026) | banco de produção | 🟢 |
| 14 | A **chave** leva o endereço da embarcação ao bordo (decisão D3) | `terra = linha_emb["terra_url"]` → `gerar_token(chave, terra, emb)` | `ground/api.py:7803-7806` | 🟢 |
| 15 | O bordo **não descobre** endereço novo: ele usa o que veio na chave e ficou no vínculo, e o `gravar()` **não sobrescreve** endereço já gravado | `endereco_do_terra()`; `if do_token.get("endereco") and not guardado.get("endereco")` | `ground/licenca.py:143-148, 210-216` | 🟢 |
| 16 | A licença expõe o endereço ao operador | `"terra_url": terra` | `ground/api.py:7807` | 🟢 |

## O pedido, decomposto

### Parte A — o seletor de embarcações (app do cliente)
1. **A1** — **Uma** embarcação no escopo → **sem seletor**; fica o nome dela como texto.
2. **A2** — **Mais de uma** → escolha **múltipla** (uma, várias ou todas).
3. **A3** — Abre com **TODAS** marcadas.
4. **A4** — A grade mostra a **união** das câmeras marcadas; cada quadro diz de qual embarcação é.
5. **A5** — Vale igual para os quatro tipos (o observador incluído).
6. **A6** — O servidor aceita uma **lista** de embarcações (`embarcacao=a,b,c`); sem o parâmetro, todas as visíveis (o que já existe).

### Parte B — o endereço do lado terra (app admin)
7. **B1** — O endereço aparece **no cartão** da embarcação, com **de onde ele vem** ("desta embarcação" / "da empresa" / "a nossa VPS").
8. **B2** — A **empresa** ganha "Endereço do lado terra".
9. **B3** — Resolução: **embarcação → empresa → o padrão da instalação**. É o que faz "por embarcação" e "por empresa" conviverem.
10. **B4** — A **chave** passa a levar o endereço **efetivo** (`endereco_do_terra`), não só o campo da embarcação.

## Critérios de aceite (o que a prova tem de mostrar)

- **A1** — com **1** embarcação, a barra **não** tem controle de escolha (nenhum `input[type=checkbox]` de embarcação) e o nome aparece como texto.
- **A2/A3** — com **≥2**, há o controle, e ele abre com **todas** marcadas (`marcadas == total`).
- **A4** — desmarcar uma reduz a lista de câmeras ao **subconjunto** das marcadas; marcar de volta devolve o total; e cada quadro nomeia a embarcação quando há mais de uma na tela.
- **A5** — o **observador** (tipo 4) recebe o mesmo controle e o mesmo comportamento.
- **A6** — `GET /api/cameras?embarcacao=a,b` devolve a **união** (e as câmeras de fora do escopo do cliente continuam fora).
- **B1** — o cartão mostra o endereço efetivo e a origem dele; o "editar embarcação" salva o endereço (auditado).
- **B2/B3** — a empresa ganha o campo; com a empresa preenchida e a embarcação vazia, o efetivo é **o da empresa**; com a embarcação preenchida, **o dela** manda; com os dois vazios, **o padrão da instalação**.
- **B4** — a chave gerada carrega o endereço **efetivo** (o teste abre a chave e lê o endereço de dentro).
- **R** — as provas das rodadas **042** (teto por câmera / vazio = sem limite) e **043** (ligar todas) continuam verdes.

## Fora de escopo (não muda)

O teto da transmissão (por câmera), o batimento de 60 s, a grade (modos/ícone) da 044, o "Ligar/Desligar
todas" (043), a varredura de câmeras, o cadastro de câmera (só no app de captura), a chave em si (formato) e
o bordo (não descobre endereço novo — comportamento **medido**, agora documentado). Sem bump/release: a
regra do dono é não empacotar antes do teste dele.
