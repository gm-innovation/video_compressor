# Plano — a tela de Gravações igual ao mockup aprovado ("tem que ser esse front!")

> Status: **aguardando o "aprovado" do dono** (02/12/2026). Nada é codado antes do "aprovado".
> Front alvo **congelado** em `_reversa_forward/013-a-aba-linha-do-tempo-e-as-duas-listas/` (o mockup da 012,
> byte a byte: `mockup-hd-player-1366x768.png` = `sha256:640461c5…`, mais as visões 1 e 3 e o `mockup.html`).
> Feature Reversa: `_reversa_forward/013-a-aba-linha-do-tempo-e-as-duas-listas/` — `requirements` ✅ ·
> `clarify` ✅ · `plan` (este arquivo) → falta `to-do` → `coding` → `audit` → `sync`.
> Rodada alvo: 0.46.0.

## 1. O pedido (verbatim)

> 02/12/2026, com a imagem `mockup-hd-player-1366x768.png`: **"tem que ser esse front!"**
>
> Antes, sobre a tela entregue na 0.45.0: *"a tela de gravação segue no padrão antigo, só tem as duas abas de
> gravado do hd e gravado ao vivo, mas não tem nada dentro delas e falta a aba de linha do tempo que é a inicial
> da tela de gravações"*. E, nas decisões: *"é lógico! nas outras abas são as listas"* · *"a" só o que foi gravado
> do hd* · *"lista de gravações também, da mesma forma que a aba 'Gravado do HD', os nomes das abas são auto
> explicativos"*.

## 2. O que o mockup pede (as três visões)

- **Cartão da lista**: cabeçalho ("Gravado do HD · os trechos que você tirou do HD do barco"), botão **"escolher
  outro trecho no HD"** e a tabela `EMBARCAÇÃO / CÂMERA / TRECHO (início → fim) / DURAÇÃO / TAMANHO / GUARDA ATÉ`
  com `assistir` e `baixar` em cada linha.
- **Barra de abas** com a nota à direita: *"os trechos ficam no terra 7 dias ou até o download"*.
- **Player** (visão 2): cabeçalho `Reprodução do trecho · 02/12/2026 07:49:08` + `⏸` + `⤓ baixar o trecho (11 min)`
  + `⛶ tela cheia` + `← voltar para a lista`; área de vídeo; **barra de reprodução própria** (`⏸`, `−10 s`, fita
  de progresso, `+10 s`, `07:49:08 / 07:52:40`, volume); **uma linha**: *"trecho marcado na fita 07:41:10 →
  07:52:40 · 11 min"* · *"10,7 MB — guardado no lado terra"* · *"o streaming só se mantém enquanto você está
  acompanhando"*; e a **linha do tempo abaixo do player**.
- **Observador**: sem a aba "Gravado ao Vivo" (regra vigente).

## 3. Divergências medidas hoje (sonda `scratch/sonda-013-tela-de-gravacoes.py`, API local + Chromium)

| # | O mockup pede | O app entrega hoje |
|---|---------------|--------------------|
| 1 | aba **"Linha do tempo"** primeira e inicial (a fita é o conteúdo dela) | 2 abas; a fita vive dentro da janela do player e aparece nas duas |
| 2 | a nota do prazo à direita das abas | ausente |
| 3 | cabeçalho do player com pausa, "baixar o trecho (N min)", "tela cheia", "← voltar para a lista" | `Reprodução do trecho · 02/12/2026 10:48:38-radar-01` + `▶` + `⛶` + `voltar` |
| 4 | barra de reprodução própria (`−10 s` / fita / `+10 s` / tempos / volume) | não existe |
| 5 | uma linha com o trecho marcado + o MB + a nota do streaming | "trecho completo em terra · 0,3 MB — guardado no lado terra" + botão "baixar" solto |
| 6 | lista do HD no cartão com as 6 colunas e o botão "escolher outro trecho no HD" | lista simples (quando / tamanho / guarda até / assistir / baixar) |
| 7 | lista do ao vivo no cartão com a nota da regra e 5 colunas | "Suas gravações · o que você gravou no ao vivo" + tabela de 7 colunas |
| 8 | `GUARDA ATÉ` com data (`09/12 07:52`) | `guarda até Invalid Date` |
| 9 | título do player só com a data/hora | título com o sufixo do arquivo (`-radar-01`) |
| — | nenhum erro de página | sonda: `ERROS DE PAGINA: nenhum` |

## 4. Fases

