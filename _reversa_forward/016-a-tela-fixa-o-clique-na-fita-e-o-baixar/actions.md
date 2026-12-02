# 016 — Ações (arquivos tocados na rodada 0.49.0)

## Código (o defeito)

| Arquivo | O que mudou |
|---|---|
| `app/app.js` | **`soltar()`** (o clique na fita): não zera mais `S.selecao`/`S.intervalo`; pede o bloco apontado ao bordo (`pedirSeFalta`) e só troca o trecho quando o bloco apontado **já tem bytes** (ou quando nada está tocando). **`desenharTrecho()`** (o "baixar o trecho"): o `href` só existe com o pedido em `estado='enviado'`; sem o arquivo, `aria-disabled` e o rótulo diz o que falta; o rótulo passa a usar `faixaDoBloco` (o tamanho do arquivo que o botão entrega). **`montarPlayer()`**: o clique no "baixar o trecho" sem `href` pede o trecho ao bordo (não é beco sem saída). **`desenharIntervalo()`**: a barra do trecho marcado é renderizada sempre (com dica quando vazia) — o lugar reservado é o que impede a fita de pular. |
| `app/index.html` | `title` da fita: "clique para levar o cursor · arraste para marcar o trecho · o trecho marcado sai no 'limpar'". |
| `fronts/vms.css` | `a.pil` (link-pílula sem `underline`/azul do navegador, `:visited` incluso, `[aria-disabled="true"]` esmaecido) · `.ldd-intervalo{min-height:45px}` + `.ldd-int-vazio`. |

## Provas

| Arquivo | O que mudou |
|---|---|
| `tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py` | **NOVA** (a prova da 016). Semeia 301 blocos (09:00–14:00), marca na fita pelo arrasto, abre o trecho pelo "assistir dali" e mede: tela sem rolagem, fita dentro da janela, geometria que não pula, o clique que não troca nem apaga, o `href` que só nasce com o arquivo em terra e o download 200 + bytes + `Content-Disposition`. |
| `tests/e2e-a-fita-o-cabecalho-e-as-abas-como-o-print.py` | (015) alinhada ao contrato novo: antes de exigir o `href` do baixar, **manda o bordo enviar** o trecho marcado (o pedido vira `enviado` e o arquivo chega no HD de terra). Sem isso a prova mediria o link morto que a rodada veio matar. |
| `tools/regressao-0130.py` | A prova 016 entra na lista (91 → **92 provas**), com o comentário do que ela mede. |

## Artefatos do Reversa

`requirements.md` (as causas medidas) · `roadmap.md` (5 fases, P0/P1/P2) · `actions.md` (este) · `audit.md`
(o que a rodada prova e o que continua GAP) · `.reversa/active-requirements.json` no estágio `sync`.

## Fora do código

Nada do **app de captura (bordo)** — segue congelado até a ida presencial.
