# 074 Fase 14 — o gráfico responde ao dedo: hover/toque com tooltip do ponto medido (bordo)

**Rodada:** 074 · **Fase:** 14 · **Aberto:** 29/12/2026 (pedido do dono 12:07, com foto dos gráficos de saúde)
**Origem:** ordem do dono (verbatim): *"passar o mouse sobre os gráficos e ver as informações daquele ponto"* — hover em qualquer ponto da série mostra **tooltip com horário do ponto e valor medido, na unidade do card** (CPU %, memória %, disco %, rede Mbps); **ponto destacado** no hover e **linha-guia vertical**; **funciona nos quatro cards e em qualquer gráfico de série do painel que use o mesmo componente** (sem duplicar implementação por card); **não quebra a atualização automática** (o tooltip não some nem pula quando a série atualiza; se o ponto sair da janela, o tooltip fecha declarando isso ou acompanha o ponto); **toque em tela sensível** (tocar e arrastar mostra o mesmo tooltip — painel em tablet/TV).
**Prova:** no **pacote instalado** — foto/captura do tooltip aberto num ponto **antigo** da série, com horário e valor conferindo com a medida daquele minuto; **vermelho antes, verde depois**.
**Regras (verbatim):** pelo **Reversa**; commit sozinho; push sozinho; release pelo GitHub **só validada**; aceite na bancada com foto do dono ou captura conferida; **não mistura** com D15 nem dívidas D-074; a bancada **segue gravando** na **0.94.0** (aceite da 0.94.0 **APROVADO em 29/12 12:03**).
**Status:** `aprovado` (29/12) — **implementada, provada e publicada** (F14.1–F14.5); release `v0.95.0` id `502582929`; aceite na bancada pendente.

---

## 1. Estado medido do código (o vermelho de hoje)

| # | Fato medido | Onde |
|---|---|---|
| 1 | **Não existe** handler de hover/toque em nenhum gráfico do bordo (`grep` de `mousemove\|pointermove\|touchstart\|touchmove\|mouseenter` = **0 linhas**) | `bordo/index.html` |
| 2 | **Não existe** elemento de tooltip/dica para os gráficos (`grep tooltip\|dica` só acha a dica do cadastro de câmera, `rede-dica`) | `bordo/index.html:320,801-829` |
| 3 | A curva é um **componente único** `desenharCurva(cfg, pontos, motivo)` — os **quatro** cards saem de `CURVAS` (cpu/mem/disco/rede_mbps) e o mesmo componente serve qualquer série do painel | `bordo/index.html:1572-1577` (CURVAS), `:1602` (componente), `:1665` (chamada) |
| 4 | **A atualização redesenha tudo**: `svg.innerHTML = ''` a cada desenho, e `setInterval(carregarCurvas, 30000)` (:1697) — é aqui que um tooltip ingênuo **sumiria/pularia** a cada 30 s (e o número de agora atualiza a cada 10 s, `:1696`) | `bordo/index.html:1637`, `:1696-1697` |
| 5 | Cada ponto da série **já traz o horário e a medida**: `t` (ISO), `cpu`, `mem`, `disco`, `rede_mbps` — a tooltip não precisa inventar nada | `ground/saude_do_bordo.py:570-578` (`ponto_do_retrato`), `ground/api.py:6124` (`/api/bordo/serie`) |
| 6 | O teto da escala é fixo em 100 % para CPU/mem/disco e automático para a rede (`cfg.teto`) — o **y do ponto** tem de sair da MESMA função usada para desenhar (fonte única) | `bordo/index.html:1629-1631` |

## 2. O que o dono pediu, em requisitos

- **RN-32** — **Hover em qualquer ponto** da série: tooltip com **horário do ponto** e **valor medido**, na **unidade do card** (CPU %, memória %, disco %, rede Mbps).
- **RN-33** — **Ponto destacado** visualmente no hover **e linha-guia vertical** no gráfico.
- **RN-34** — **Um componente só**: os quatro cards e **qualquer gráfico de série do painel** que use o mesmo componente ganham o comportamento — **sem duplicar implementação por card**.
- **RN-35** — **Não quebra a atualização automática**: a tooltip **não some nem pula** quando a série é redesenhada (30 s); se o **ponto sair da janela**, a tooltip **fecha declarando isso** ou **acompanha o ponto** (nunca um valor que não corresponde mais ao que está sob o cursor).
- **RN-36** — **Toque** (tablet/TV): **tocar e arrastar** mostra o **mesmo** tooltip; soltar mantém a leitura legível.
- **RN-37** — Prova no **pacote instalado**: captura do tooltip num **ponto antigo** da série, com **horário e valor conferindo com a medida daquele minuto**; **vermelho antes, verde depois**.

## 3. Desenho proposto (a decidir com o dono — §6)

- **Fonte única do par (x, y)**: o componente passa a montar uma **tabela de pontos plotados** (`[{x, y, i, t, valor}]`) na MESMA função que gera o `d` do `path`; o hover só consulta essa tabela. Nada de recalcular escala no handler (era assim que a tela e a tooltip divergiriam).
- **Destaque e linha-guia** como **dois elementos do próprio `svg`** (`circle` + `line`), recriados junto com a série — assim eles seguem existindo depois do redesenho.
- **Tooltip** = um `div` **fora** do `svg` (posicionado sobre o card), preenchido a partir do índice ativo; não é filho do `svg`, então o `innerHTML = ''` do redesenho **não a apaga**.
- **Estado do hover preservado no redesenho (RN-35)**: guardar o **instante** do ponto ativo (`t`) + o índice; no redesenho, **reaplicar** o mesmo instante se ele ainda estiver na janela; se **saiu**, a tooltip **fecha declarando** `ponto saiu da janela` (proposta) — nunca mantém o valor antigo como se fosse o de agora.
- **Toque (RN-36)**: `pointermove`/`pointerdown`+`pointermove` (Pointer Events cobrem mouse e dedo; `touch-action: none` no `svg` só durante o arrasto) — o **mesmo** caminho de código do mouse, sem um segundo conjunto de handlers.

