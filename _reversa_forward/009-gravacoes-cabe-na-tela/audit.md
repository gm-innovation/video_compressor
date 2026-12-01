# Auditoria — 009: a tela de Gravações cabe na janela

**Rodada:** 0.42.0 · **Data:** 01/12/2026 · **Método:** Reversa (forward)
**Veredito:** 🟢 **CONFIRMED** — a tela de Gravações cabe na janela com o player tocando, medido em
produção (a sonda) e em bancada (a prova), nas duas janelas.

## 1. O defeito (vermelho, medido ANTES da correção)

`probe0195-layout.py` — Chrome real, sessão de cliente na VPS `187.127.60.250:8085`, na tela Gravações
**com o player aberto e o trecho tocando**:

| janela | documento | transbordo | `#hd-trecho` | vídeo | topo da fita | a fita aparece? |
|---|---|---|---|---|---|---|
| 1600×950 | 1110 px | +160 px | 801 px | 665 px (70vh) | 938 px | 12 px |
| 1366×768 | 1011 px | +243 px | 674 px | 538 px | **811 px** | **não** (janela acaba em 768) |

🟢 **CONFIRMED** — o defeito do dono ("nem consigo ver a linha do tempo, o scroll não funciona") é este:
a fita cai **43 px abaixo** da janela do notebook. A causa é **altura não cedida** (teto fixo de `70vh`),
não a ordem dos blocos.

## 2. A correção (o que foi feito)

| # | Mudança | Onde |
|---|---|---|
| 1 | O `<body>` ganha `data-tela` (espelho de `S.tela`) | `app/app.js:1717` (`desenharTela`) |
| 2 | A coluna da tela não rola; cabeçalho, filtro e rodapé fixos | `fronts/vms.css` — bloco "A TELA DE GRAVAÇÕES CABE NA JANELA" |
| 3 | O player **cede** a altura (`flex:1 1 auto;min-height:150px`) — sai o `70vh` | idem |
| 4 | O `<video>` é esticado na **caixa** (linha do grid `minmax(0,1fr)` + `object-fit:contain`) | `fronts/vms.css:292-302` |
| 5 | A fita sempre inteira (`flex:0 0 auto`) + a tabela com rolagem própria (`max-height:30vh`) | idem |

🟢 A **causa-raiz** (o teto em `vh` e a linha do grid em `auto`) foi corrigida — **não** contornada: o
`max-height:70vh` **não existe mais** como regra (só aparece em 2 comentários que documentam a remoção,
verificado por `grep` no arquivo que a VPS serve).

## 3. A prova (verde, MEDIDA)

`tests/e2e-gravacoes-cabe-na-tela.py` — bancada, com o vídeo **tocando**, nas janelas **1366×768** e
**1600×950**:

| medida | 1366×768 | 1600×950 |
|---|---|---|
| documento × janela | **768 × 768** (sem transbordo) | **950 × 950** (sem transbordo) |
| rolagem de fato (`scrollY` após tentar rolar) | **0 px** | **0 px** |
| caixa da fita | 552..666 (dentro) | 722..836 (dentro) |
| vídeo dentro da caixa | 281 ≤ 281 | 451 ≤ 451 |
| o vídeo encolhe com a janela | 281 < 451 🟢 | — |

🟢 **CONFIRMED** — todas as verificações da prova passam (e a jornada não deixa erro de JS).

## 4. Rede de caracterização (o que estava funcionando e continua)

- `tests/e2e-agulha-de-segundo-e-fita-abaixo-do-player.py` (a 008) — ajustada: deixa de cobrar o teto
  fixo de `70vh` (que não existe mais) e passa a cobrar o **vídeo enchendo a caixa** com altura útil, a
  **fita inteira** e a **página sem rolagem**. Os 3 primeiros blocos (a ordem, o zoom de 20 m, a agulha de
  segundo a segundo) seguem **intactos** e verdes.
- A suíte inteira (`tools/regressao-0130.py`, agora com **77 provas**) — **TUDO VERDE (77 provas)**,
  `EXIT=0` (medido em 01/12/2026, com a prova nova já dentro da lista).
- Nenhuma prova da 005/006/007 (emenda contínua, o player que não vaza de tela, o trecho sem bytes)
  regrediu.

## 5. Fechamento

- **Commit:** `d234577` (o código + as provas + o Reversa 009 + o plano aprovado).
- **Deploy terra:** VPS `187.127.60.250:8085` em **0.42.0** — endpoints 200, `VERSION` 0.42.0, e o que a
  VPS **serve** conferido (`document.body.dataset.tela` no `app.js`, o bloco novo e o
  `grid-template-rows:minmax(0,1fr)` no CSS).
- **Release:** `v0.42.0` id **464912997** (*latest*) — `LECSOR-0.42.0-x64.exe` **171 927 438 B**,
  sha256 `956b92d5fa93cdd7a730b3c6292f98f8151a23c1c1d0c3ab69ee30622ed0d409` (tamanho e digest conferidos
  contra o arquivo local).
- **Instalador:** build `desktop/dist/unico/LECSOR-0.42.0-x64.exe`, `EXIT=0`, com o Python do pacote
  importando `psutil` 7.2.2.
- **Vault:** runbook + bullet no `origin/master` — commit **`a810da8`**.
- **Repo:** `main` empurrado — `e06a141..d234577`.

## 6. Escala (o que é 🟢, o que é 🟡 e o que é 🔴)

| Item | Escala |
|---|---|
| A fita fora da janela (o defeito reclamado) | 🟢 medido em produção e fechado |
| A página que rolava | 🟢 medido (160/243 px antes; 0 depois) |
| O vídeo dentro da caixa em janela pequena | 🟢 medido na prova |
| O "às vezes funciona, às vezes não" | 🟡 **duas** explicações medidas (o tamanho da janela e o bloco sem bytes em terra); **falta o exemplo do dono** (D-01) para afirmar qual |
| A tabela sumir com o player aberto | 🔴 **GAP conhecido** — decisão de produto (D-02): ficou visível como faixa com rolagem (é o que a imagem aprovada mostra) |
| Tela cheia no player | 🔴 **GAP conhecido** — fora desta rodada (D-03) |

## 7. Limites honestos

- A prova mede **bancada** (API local + Chrome real) em duas janelas; a verificação em **produção** foi a
  sonda de layout (`probe0195`), que lê a tela real servida pela VPS — as duas concordam no essencial
  (a página não rola e a fita fica inteira na janela).
- `object-fit:contain` deixa tarja preta quando a proporção do vídeo não bate com a da caixa — é
  esperado (a alternativa seria cortar a imagem, o que o dono já recusou em 24/11/2026).
