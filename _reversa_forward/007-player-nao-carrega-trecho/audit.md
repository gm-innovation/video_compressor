# Audit — 007: o player não carrega o trecho que chega DEPOIS

**Rodada 0.40.0** · **Data:** 01/12/2026 · **Método:** Reversa (requirements → clarify → plan → to-do →
coding → audit → sync). **Entrada:** print do dono (`image_5c890b.png`) + *"o player não está funcionando"*.

## 1. O defeito, medido (não inferido) — 🟢 CONFIRMED

Print do dono: `Reprodução do trecho · 01/12/2026 00:57:00`, **▶ 0:00**, sem imagem, com o texto *"trecho
completo em terra · 10,7 MB — guardado no lado terra"*.

- O **pedido real** é `e49825ba4b2d316d` (`bloco-20261201-005700.mp4`): **criado 10:46:37, pronto 10:46:43**
  — **exatamente** o instante do print. O bloco tem **11 235 870 B** e **é tocável** (servido em terra, no
  Chrome: 59,99 s, frame renderiza).
- **Reproduzido em bancada** com o bloco real + banco real, no Chrome (`repro-pedido-tardio.py`): clicar num
  bloco **sem bytes** → `<video>` montado com `/api/hd/tocar?id=…&q=0` → **`MEDIA_ELEMENT_ERROR: Format
  error` (código 4)**, `readyState 0`, `duration NaN`.
- **Medição negativa (o que NÃO é):** o mesmo bloco, já em terra, **toca**; e a jornada
  Gravações → Visualizar → Gravações pausa/retoma certo (a 006 está de pé em produção). O codec **não** é a
  causa do print (o 4:2:2 renderiza no Chrome) — é um defeito **separado**, encontrado na mesma jornada.

## 2. Cadeia — 🟢 CONFIRMED

| SPEC | CODE | TEST |
|------|------|------|
| RF-01/02/03 — o trecho que chega depois toca sozinho | `app/app.js` (`trechoTemBytes`, `desenharTrecho`, `pintaEstadoDoTrecho`) | `tests/e2e-trecho-que-chega-depois.py` |
| RF-04 — o `<video>` em erro se recupera | `app/app.js` (`TENTATIVAS`/`MAX_TENTATIVAS`, `urlDoTrecho` com `&t=`) | `tests/e2e-player-se-recupera-do-erro.py` |
| RF-05 — o endpoint não serve 0 byte | `ground/api.py` (`409 {estado: 'pedindo'}`) | `tests/test-tocar-sem-bytes.py` |
| RF-06 — o gravador grava 4:2:0 | `ground/gravacao_continua.py` (`-pix_fmt yuv420p`, 2 ramos) | `tests/test-bloco-em-4-2-0.py` |

**Rede de caracterização:** nenhum comportamento anterior foi afetado — a suíte COMPLETA (75 provas) fecha
verde, incluindo as provas da 006 (`e2e-o-player-nao-vaza-de-tela.py`), da 005 (emenda sem travar) e da 004
(fita contínua).

## 3. Prova vermelha → verde

- **Vermelha:** com o `app/app.js` **antigo** (`git checkout`), a prova nova acusa **6 falhas** — o defeito do
  dono reproduzido fielmente (o `<video>` não se recupera e o trecho não toca).
- **Verde:** com a correção, `e2e-trecho-que-chega-depois.py` **10/10**; a recuperação **4/4**; o endpoint
  **5/5**; o gravador **5/5**.

## 4. Regressão

`tools/regressao-0130.py` (RODADA 0.40.0) — **TUDO VERDE (75 provas)**, `EXIT=0`.

## 5. Riscos e limites honestos

- **Os blocos JÁ gravados** (4:2:2) continuam 4:2:2 — o player toca (Chrome), mas **Firefox/Safari** podem
  não decodificar os antigos. Os **novos** já saem 4:2:0. Não há re-encode em lote (custo).
- **A montagem do `<video>` sem bytes** era a causa do print; a correção **não** muda o `enviar`/`comprimir` do
  bordo (Fase 4 só fixa o pixel format do encoder).
- **Falta a prova de campo:** instalar no PC de captura (inclusive a 0.39.0, ainda pendente) para ver a
  emenda e o trecho tardio fora da bancada.
- **Lacuna aberta (L-03):** arquivo único no bordo — fora de escopo (a contiguidade é de **leitura**).

## 6. Escala

🟢 **CONFIRMED** — causa medida com o dado real, cadeia SPEC↔CODE↔TEST fechada, prova vermelha registrada,
regressão completa verde, deploy e release publicados.
