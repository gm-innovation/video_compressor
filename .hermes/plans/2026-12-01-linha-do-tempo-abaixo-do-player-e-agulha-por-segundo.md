# Plano — linha do tempo ABAIXO do player e a agulha por SEGUNDO (feature 008, versão 0.41.0)

Status: **aguardando aprovação** · autor: Hermes · data: 01/12/2026

## 1. O que o dono pediu (01/12/2026, com o print da 0.40.0 rodando)

> *"a linha do tempo deve ficar abaixo do player, o player deve ter um pouco mais de zoom para que a agulha
> se mova por segundos, não por minutos"*

## 2. Causa-raiz da agulha "minuto a minuto" (medida na PRODUÇÃO, não deduzida)

Sonda `probe0192-agulha.py` (Chrome real, sessão de cliente, VPS `187.127.60.250:8085`), tela Gravações:

| medido | valor |
|---|---|
| `#ldd-fita` (a fita) | **1316 px** para a janela de **1440 min** (o "24h") |
| logo | **1 px = 65,7 s** de vídeo |
| 1 segundo de vídeo | **0,0152 px** na fita |
| `S.janela` / `S.fitaIni` | 1440 / 0 (o dia inteiro) |
| `#ldd-cursor` (`left`) | 37,4306 % (= `S.cursor` 539 → 08:59, o "agora") |
| dia | 540 blocos de 1 min (523 min gravados) |

O navegador pinta o `#ldd-cursor` **em pixels inteiros**: como 1 px vale 65,7 s, a agulha **só anda de
minuto em minuto** — exatamente o que o dono viu. Não é o `timeupdate` nem o `currentTime` (a posição é
calculada contínua); é a **escala da fita** que não tem resolução para o segundo.
Para **1 px = 1 s** a janela tem de ser ≈ 1316 s ≈ **22 min**. Nos botões de hoje (24h/2h/1h/30m), o mais
fino (30m) dá 1 px ≈ 1,4 s — quase, mas ainda não é o segundo.

## 3. As duas mudanças pedidas

### Fase 1 — a linha do tempo ABAIXO do player (P0)
- Hoje o DOM é `#hd-filtro` (`index.html:79`) → `#hd-linha-do-dia` (`:94`) → `#hd-trecho` (`:123`) → `#palco`
  (`:125`): a fita nasce **acima** do player.
- Mover a `#hd-linha-do-dia` para **depois** do `#hd-trecho` (o player continua **fora** dos contêineres de
  tela — regra da 006) e acertar o CSS/`order` para o empilhamento.
- A fita ganha a largura inteira embaixo do player (hoje ela divide a coluna com o resto).

### Fase 2 — a fita com zoom de SEGUNDO (P0)
- **Grade nova**: 24h · 2h · 1h · 30m · **5m** (1 px ≈ 0,23 s) ou **20m** (1 px ≈ 0,9 s) — o degrau que
  entrega o "por segundo" pedido.
- **Padrão ao abrir Gravações**: a janela mais fina que ainda cobre os últimos trechos (o dono vê a agulha
  andando de segundo em segundo assim que abre a tela); o resto dos degraus continua disponível.
- `janelaDaFita()` já sabe centrar no cursor — a fita passa a seguir a agulha enquanto ela anda.

### Fase 3 — a agulha por segundo, de verdade (P1)
- O rótulo do cursor passa de `hh:mm` para **`hh:mm:ss`** (hoje ele arredonda o minuto e "trava" a leitura).
- Enquanto o `<video>` toca, mover a agulha num passo próprio (rAF/250 ms) lido do `currentTime` — não
  depender só do `timeupdate` — e posicioná-la por `transform` (sub-pixel) para o movimento ficar contínuo.

### Fase 4 — a prova (P1)
- Teste novo: com o trecho tocando, amostrar o `left`/o rótulo do `#ldd-cursor` a cada segundo e **exigir
  mudança a cada segundo** (o código de hoje REPROVA na janela de 24h).
- Teste de layout: `#hd-linha-do-dia` **depois** do `#hd-trecho` na ordem de leitura/renderização, e a fita
  em largura cheia abaixo do player.

### Fase 5 — fechamento (P2)
- Regressão completa (as provas da 004/005/006/007 têm de continuar verdes); Reversa 008 (audit + sync);
  bump 0.41.0; deploy VPS; release + instalador; vault.

## 4. Decisão aberta para o dono (D1)

Qual o **degrau padrão** ao abrir Gravações: **20 m** (1 px ≈ 0,9 s, quase o dia de ontem à vista) ou
**5 m** (1 px ≈ 0,23 s, o segundo bem visível, mas cobre só 5 min)? Se não houver resposta, sigo com **20 m**
como padrão e os demais nos botões.

## 5. Fora de escopo

- Miniaturas na fita (filmstrip) e o arquivo único no bordo (lacuna L-03). Nada muda no bordo nem no terra
  (`ground/`): é tela.

## 6. Riscos

- A Fase 1 mexe no empilhamento de uma tela que já deu defeito de "vazar" (006): a rede de caracterização
  (`e2e-o-player-nao-vaza-de-tela.py`) protege, e a `desenharTela()` continua sendo a dona de esconder.
- Mudar o degrau padrão altera o que o cliente vê ao abrir a tela; por isso é o D1.
