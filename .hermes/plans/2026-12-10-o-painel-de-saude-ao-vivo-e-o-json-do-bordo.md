**Status:** aprovado (dono: "prossiga", 10/12/2026)

# 047 — O painel de saúde se atualiza sozinho (60 s) e o JSON do bordo fica visível

> Rodada 047 · 10/12/2026 · repo `video_compressor` · **sem bump/release** (a regra do dono).

## 1. Pedido (dono, verbatim, 10/12/2026)

> *"preciso que essas informações sejam atualizadas automaticamente a cada 60s, e também preciso poder visualizar o json enviado pelo bordo com essas informações"*

(com o print do painel **"Saúde e desempenho"** da embarcação: `saúde: ok · CPU 69.8% · memória 54.8% · gravação 25.3 GB de 50 GB (51%) · ffmpeg presente · mediamtx ativo · dispositivos de vídeo 4 · varredura sem medida · disco do radar… · rede 10.6 / 10.0 Mbps agora · … último retrato 2026-12-10T13:16:46+00:00`)

## 2. Evidência (medida antes de escrever as fases)

### 2.1 A sonda no navegador de verdade — o defeito está confirmado

Sonda descartável `scratch/sonda-047-painel.py` (sobe a API de verdade, banco próprio, Chromium do Playwright):
abre **Empresas e configuração → Petrobras → o cartão da embarcação**, lê o painel, o bordo manda um **retrato novo**
(CPU 10 → 90) direto na tabela `saude_bordo`, espera **20 s** (o dobro do timer de 15 s da tela) e lê de novo:

| passo | o que a sonda mediu |
|---|---|
| [1] painel logo após abrir | `saúde: problema \| CPU 10% \| … \| último retrato 2026-12-10T13:20:48+00:00` |
| [2] o bordo manda retrato novo (CPU 90) | — |
| [3] painel depois de **20 s sem tocar na tela** | `CPU 10%` — **NÃO mudou** (o `último retrato` segue o antigo) |
| [4] painel depois de clicar **"Atualizar"** (controle) | `CPU 90% \| último retrato …13:20:52` — **mudou** |

**Veredito da sonda:** `mudou sozinho = NÃO` · `mudou no manual = SIM` → **o dado chega; a tela é que não se auto-atualiza.**

### 2.2 A causa, no código (`arquivo:linha`)

| fato | como foi verificado |
|---|---|
| O painel é o `#tela` da **área única** — o cartão da embarcação dentro da empresa | `admin/admin.js:3058` (`areaDaEmpresa` chama `cartaoDaEmbarcacao`) → `:3162` → `painelDeSaude` em `:3091`, e cai em `caixa.appendChild(painelDeSaude(...))` em `:3465` |
| A tela **Empresas** está na lista de telas que o auto-refresh **NÃO repinta** | `admin/admin.js:113` — `TELAS_DE_FORMULARIO = { empresas: 1, envios: 1, usuarios: 1, licencas: 1, … }` |
| O auto-refresh de 15 s **retorna cedo** nessas telas (só avisa "clique em Atualizar") | `admin/admin.js:103` (timer) e `:184-195` (`atualizarDoRelogio`: `if (TELAS_DE_FORMULARIO[A.tela]) { … return; }`) |
| Logo, o cartão/painel só é reconstruído na **ação do usuário** ou trocando de tela | `cartaoDaEmbarcacao` só é chamado em `:3058` e no `refazerCartaoDaEmbarcacao` (`:3766`), ambos fora do ciclo do relógio |

**É de propósito** que a tela Empresas não repinta sozinha (`:110-113`: *"o auto-refresh de 15 s NÃO repinta estas telas — se a tela for reconstruída no meio, o que ele digitou/escolheu se perde"*) — **o conserto não pode ser repintar a tela** (perderia o formulário do admin). Tem de ser um refresco **cirúrgico**: só o painel.

### 2.3 O JSON do bordo já existe no servidor — falta a janela

