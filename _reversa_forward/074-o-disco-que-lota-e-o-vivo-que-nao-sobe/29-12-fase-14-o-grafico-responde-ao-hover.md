# 074 Fase 14 — o gráfico responde ao dedo: hover/toque com tooltip do ponto medido (29/12/2026)

**Pedido do dono (12:07, com foto dos gráficos de saúde):** *"passar o mouse sobre os gráficos e ver as informações daquele ponto"*.
**Prova:** vermelho na **0.94.0** → verde na corrigida. **Suíte da área:** `test-100..106`.

## Causa MEDIDA (0.94.0) — o vermelho de hoje

| # | Fato medido | Onde |
|---|---|---|
| 1 | **Não existia** handler de hover/toque em nenhum gráfico (`grep mousemove\|pointermove\|touchstart\|mouseenter` = **0 linhas**) | `bordo/index.html` |
| 2 | **Não existia** tooltip para os gráficos (o único `dica` do arquivo é o do cadastro de câmera) | `bordo/index.html:320,801-829` |
| 3 | A curva é **um componente único** `desenharCurva` alimentado por `CURVAS` — os **quatro** cards (cpu/mem/disco/rede_mbps) | `bordo/index.html:1572-1577`, `:1602`, `:1665` |
| 4 | O redesenho apaga o `svg` e roda **de 30 em 30 s** — era aqui que uma tooltip ingênua sumiria | `bordo/index.html:1637` (`svg.innerHTML = ''`), `:1697` (`setInterval(carregarCurvas, 30000)`) |
| 5 | Cada ponto **já traz** `t` (ISO), `cpu`, `mem`, `disco`, `rede_mbps` — a tooltip não inventa nada | `ground/saude_do_bordo.py:570-578`; `/api/bordo/serie` em `ground/api.py:6124` |
| 6 | **VERMELHO medido** (`tests/test-106`, worktree `$LOCALAPPDATA/Temp/f14-red`, HEAD público `8763e03`): **33 falhas**, `rc=1` — mover o mouse sobre a série **não abre nada** (sem tooltip, sem destaque, sem guia) | prova |

## Correção (arquivo:linha)

| # | O que muda | Onde |
|---|---|---|
| 1 | **A medida do ponto na MESMA passada do desenho**: `desenharCurva` publica `PLOTADOS[rotulo] = [{x, y, t, ms, valor}]` — a tabela que gerou o `path`. O hover **lê** dessa tabela, nunca recalcula escala (senão a tooltip divergiria do traço) | `bordo/index.html` (`desenharCurva`) |
| 2 | `pontoMaisProximo(cfg, x)` + `xNoGrafico(svg, clientX)` — o ponto sob o cursor pelo `clientX` (viewBox 600x120 com `preserveAspectRatio="none"`) | `bordo/index.html` |
| 3 | **Tooltip = `div` FORA do `svg`** (`.curva-tip`, `id=tip-<rotulo>`), criada pelo componente: o `innerHTML = ''` do redesenho apaga os filhos do svg, **nunca** a tooltip | `bordo/index.html` (`ligarHover`) + CSS `.curva-tip` |
| 4 | **Ponto destacado** (`circle.destaque`) e **linha-guia vertical** (`line.guia`) recriados junto com a série e escondidos até o hover | `bordo/index.html` (`desenharCurva`) |
| 5 | O **instante ativo** vive em `HOVER[rotulo]` (fora do svg) e é **reaplicado** no redesenho (`reaplicarHover`) — a tooltip não some nem pula | `bordo/index.html` |
| 6 | Ponto fora da janela ⇒ `declararSaida` fecha a tooltip **declarando** `ponto saiu da janela` (`data-tip-estado="saiu-da-janela"`, 4 s) | `bordo/index.html` |
| 7 | **Toque**: `pointermove` + `pointerdown` com `setPointerCapture` e `touch-action` — o **mesmo** caminho do mouse (sem um segundo conjunto de handlers); a leitura fica na tela depois de soltar e fecha no toque fora | `bordo/index.html` (`ligarHover`) + CSS |
| 8 | **Um caminho só para os quatro cards**: `for (const cfg of CURVAS) ligarHover(cfg)` | `bordo/index.html` |
| 9 | **Conserto medido no print**: a posição da tooltip saiu de `svg.offsetLeft/offsetTop` (misturava a origem do card com a medida da tela e jogava a caixa **37 px abaixo do rodapé do card**) para a **diferença entre o retângulo do svg e o do card**, com trava `top ∈ [2, altura do card − altura da tooltip − 2]` — a tooltip fica **sempre dentro do card** | `bordo/index.html` (`mostrarPonto`) |

