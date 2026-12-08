# 032 · a segunda câmera que grava (a `USB Video (1)` marcada no admin)

## Resumo executivo

O dono marcou **duas** câmeras na tela de admin (`USB Video (1)` e `Radar de Óleo`) e no bordo
**só o radar está gravando**. Medido: a lista chega e é aplicada (`hd_cameras`, 16:07:03), o
dispositivo da segunda câmera é resolvido (`@device_pnp_…vid_534d…`), mas o catálogo do bordo
(16:11:55) publica a linha dela com **`ligada: false` / `gravando: false`**. Não é o dispositivo e não
é a lista: é o **interruptor**.

## Defeitos (levante)

| # | Defeito | Onde (medido) | Escala |
|---|---------|---------------|--------|
| D1 | `ligar()`/`desligar()` escrevem o desejo **sem nome** → só valem para a câmera `radar`; as outras (`ligada-<slug>.txt`) nunca são escritas → `_garantir_uma()` responde "desligada pelo desejo" e o laço da segunda câmera não sobe | `ground/gravacao_continua.py:391` (`_arquivo_do_desejo`), `:830` (`_sufixo_do_estado`), `:194` | 🟢 CONFIRMED (catálogo do bordo, `ligada: false`) |
| D2 | `aplicar_gravacao_continua` chama só `ligar()`/`desligar()`; `garantir()` (o que percorre as câmeras) nunca é chamado ao aplicar `hd_cameras` | `ground/api.py:1515` e `:1710` | 🟢 CONFIRMED (código) |
| D3 | `cameras_de_gravacao()` devolve o **id do cadastro** e não normaliza o id da câmera do radar para `radar` → o radar tem duas identidades (o laço real `radar` e a linha do catálogo presa no id, sempre `ligada: false`) | `ground/gravacao_continua.py:854` + `resolucao()["camera"]` | 🟢 CONFIRMED (catálogo do radar com `ligada: false` e bloco/pid de pé) |
| D4 | O desligar (se corrigido só no desejo do radar) deixaria a segunda câmera gravando | decorrência de D1 | 🟡 INFERRED |
| D5 | O cartão do HD no admin diz **"parado"** com a gravação em curso: a linha do disco que o bordo publica no retrato não leva o campo `gravando`, e o cartão escolhe o selo exatamente por ele | `ground/saude_do_bordo.py` (`_discos()`) × `admin/admin.js` (`emUso = discosDoBordo.find(d => d.gravando)`) | 🟢 CONFIRMED (retrato de 16:37:49: 33 blocos, último às 13:37:47, selo "parado") |

## Requisitos

- **RF-01** — Ligar a gravação contínua liga **todas** as câmeras que gravam; desligar desliga todas.
- **RF-02** — A câmera escolhida no admin sobe o laço **na hora** (sem esperar a rodada seguinte).
- **RF-03** — A câmera `radar` mantém a identidade `radar` (arquivo sem sufixo, pasta plana) — o
  acervo instalado e o desejo já dado não mudam.
- **RF-04** — A tela (admin e bordo) diz `gravando` / `desligada` **por câmera**.
- **RF-05** — O selo do cartão do HD segue a **medida** do gravador (desejo + laço de pé + bloco
  recente), nunca o desejo sozinho; sem medida, o selo é "parado" (nunca inventado).
- **RN-01** — Nada do que foi gravado é movido ou apagado.
- **RN-02** — Lista vazia continua significando "a instalação decide" (`LECSOR_HD_CAMERAS`).

## Não-objetivos

- O teto, a cota e o disco (029/026) não mudam.
- O lado terra não abre conexão para o bordo (regra do dono).

## Prova

`tests/test-a-segunda-camera-que-grava.py` — prova **vermelha antes** (1 laço com duas câmeras
ligadas) e **verde depois** (2 laços), mais o desligar (0 laços). E
`tests/test-o-selo-do-hd-diz-a-verdade.py` (D5) — **vermelha antes** (5 falhas: o campo `gravando` não
existia na linha do disco) e **verde depois** (8 provas). Regressão
`tools/regressao-0130.py --rapido` sem falhas.

## Estado

**D1–D5 implementados, provados e publicados** (commit `e9ae767` = D1–D4; o D5 no commit desta rodada).
O conserto do D5 é do **bordo** (o retrato é gerado lá): o selo só fica certo no PC de captura com o
app que tem a correção.
