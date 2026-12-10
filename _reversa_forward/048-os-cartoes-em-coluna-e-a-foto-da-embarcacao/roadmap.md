# 048 — roadmap

## 1. Objetivo

Na tela **"Empresas e configuração"** (`data-tela=empresas`): os cartões de empresa e de embarcação em **grade**,
o formulário de "editar" no **topo** do bloco, e a **foto da embarcação** e a **logo da empresa** podendo ser
inseridas pelo admin e aparecendo no cartão do dono.

## 2. Contrato (interfaces — como ficou)

- `areaDasEmpresas(t, ...)` (`admin/admin.js:2937`): os cartões viram filhos de `div.cartes.cartes-empresas`
  (e o contêiner é anexado à tela uma vez, no fim do laço).
- `areaDaEmpresa(t, empresa)` (`admin/admin.js:3087`): o `for` das embarcações preenche
  `div.cartes.cartes-embarcacoes` (2 colunas).
- `formularioDeEdicao(caixa, campos, aoSalvar)` (`admin/admin.js:2909`): entrega com
  `titulo.insertAdjacentElement('afterend', f)` (título = o primeiro `h2` do bloco), com `prepend` como
  fallback. Aceita campo `{tipo:'imagem', rota, tem, marca}` — vira `campoDeImagem()`.
- `campoDeImagem(pai, c)` / `enviarImagem(rota, arquivo)` (`admin/admin.js`, logo abaixo de `formularioDeEdicao`):
  o arquivo sobe no `POST` (corpo = o próprio arquivo, sem multipart) **antes** do texto do formulário.
- `POST /api/embarcacoes/<id>/foto` · `POST /api/clientes/<id>/logo` — corpo cru = os bytes; resposta
  `{ok, alvo, tipo, bytes, em, tem}`; **413** acima de 4 MB; **422** se a assinatura não for JPEG/PNG/WebP.
  Corpo **vazio** = tira a imagem (`tem:false`). `GET` gêmeo: os bytes + `Content-Type` +
  `Cache-Control: private, max-age=60`; **404** sem imagem.
- `cartaoDaEmbarcacao(emb)` (`admin/admin.js:3332`) e `areaDasEmpresas`: o `img.foto-embarcacao` /
  `img.logo-empresa` entram **antes** do `<h2>` (o topo do cartão), com `?v=<foto_em|logo_em>` no `src`.

## 3. Decisões

- **D1** — as colunas: **3 por linha** nas empresas (`repeat(auto-fill, minmax(330px,1fr))`) e **2 por linha**
  nas embarcações (`minmax(560px,1fr)`); medido: 388 px e 588 px numa janela de 1440 px.
- **D2** — a embarcação em 2 colunas: **o cartão inteiro reflui** (o painel de saúde, a licença e a grade de
  câmeras se reacomodam); nada de colapsar detalhes atrás de botão. Medido: o cartão da `emb-1` (7 câmeras)
  passou de 2415 px para 3724 px de altura — mais alto e mais estreito, sem nada estourar na horizontal.
- **D3** — a imagem entra por **arquivo** (o admin escolhe do computador); a alternativa (colar a URL de um
  site externo) não é usada.
- **D4** — a imagem fica **no banco** (BLOB em `embarcacoes.foto` / `clientes.logo`), teto de **4 MB**,
  JPEG/PNG/WebP; o backup da VPS já cobre e não há caminho novo em disco.
- **D5** — as imagens aparecem **nos cartões do admin** nesta rodada (a foto no card da embarcação, a logo no
  card da empresa); mostrar também na tela do cliente é rodada seguinte.
- **D6** — o formulário abre **logo abaixo do título do bloco** e a correção vale para **os três** formulários
  (embarcação, cartão da empresa, área da empresa).
- **D7** — o **tipo** da imagem sai da **assinatura** do arquivo (não do `Content-Type` que o navegador manda);
  medido: um PNG enviado como `image/jpeg` é gravado como `image/png`.

## 4. Fases

- **F1 (P0)** — a lista de **empresas** vira grade (3 por linha). ✅
- **F2 (P0)** — a lista de **embarcações** vira grade (2 por linha). ✅
- **F3 (P0)** — a **foto da embarcação** e a **logo da empresa**: as 6 colunas + as 4 rotas + o campo no
  formulário + a miniatura no cartão. ✅
- **F3 (P1)** — "tirar a imagem" (mesma rota, corpo vazio). ✅
- **F4 (P0)** — o **formulário no topo** do bloco (os 3 chamadores). ✅
- **F5 (P0)** — a prova versionada `tests/e2e-os-cartoes-em-coluna-e-a-foto-da-embarcacao.py`
  (**vermelho** no código de hoje) + a regressão (046/047 + 8 testes de servidor). ✅
- **F6 (P1)** — publicar: commit, push, deploy na VPS (com a migração das colunas), vault, Reversa `sync`.
  **Sem bump/release.** ⏳

## 5. Riscos

| Risco | Mitigação | Resultado |
|---|---|---|
| o cartão da embarcação espremido em 588 px piorar a leitura | medir; se piorar, D2 volta (colapsar os detalhes) | fica mais ALTO (3724 px), mas nada estoura na horizontal; o dono testa na tela |
| a grade interna estourar a largura do cartão | `min-width:0` nos filhos; a sonda mede a largura de cada cartão | a foto saiu com 556 px dentro de um cartão de 588 px ✅ |
| a imagem inflar o banco (empresas + embarcações × 4 MB) | teto de 4 MB por imagem, declarado; o backup cobre | teto medido: **413** acima de 4 MB ✅ |
| a rota da imagem abrir sem querer para o cliente/o observador | a escrita é **só admin**; a leitura confere o vínculo | o cliente: **403** ao escrever, **200** na própria empresa e **404** na de outra ✅ |
| o BLOB vazar para o JSON (`SELECT *` agora traz `foto`) | `sem_blob()` troca o BLOB pelo sinal nas rotas de lista | pego em teste: `/api/embarcacoes` deu "not JSON serializable" e foi corrigido ✅ |
| a imagem ir para o bordo | não vai: fica nas rotas do lado terra, fora do fluxo de captura | ✅ |

## 6. Critério de pronto

- [x] a sonda mede **3 empresas no mesmo y** e **2 embarcações no mesmo y**.
- [x] a altura da lista de 5 empresas caiu de ~728 px (5 linhas de 130 px + folgas) para 2 linhas.
- [x] o `.form-edicao` nasce **logo abaixo do título** nos 3 blocos.
- [x] as rotas da foto/logo devolvem os **mesmos bytes** e o mesmo `Content-Type` que o admin subiu.
- [x] os cartões mostram a miniatura depois de salvar (`naturalWidth > 0`).
- [x] **vermelho antes do verde**; regressão 046/047 + 8 testes de servidor verdes.