| fato | como foi verificado |
|---|---|
| O bordo manda o retrato **a cada 60 s** | `ground/agente_de_ordens.py:691` (`intervalo_da_saude`) → `:770` `enviar_saude` → `POST /api/saude-do-bordo` |
| O retrato cru é gravado **como veio** (a coluna `retrato`, JSON) | `ground/api.py:2428` (`receber_saude_do_bordo`) → `INSERT INTO saude_bordo (…, retrato)` |
| A rota que devolve o retrato inteiro é o `GET /api/saude-do-bordo?embarcacao_id=<id>` | `ground/api.py:4714` (handler) → `saude_de(emb)` |
| `saude_de` devolve `atual.retrato` = **o JSON exato que o bordo mandou** | `ground/api.py:2465-2500` |
| Hoje só a tela "Saúde do bordo" (`telaSaudeDoBordo`) lê essa rota, e mostra a **tabela de sinais** — não o JSON cru | `admin/admin.js:2852-2886` |

### 2.4 O que **não** é o defeito (para não consertar o que não está quebrado)

O dado **sobe** e a rota **responde** — provado no passo [4] da sonda (o clique manual mostra o CPU 90). Não é falha de coleta, de rota nem de banco: é **falta de refresco na tela**.

## 3. Objetivo

1. O painel **"Saúde e desempenho"** de cada embarcação volta a ler o último retrato **sozinho, a cada 60 s** — **sem** reconstruir a tela (para não apagar o que o admin estiver digitando).
2. Fica visível, na própria embarcação, o **JSON cru** que o bordo mandou (com o carimbo do recebimento), com botão de **copiar**.

## 4. Arquitetura da correção (em uma frase)

Um **timer dedicado** lê a saúde e troca **só o nó do painel** (`.saude-emb[data-emb=…]`) de cada cartão na tela; e um botão **"ver o JSON do bordo"** busca `GET /api/saude-do-bordo?embarcacao_id=<id>` e mostra `atual.retrato` num diálogo — nada disso toca nos campos de formulário do cartão.

## 5. Fases

### Fase 1 — P0: o painel se atualiza sozinho a cada 60 s
- **P0** `admin/admin.js`: o nó do painel ganha um marcador estável — `painelDeSaude` passa a devolver `cx.dataset.emb = emb.id` (o `data-emb` é o alvo do refresco cirúrgico; a classe `saude-emb` segue intocada, é contrato dos e2e).
- **P0** `admin/admin.js`: novo `atualizarPainelDeSaude()` — lê `/api/embarcacoes`, encontra cada cartão na tela e **substitui apenas** o `.saude-emb[data-emb]` pelo painel recém-montado (`painelDeSaude(embAtual, cfgAtual)`); se o cartão não estiver na tela (outra tela aberta), **não faz nada**.
- **P0** `admin/admin.js`: o timer — `setInterval(atualizarPainelDeSaude, 60000)` **com a guarda** `if (A.tela !== 'empresas') return;` e a guarda de "não mexer enquanto o admin digita" reutilizada (`digitandoNaTela()`), para nunca roubar o foco nem apagar campo.
- **P1** O cabeçalho do painel mostra a idade do retrato de forma honesta ("há X min", ao lado do `último retrato`), para o dono ver que o número é velho **quando o bordo é que está mudo** — não a tela.

### Fase 2 — P0: o JSON do bordo na mão
- **P0** `admin/admin.js`: botão **"ver o JSON do bordo"** no painel de cada embarcação (só admin/operação — a rota já é 401/403 para cliente) que chama `GET /api/saude-do-bordo?embarcacao_id=<id>` e mostra `atual.retrato` (JSON **cru**, `JSON.stringify(…, 2)`) num diálogo `<pre>`, com **"copiar"**.
- **P0** Se a rota falhar ou o bordo nunca ter reportado, o diálogo **diz o motivo** (nunca abre vazio) — é a regra "sem medida, `NÃO MEDIDO`".
- **P1** O diálogo traz também o `recebido_em` e o `estado` classificados (o contexto do retrato), mas o **JSON cru é o corpo** — é o que o dono pediu.

