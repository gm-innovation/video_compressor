# BUG-20261216-PCAP — a placa de captura que dorme (o quadro preto que volta)

**Status:** APROVADO (16/12/2026) pelo dono — *"Com os quatro ajustes incorporados, pode liberar."*
**Gate Reversa:** liberação ESTREITA — só `ground/agente_de_ordens.py` e o teste novo
(`tests/test-bug-pcap-a-placa-de-captura-dorme.py`). `.reversa/reversa-config.json` com
`allowedPaths` exatamente esses dois.
**Bug Reversa:** `_reversa_bugs/bordo-transmissao-ao-vivo/bugs/BUG-20261216-PCAP-a-placa-de-captura-dorme/`
(`bug.md` high/P0, `root_cause: confirmed`; `fix/plan.html` rev. 2; `fix/CHG-001.diff`).

## O defeito (medido, 16/12/2026)

A placa de captura do bordo DORME e o quadro fica PRETO — sem sumir do `mediamtx`. A correção da
feature 023 ("o quadro preto") EXISTE, mas o leitor dela morava só no `__main__` do
`ground/enviar_para_vps.py`, que é script de BANCADA e **não roda no PC de captura**. Medido no bordo:
sobem `api.py`, `agente_de_ordens.py`, `gravacao_continua.py` (2×) e `repasse.py` (3×); nenhum
`enviar_para_vps.py`. O `blackdetect` roda e escreve o lateral `...quadro-preto`, mas ninguém lê; o
`agente_de_ordens` só reabria quando a path SUMIA do `mediamtx` — e o preto mantém a path `ready:true`
com bytes subindo. Resultado: câmera dorme, tela preta e o sistema não reage. Código certo no processo
errado é código que não existe.

## A correção (menor coerente)

O agente do bordo passa a LER o lateral `...quadro-preto` e a reabrir a câmera **com o mesmo freio e a
mesma reconciliação que já existem** (`_deixo_reabrir` / `_reconciliar`, da 064) — sem processo novo,
sem estado novo em disco, sem schema novo:

- `PRETO_CONTINUO_S = 30.0` — o preto tem de ser CONTÍNUO por 30 s (o 023 usava 2 s: curto demais);
- `PRETO_JANELA_S = 120.0` — só o INÍCIO do preto reabre (cena escura que já dura horas não fica reabrindo);
- `pic_th=0.98` no `blackdetect` do comando do vivo (≥98% do quadro preto) — cena com detalhe escuro não conta;
- guarda do lateral VELHO: `mtime >= desde` (desta sessão) — um `black_start` órfão de sessão anterior
  (o ffmpeg morreu no meio do preto, ou o bordo reiniciou) NÃO reabre câmera saudável.

## Os quatro ajustes do parecer (incorporados)

1. **Quem sobe o processo no bordo** — medido: `LECSOR.exe` (pid 4564, `app.asar`) é o pai de
   `agente_de_ordens.py` e de `api.py`; NÃO é o `desktop/servidor.js`. O `app.asar` é montado a partir de
   `desktop/`, que a regra de 15/12 declara LEGADO DESCONTINUADO — **o conflito fica declarado no
   `bug.md`**, nada é tocado em `desktop/`.
2. **Preto de verdade × cena escura** — a decisão do limiar está acima (30 s contínuos, 120 s de janela,
   `pic_th=0.98`) e o que acontece com cena legitimamente escura: NÃO reabre.
3. **Lateral velho não pode disparar** — a guarda `mtime >= desde` está no `CHG-001`; o teste cobre o
   TERCEIRO caso (lateral de sessão anterior → não reabre), que é o perigoso.
4. **Aceite de campo numérico** — depois de instalar no bordo e provocar/esperar o preto: a imagem volta
   em **≤ 60 s**; **janela de observação de 7 dias** sem tela preta presa e **zero reaberturas por cena
   escura legítima** nesse período. Sem número, "fechado" vira opinião.

Ponto menor aceito: o teste nasce pelo COMPORTAMENTO (chama o `aplicar_flag` REAL), não pela assinatura —
vermelho por `AttributeError` provaria que a função não existe, não que o comportamento está errado.

## Fases

### Fase 1 — o vermelho de comportamento
- [P0] Teste novo (`tests/test-bug-pcap-a-placa-de-captura-dorme.py`) rodando VERMELHO no caso 1
  (preto contínuo → o `aplicar_flag` real NÃO reabria), com o código ainda sem o `CHG-001`.

### Fase 2 — o código do bordo
- [P0] `CHG-001` em `ground/agente_de_ordens.py`: `_quadro_preto_do_fluxo()` (lê o lateral, com as três
  guardas) + a reabertura pelo preto no ramo do `aplicar_flag`, reusando `_deixo_reabrir`/`_reconciliar`.
- [P0] `py_compile` ok; `git apply` limpo; gate estreito aberto só para os dois arquivos.

### Fase 3 — o verde e a regressão
- [P0] O teste novo VERDE (4 casos: preto contínuo reabre; quadro normal não reabre; lateral velho não
  reabre; cena escura longa não reabre).
- [P0] Regressão da área: `test-064`, `test-065`, `test-o-bordo-...`, `e2e-ordem-do-lado-terra-sobe-no-bordo`
  e a suíte curada `tools/regressao-0130.py`.

### Fase 4 — a entrega
- [P0] Commit + push do código (`ground/agente_de_ordens.py` + teste + gate) e dos artefatos Reversa
  (`bug.md` em `fixing`, `plan.html` rev. 2, `CHG-001.diff`, views regeradas).
- [P1] Declarar no `bug.md` o conflito do `desktop/` (ajuste 1) e o aceite numérico (ajuste 4).

### Fase 5 — o campo (depende da janela do bordo)
- [P0] Deploy no bordo do instalador com o `CHG-001` e medir o tempo até a imagem voltar (≤ 60 s).
- [P1] Observação de 7 dias: zero tela preta presa e zero reabertura por cena escura legítima.
- [P2] Só então fechar o bug como `resolved`; até lá ele fica `fixing`.

## Risco declarado com honestidade

O app do bordo é CONGELADO: a correção só chega ao bordo presencialmente (instalador), e o fechamento
exige janela de observação. Alternativas descartadas com motivo: subir o script de bancada brigaria pelo
dispositivo; contar bytes é o que já falha hoje (o preto sobe bytes).

## Aceite

- [P0] Teste novo verde e demo do vermelho→verde registrado.
- [P0] Suíte curada da área verde (o que já era vermelho antes continua vermelho e está declarado).
- [P1] `bug.md` em `fixing` com CHG-001/CHG-002 `applied` e os 4 ajustes rastreáveis.
- [P1] No bordo: imagem volta em ≤ 60 s após o preto; 7 dias sem tela preta presa.
