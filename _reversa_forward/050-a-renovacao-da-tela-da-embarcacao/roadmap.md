# 050 — roadmap (contrato → código → prova)

A tela da embarcação é um único ponto de composição: `cartaoCompletoDaEmbarcacao(emb)`. Nada fora dele mudou.
Cada item abaixo tem o nome exato do que foi criado, onde, e a checagem do teste que o prende.

## 1. Estrutura da tela

- **`blocoDaEmbarcacao(nome, titulo, conta)`** — cria `section.bloco-emb[data-secao=nome]` com
  `header > h3 + span.conta` e um `div.corpo`. É o que troca "12 filhos irmãos sem hierarquia" por 5 seções.
- **`linhaDeAcao(rotulo, controles, explicacao)`** — `div.linha-acao` com `.rot` (240 px) · `.ctrl` · `.exp`
  (na própria coluna, abaixo). Substitui a `.linha-form` que dividia em partes iguais.
- **Cabeçalho** — `.cab-emb` (grid 96 px · 1fr · auto) com `img.foto-embarcacao`, `.cab-id` (h2 + `.meta`) e
  `.cab-acoes` (onde vive o "editar embarcação").
- **`.zona-form`** — logo abaixo do cabeçalho; é onde `formularioDeEdicao` abre, com a largura toda.

## 2. Bloco de gravação (emenda do dono)

- **`faixaDaGravacao(emb)`** — `div.numeros` com **3 × `.num-card`**: "Usado pela gravação" (`hd_radar_bytes` na
  régua 1024³, com `hd_escolha_cota_gb` e o %), "Livre no disco do radar" (`disco_livre_gb` / `disco_total_gb` /
  `disco_usado_pct`) e "Gravação contínua" (`discos[].gravando`). Cada um com `.barra i` quando há percentual.
- Sem retrato → **"—"** e "o bordo ainda não mandou o retrato". Nunca zero com cara de saúde.

## 3. Câmeras

- **`cartaoDaCamera`** passou a devolver `<details class="cartao-camera cam">`:
  - `summary.cam-topo` = nome (`input.nome-camera`) + `.linha-selos` + **"▶ testar ao vivo"** — sempre visível;
  - `.cam-corpo` = tudo o que era a parede de campos (notas, qualidade, teto, tipo, desligar, remover);
  - `summary` com guarda de clique: `input/button/select` de dentro **não** alternam o `<details>`.
- **"expandir todos" / "recolher todos"** no `header` da seção; só alterna quando **todas** estão abertas.
- **`recarregarCartao` / `recarregarCartaoDaEmbarcacao`** preservam `open` das câmeras depois do redesenho.

## 4. Player ao vivo (emenda do dono)

- **`abrirPlayerAoVivo(c, emb)`** — `<dialog class="janela-ao-vivo">` de 860 px: `header` (título + "parar e
  fechar"), `video.video-ao-vivo`, `.aviso-ao-vivo`.
- Fluxo: `c.no_ar` → `window.Video.ligar` direto; senão `ligarCameraNoAdmin` e o aviso *"aguardando o bordo ligar
  esta câmera…"*, relendo `/api/empresas` a cada 4 s; batimento a cada 4 s enquanto a janela estiver aberta.
- Fechar (`close`/`cancel`) → `Video.parar` + `pararCameraNoAdmin` + `dlg.remove()`, uma única vez (`fechou`).

## 5. CSS (`fronts/admin.css`, bloco "A RENOVAÇÃO DA TELA DA EMBARCAÇÃO")

`.cab-emb` · `.bloco-emb` · `.linha-acao` · `.chips` · `details.resumo` · `.numeros/.num-card/.barra` ·
`details.cam` + `summary.cam-topo` + `.cam-corpo` · `button.acao.sec|.perigo|.sec-mini` ·
`dialog.janela-ao-vivo`.

## Fora do escopo (declarado)

- O **painel do HD** (`hd-painel`, 326 px) não foi reescrito: ficou dentro da seção Gravação, abaixo dos números.
- Nenhuma mudança em `ground/`, `db/`, no app de captura ou em rotas.