### Fase 3 — P0: prova vermelho→verde + regressão + entrega
- **P0** Prova nova versionada `tests/e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo.py` (Playwright + API de verdade): (a) o painel **muda sozinho** quando chega retrato novo (o inverso exato da sonda, §2.1); (b) **não** apaga o que está sendo digitado num campo do cartão enquanto o painel se atualiza; (c) o botão do JSON abre com o `retrato` **idêntico** ao que o bordo mandou; (d) sem erro de JS. **Vermelho** antes do conserto (o passo (a) falha no HEAD, como a sonda já mediu).
- **P0** Regressão: `e2e-admin-unificado` (o cartão e o botão de ativar/desativar moram aqui), `test-teto-por-camera-e-sem-limite` (042), `test-o-botao-ligar-todas-a-carteira` (043), `e2e-grade-no-icone-e-cabecalho-limpo` (044), `e2e-o-seletor-de-embarcacoes-do-cliente` (045), `test-a-camera-que-o-admin-desativou-nao-volta` (046).
- **P0** Deploy terra na VPS (`187.127.60.250:8085`, backups `*.antes-047`, `/api/saude` 200, conferido de fora) + Reversa `sync` (`_reversa_forward/047-…/`) + nota no vault.

## 6. Critério de aceite (verificável por comando)

| # | critério | como se verifica |
|---|---|---|
| A | O painel muda **sozinho** ao chegar retrato novo | a prova nova (a) — e a sonda `scratch/sonda-047-painel.py` passa a imprimir `mudou sozinho = SIM` |
| B | O refresco **não** apaga campo em edição | a prova nova (b): digitar no `input.nome-camera`, esperar um ciclo, o texto continua |
| C | O JSON mostrado é o **cru** do bordo | a prova nova (c): compara com a linha `retrato` da tabela `saude_bordo` |
| D | Nada quebra | `e2e-admin-unificado` e a regressão da §5-F3 verdes |
| E | No ar | `/api/saude` 200 na VPS e o `admin.js` servido com o timer de 60 s |

## 7. Arquivos que mudam

- **`admin/admin.js`** — `painelDeSaude` (`:3091`, ganha `data-emb` + a idade do retrato), `cartaoDaEmbarcacao` (`:3162`, o botão do JSON), o **novo** `atualizarPainelDeSaude` + `abrirJsonDoBordo` + o timer de 60 s (junto do timer do `:103`), e a constante `TELAS_DE_FORMULARIO` (`:113`) fica **como está** (não é ela que muda).
- **`fronts/admin.css`** — o estilo do diálogo do JSON e do botão (`.saude-emb`, `.json-bordo`).
- **`tests/e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo.py`** — nova.
- **`_reversa_forward/047-…/{requirements,roadmap,actions,audit}.md`** — Reversa.
- **Sem** mudança em `ground/api.py` (a rota `GET /api/saude-do-bordo` já entrega `atual.retrato` — §2.3), **sem** mudança no bordo e **sem** bump/release.

## 8. Riscos e limites (declarados)

- **O intervalo é do bordo (60 s).** O painel atualiza a cada 60 s, mas se o bordo estiver mudo o número continua o mesmo — o que muda é a **idade** dele (Fase 1/P1). "Atualizar a tela" nunca vai valer mais que "o bordo falou": sem medida, a tela diz que não mediu.
- **Tela Empresas é formulário.** O refresco é cirúrgico (só `.saude-emb`); se um dia o painel passar a ter campo de formulário dentro, ele terá de sair do alvo do refresco.
- **Não medido:** o ganho em tela cheia (muitas embarcações na empresa, N cartões) — a prova cobre 1 embarcação; com N, o custo de redesenhar só os painéis é o mesmo, mas não será medido nesta rodada.

## 9. Decisões (com a recomendação marcada)

1. **Cadência do refresco:** *(recomendo)* **60 s**, casado com o envio do bordo — ou 30 s se quiser parecer "ao vivo". *(Recomendo 60 s: é o que o dono pediu e o ritmo do dado.)*
2. **O que o refresco troca:** *(recomendo)* **só o painel** (`.saude-emb`) — nunca o cartão inteiro (os campos de nome/qualidade estão ali). *(Alternativa: o cartão todo, que arrisca o formulário.)*
3. **Onde fica o botão do JSON:** *(recomendo)* **no painel de cada embarcação** (uma vez por embarcação). *(Alternativa: também na tela "Saúde do bordo".)*
4. **O que o JSON mostra:** *(recomendo)* **o último retrato** (o mesmo que o painel mostra). *(Alternativa: os últimos 5, que é histórico — pode ser rodada seguinte.)*
5. **Reserva de 60 s no relógio da tela:** *(recomendo)* manter o auto-refresh de 15 s como está para as outras telas e somar o de 60 s só para o painel — mexer no de 15 s é risco sem pedido.