## 4. Fases (P0/P1 marcados dentro de cada fase)

### Fase 14.1 — a medida do ponto (P0)
- **P0** — `desenharCurva` devolve/guarda os pontos plotados (`x`, `y`, `t`, valor, `unidade`, `rotulo` do card) **na mesma passada** em que desenha a linha: fonte única para o hover.
- **P0** — função única `pontoMaisProximo(svg, clientX)` (converte `clientX` → x do viewBox → índice mais próximo; nunca "a olho") e outra para posicionar o destaque.

### Fase 14.2 — a tooltip e o destaque (P0)
- **P0** — `div` de tooltip no card (uma por gráfico, criada pelo próprio componente — **sem duplicação por card** no HTML) com: **horário do ponto** (`t`, HH:MM), **valor medido** com a **unidade do card** e o rótulo da série.
- **P0** — **ponto destacado** (`circle`) + **linha-guia vertical** (`line`) como elementos do `svg`, atualizados a cada movimento.
- **P1** — min/máx do instante (só se já houver na série sem custo extra) e indicação de que o ponto é **antigo** (`há 2 h`) quando não for o último.

### Fase 14.3 — hover sobrevive ao redesenho e ao toque (P0)
- **P0** — **preservar o instante ativo** entre redesenhos (30 s): reaplicar se o ponto ainda existir; **fechar declarando** `ponto saiu da janela` se não existir (RN-35).
- **P0** — **toque**: tocar e arrastar move o destaque e a tooltip (Pointer Events; mouse e dedo no **mesmo** caminho) — em **modo TV** (`body.tv`) também.
- **P1** — a tooltip **não** pode cobrir o valor de agora do card (posição preferida: acima do ponto, abaixo se faltar espaço).

### Fase 14.4 — prova vermelho→verde (P0)
- **P0** — `tests/test-106-o-grafico-responde-ao-hover.py` (NOVO), com **DOM real** (Chromium, como os `test-102`/`test-104`): **vermelho na 0.94.0** (sem handler e sem tooltip: mover o mouse sobre a série **não** muda nada) e **verde na corrigida**: hover num ponto **antigo** mostra horário+valor **conferindo com o ponto da série medida**, ponto destacado e linha-guia presentes, `data-*` medidos (nada de "a olho").
- **P0** — negativos: (a) **redesenho com o tooltip aberto** — o mesmo instante continua ativo (não some, não pula) e, quando o ponto **sai da janela**, a tooltip **declara** e fecha; (b) **toque/arrasto** (`Input.dispatchTouchEvent` ou pointer events sintéticos) produz **o mesmo** tooltip; (c) os **quatro** cards respondem pela **mesma** implementação (contagem de componentes = 1).
- **P0** — regressão da área: `test-100`..`test-106` pela suíte do repo (verde).

### Fase 14.5 — release só validada + aceite (P0)
- **P0** — bump na **próxima** release (0.95.0), commit no `main` primeiro, build, marcas conferidas **dentro do pacote**, **release só validada**.
- **P0** — aceite na bancada: captura do tooltip num **ponto antigo** conferindo com a medida daquele minuto (foto do dono ou captura verificada).

## 5. Critério de pronto (numérico)

1. Hover em **qualquer** ponto dos **quatro** cards mostra tooltip com **horário + valor na unidade do card** — conferindo com o ponto da série (prova programática).
2. **Ponto destacado + linha-guia vertical** presentes no hover.
3. **Um** componente: os quatro cards (e qualquer gráfico da mesma série no painel) usam a **mesma** função — nenhuma duplicação por card.
4. Com o **redesenho de 30 s** e o tooltip aberto: ele **não some nem pula**; ponto fora da janela ⇒ **declaração** e fechamento.
5. **Toque/arrasto** produz o **mesmo** tooltip (tablet/TV).
6. **Vermelho→verde** medido (0.94.0 × corrigida) e zero regressão em `test-100..106`.

## 6. O que depende do dono antes do código

- **`aprovado`** nesta fase.
- **Ponto antigo com o tooltip aberto e a série rolou (30 s depois)**: (proposta) **manter a leitura do mesmo instante** enquanto ele existir e, quando sair da janela, **fechar declarando** `ponto saiu da janela`. Alternativa: acompanhar sempre o **último** ponto.
- **Tooltip**: (proposta) **acima do ponto**, abaixo se faltar espaço, com `HH:MM · <valor><unidade>` + `série <rótulo> do card`; mostrar também **"há X min/h"** quando for ponto antigo?
- **Toque**: (proposta) manter a tooltip **depois de soltar** (o operador consegue ler) e fechá-la no toque **fora** do gráfico.
- **Escopo**: só o **bordo** (o painel do PC de captura é o único com séries hoje — medido: `desenharCurva` existe **só** em `bordo/index.html`) — confirma?
- **Liberação de gate**: `bordo/index.html`, `tests/test-106-*.py` (arquivos de prova).
