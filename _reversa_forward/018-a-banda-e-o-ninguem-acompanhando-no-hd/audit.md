# 018 — Auditoria da rodada 0.51.0 (a banda e o "ninguém acompanhando" no HD)

**Método:** a prova roda o **código publicado na bancada** com o **lado terra DE VERDADE** (servidor
`ground/api.py` como processo, banco SQLite e pasta do HD próprios) e o **cliente por HTTP** (sessão,
cookie). O tempo é enganado pela **coluna do batimento** (carimbo no passado) e pelo **vigia real** do
lado terra — nada é declarado pronto sem medida.

## O que a rodada PROVA (MEDIDO 🟢)

| # | O que | Como foi medido | Resultado |
|---|---|---|---|
| 1 | O pedido do trecho **NASCE** com presença | `SELECT batimento_em, criado_em FROM hd_pedidos` logo depois do `POST /api/hd/pedir` | `batimento_em = criado_em` 🟢 |
| 2 | A tela de Gravações **bate ponto** no pedido | `POST /api/hd/pedido/<id>/batimento` (200, `ok: true`) | 200 🟢 |
| 3 | O "estou aqui" **renova** o batimento | leitura do `batimento_em` antes × depois | 13:59:34 → 14:00:14 🟢 |
| 4 | **Outro cliente** não bate ponto no pedido alheio | `POST …/batimento` com a sessão de outro usuário | **403** 🟢 |
| 5 | Sem ninguém acompanhando, o pedido é **CANCELADO** | `GET /api/hd/catalogo` e `SELECT estado` (vigia do lado terra) | `cancelado` 🟢 |
| 6 | O motivo diz que o cliente **saiu da tela de Gravações** | `SELECT motivo` | *"você saiu da tela de Gravações por mais de 60 s (ou a tela foi fechada) — o envio do trecho foi cancelado"* 🟢 |
| 7 | O **parcial** que já chegou a terra **sai** no encerramento | 200 000 bytes escritos no `hd_dir()` antes do cancelamento, `exists()` depois | o arquivo **não existe** depois 🟢 |
| 8 | O cancelado **sai da FLAG** que o bordo consulta | `GET /api/estado-desejado` (token do bordo) | o id **não** está em `pedidos` (antes estava) 🟢 |
| 9 | A **banda medida** bate com a conta | parcial de **1 500 000 B em 30 s** → `bytes × 8 ÷ segundos ÷ 1000` | **400 kbps** = o esperado 🟢 |
| 10 | O catálogo diz **quanto já chegou** | `bytes_chegados` no pedido do catálogo | **1 500 000** 🟢 |
| 11 | O catálogo leva o kbps da **janela** | presença da chave `kbps_agora` | presente 🟢 |
| 12 | O **AO VIVO não mudou** (rede de caracterização) | transmissão com `batimento_em` no passado + o vigia | `encerrada`, motivo *"você saiu da tela ao vivo…"* 🟢 |
| 13 | Prova **VERMELHA** antes | a mesma prova com o `git stash` de `ground/api.py` + `app/app.js` | **12 falhas** (sem `batimento_em`, sem a rota, sem cancelamento, sem banda) 🟢 |
| 14 | A prova **verde** depois | `python tests/e2e-a-banda-e-o-ninguem-acompanhando-no-hd.py` | **19/19 OK — TUDO VERDE** 🟢 |
| 15 | A **regressão inteira** | `python tools/regressao-0130.py` | **TUDO VERDE (94 provas)** — 93 → 94 🟢 |
| 16 | O código publicado é o construído | `VERSION` da VPS + os marcadores no código servido + `/api/saude` 200 | 0.51.0 `active`, 7 marcadores 🟢 |

## GAP (assumido, não é sucesso)

* **A janela do dono.** A bancada prova o comportamento do lado terra (servidor + banco + HD próprios). A
  rodada só fecha com o dono abrindo a tela de Gravações dele e vendo a **banda** subindo e o trecho parando ao
  sair — Fase 5 do plano, **aberta**.
* **A Fase 4 (o bordo interrompe um envio EM CURSO).** O app de captura está **congelado** até a ida presencial.
  O que está provado é que o **terra para de mandar** (o cancelado sai da flag). Se o bordo insistir no que já
  começou a enviar, isso **não foi medido** — é **GAP da ida presencial**, declarado.
* **A janela de 60 s com o cliente de verdade.** A prova envelhece o carimbo por SQL; ela **não** espera 60 s de
  relógio com um navegador aberto. O vigia real foi quem executou o fechamento, mas o "cliente ausente" é
  simulado.
* **O banco real do dono.** A bancada usa um banco e um HD semeados. Os 16 pedidos em `erro` por falta de SPS/PPS
  (anteriores à 0.32.0) e as câmeras reais não foram tocados nem medidos nesta rodada.
* **O kbps na régua larga.** A conta da banda foi provada com **um** parcial (1,5 MB / 30 s = 400 kbps). A
  variação do `kbps_agora` ao longo do tempo (o número subindo e descendo) tem a chave publicada e é usada na
  tela, mas **não** foi medida em várias janelas.

## Riscos que NÃO se confirmaram

* **R1 — a regra do HD derrubar o ao vivo:** não aconteceu. A mudança foi **aditiva** (coluna nova + função
  nova + rota nova) e a prova mede o ao vivo **antes e depois** com a mesma janela e o mesmo motivo — a
  transmissão sem batimento continua sendo encerrada.
* **R2 — o pedido cancelado "sumir" da trilha:** não aconteceu. O pedido **não é apagado** (vira `cancelado`
  com motivo e vai para a auditoria `trecho_do_hd_sem_batimento`); o que sai é só o **arquivo** parcial.
* **R3 — o bordo precisar mudar:** não aconteceu. O cancelamento em terra tira o pedido da flag e o
  `pedidos_de_hd()` só oferece `estado='pedido'` — o app de captura **não mudou uma linha**.
* **R4 — o parcial apagado antes de o cliente baixar:** aceito por decisão do dono (D-1). O arquivo só sai
  **depois** dos 60 s sem ninguém acompanhando — quando não há mais quem esteja olhando (nem baixando).
