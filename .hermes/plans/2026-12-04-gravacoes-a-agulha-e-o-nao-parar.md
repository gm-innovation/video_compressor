# Plano — a tela de Gravações: a agulha parada e a transmissão que não para (feature 024)

## O pedido (dono, 04/12/2026, VERBATIM)

> "permanecemos com um problema crítico na página de gravações. está cheio de pequenos bugs, uma hora
> funciona, outra não, nesse caso, por exemplo eu selecionei um trecho, o vídeo está rodando, mas a agulha
> está parada, e outros pequenos bugs intermitentes, porém há outra coisa muito crítica: eu saí da tela e
> fiquei bastante tempo sem abrí-la, e quando retornei, ainda estava transmitindo, mesmo que seja o que já
> está salvo na vps, ela deveria ter parado após 1 minuto fora da página, como na página de visualização, as
> regras devem ser as mesmas, não pode ficar consumindo a banda de bordo sem necessidade"

Dois assuntos: **(A)** a agulha parada + os bugs intermitentes da tela; **(B)** [CRÍTICO] a transmissão do
HD que não para depois de 1 min fora da página.

## O que já está MEDIDO no código (sem chute)

**(A) A agulha parada.** A bandeira `S.agulhaDoUsuario` (feature 021, o clique manda) é ligada no clique
(`app.js:1497`) e **só** é baixada quando o `<video>` **troca de bloco** (`usarSlot`, `app.js:1883`). O
`agulhaDoVideo` sai cedo enquanto ela está ligada (`app.js:1978`) — é o que impede o vídeo de puxar a agulha
de volta logo após o clique (o defeito do 021). **O efeito colateral:** quando o trecho selecionado cai no
bloco que **já** está tocando, o bloco não troca, a bandeira nunca baixa e a **agulha fica parada enquanto o
vídeo roda**.

**(B) A transmissão que não para.** O `baterPonto` (`app.js:2884`) bate ponto no pedido do HD **só** na tela
de Gravações e com a aba **visível**; o terra cancela o pedido sem batimento em **60 s**
(`fechar_pedidos_do_hd_sem_batimento`, `api.py:1104`, chamado pelo vigia de fundo, `api.py:2483`). Mas um
pedido de trecho do HD **completa em segundos** (`estado='enviado'`) — na VPS, **863 enviados** contra
**6 cancelados**. Logo a janela de 60 s quase nunca alcança o pedido em voo: quem mantém o bordo enviando é
o **pedido novo**, criado pelo player quando ele avança para o bloco seguinte — e o player do HD **segue
tocando com a aba escondida** (não há `visibilitychange` que o pause, `app.js:3156`). O `pagehide`
(`app.js:3146`) cancela o que está em voo, mas **não dispara** ao trocar de tela dentro do app (SPA).

**(C) O "baixar o arquivo" que dá 404 [medido e reproduzido].** O front monta o link do arquivo juntado
(`app.js:1451`, `a.href = it.url`) com a URL que o terra devolve (`api.py:2445`):
`/api/hd/intervalo?chave=<16hex>&camera_id=<id>`. Só que o bloco que trata essa rota está **dentro do
`do_POST`** (`api.py:6481`, e o `do_POST` começa em `api.py:4834`) — logo o ramo
`if self.command == "GET"` (`api.py:6488`) é **código morto**: nenhum GET chega ali. O GET cai no
`SimpleHTTPRequestHandler` (a classe é `Handler(SimpleHTTPRequestHandler)`, `api.py:3258`) e devolve a
**página crua de 404 "File not found"** — reproduzido na VPS com
`curl "http://127.0.0.1:8085/api/hd/intervalo?chave=0000000000000000&camera_id=x"`. (O `POST` funciona: é
por isso que o "3 minuto(s) em UM arquivo" aparece e o download não.)

**(D) Dois botões para uma coisa só.** Hoje o dono clica em **"baixar o trecho (N min)"** (a ação, que pede
os blocos ao bordo, `app.js:1429`) e depois aparece um **"baixar o arquivo"** (`app.js:1451`). O dono quer
**um** fluxo: um clique carrega e, quando o arquivo fica pronto, **dispara o download** (a janela de salvar
é do navegador). Isso depende de consertar o (C) primeiro — sem o GET, o download não existe.

