# Plano — A transmissão que cai sozinha ("ninguém assistindo") e a gravação que não desliga

**Data:** 2026-12-14 · **Dono:** Alexandre · **Status: aguardando "aprovado"**
**Artefato do Reversa (a fonte):**
`_reversa_forward/062-a-transmissao-que-cai-e-a-gravacao-que-nao-desliga/requirements.md`
**Absorve a rodada anterior:** `.hermes/plans/2026-12-14-tela-preta-no-teste-ao-vivo-do-admin.md`
(a tela preta é o mesmo nó: o dispositivo da câmera preso por outro processo).

## O que já está MEDIDO (não é hipótese)

1. **A sessão devia durar 900 s** (`transmissoes.segundos_max = 900`) e caiu em **75–100 s**:
   `11:40:08→11:41:45` · `11:43:23→11:44:38` · `11:47:14→sem_sinal 11:48:54`.
2. **O motivo do encerramento** (medido): "a tela do cliente foi fechada" · "o cliente saiu do sistema" ·
   "a transmissao foi encerrada na tela do cliente" · `sem_sinal` ("a maquina de captura nao concluiu o pedido").
3. **Quem apaga a luz:** `ground/api.py:860-898` (`_desejo_das_cameras`) só mantém `desejo="ligar"` com
   transmissão viva; sem ela, `"parar" — "ninguem esta' assistindo"` (`api.py:898`), que é o que o bordo
   pinta (`agente_de_ordens.py:392`).
4. **O relógio da queda:** `SEGUNDOS_SEM_BATIMENTO = 60` (`api.py:617`), batimento só na tela `visualizar` e
   com a aba visível (`app/app.js:3277`); `SEGUNDOS_SEM_RESPOSTA = 30` / `SEGUNDOS_ENTREGA_LENTA = 90`.
5. **A câmera presa:** o bordo reporta `cpu_pct = 100` e a Cam1 em `envios_mortos` com *"a camera nao abriu:
   pode estar em uso por outro envio"* (`saude_bordo`, 08:44:03); os vivos são só Radar (42,6 %) e Cam2 (62,5 %).
6. **A raiz da disputa:** o **gravador** abre o **mesmo `dshow`** do envio
   (`ground/gravacao_continua.py:1474-1490` — `-f dshow -i video=<dispositivo>`).
7. **Desmarcar não encerra:** o painel mostra o PEDIDO (caixa) e a MEDIDA do bordo ("HD: gravando",
   `admin/admin.js:4360-4382`) — os dois divergem no print do dono.
8. **O painel mente:** `admin/admin.js:4584-4590` escreve "no ar" antes de qualquer quadro; o `no_ar` é
   prontidão do mediamtx (`api.py:2080`).

## Fase 1 — Preparação e medição (o que ainda falta medir)

- **P0** Medir o ciclo de UMA sessão no terra com a tela aberta (linha do tempo de `batimento_em`,
  `estado` e `motivo` a cada 5 s) — é o que separa "a tela não bateu ponto" de "o bordo não respondeu".
- **P0** Medir no PC de captura quem segura o `dshow` de cada câmera (gravador × envio × ffmpeg órfão).
- **P1** Medir o teto real do PC com 3 envios + gravação (o `cpu_pct` de 100 % sozinho não diz qual processo).
- **P2** Escrever as medições no `investigation.md` do 062.

## Fase 2 — Testes (as provas vermelhas, antes do fix)

- **P0** Prova de que a sessão com a tela aberta **vive os 900 s** (hoje cai em ~90 s) — vermelha hoje.
- **P0** Prova de que o motivo mostrado na tela é o `transmissoes.motivo`, não "parada (ninguém assistindo)".
- **P1** Prova de que **desmarcar a gravação** encerra a gravação da câmera.
- **P1** Prova de que o envio da câmera gravada **não** cai com "em uso por outro envio".

## Fase 3 — Núcleo: a sessão e o motivo

- **P0** O batimento (a sessão só cai com a aba fora da tela de câmeras por 60 s) e o **motivo real** na tela.
- **P0** O `no_ar` do painel do admin só com **quadro chegando** (nada de "no ar" com tela preta).
- **P1** O `desejo` do bordo leva o motivo (a tela do cliente diz o que o terra decidiu e por quê).
- **P2** Ajustar o teto/sessão para o que o dono fechar na D1 do `clarify`.

## Fase 4 — Integração: a câmera e o gravador

- **P0** O gravador e o envio da MESMA câmera **não disputam o dispositivo** (ler o fluxo publicado ×
  exclusividade — decide a D2).
- **P1** "Aplicar no PC de captura" (o desmarque) com a confirmação do bordo — e o que fazer quando não pega.
- **P2** O aviso no cartão da câmera quando o envio morreu (o motivo já chega em `envios_mortos`).

## Fase 5 — Polimento

- **P2** Textos e o aviso do modal (sem mentir).
- **P2** Prova visual no navegador real + fecho do Reversa (`audit` → `sync`), **sem bump/release** até o
  teste do dono.

## Decisões que só o dono fecha (estão no `requirements.md` §Dúvidas)

- **D1** O batimento de 60 s continua, ou "tela aberta = sessão viva pelos 15 min"?
- **D2** Gravação e envio da mesma câmera: ler o fluxo publicado, ou exclusividade?
- **D3** "No ar" pelo quadro que chega, ou pela prontidão do mediamtx?
