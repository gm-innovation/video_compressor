# 066 — A revisão da tela de Gravações (app do cliente)

**Feature:** `066-a-revisao-da-tela-de-gravacoes`
**Origem:** pedido do dono (15/12/2026), depois da release **v0.71.0** publicada.
**Dono (verbatim):** *"preciso que você chame o reversa para revisar a tela de 'Gravações' do app do cliente,
preciso de testes completos e relatório, com correções de bugs"*.
**Estado:** requirements (antes da primeira linha de código — regra do Reversa).
**Antecessor:** 065 (pausada nesta rodada) · **próximo:** clarify → plan → to-do → coding → audit.

## O que o dono pediu, decomposto

1. **Revisar** a tela de Gravacões **do app do cliente** (a web `/app`, VPS `:8085` — o escopo de apps de
   15/12/2026 põe `desktop/`, `entrada/` e `portal/` fora: legado descontinuado).
2. **Testes completos** — a suíte da tela rodada inteira, e o mapa verde/vermelho de cada prova.
3. **Relatório** — os achados com `arquivo:linha` e a medição de cada um (o `audit/cross-check.md` da rodada).
4. **Correções de bugs** — os defeitos achados entram corrigidos na mesma rodada, com a prova vermelha antes do fix.

## Escopo AMPLIADO pelo dono (15/12/2026) — emenda, vira requisito

**Dono (verbatim):** *"precisa entrar também a seleção de trecho para download, o próprio download, posição da
agulha e início da reprodução, etc... preciso de testes completos, não é só abrir a tela e ver se está rodando"*.

Ou seja: a revisão **não é um smoke** ("a tela abre e roda") — é FUNCIONAL, por caminho de uso. Cada bloco
abaixo entra no escopo com teste completo.

| Bloco | O que a revisão tem de medir | Prova de código (`arquivo:linha`) |
|---|---|---|
| **Seleção de trecho p/ download** | o clique e o arraste na fita marcam o trecho no **SEGUNDO** (não arredondam ao minuto) e o recorte cobre o bloco marcado | `app/app.js:1201` (`minutosDaSelecao`), `:1458` (o `minutos` do trecho), `:1535` (`minutoDoEvento`), `:894` (`S.cursor`/`S.selecao`) |
| **O próprio download** | o link só aparece com o arquivo **em terra** (404 "trecho não está pronto em terra" senão); o `href` do trecho é `/api/hd/baixar?id=` e o baixar do HD é `/api/hd/intervalo` | `app/app.js:637` (`baixarTrecho`), `:2295` (`btnBaixar.href`), `:2496` (link do HD), `:1753` (`/api/hd/tocar`); servidor `ground/api.py:5356` (`/api/hd/baixar`), `:5371`/`:7641` (`/api/hd/intervalo`), `:5263`/`:7537` (`/api/hd/catalogo`), `:7588` (`/api/hd/pedir`), `:5393` (`/api/hd/tocar`) |
| **Posição da agulha** | a agulha cai **ONDE o cliente clica**, no segundo; o desenho do vídeo (`agulhaDoVideo`) **não** sobrescreve `S.cursor` | `app/app.js:1413` (`cur.style.left = pos(S.cursor)`), `:1310-1319` (o estado da agulha), `:1545-1562` (o conserto do clique sobre a fita) |
| **Início da reprodução** | o play do trecho puxa do bordo (`/api/hd/tocar`, bloco mp4 fragmentado que CRESCE) e o player **se recupera** do erro | `app/app.js:1753` (`/api/hd/tocar?id=&q=`), `:1659`/`:1669` (`/api/hd/intervalo`), `:902` (o comentário do bloco que cresce) |
| **O fim do trecho (o `até`)** | o trecho fecha no `até` certo e o marcador do "agora" não invade o trecho | `app/app.js:1444-1483` (o bloco da seleção), `:1462` (o trecho sai no segundo) |

Provas JÁ existentes que tocam esses blocos — entram na rodada, cada uma classificada (verde / da rodada /
pré-existente): `tests/e2e-a-agulha-e-a-selecao-da-fita.py`, `e2e-a-agulha-no-inicio-do-trecho-ao-ciclar.py`,
`e2e-a-agulha-no-trecho-e-o-marcador-do-agora.py`, `e2e-a-agulha-onde-eu-clico.py`,
`e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py`, `e2e-o-baixar-do-trecho-e-o-hd-que-nao-para.py`,
`e2e-play-do-trecho-e-seletor-sem-digitar.py`, `e2e-o-fim-do-trecho-no-ate.py`, `e2e-hd-do-radar-cliente-pede-trecho.py`,
`e2e-trecho-que-chega-depois.py`, `e2e-player-se-recupera-do-erro.py`, `e2e-reproducao-continua-sem-travar.py`,
`test-o-nome-da-camera-e-a-agulha.py`, `test-trecho-1-minuto.py`, `test-o-trecho-vem-da-camera-certa.py`,
`test-o-trecho-do-dia-escolhido-nao-abre.py`, `test-trecho-cortado-nao-vira-historico.py`, `test-camera-na-fita.py`,
`test-fita-continua.py`, `test-qualidade-na-fita.py`, `test-intervalo-continuo.py`,
`test-o-dez-segundos-atravessa-o-bloco.py`, `test-o-fuso-do-bloco-e-do-dono.py`.

## O que foi MEDIDO (a prova de cada item — nada estimado)