### Fase 1 — a aba "Linha do tempo" e a barra de abas do mockup (P0)
- Abas: **Linha do tempo** (1ª e inicial) · Gravado do HD · Gravado ao Vivo; a fita (`#hd-linha-do-dia`) é o
  conteúdo da aba "Linha do tempo" e **some** nas outras duas (D-01).
- A nota "os trechos ficam no terra 7 dias ou até o download" à direita da barra.

### Fase 2 — as duas listas como os cartões do mockup (P0)
- Cartão com cabeçalho e tabela: HD = `EMBARCAÇÃO / CÂMERA / TRECHO / DURAÇÃO / TAMANHO / GUARDA ATÉ` +
  `assistir`/`baixar` + o botão **"escolher outro trecho no HD"** (leva à aba "Linha do tempo").
- Ao Vivo = cartão com a nota da regra J5 e as colunas `EMBARCAÇÃO / CÂMERA / QUANDO / DURAÇÃO / TAMANHO` +
  `assistir`/`baixar`.
- Sem trecho: o cartão diz o motivo e onde se pede (nunca tela vazia e muda).

### Fase 3 — a janela do player igual ao mockup (P0)
- Cabeçalho: título `Reprodução do trecho · dd/mm/aaaa hh:mm:ss` (sem o sufixo do arquivo), `⏸` (pausa NO$SA),
  `⤓ baixar o trecho (N min)`, `⛶ tela cheia` (a janela inteira, como hoje), `← voltar para a lista`.
- Barra de reprodução própria: `⏸`, `−10 s`, fita de progresso, `+10 s`, `atual / total`, volume.
- A linha única do trecho marcado + `X MB — guardado no lado terra` + a nota do streaming.
- A fita continua **abaixo** do player (decisão do dono, 01/12/2026).

### Fase 4 — o prazo de guarda válido (P0)
- `new Date(String(p.criado_em).replace(" ", "T"))` (o valor já vem com offset) → "guarda até 09/12 07:52".

## 5. Provas
- **Prova vermelha nova** (antes de codar): `tests/e2e-a-tela-de-gravacoes-igual-ao-mockup.py` — compara a tela
  com o mockup congelado pelos **textos e pela geometria**: as 3 abas na ordem, a inicial, a fita só na aba dela,
  a nota do prazo, o cabeçalho do player com os 4 controles, a barra de reprodução, a linha única, as colunas das
  duas listas e o "guarda até" em data válida. Ela **falha** contra o código de hoje.
- A prova entra na lista do `tools/regressao-0130.py`; a rodada fecha com a **regressão inteira verde**.
- A prova da 012 continua verde (fita, player, tela cheia, pedido do trecho).

## 6. Arquivos que devem mudar
- `app/index.html` — `#grav-abas` (3 abas + a nota), a fita saindo de `#hd-janela-player`, o cabeçalho e a barra
  do player, os cartões das listas.
- `app/app.js` — `desenharAbas` (3 abas, padrão `linha`), `desenharLinhaDoDia`, `desenharListaDoHd` (cartão +
  tabela + prazo válido), `desenharListaDoVivo` (cartão + nota), `desenharTrecho` (cabeçalho/barra/linha única).
- `fronts/vms.css` — a barra de abas com a nota, o cartão e a tabela, a barra de reprodução, a fita abaixo.
- `tests/` — a prova nova + `tools/regressao-0130.py`.

## 7. Riscos
- **R1** — a 012 tem 17 checagens em cima da fita/player/tela cheia; mexer no lugar da fita e no cabeçalho mexe
  nelas (a regressão inteira é a rede).
- **R2** — a barra de reprodução própria tem de funcionar com o arquivo que **cresce** (o trecho chega em blocos):
  o `−10 s`/`+10 s` e a barra usam o vídeo em memória, não um arquivo completo.
- **R3** — nada muda no bordo nem no admin.

## 8. O que fica FORA (declarado)
- O acervo do HD do bordo dentro da aba "Gravado do HD" (D-02 = "a") — ele é o conteúdo da fita.
- Miniaturas na fita (B-03), re-encode de blocos 4:2:2 antigos, a regra J5, o cadastro de câmeras, o teto do admin.
- No app de captura: **nada** — ele segue congelado até nova ida presencial.

## 9. Ordem do Reversa (regra do dono, 02/12/2026)
`requirements` ✅ → `clarify` ✅ → `plan` (este arquivo, aguardando "aprovado") → `to-do` → **só então** `coding`
→ `audit` (depois de medir) → `sync`. Estado em `.reversa/active-requirements.json`.
