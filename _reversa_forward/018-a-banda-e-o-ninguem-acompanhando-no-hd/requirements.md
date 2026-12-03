# 018 — A BANDA E O "NINGUÉM ACOMPANHANDO" NO HD

> Rodada alvo: **0.51.0** · aberta em 03/12/2026 · dono: Alexandre (LECSOR)
> Estágio: `requirements` ✅ → `clarify` ✅ → `plan` ✅ ("prossiga") → **`to-do` ✅ → `coding` ✅ → `audit`** → `sync`
> Nada é codado antes do "aprovado" (regra do dono, 02/12/2026).

## 1. O pedido (verbatim)

> 03/12/2026, com a 0.50.0 no ar (o player já no palco da tela de Gravações):
>
> *"quando estou vendo as gravações do HD não estou tendo a medição da banda utilizada e também não está seguindo
> as regras de parar a transmissão quando não tiver ninguém acompanhando, da masma forma que as câmeras ao vivo"*

Dito de outra forma: **o trecho do HD é um streaming como o ao vivo** — e as duas coisas que o ao vivo já faz e o
HD não fazia são (a) **medir a banda** que o trecho está consumindo, na tela; e (b) **parar sozinho** quando
ninguém mais está acompanhando.

## 2. A MEDIDA (sonda `scratch/sonda-018-onde-estao-os-componentes.py` — leitura do lado terra e do cliente)

As duas causas foram **medidas no código que estava no ar (0.50.0)**:

| # | onde | o que se mediu |
|---|---|---|
| 1 | `app/app.js` `baterPonto()` (l. 2646) | abria com `if (S.tela !== 'visualizar' …) return;` — na tela de **Gravações** o "estou aqui" **nunca saía** |
| 2 | `ground/api.py` | o endpoint `…/batimento` só existia em `/api/transmissao/<id>`; **não havia** `/api/hd/pedido/<id>/batimento` |
| 3 | `ground/api.py` `sessoes_vivas()` (l. 685) | só contava `transmissoes` — o pedido do HD não entrava na conta de "quem está acompanhando" |
| 4 | `ground/api.py` `_vigiar_uma_vez()` | fechava o pedido do HD só por "o bordo não respondeu em `LECSOR_MINUTOS_SEM_RESPOSTA_HD` (600 s)" — **nunca** por ninguém acompanhar |
| 5 | `hd_pedidos` (banco) | guardava `bytes`/`criado_em`/`pronto_em`, mas **a banda do HD não existia em lugar nenhum** — nenhuma rota, nenhuma tela |

Leitura: o trecho do HD continuava chegando **depois de o cliente sair da tela**, gastando banda do Starlink
Maritime, e a tela **não dizia** quanta banda aquele trecho estava consumindo. Os dois são o mesmo defeito visto
por dois lados: **o pedido do HD não tinha "presença"** (batimento) e **não tinha "vazão"** (banda).

A regra do ao vivo é `SEGUNDOS_SEM_BATIMENTO = 60 s`: sem "estou aqui" por 60 s, a transmissão é encerrada com o
motivo *"você saiu da tela ao vivo por mais de 60 s (ou a tela foi fechada) — a transmissão foi encerrada"*.

## 3. A prova (o que a rodada entrega, medido)

`tests/e2e-a-banda-e-o-ninguem-acompanhando-no-hd.py` — o lado terra **de verdade** (servidor + banco + HD
próprios) e o cliente **por HTTP**:

- **VERMELHA contra a 0.50.0: 11 falhas** (`scratch/018-vermelho.log`) — sem `batimento_em`, sem a rota do
  batimento do HD, o pedido não é cancelado, o bordo continua sendo mandado buscar, e não há banda.
- **VERDE com a correção: 18/18** (`scratch/018-verde1.log`) — o pedido nasce com batimento, o "estou aqui"
  renova, o batimento velho faz o pedido virar `cancelado` ("saiu da tela de Gravacoes") e **o cancelado sai da
  flag do bordo**; a banda medida bate com a conta (**400 kbps** do parcial de 1,5 MB em 30 s); e o **ao vivo**
  continua encerrando pela mesma janela (rede de caracterização).

## 4. Requisitos (o que a rodada tem de entregar)

- **R-01** — o pedido do trecho do HD **nasce com batimento** (`batimento_em` = `criado_em`) e a tela de
  Gravações **renova** esse batimento enquanto está aberta (mesma janela de **60 s** do ao vivo).
- **R-02** — sem batimento por 60 s, o pedido vira **`cancelado`** com motivo que diz que o cliente saiu da tela
  de Gravações; **o pedido não é apagado** (trilha de auditoria imutável — `trecho_do_hd_sem_batimento`).
- **R-03** — o pedido cancelado **sai da flag** que o bordo consulta (`/api/estado-desejado`): é assim que o
  bordo para de enviar **sem o app de captura mudar uma linha**.
- **R-04** — a **banda medida** do trecho aparece no catálogo (`bytes_chegados`, `kbps_medio`, `kbps_agora`) e na
  tela (`textoDaBanda`): `bytes × 8 ÷ segundos` sobre o que **chegou**, nunca sobre o alvo declarado.
- **R-05** — o **ao vivo não muda**: a transmissão sem batimento continua encerrada pela mesma janela, com o
  motivo dela (rede de caracterização na prova).
- **R-06** — nada muda no bordo (app de captura **congelado** até a ida presencial), no admin, nem na regra do
  streaming.
- **R-07** — nenhum erro de JS; a regressão inteira verde.

## 5. Perguntas de esclarecimento (respondidas pelo dono / pelas decisões vigentes)

- **C-01 — a janela do HD é a mesma do ao vivo (60 s)?** Sim — reusar `SEGUNDOS_SEM_BATIMENTO`; o dono pediu
  *"da mesma forma que as câmeras ao vivo"*.
- **C-02 — o bordo precisa de mudança?** Não: `pedidos_de_hd()` só oferece o que está em `estado='pedido'`; o
  cancelamento em terra tira o item da flag e o bordo **para sozinho** (o app de captura fica congelado).
- **C-03 — o que acontece com o parcial que já chegou quando o cliente sai?** **D-1**: sai no encerramento
  (regra do dono: "só mantém na VPS o que for gravado… quando ele desligar o sistema ou sair da tela os arquivos
  serão apagados") — decidido como **sai (padrão)**.
- **C-04 — o pedido é apagado ao ser encerrado?** Não: vira `cancelado` com motivo e vai para a auditoria.

## 6. Escopo (o que fica fora, declarado)

- **Fase 4 — o bordo interrompe um envio EM CURSO?** O app de captura está **congelado**; o terra para de aceitar
  (a flag não leva mais o pedido) e o item vira **GAP da ida presencial** se o bordo insistir.
- Re-encode de blocos antigos, miniaturas na fita (B-03), o admin, listas das outras abas.
