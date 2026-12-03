# 018 — Ações (arquivos tocados na rodada 0.51.0)

## Código (o lado terra e a tela)

| Arquivo | O que mudou |
|---|---|
| `ground/api.py` | **Migração**: `ALTER TABLE hd_pedidos ADD COLUMN batimento_em` (idempotente, no boot). O `INSERT INTO hd_pedidos` passa a gravar **`batimento_em = agora`** — o pedido nasce com presença. **`fechar_pedidos_do_hd_sem_batimento()`** (nova): pedidos em `pedido`/`pedindo` com `batimento_em <> ''` mais velho que **`SEGUNDOS_SEM_BATIMENTO` (60 s)** viram **`cancelado`** com o motivo da tela de Gravações, vão para a **auditoria** (`trecho_do_hd_sem_batimento`) e têm o **parcial apagado** (`_apagar_parcial_do_pedido`); o pedido **não é apagado**. Chamada no **vigia** `_vigiar_uma_vez()` **e** na **leitura do catálogo** (`/api/hd`). **`_banda_do_pedido(p)`** (nova): `bytes_chegados`/`kbps_medio`/`kbps_agora` a partir do que chegou (`_bytes_do_trecho_parcial`) — a leitura faz `p.update(_banda_do_pedido(p))` em cada pedido. **`_apagar_parcial_do_pedido(p)`** (nova): apaga `<id>-<bloco>.mp4` do `hd_dir()`. **`feitas`** ganha a chave `"pedidos_do_hd_sem_batimento": []`. **Rota nova** `/api/hd/pedido/<id>/batimento` (o "estou aqui" da tela de Gravações; só o **dono** do pedido — 403 para outro cliente). |
| `app/app.js` | **`baterPonto()`**: deixa de sair cedo em `S.tela !== 'visualizar'` e passa a bater ponto **também nos pedidos do HD em voo** (mesma janela). A entrada da tela `gravacoes` passa a `…then(() => { desenharTela(); baterPonto(); })`. **`textoDaBanda(p)`** (nova): o sufixo *"· N kbps agora"* / *"· N kbps"* (vazio quando não há o que medir), usado no **`desenharTrecho()`** (os dois textos do trecho) e na **célula da tabela** (junto do `emMB(p.bytes)`). |
| `app/index.html` | **Nada** — a tela já tinha o lugar dos textos; só o `app.js` passou a escrever a banda neles. |

## Provas

| Arquivo | O que mudou |
|---|---|
| `tests/e2e-a-banda-e-o-ninguem-acompanhando-no-hd.py` | **NOVA** (a prova da 018). Sobe o lado terra **de verdade** (servidor, banco e HD próprios) e fala pelo **HTTP do cliente**: o pedido nasce com batimento (`batimento_em` = `criado_em`); o "estou aqui" renova; outro cliente não bate ponto no pedido alheio (403); o batimento velho faz o pedido virar `cancelado` ("saiu da tela de Gravacoes"), **o parcial sai** e o **cancelado sai da flag** do bordo (`/api/estado-desejado`); a banda medida de um parcial de 1,5 MB em 30 s dá **400 kbps** e o `kbps_agora` existe; e o **ao vivo** continua encerrando pela mesma janela de 60 s, com o motivo dele (rede de caracterização). **18/19 provas verdes.** |
| `tools/regressao-0130.py` | A prova 018 entra na lista (93 → **94 provas**), com o comentário do que ela mede e os números do vermelho/verde. |

## Artefatos do Reversa

`requirements.md` (as duas causas medidas na 0.50.0 e o caso do dono) · `roadmap.md` (5 fases, P0/P1/P2) ·
`actions.md` (este) · `audit.md` (o que a rodada prova e o que continua GAP — na fase de auditoria) ·
`.reversa/active-requirements.json` no estágio `sync`.

## Fora do código

Nada do **app de captura (bordo)** — segue congelado até a ida presencial (o bordo para de enviar pela **flag**,
sem mudar uma linha).