| # | Item | Prova (`arquivo:linha` / medição de 15/12/2026) |
|---|---|---|
| 1 | A tela de Gravacões do cliente é a rota `/app` (web, VPS `:8085`), desenhada por `app/app.js` (3.771 linhas) sobre `app/index.html` (197 linhas) | `app/app.js:1`, `app/index.html:1`; `wc -l` = 3771 / 197 |
| 2 | A aba inicial da tela é **"Linha do tempo"** | `app/index.html:131` — `<button class="aba on" data-aba="linha">Linha do tempo</button>` |
| 3 | O player vive em `.janela-do-player` (`oculto` quando não há trecho) e a fita fica **abaixo** dele | `app/index.html:139` (`hd-janela-player`), `:163` (`ldd-fita`) |
| 4 | A tela consome **22 rotas** `/api/*` — `transmissao`, `hd` (catalogo/intervalo/baixar/tocar/cancelar/pedir), `gravacoes`, `embarcacoes`, `cameras`, `trechos/<id>/atestado`, `eventos`, `eu`, `analises`, `resumo` | `app/app.js` — `grep -oE "/api/..."` (contagem por rota) |
| 5 | O servidor tem as rotas correspondentes, e o módulo de gravacões também serve o **HD** | `ground/api.py` — `/api/gravacoes/` (4), `/api/hd/intervalo` (4), `/api/hd/catalogo` (3), `/api/hd/pedido/` (2) |
| 6 | A tela já tem **22 e2e** + **8 unit** dedicados | `tests/e2e-*gravaco*`, `e2e-*fita*`, `e2e-*agulha*`, `e2e-o-player-*`; `tests/test-camera-na-fita.py`, `test-fita-continua.py`, `test-o-nome-da-camera-e-a-agulha.py`, `test-qualidade-na-fita.py`, `test-trecho-1-minuto.py`, `test-o-trecho-vem-da-camera-certa.py`, `test-o-trecho-do-dia-escolhido-nao-abre.py`, `test-trecho-cortado-nao-vira-historico.py` |
| 7 | A tela é a mais RETRABALHADA do sistema: **~20 rodadas** forward a tocaram | `_reversa_forward/` — 008, 009, 012, 013, 014, 015, 016, 017, 018, 019, 020, 021, 022, 023, 024, 025, 034, 037, 038, 039 |
| 8 | Blocos-chave da tela (medidos por nome de função) | `app/app.js` — `desenharArvoreDeGravacoes()`, `pintarEstados():696`, `desenharCaixas():726`, `linhaTrecho():630`, `trocar/desenhar a fita`, `JANELAS_DA_FITA` (`:1052`), `BLOCO_SEGUNDOS` (`:1050`), `FAIXA_TOLERANCIA_SEGUNDOS` (`:1051`) |
| 9 | A revisão é do **app do cliente** — o observador (tipo 4) tem árvore por embarcação; os outros papéis usam o seletor | `app/index.html:34-36` (comentário do próprio arquivo) |

## Critérios de aceite (NÚMEROS, não opinião)

1. **A revisão cobre a tela inteira**: cada bloco do item 8 acima e cada rota do item 4 tem ao menos uma
   medida nesta rodada (a entrega é o mapa bloco × rota × prova), e cada bloco FUNCIONAL da emenda acima (a seleção do trecho, o
   download, a agulha, o início da reprodução e o `até`) tem **teste completo** — a revisão **não é um smoke**.
2. **Testes completos**: a suíte da tela roda **INTEIRA** (os 22 e2e + os 8 unit + os demais) e sai o mapa
   verde/vermelho — cada vermelho classificado como **da rodada** ou **pré-existente** (comparado no `HEAD`,
   linha a linha, não só por contagem).
3. **Relatório** em `_reversa_forward/066-*/audit/cross-check.md`: cada achado com ID, severidade e a
   evidência (`arquivo:linha` ou medição de runtime) — achado que afirma causa de runtime **sem medição de
   runtime** entra marcado como INFERÊNCIA.
4. **Correções**: todo defeito achado DENTRO do escopo entra corrigido na mesma rodada, com a prova
   **vermelha antes** do fix (o código antigo rodando a prova) e a suíte completa comparada contra o `HEAD`.
5. **Execução no navegador real**: as provas de tela rodam contra a instalação que o cliente usa
   (VPS `:8085`, rota `/app`), não contra um dublê.
6. **Sem regressão**: nenhuma prova que passa hoje no `main` pode falhar depois do fix.

## Fora de escopo

- As telas do **admin** (`/admin`) e do **bordo** (app de captura) — o pedido é a tela do **cliente**.
- `desktop/`, `entrada/`, `portal/` (legado descontinuado — não abrir, não testar, não corrigir).
- `bump`/release: a rodada fecha com o **teste do dono** (regra de versão do Reversa).

## Dúvidas

- [DÚVIDA] **Escopo da revisão**: é a tela de Gravacões do cliente **no papel cliente** (radares de óleo das
  embarcações dele) ou também no papel **observador** (a árvore por embarcação)? Os dois papéis desenham a
  mesma tela por caminhos diferentes (`app/index.html:34-36`), e uma revisão de um só pode deixar o outro de fora.
- [DÚVIDA] **Ambiente da prova**: as provas de tela rodam contra a **VPS de produção** (`:8085`, os dados
  reais dos clientes) ou contra uma instância local com dados de bancada? A primeira mede o que o cliente vê,
  mas mexe no ambiente que ele usa.
