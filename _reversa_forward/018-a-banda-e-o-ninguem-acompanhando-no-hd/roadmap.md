# 018 — Roadmap em 5 fases (rodada 0.51.0)

Prioridade DENTRO de cada fase (P0 = segura a rodada · P1 = fecha o pedido · P2 = acabamento).
Regra da rodada: **nada é declarado pronto sem medida** (prova vermelha antes, verde depois, regressão inteira).

## Fase 1 — A presença no pedido do HD (P0)

* **P0** `hd_pedidos` ganha **`batimento_em`** (migração idempotente no boot) e o `INSERT` grava
  `batimento_em = criado_em` — o pedido **nasce com presença**.
* **P0** A tela de Gravações passa a bater ponto: `baterPonto()` deixa de sair cedo em
  `S.tela !== 'visualizar'` e inclui **os pedidos do HD em voo**; a entrada da tela chama
  `desenharTela(); baterPonto();` — a mesma janela de **60 s** (`SEGUNDOS_SEM_BATIMENTO`) do ao vivo.
* **P0** Rota nova **`/api/hd/pedido/<id>/batimento`** (o "estou aqui" da tela de Gravações), que só aceita
  o **dono** do pedido (403 para outro cliente).
* **P0** **`fechar_pedidos_do_hd_sem_batimento()`**: sem batimento por 60 s, o pedido vira **`cancelado`**
  com o motivo *"você saiu da tela de Gravações por mais de 60 s (ou a tela foi fechada) — o envio do trecho
  foi cancelado"* e vai para a **auditoria** (`trecho_do_hd_sem_batimento`, trilha imutável). O **pedido não é
  apagado**; cobre sair da tela, fechar a aba, fechar o computador e cair a conexão.
* **P0** A função roda em **dois lugares**: no **vigia** `_vigiar_uma_vez()` (sozinho, a cada passagem) **e** na
  **leitura do catálogo** (`/api/hd`) — o pedido não fica de pé por causa de uma leitura que chegou antes.

## Fase 2 — A banda MEDIDA do trecho (P0)

* **P0** **`_banda_do_pedido(p)`** (nova): `kbps_medio = bytes_chegados × 8 ÷ segundos ÷ 1000` sobre o que
  **chegou** (`_bytes_do_trecho_parcial`), nunca sobre o alvo declarado pelo admin; `kbps_agora` sai da
  diferença para a medida anterior (o número sobe e desce enquanto o arquivo cresce); `segundos` = idade do
  pedido. A leitura do catálogo faz `p.update(_banda_do_pedido(p))` e publica
  **`bytes_chegados` / `kbps_medio` / `kbps_agora`** em cada pedido.
* **P0** Na tela, **`textoDaBanda(p)`** (nova) monta o sufixo *"· N kbps agora"* / *"· N kbps"* (vazio quando não
  há o que medir) e entra no **`desenharTrecho()`** (os dois textos do trecho: "chegando do bordo…" e "o bordo
  está enviando…") e na **célula da tabela** (junto do `emMB(p.bytes)`).
* **P0** Medido na prova: um parcial de **1,5 MB em 30 s** dá **400 kbps** — a tela e a conta batem.

## Fase 3 — O parcial sai no encerramento (P0) — decidido pelo dono (D-1: sai, padrão)

* **P0** **`_apagar_parcial_do_pedido(p)`** (nova): o arquivo que já chegou a terra (`<id>-<bloco>.mp4`) é
  **apagado** quando o pedido é encerrado sem ninguém acompanhando — a regra do dono: *"quando ele desligar o
  sistema ou sair da tela os arquivos serão apagados"*.
* **P0** O **pedido continua no banco** (`cancelado` + motivo + auditoria): a trilha é imutável; o que sai é o
  **arquivo**.

## Fase 4 — O bordo para sem mudar uma linha (P0)

* **P0** O cancelamento em terra **tira o pedido da flag** que o bordo consulta (`/api/estado-desejado`), porque
  `pedidos_de_hd()` só oferece o que está em `estado='pedido'` — **é assim que o bordo para sozinho**, com o
  app de captura **congelado**. Medido na prova: o id do cancelado **não está** na flag.
* **P0** **Medir** se o bordo interrompe um envio **em curso**: o app de captura está congelado até a ida
  presencial; se ele insistir, o terra **para de aceitar** (a flag não leva mais o pedido) e o item vira
  **GAP da ida presencial** — declarado, não escondido.

## Fase 5 — A prova da medida (P0) — vermelho antes, verde depois

* **P0** `tests/e2e-a-banda-e-o-ninguem-acompanhando-no-hd.py` (nova), com o lado terra **de verdade** (servidor
  + banco + HD próprios) e o cliente **por HTTP**: o pedido nasce com batimento; o "estou aqui" renova; outro
  cliente não bate ponto no pedido alheio (403); o batimento velho faz o pedido virar `cancelado` com o motivo
  da tela de Gravações; **o parcial sai**; o cancelado **sai da flag**; a **banda medida bate com a conta**
  (400 kbps); e o **ao vivo** continua encerrando pela mesma janela (rede de caracterização).
* **P0** **Vermelho primeiro** contra a 0.50.0: **12 falhas** (`scratch/018-vermelho.log`).
* **P0** **Verde depois**: **19/19** (`scratch/018-verde1.log`) — **TUDO VERDE**.
* **P0** A prova entra na regressão (`tools/regressao-0130.py`, 93 → **94 provas**) e a rodada fecha com a
  **regressão inteira verde**.

## O que NÃO muda (declarado)

* O **bordo** (app de captura congelado até a ida presencial), o **admin** e o **streaming**.
* O **ao vivo**: continua com a **mesma janela de 60 s** e o **mesmo motivo** (a prova da 018 o mede como rede
  de caracterização).
* A **fita**, o gesto de marcar o trecho e a marca "o streaming só se mantém enquanto você está acompanhando".
