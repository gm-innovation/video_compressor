# 057 — avisos que falam (e não piscam) — requisitos

## Pedido (dono, verbatim, 11/12/2026)

> "por que está crítico?" — print da grade de câmeras do nível 3 (4 câmeras, TODAS "Crítico").
> "aqui também... qual o alerta?" — print do cartão "EQUIPAMENTO — COMPUTADOR DE CAPTURA A BORDO · 1 alerta".

Luz verde: `prossiga`.

## Contexto

A rodada 056 entregou os três níveis (frota → empresa → embarcação). Nela, a grade de câmeras do nível 3
nasceu do `no_ar` (prontidão do mediamtx) e o cartão de causa mostrava só a contagem por causa. Duas
consequências que o dono viu:

- **Toda câmera não-ao-vivo virava "Crítico"** — inclusive a **parada** (ninguém assistindo) e a
  **desativada** pelo admin.
- **O cartão de causa não dizia QUAL o alerta** ("1 alerta", sem o sinal).

## Requisitos funcionais

- **RF-01** A grade do nível 3 distingue, por câmera: **no ar**, **parada**, **desativada**, **em erro**,
  **sem entrada** e **sem retorno do bordo**. Só `erro`/`sem_entrada` são **Crítico**; `parado` e
  desativada são **neutros**; o bordo que não responde é **Atenção** (silêncio não é saúde).
- **RF-02** O `cameras[]` do nível 3 leva o **estado do bordo** (`estado_bordo`) e o motivo — a régua da
  tela não é adivinhação sobre o `no_ar`.
- **RF-03** O cartão de causa (sistema / equipamento / internet) diz **QUAL** o alerta: nome curto do sinal
  + valor + unidade (ex.: `1 alerta · CPU 80%`), até 3 sinais por causa.
- **RF-04** O alerta **não pisca**: um retrato em alerta dentro de `JANELA_ALERTA_S` (300 s) mantém o
  alerta mesmo com o retrato mais novo em `ok`; o KPI numérico continua o do retrato mais novo.
- **RF-05** O `estado` da embarcação acompanha a janela (o cartão da embarcação, o KPI e o cartão de causa
  contam a MESMA história).

## Fora de escopo (declarado)

- Player de vídeo ao vivo por câmera no nível 3 (melhoria nomeada da 050).
- Levar a telemetria de reinício do bordo ao terra (melhoria nomeada da 056).
- Alerta externo (e-mail/WhatsApp) — D2 da 055: "por enquanto alerta na tela".

## Restrições

- Sem bump/release (VERSION segue 0.66.0) até o teste do dono.
- Nenhum IP/senha de câmera no lado terra.
- Nada sem o Reversa.
