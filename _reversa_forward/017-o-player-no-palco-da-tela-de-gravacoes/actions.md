# 017 — Ações (arquivos tocados na rodada 0.50.0)

## Código (a tela)

| Arquivo | O que mudou |
|---|---|
| `app/app.js` | **`montarPlayer()`**: a barra de reprodução sai do rodapé (e com ela o `<input range>` do progresso, os tempos `00:00:12 / 00:00:59` e o `fmtT`); nascem as **duas colunas laterais** (`.controles-laterais.esq` com play/−10 s/+10 s/volume e `.dir` com tela cheia/baixar o trecho/voltar) e o chapéu fica **só com o título**; o `<div>`s vazios do estado/ações não gastam o `gap`. **`ajustarLaterais()`** (nova): mede a sobra do letterbox e publica `--barra-lateral` + a classe `estreito` (< 120 px), chamada na entrada do trecho, no `resize` e nos eventos de metadata do `<video>` (`pintarBarra` virou a medida das colunas). **`pintaEstadoDoTrecho()`**: o estado do trecho **pronto** fica **vazio** (a nota "guardado no lado terra … o streaming só se mantém enquanto você está acompanhando" saiu da tela); o aviso fica só quando o trecho ainda não está no ar. O rótulo do baixar continua dizendo o tamanho ("(1 min)/aguardando o barco"). |
| `fronts/vms.css` | **Bloco 017**: `.duplo-video{position:relative}` + `.controles-laterais` (coluna nas laterais, `width:var(--barra-lateral)`, `z-index:3`; rótulo que quebra em vez de vazar); `.duplo-video.estreito` (recuo: faixa translúcida sobre a base da imagem); `#hd-trecho .estado-trecho:empty`/`.acoes-trecho:empty{display:none}` (não gastam o `gap`); `#hd-trecho.palco-do-trecho{gap:8px}`. **Fita**: `.linha-do-dia` (padding/margens), `.ldd-cabecalho`, `.ldd-campo{height:30px}`, `.ldd-intervalo{min-height:30px}` — 168 → 136 px. **Topo**: título+subtítulo na mesma linha (o `.cabecalho > div:first-child` vira flex), `.cabecalho{padding:6px 18px 4px}`, `.faixa-hd`/`.abas-gravacoes` mais juntos — 160 → 115 px. Tudo escopado em `body[data-tela="gravacoes"]` (as outras telas não mudam). |
| `app/index.html` | **Nada** — o HTML do cartão não mudou: as colunas nascem no `montarPlayer()` e o `#sub-tela` continua no lugar (só o CSS o põe na mesma linha do título). |

## Provas

| Arquivo | O que mudou |
|---|---|
| `tests/e2e-o-player-no-palco-da-tela-de-gravacoes.py` | **NOVA** (a prova da 017). Sobe a API local + Chromium, semeia 241 blocos **em volta do horário atual** (`agora ± 120 min`), marca o trecho **arrastando na fita**, abre pelo "assistir dali", o bordo manda os trechos, e mede em **1366×768 e 1920×1080**: a imagem ≥ 50%/55% da altura, o preto ≤ 25% de cada lado, a caixa ≥ 320 px, o topo ≤ 120 px, a tela sem rolagem, a fita inteira, a barra e a nota **fora** do cartão, os 5 comandos **uma vez cada** (+ play/pausa e volume), as duas colunas, **nenhum botão sobre a imagem**, o trecho marcado abrindo e o "baixar o trecho" respondendo **200**. |
| `tools/regressao-0130.py` | A prova 017 entra na lista (92 → **93 provas**), com o comentário do que ela mede e os números do vermelho/verde. |

## Artefatos do Reversa

`requirements.md` (as medidas da 0.49.0 e o caso do dono) · `roadmap.md` (5 fases, P0/P1/P2) · `actions.md`
(este) · `audit.md` (o que a rodada prova e o que continua GAP — na fase de auditoria) ·
`.reversa/active-requirements.json` no estágio `sync`.

## Fora do código

Nada do **app de captura (bordo)** — segue congelado até a ida presencial.
