# 048 — actions (to-do)

## Servidor
- [x] `db/schema-fase4.sql` — `embarcacoes.foto BLOB` + `foto_tipo` + `foto_em` e `clientes.logo BLOB` +
      `logo_tipo` + `logo_em`.
- [x] `ground/api.py` — a migração (`ALTER TABLE`, o padrão da 046) para as 6 colunas.
- [x] `ground/api.py` — `tipo_da_imagem()` (assinatura JPEG/PNG/WebP) e `IMG_TETO = 4 MB`; `_corpo_bytes()`
      (corpo cru em memória, com teto conferido ANTES de ler) e `_bytes()` (resposta binária).
- [x] `ground/api.py` — `POST`/`GET /api/(embarcacoes|clientes)/<id>/(foto|logo)`: escrita só admin, leitura com
      o vínculo conferido, corpo vazio tira a imagem.
- [x] `ground/api.py` — `sem_blob()` + `tem_foto`/`tem_logo`/`foto_em`/`logo_em` em `arvore_do_painel`; e
      `sem_blob` em `GET /api/embarcacoes` e `GET /api/clientes` (o `SELECT *` passou a trazer o BLOB).
- [x] `ground/producao.py` — o `SELECT *` das embarcações também filtra o `foto` (o dict vai para o JSON).

## Tela
- [x] `admin/admin.js` — `areaDasEmpresas` monta `div.cartes.cartes-empresas`; `areaDaEmpresa` monta
      `div.cartes.cartes-embarcacoes`.
- [x] `admin/admin.js` — `formularioDeEdicao` insere no topo (`insertAdjacentElement('afterend')`).
- [x] `admin/admin.js` — `campoDeImagem()` + `enviarImagem()`; o campo da foto no formulário da embarcação e o
      campo da logo nos dois formulários da empresa; a miniatura em `cartaoDaEmbarcacao` e no cartão da empresa.
- [x] `fronts/admin.css` — `.cartes-empresas`, `.cartes-embarcacoes`, `.logo-empresa`, `.foto-embarcacao`,
      `.campo-imagem`, `.previa-imagem`.

## Prova
- [x] `tests/e2e-os-cartoes-em-coluna-e-a-foto-da-embarcacao.py` (novo) — **26 checagens, 0 falhas**;
      **vermelho** no código do HEAD (a rota da imagem dá **404**; os cartões ficam em 1 por linha).
- [x] Regressão: `test-a-camera-que-o-admin-desativou-nao-volta` (046), `e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo`
      (047), `e2e-admin-unificado`, `e2e-saude-e-desempenho-na-area` + 7 testes de servidor — **verdes**.

## Publicação
- [ ] commit (sem `git add -A`), push, deploy na VPS (`*.antes-048`, a migração), vault, Reversa `sync`. **Sem release.**
