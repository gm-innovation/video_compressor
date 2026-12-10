# 050 — a renovação da tela da embarcação (UI/UX)

**Rodada:** 050 · **Versão:** sem bump (`desktop/package.json` segue **0.66.0** — o dono proibiu release antes do
teste dele) · **Data:** 10/12/2026

## O pedido (verbatim)

> *"a tela de detalhes da embarcação está bem bagunçada e alguns elementos espremidos, precisa criar um plano de
> renovação de UI/UX"*

e, depois de ver o mockup, duas emendas no mesmo dia:

> *"o bloco de gravação precisa também de quantidade de espaço utilizado, não apenas percentual"*
> *"nas câmeras poderia poder abrir um player para eu testar, ao invés de eu precisar abrir o monitoramento da
> frota para ver ao vivo"*

## O defeito, MEDIDO antes de qualquer linha (`scratch/mede-050-detalhe.py`)

Janela 1440×900, área útil do conteúdo **1224 px**, embarcação real (`bancada`: foto + retrato de saúde + 7
câmeras):

| medida | valor medido |
|---|---|
| cartão completo | **1188 × 2136 px** |
| filhos diretos | **12**, todos irmãos, **nenhuma `<h3>`/seção** em nenhum ponto |
| grade de câmeras | **1140 px = 53% do cartão** |
| botão "editar embarcação" | **1156 px (100% da linha)** |
| linha com botão + nota espremida | **379 px + 379 px (33% + 33%) em 34 px de altura** — frase cortada |
| outros botões soltos | 573 px (50%), 155 px, 136 px |

## O que a rodada entrega

1. **Cabeçalho** (`.cab-emb`): foto **96 px** · nome + selo de saúde · linha de meta (câmeras, no ar, ativas,
   envios mortos, versão do app, licença) · **"editar embarcação" à direita** (secundário, 137 px).
2. **Cinco seções com título** (`section.bloco-emb[data-secao]` + `h3`): **Transmissão · Gravação · HD do radar ·
   Câmeras · Saúde do PC de captura · Licença do PC de captura**.
3. **Linhas de ação em colunas fixas** (`240 · controle · explicação`): a explicação vive na própria coluna, abaixo
   do controle — acabou o "33% botão + 33% nota" com 34 px.
4. **Bloco de gravação com QUANTIDADE** (emenda): faixa de **três números em GB** — usado pela gravação (com cota e
   %), livre no disco do radar (com total e usado) e o estado real da gravação contínua, cada um com barra.
5. **Câmeras recolhíveis** (`details.cam`): a linha de cima (nome, fluxo, selos, qualidade, **"▶ testar ao vivo"**)
   fica sempre visível; os ajustes (teto, qualidade, tipo, desligar, remover) abrem ali mesmo; **"expandir todos"**
   / **"recolher todos"** no cabeçalho da seção.
6. **Player ao vivo DENTRO da tela** (emenda): `<dialog class="janela-ao-vivo">` de 860 px, com o vídeo, o aviso
   *"aguardando o bordo ligar esta câmera…"* e **"parar e fechar"** (que encerra a sessão). Reusa
   `ligarCameraNoAdmin` / `pararCameraNoAdmin` / `window.Video.ligar` — os mesmos do Monitoramento da frota.
7. **Hierarquia dos botões**: primário (marca) · secundário (`sec`) · perigo (`perigo`, para "desligar a gravação").

## O que NÃO muda (e por quê)

- **Servidor, banco e bordo**: nenhuma rota, coluna ou chave nova. Os GB e o player usam o que já existe
  (`hd_radar_bytes` + `hd_escolha_cota_gb` em `ground/api.py:2143`, `discos[].bytes/cota_gb` no retrato;
  `SESSAO_AO_VIVO` + `/api/transmissao/iniciar|encerrar|batimento`).
- **Nenhum controle removido**: tudo o que existia continua na tela — o que era parede de campos virou corpo
  recolhível.
- **O teto por câmera** continua no cartão de cada câmera (decisão do dono, 09/12/2026).

## Contrato (SPEC ↔ CODE ↔ TEST)

| contrato | código | prova |
|---|---|---|
| cabeçalho + 5 seções, sem 12 irmãos | `cartaoCompletoDaEmbarcacao` (`blocoDaEmbarcacao`) | A |
| linhas `240 · controle · explicação` | `linhaDeAcao` + `.linha-acao` no CSS | C |
| GB da gravação | `faixaDaGravacao` | D |
| câmeras `<details>` recolhidas | `cartaoDaCamera` (summary + `.cam-corpo`) | E, F |
| player na própria tela | `abrirPlayerAoVivo` | G |
| "editar" no cabeçalho, form abaixo | `acoesDoTopo` + `zonaDoForm` | H |
| nada espremido/estourando | `fronts/admin.css` (bloco 050) | B |

## Riscos registrados

- **O player abre e não há imagem** (o bordo só transmite com alguém assistindo) → a janela diz *"aguardando o bordo
  ligar esta câmera…"*, nunca tela preta muda; relê a árvore a cada 4 s e liga sozinha quando a câmera sobe.
- **`refazerCartao` / `recarregarCartaoDaEmbarcacao` redesenham** → o estado `open` das câmeras é preservado.
- **A seção Gravação ainda carrega o painel do HD antigo (326 px)** — não foi reescrito nesta rodada; é o maior
  bloco restante e o próximo candidato a refinamento, se o dono quiser.