## Provas (programáticas, arquivo:linha — nada a olho)

- `tests/test-106-o-grafico-responde-ao-hover.py` (**NOVO**): série de **12 pontos de 60 s** servida por interceptação de `/api/bordo/serie` (o painel desenha pelo **caminho de produção**); o alvo é o **ponto 7** (antigo, não o último).
  - **VERMELHO na 0.94.0** (worktree `$LOCALAPPDATA/Temp/f14-red`, `8763e03`): **33 falhas**, `rc=1` — nenhum tooltip, nenhum destaque, nenhuma guia.
  - **VERDE na corrigida**: `rc=0`, **38 OK** — tooltip com **horário `09:08` e valor `24.0 %`** conferindo com o ponto da série, **linha-guia vertical** no x do ponto (medida no DOM), **ponto destacado** com `cx/cy` conferidos, e o ponto declarado **antigo** (`há 3 h`).
  - **Os quatro cards** respondem pela **mesma** implementação: cada um com o **seu** valor e a **sua** unidade (`%`, `%`, `%`, ` Mbps`) — e **quatro** tooltips criadas pelo componente (nenhuma no HTML).
  - **Redesenho com a tooltip aberta**: re-desenhar a série mantém o **mesmo** ponto ativo (horário e valor idênticos, destaque e guia de volta) — nada de sumir/pular.
  - **Ponto fora da janela**: a tooltip passa a `data-tip-estado="saiu-da-janela"` com o texto *"ponto saiu da janela"*.
  - **Toque** (`PointerEvent` com `pointerType: 'touch'`): mesmo tooltip, mesmo horário e valor; **fica na tela depois de soltar** e **fecha no toque fora**.
  - Print: `prova/f14-1-tooltip-num-ponto-antigo.png` (tooltip aberto no ponto antigo, dentro do card) e `prova/f14-2-cpu-tooltip.png` (card isolado).
- **Armadilha medida na prova**: a guia é uma **linha vertical** — a caixa dela tem **largura 0**; medir `width > 0` reprovava a guia desenhada. A medida da guia é pela **altura**.
- Regressão da área: `LECSOR_SUITE_APENAS='test-100*.py,…,test-106*.py' python -m unittest discover -s tests -p 'suite.py' -t .`.

## Decisões do dono aplicadas (aprovadas em 29/12)

Ponto antigo: **manter a leitura do mesmo instante** e, ao sair da janela, **fechar declarando** `ponto saiu da janela`. Tooltip **acima do ponto** (`HH:MM · <valor><unidade>` + série do card + `há X`), abaixo quando falta espaço, sempre dentro do card. Toque: **mantém** a leitura após soltar e fecha no toque **fora**. Escopo: só o **bordo** (o único painel com séries hoje — `desenharCurva` não existe em `fronts/`, `app/`, `admin/`).

## Não entra nesta fase

D15 e as dívidas **D-074-1..5**; a bancada **segue gravando** na 0.94.0 (aceite da 0.94.0 **aprovado em 29/12 12:03**).

## Release

**PUBLICADA**: `v0.95.0` id **`502582929`** — 4/4 assets `uploaded`, `digest_igual_local=True`
(`LECSOR-0.95.0-x64.exe` 172.139.516 B · `LECSOR-Terra-0.95.0-x64.exe` 172.139.393 B ·
`lecsor-terra-0.95.0-linux-amd64.tar.gz` 182.414.458 B · `lecsor-terra-0.95.0-windows.zip` 138.732.017 B),
conferido de fora pela API do GitHub (`draft: false`, `prerelease: false`). Commits: `6b88dca` (código),
`f989e18` (bump + notas + publicador). Builds: `rc-instaladores=0`, `rc-terra-linux=0`, `rc-terra-win=0`.
Marcas conferidas DENTRO dos dois pacotes montados. **Falta o aceite na bancada** (captura do tooltip num ponto
antigo conferindo com a medida daquele minuto).