## Fases (com a prioridade dentro de cada uma)

### F1 — MEDIR antes de mexer (P0)
- Instrumentar a linha do tempo: quais pedidos de HD nascem **enquanto a tela está fora/escondida** (o
  registro de `hd_pedidos` tem `criado_em` e o `motivo`; a auditoria tem quem pediu). Reproduzir na VPS.
- Provar se o player do HD continua pedindo com a aba escondida (o `<video>` avançando + o intervalo de 3 s
  em `app.js:3128`) — sonda em `scratch/`.
- Sem essa medida, o fix da F2 seria chute.

### F2 — O HD PARA COM A TELA FORA, como o ao vivo (P0) — o CRÍTICO
- **P0:** ao esconder a aba ou sair da tela de Gravações, **pausar o player do HD** e **parar os pedidos de
  trecho** (um `visibilitychange` que pause o `<video>` e suspenda o laço de 3 s), e **cancelar o que está
  em voo** na hora — a mesma regra do ao vivo. A janela de 60 s continua valendo como rede de segurança.
- **P1:** não pedir de novo ao bordo o que o terra **já tem** (`hd_catalogo`): se o trecho já está salvo na
  VPS, servir do terra em vez de consumir a banda do bordo ("mesmo que seja o que já está salvo na vps").
- **P2:** um contador do que está em voo na tela, para o dono ver o que está sendo consumido.

### F3 — A agulha volta a acompanhar o vídeo (P0)
- **P0:** baixar a bandeira `S.agulhaDoUsuario` quando o **seek** do clique **concluir** (o `<video>`
  alcança o ponto clicado e volta a andar), e **não** só quando o bloco troca. Assim a agulha fica onde o
  dono clicou e **volta a acompanhar o filme** logo em seguida.
- **P1:** a agulha não pode "travar" quando a seleção cai no bloco que já toca (é o caso do print).

### F4 — O baixar do arquivo (o 404) e o botão único (P0) — o defeito de hoje
- **P0:** o `GET /api/hd/intervalo?chave=…&camera_id=…` passa a ser **servido de verdade** (levar o ramo de
  GET para o despachante de GET, com a mesma checagem de login e de permissão da câmera que o POST já faz).
  Prova vermelha: hoje o `curl` na VPS devolve a página crua `404 File not found`; depois, tem de devolver o
  MP4 (ou o JSON certo quando ainda não está pronto).
- **P0:** **um botão só**: "baixar o trecho (N min)" vira o próprio fluxo — pede e, quando o arquivo fica
  pronto, **dispara o download** (`<a download>` com o nome do arquivo). O "baixar o arquivo" separado sai.
- **P1:** o nome do arquivo no download (ex.: `trecho-<embarcacao>-<dia>-<hhmm>-<N>min.mp4`), para o dono
  achar o que salvou.
- **P2:** se o trecho **já está pronto no terra**, um clique baixa direto, sem re-pedir ao bordo (casa com o
  "não re-pedir o que já está salvo na VPS" da F2).

### F5 — Os bugs intermitentes (P1/P2)
- **P1:** varrer a tela de Gravações com uma sonda que repete a jornada (selecionar, tocar, sair e voltar) e
  **listar** cada falha com a evidência (o dono pediu minúcia nos testes).
- **P2:** só então corrigir o que a varredura apontar — nada por "parece que".

### F6 — Prova, regressão e publicação (P0)
- Prova vermelha antes de cada correção; prova presa a SPEC↔CODE↔TEST; regressão; e o de sempre: o app de
  captura **congelado** (nada a bordo muda nesta feature — é tudo tela/terra).

## Ordem do Reversa
`requirements` → `clarify` → `plan` (este) → `to-do` fecham **antes** de codar; `coding` só depois; `audit`
só **depois de medir**. **Caixa não medida não é marcada.**
