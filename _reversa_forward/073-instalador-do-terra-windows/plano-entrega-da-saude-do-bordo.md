# Plano D14 — a entrega de saúde tem de nascer no bordo

Medição em `evidencia/d14-a-entrega-de-saude-nao-nasce-23-12.md` (2026-12-23, bordo real: OPERANDO +
"Sem medidas de saúde ainda" + "último sinal há 1798054491 s" + card do retrato verde com o token presente).
Regra: Reversa primeiro; **prova vermelha reproduzindo instalação migrada sem medidas**, verde com medida gerada,
**entregue ao lado terra** e front do terra mostrando **BORDO CONECTADO com último sinal**; **aceite só com entrega
real chegando ao Servidor 2**; sem deploy na VPS.

## F1 — A entrega nasce sem depender da flag/ordens  (P0)

**Por que**: `ground/agente_de_ordens.py:1202` e `:1215-1217` só chamam `enviar_saude(...)` quando o lado terra
respondeu à flag (ou às ordens); em `:1210-1212` a rodada **retorna** antes do bloco da saúde. Medido: com o lado
terra mudo, `enviar_saude` nunca é chamado (`ULTIMA_SAUDE` fica `0.0`) — a entrega não nasce.
Além disso `ler_flag` (`:238-250`) não trata conexão recusada e a rodada estoura antes (`WinError 10061` medido).

**O que muda**: a saúde passa a ser entregue **em toda rodada** em que vencer o intervalo
(`intervalo_da_saude()`), independente de a flag ter vindo; a rodada tolera a recusa de conexão (log + cura de
endereço já existente em `curar_o_endereco_do_terra`) sem pular a saúde; o motivo da falha fica no log com o
endereço tentado.

**Onde**: `ground/agente_de_ordens.py` (`uma_rodada` — mover o bloco da saúde para fora dos ramos; `ler_flag`;
`enviar_saude` mantendo a cura D9).

**Prova**: com o lado terra **mudo** (porta fechada) a entrega TEM de sair assim que o lado terra voltar; com o lado
terra **recusando a flag mas aceitando a entrega**, a saúde chega — vermelho hoje (nunca sai), verde depois.

## F2 — A tela do bordo lê a medida que existe  (P0)

**Por que**: `ground/api.py:9891-9892` manda `saude = retrato()`, e `bordo/index.html:885-887` lê
`s.estado`/`s.resumo.estado` — `retrato()` não tem nenhum dos dois (medido) → "Sem medidas de saúde ainda" com
CPU/memória/disco medidos.

**O que muda**: `/api/bordo` passa a mandar, junto do retrato, o **`estado` e o `resumo`** da saúde pela MESMA
classificação que o lado terra usa (uma régua só, sem segunda verdade); a página continua lendo
`estado`/`resumo.estado` e passa a cair no retrato quando o estado não vier (nunca inventa número).

**Onde**: `ground/api.py` (`_resumo_do_bordo`, a classificação usada por `_saude_resumida`/`saude_de`),
`bordo/index.html:885-887`.

**Prova**: com o retrato medindo, a tela diz o estado real ("Máquina saudável"/"em atenção") e mostra CPU/memória/
disco; sem medida nenhuma, volta a dizer "sem medida" com o motivo — nunca um verde de enfeite.

## F3 — Carimbo do último sinal na unidade certa  (P0)

**Por que**: `ground/api.py:9625` manda `em_em_segundos` = **idade**; `bordo/index.html:376-380` trata o valor como
**epoch** (`Date.now()/1000 - desde`) → "há 1798054491 s" (≈ o próprio epoch, a idade era ~0 s).

**O que muda**: uma unidade só, explícita no nome — `em_em_segundos` continua idade e a página formata a partir
dela (ou passa a mandar `em` ISO e a página formata); o texto mostra idade legível ("há 3 s", "há 2 min") com
**idade negativa impossível** (relógio adiantado vira "agora", registrado no log).

**Onde**: `ground/api.py:9613-9626`, `bordo/index.html:376-380` e o uso em `:926`.

**Prova**: prova compara o texto da tela com o instante do arquivo `agente-vivo.json` (delta real), nos dois
sentidos (agente fresco e agente velho).

## F4 — O card de conexão mede a ENTREGA, não o token  (P1)

**Por que**: `bordo/index.html:920-924` mostra "Bordo → terra (retrato)" = `ok` só porque `tok.presente` — foi o
"retrato verde" da foto, com a entrega nunca tendo saído.

**O que muda**: o card passa a mostrar o que foi **medido da entrega**: hora da última entrega aceita (gravada pelo
bordo quando o POST volta 200) e, quando não houver, a última recusa com o motivo — o mesmo desenho da RN-29(e).

**Onde**: `ground/agente_de_ordens.py` (`enviar_saude` grava `ordens/entrega-saude.json`), `ground/api.py`
(`_resumo_do_bordo`), `bordo/index.html:920-924`.

**Prova**: entrega recusada → card vermelho com o motivo; entrega aceita → verde com a hora da última entrega.

## F5 — Prova vermelha da instalação migrada sem medidas → verde com entrega  (P0)

**Roteiro** (`tests/test-088-*.py`):
1. instalação **migrada**: banco antigo (sem as colunas de uid/equipamento) + cadastro real + licença + token;
2. bordo sobe o agente apontando para um lado terra que **recusa a flag** mas aceita `POST /api/saude-do-bordo`;
3. **vermelho** (base atual): nenhum ponto no anel do bordo, nenhuma linha de `saude_bordo` no lado terra, tela do
   bordo dizendo "Sem medidas de saúde ainda" e carimbo gigante;
4. **verde**: medida gerada no bordo, entregue, gravada no lado terra e o **front do terra** mostrando
   **BORDO CONECTADO com último sinal**, equipamento identificado e versão.

**Pronto quando**: vermelho e verde no mesmo arquivo, sem quebra em `test-085`/`test-086`/`test-087`; **aceite na
tela do Servidor 2 com entrega real chegando** — F2–F5 da D13 seguem em paralelo, sem deploy na VPS.

## Fora de escopo

Deploy na VPS; republicar `v0.85.0`; assinatura de código (D11 — decisão do dono); edição em `desktop/`, `entrada/`,
`portal/`.
