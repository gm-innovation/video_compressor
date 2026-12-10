# 048 — audit

## O que foi medido, com o quê, e deu quanto

| # | checagem | instrumento | resultado |
|---|---|---|---|
| 1 | o `.form-edicao` é o **último** filho (12º de 12 no cartão da embarcação; 5º de 5 no da empresa) | `scratch/sonda-048-editar-no-topo.py` (Chromium, 1440×900) | 🔴 CONFIRMED — y do formulário 1020 vs 404 do título |
| 2 | os cartões de empresa/embarcação tinham **1188 px** e **1 por linha** | `scratch/sonda-048b-layout.py` + `scratch/tira-048.py` | 🔴 CONFIRMED — x = 234 fixo, y = 301/443/585/727/869 |
| 3 | o servidor não tinha **nenhuma** coluna nem rota de imagem | `grep -c foto ground/api.py` → 0; `db/schema-fase4.sql` | 🔴 GAP |
| 4 | depois do conserto, o formulário é o **filho imediatamente abaixo do `h2`** nos 3 blocos | `tests/e2e-os-cartoes-em-coluna-e-a-foto-da-embarcacao.py` (B2/B3) | 🟢 CONFIRMED — `['H2.','DIV.form-edicao','P.nota']` e `['IMG.foto-embarcacao','H2.','DIV.form-edicao']` |
| 5 | depois do conserto, **3 colunas** de empresa (388 px) e **2** de embarcação (588 px), no mesmo y | o mesmo teste (B1/B3) | 🟢 CONFIRMED — `388px 388px 388px` e `588px 588px` |
| 6 | a foto/logo sobem, ficam no banco e **voltam idênticas** | o mesmo teste (A/A5) | 🟢 CONFIRMED — 633 B JPEG e 77 B PNG, os mesmos bytes; `foto_tipo = image/jpeg` |
| 7 | o **tipo sai da assinatura**, não do `Content-Type` | o mesmo teste (A3) | 🟢 CONFIRMED — PNG enviado como `image/jpeg` fica `image/png`; um `MZ…` é **422** |
| 8 | o teto de **4 MB** | o mesmo teste (A4) | 🟢 CONFIRMED — **413** acima de 4 MB |
| 9 | permissão: o cliente **não** escreve; lê a própria empresa e **não** a outra | o mesmo teste (A6) | 🟢 CONFIRMED — 403 / 200 / 404 |
| 10 | o **BLOB não vai no JSON**; o cartão recebe o sinal (`tem_foto`/`tem_logo`) e a hora | o mesmo teste (A2) | 🟢 CONFIRMED — a árvore tem 4889 chars com a foto gravada |
| 11 | as miniaturas **carregam** de verdade e a foto ocupa a largura do cartão | o mesmo teste (B2/B4) | 🟢 CONFIRMED — `naturalWidth = 8`; a foto com **556 px** num cartão de 588 px |
| 12 | nenhum erro de JS na jornada | o mesmo teste (B5) | 🟢 CONFIRMED |

## Vermelho antes do verde

`tests/e2e-os-cartoes-em-coluna-e-a-foto-da-embarcacao.py` rodado contra o `HEAD` (as 5 mudanças guardadas e
restauradas com `cp` para `scratch/backup-048/`, sem `git add -A`): **FALHA**
(`POST /api/embarcacoes/emb-1/foto` → **404 rota inexistente**) — o teste mede o comportamento NOVO.

Para a TELA o vermelho está nas sondas (registro 1 e 2 acima, com os retratos `scratch/tira-048/`): o formulário
como 12º filho e os cartões de 1188 px — os dois reprovam as checagens 4 e 5.

## Regressão

| teste | resultado |
|---|---|
| `test_captura_no_admin` · `test-a-embarcacao-e-o-endereco` · `test-alvo-do-bordo-chega-no-terra` · `test-dashboard-frota` · `test-escopos-de-acesso` · `test-fluxo-no-lado-terra` · `test-fluxo-sem-cadastro-na-tela` | 🟢 PASSOU |
| `test-a-camera-que-o-admin-desativou-nao-volta` (046) | 🟢 PASSOU |
| `e2e-admin-unificado` · `e2e-saude-e-desempenho-na-area` | 🟢 PASSOU |
| `e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo` (047) | 🟢 PASSOU |

## Falso alarme que virou conserto

`/api/embarcacoes` morreu com **"Object of type bytes is not JSON serializable"** no primeiro teste: o
`SELECT * FROM embarcacoes` passou a trazer o BLOB `foto` e a rota devolvia a linha inteira em JSON. Conserto
geral: `sem_blob()` (troca `foto`/`logo` por `tem_foto`/`tem_logo`) em **todas** as rotas de `SELECT *`
(`arvore_do_painel`, `GET /api/embarcacoes`, `GET /api/clientes`) e o filtro no `ground/producao.py`.

## Escala

🟢 **CONFIRMED** para os 3 pedidos do dono (formulário no topo · cartões em coluna · foto/logo no cartão).
**Sem ressalvas de código.** O teste do dono nas telas (com a foto e a logo reais dele) continua sendo dele.

## Commit

`70b1a5b` — `048 — os cartões em coluna, o formulário no topo e as imagens (foto da embarcação e logo da empresa)`.
