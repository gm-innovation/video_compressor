# Feature 024 — a tela de Gravações (o baixar do trecho, a agulha e o HD que não para)

Rodada **0.57.0**. Dono, 04/12/2026 (VERBATIM):

> "permanecemos com um problema crítico na página de gravações. está cheio de pequenos bugs, uma hora
> funciona, outra não, nesse caso, por exemplo eu selecionei um trecho, o vídeo está rodando, mas a agulha
> está parada, e outros pequenos bugs intermitentes, porém há outra coisa muito crítica: eu saí da tela e
> fiquei bastante tempo sem abrí-la, e quando retornei, ainda estava transmitindo, mesmo que seja o que já
> está salvo na vps, ela deveria ter parado após 1 minuto fora da página, como na página de visualização, as
> regras devem ser as mesmas, não pode ficar consumindo a banda de bordo sem necessidade"

> "pr quê 2 botões para baixar o arquivo? clico no botão baixar trecho, ele carrega e aí aparece o botão
> baixar o arquivo. deveria ser apenas um botão, quando o arquivo termina de carregar, abre a janela para
> definir onde salvar e o nome do arquivo. quando clico em baixar o arquivo, abre uma página de erro"

## Requisitos

- **R-A.** O download do trecho é **um botão só**: o "baixar o trecho" pede e, quando o arquivo fica pronto,
  o download **dispara sozinho** (a caixa de salvar é a do navegador). O segundo botão ("baixar o arquivo")
  não pode existir — ele abria a página de erro.
- **R-B.** O `GET /api/hd/intervalo?chave=…&camera_id=…` tem de ser **servido pela rota**, com a mesma
  checagem de login e de permissão da câmera do POST.
- **R-C.** A agulha **não pode ficar parada** com o vídeo rodando: ao selecionar um trecho que cai no bloco
  já carregado, ela fica onde o dono clicou e **volta a acompanhar** o filme em seguida.
- **R-D.** A transmissão do HD tem de **parar depois de 1 minuto fora da tela** (sair da tela ou esconder a
  aba), com as **mesmas regras** da página de visualização.
- **R-E.** Nada disto muda o **app de captura** (o bordo segue congelado — a rodada é do lado terra e da tela).

## Clarify (respondido pelo dono)

> "F1: tanto faz, 1 minuto fora da tela para a transmissão"

As **duas** saídas (trocar de tela dentro do app e esconder a aba) valem a **mesma** janela de 60 s.

## Medido antes de corrigir (nada por hipótese)

- **O 404, reproduzido:** `curl "http://127.0.0.1:8085/api/hd/intervalo?chave=…&camera_id=x"` na VPS devolve
  a **página crua `404 File not found`** (o `SimpleHTTPRequestHandler`), não o JSON da rota.
- **A causa:** o bloco `rota == "/api/hd/intervalo"` (`ground/api.py:6481`) vive **dentro do `do_POST`**
  (que começa em `api.py:4834`) — logo o ramo `if self.command == "GET"` (`api.py:6488`) é **código morto**.
- **A agulha:** `S.agulhaDoUsuario` (021) só baixa em `usarSlot` quando o `<video>` **troca de bloco**
  (`app.js:1883`), e o `agulhaDoVideo` sai cedo enquanto ela está de pé (`app.js:1978`).
- **A janela de 60 s não alcançava o pedido nunca batido:** `ground/api.py:1123` exigia
  `batimento_em <> ''`; na VPS, os dois `sem_resposta` têm `batimento_em` vazio (868 `enviado` × 6 `cancelado`).
- **O player não parava com a aba escondida:** o `pagehide` (`app.js:3136`) só dispara ao fechar a aba — o
  `visibilitychange` (`app.js:3156`) só chamava o batimento quando **visível**.
