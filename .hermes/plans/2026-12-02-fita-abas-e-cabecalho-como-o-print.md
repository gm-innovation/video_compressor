# Defeito da fita, das abas e do cabeçalho do player (rodada 0.48.0)

> Plano do dono em 02/12/2026, sobre a **0.47.0 no ar** (VPS `187.127.60.250:8085`, `VERSION` = 0.47.0).
> Repo `gm-innovation/video_compressor` · feature Reversa **015-fita-abas-e-cabecalho-como-o-print**.
> **Nada é codado antes deste plano ficar 100% e o dono dizer "aprovado".**

## 1. O que o dono reportou (verbatim)

> *"não consigo selecionar o trecho que quero gravar/baixar, as abas 'Gravado do HD' e 'Gravado ao Vivo'
> não funcionam, o player está ainda bem diferente da imagem do print"*

O print anexado é o **mockup congelado da 013** (`mockup-hd-player-1366x768.png`, o mesmo "tem que ser esse
front!"), com os badges 2, 3 e 4 visíveis no recorte que ele mandou. Ele passou a régua: **o alvo é aquele
print** e a tela viva ainda não é igual.

## 2. O que foi MEDIDO na VPS (sondas 020 e 021, como o cliente `cliente@lecsor.test`)

Nada aqui é inferência: tudo saiu de browser de verdade contra a 0.47.0 publicada.

### 2.1 A seleção na fita (o defeito nº 1) — CONFIRMADO

- Em **24h** e em **20m**, arrastar sobre `#ldd-trilha` (30% → 60%) cria a marcação no modelo
  (`S.selecao = {de: 776, ate: 782}`) **mas ela não aparece em lugar nenhum**: o rótulo
  "trecho marcado na fita …" fica `null`, **zero** faixas marcadas são desenhadas (`faixas_marcadas: []`)
  e o `baixar o trecho` continua `não existe` (só nasce com o player aberto).
- A marcação nascida (`776 → 782` min ≈ 12:56) **não tem relação com o arrasto** (o zoom era de 20 m e o
  arrasto foi de 30% a 60% da trilha).
- **A causa geométrica está medida:** a faixa "gravado" (`div.ldd-faixa`) tem
  **42631 px de largura, começando em x = −41407** no zoom de 20 m (`largura_css: 42630.8px`), quando a
  trilha visível (`#ldd-trilha`) tem 1084 px. No zoom de 24h ela tem 592 px ✔. Ou seja: a faixa é
  dimensionada pela **escala do dia** em vez da **janela**, então o clique/arrasto cai num minuto que não
  é o que o dono aponta na tela.
- Em todos os pontos medidos (20%, 50% e 80% da trilha) quem recebe o ponteiro é `div.ldd-faixa`
  (o handler existe) — o problema é a **geometria** e a **falta de desenho/rótulo**, não o listener.

### 2.2 As abas com o player aberto (o defeito nº 2) — CONFIRMADO

- Com a tela limpa, as 3 abas **trocam** (HD: 51 linhas; Vivo: 1 linha de aviso) ✔.
- **Com o player aberto, clicar em qualquer aba NÃO muda a tela:** `S.abaGravacoes` passa de `linha` para
  `hd` e para `vivo`, mas em todos os três estados ficam `player: visivel`, `trecho: visivel`,
  `lista_hd: oculto`, `lista_vivo: oculto`. É exatamente o estado do print do dono (player aberto) — por
  isso ele diz que "as abas não funcionam". **Zero erro de console.**

### 2.3 O player contra o print (o defeito nº 3) — as divergências medidas

| # | Print (alvo) | 0.47.0 viva |
|---|---|---|
| 1 | botão **"⏻ sair"** no canto superior direito | **ausente** |
| 2 | **"«"** (recolher) à direita do sair | "«" à **esquerda do título** |
| 3 | campo de data com o dia: **`02/12/2026`** | **`dd/mm/aaaa`** (vazio) |
| 4 | abas: **"Gravado do HD"** (ativa) + "Gravado ao Vivo" | **"Linha do tempo"** (ativa) + "Gravado do HD" + "Gravado ao Vivo" |
| 5 | nota da fita: `488 minuto(s) gravado(s) neste dia · o HD do barco tem 2591 bloco(s)` | `787 minuto(s) gravado(s) neste dia · gravando agora · o HD do barco tem 2891 bloco(s) em 3 dia(s), de 30/11 15:31 até agora` |
| 6 | fita **sem** linha de legenda | fita **com** a linha `■ gravado ■ sem gravação ⚠ agora` |
| 7 | título, `baixar o trecho (N min)`, `⛶ tela cheia`, `← voltar para a lista`, barra, linha do trecho marcado | **iguais** ✔ |

## 3. As perguntas que mudam o conserto (respostas do dono)

- **P-01.** As abas: o print mostra **duas** ("Gravado do HD" ativa) e a tela viva tem **três**
  ("Linha do tempo" inicial). Qual é o alvo agora?
- **P-02.** Selecionar o trecho: é **arrastar** na fita (segurar e puxar) ou **dois cliques** (início e fim)?
  E ao marcar, o rótulo "trecho marcado na fita …" + `baixar o trecho (N min)` têm de passar a valer o
  **trecho marcado** na mesma hora?
- **P-03.** O **"sair"** volta para o canto superior direito (como no print) ou fica onde está hoje?
- **P-04.** A nota da fita: volta a **curta do print** (`N minuto(s) gravado(s) neste dia · o HD do barco
  tem N bloco(s)`) e some a linha de legenda?
- **P-05.** A aba **"Gravado ao Vivo"** sem nenhuma gravação: o que ela deve mostrar?

## 4. As fases (prioridade dentro de cada fase)

**F1 — a fita: marcar, ver e baixar o trecho (P0).**
- P0: a faixa "gravado" passa a ser desenhada na **escala da janela** (no 20m, largura = trilha; nunca
  42631 px / −41407);
- P0: o arrasto (ou os dois cliques, conforme P-02) passa a **mapear** o minuto certo sob o ponteiro;
- P0: a **faixa marcada** aparece na fita (com início, fim e o trecho por cima das emendas);
- P0: o rótulo "trecho marcado na fita `hh:mm:ss → hh:mm:ss` · `N min`" e o
  `baixar o trecho (N min)` passam a refletir a **marcação viva** (hoje ficam nulos);
- P1: a agulha/`AGORA` não é mais confundida com a marcação.

**F2 — as abas com o player aberto (P0).**
- P0: clicar numa aba **fecha a janela do trecho** (ou a deixa de lado, como o print) e mostra o conteúdo
  da aba clicada; `S.abaGravacoes` e a tela nunca mais divergem;
- P0: o estado vazio de cada aba com o player aberto é medido.

**F3 — o cabeçalho do player como o print (P0).**
- P0: **"⏻ sair"** volta ao canto superior direito (componente 6 do print, hoje ausente);
- P0: o **campo de data** mostra o dia em foco (`02/12/2026`), nunca `dd/mm/aaaa`;
- P1: o "«" volta para o lado do sair.

**F4 — a fita como o print (P1).**
- P1: sai a linha de legenda (`■ gravado ■ sem gravação ⚠ agora`);
- P1: a nota volta à forma curta do print.

**F5 — prova e publicação (P0).**
- P0: **prova vermelha ANTES do conserto** (a prova da rodada mede cada item acima na VPS viva);
- P0: regressão inteira verde (hoje 90 provas) e a prova antiga do seletor mantida;
- P0: build, deploy na VPS, release `v0.48.0`, nota no vault e resposta ao dono.

## 5. Fora de escopo

- O **app de captura** continua **congelado** até a ida presencial (build novo + pendrive).
- Os blocos anteriores a 0.32.0 (sem SPS/PPS) continuam sem tocar — na fita eles **somem** (R-C02).
- A aba "Gravado ao Vivo" só pode listar o que existe; sem gravação ao vivo, o que se prova é o **estado
  vazio** (ver P-05).

## 6. Como cada caixa será medida (a prova da rodada 015)

| item | medida na prova |
|---|---|
| faixa na escala da janela | `largura_css` de `.ldd-faixa` ≤ trilha + 2 px, nos zooms 24h/2h/1h/30m/20m/5m |
| arrasto mapeia o minuto | arrasto 30%→60% no 20m ⇒ `S.selecao.de`/`ate` dentro da janela e ±2 min do esperado |
| faixa marcada desenhada | existe elemento de marcação com largura > 0 e a posição do trecho |
| rótulo e baixar | o rótulo mostra `hh:mm:ss → hh:mm:ss · N min` e o `href` do baixar muda para o trecho marcado |
| abas com o player aberto | depois do clique: `lista_*` visível **e** `trecho`/`player` de acordo com a aba |
| sair | existe botão de sair visível no canto superior direito |
| data | o campo mostra `dd/mm/aaaa` só quando não há dia; com dia, `dd/mm/aaaa` = data real |
| fita como o print | sem a linha de legenda e com a nota curta |
