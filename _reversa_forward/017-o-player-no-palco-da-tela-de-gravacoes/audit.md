# 017 — Auditoria da rodada 0.50.0 (o player no palco da tela de Gravações)

**Método:** a prova mede o CÓDIGO PUBLICADO na bancada, com a tela REAL (API local + Chromium) e o trecho
TOCANDO, em dois tamanhos de janela. Nada é declarado pronto sem medida.

## O que a rodada PROVA (MEDIDO 🟢)

| # | O que | Como foi medido | Resultado |
|---|---|---|---|
| 1 | A imagem manda na tela (1366×768) | `getBoundingClientRect` do `<video>` + `videoWidth/Height` (o retângulo do letterbox) | **52,6% da altura da janela** (era 28,6% da caixa = 8,2% da área) 🟢 |
| 2 | A imagem manda na tela (1920×1080) | idem | **66,3% da altura** (era 49,3%) 🟢 |
| 3 | O preto de cada lado ≤ 25% da caixa | geometria da imagem × a caixa | **16,8%** (1366×768) e **11,1%** (1920×1080) — era 32,0% 🟢 |
| 4 | A caixa do vídeo ≥ 320 px | altura medida da caixa | **404 px** (1366×768) e **716 px** (1920×1080) — era 220 px 🟢 |
| 5 | O topo ≤ 120 px | `bottom(#grav-abas) - top(.cabecalho)` | **115 px** (cabeçalho 38 + filtro 41 + abas 36) — era 160 px 🟢 |
| 6 | A tela não rola e a fita fica inteira | `documentElement.scrollHeight <= innerHeight + 1` e `#hd-linha-do-dia.bottom <= innerHeight` | sem rolagem nos dois tamanhos; fita com base em 726 px (768) 🟢 |
| 7 | A barra de reprodução não existe no cartão | `#hd-trecho .barra-trecho`, `.fita-trecho`, `.tempos-trecho` ausentes | nenhum dos três 🟢 |
| 8 | A linha da nota saiu | texto de `#hd-trecho .estado-trecho` sem "guardad(o)" | vazio no trecho pronto 🟢 |
| 9 | Os 5 comandos do palco existem UMA vez cada | contagem por prefixo dos rótulos dentro de `#hd-trecho` | `{'❚❚':1,'−10 s':1,'+10 s':1,'🔊':1,'⛶ tela cheia':1,'baixar o trecho (1 min)':1,'← voltar para a lista':1}` 🟢 |
| 10 | As duas colunas laterais existem | 2 × `.controles-laterais` com caixa > 0 | esquerda e direita, 182 px de sobra de cada lado 🟢 |
| 11 | Nenhum botão cobre a imagem | `getBoundingClientRect` de CADA botão × o retângulo da imagem | nenhuma interseção nos dois tamanhos 🟢 |
| 12 | O trecho marcado continua funcionando | o player abriu no trecho marcado (`S.tocando` + o `<h2>`) e o "baixar o trecho" respondeu **200** | 🟢 |
| 13 | A régua da fita NÃO saiu | `#ldd-regua` presente | 🟢 (R2: afinar a fita ≠ esconder a fita) |
| 14 | Sem erro de JS na jornada inteira | `pageerror` no Chromium, dois tamanhos | nenhum 🟢 |
| 15 | Prova VERMELHA antes | a mesma prova contra o código de hoje (`git stash` das duas fontes) | **14 falhas** (imagem 28,6%/49,3%, a barra e a nota no cartão, o topo 160, sem as colunas) 🟢 |
| 16 | A regressão inteira | `python tools/regressao-0130.py` | **TUDO VERDE (93 provas)** — 92 → 93 🟢 |
| 17 | O front publicado é o construído | `VERSION` da VPS + os marcadores no código servido + `/api/saude` 200 | 0.50.0 `active`, 9 marcadores 🟢 |

## Provas ALINHADAS ao contrato novo (todas mediam o rodapé que saiu)

* `tests/e2e-a-tela-de-gravacoes-igual-ao-mockup.py` (013) — media a barra de reprodução no cartão
  (`−10 s`, `+10 s`, `progresso`, `tempos`, `volume`) e a linha da nota; passa a medir as **colunas laterais**,
  a **ausência** da barra e a **ausência** da nota.
* `tests/e2e-trecho-que-chega-depois.py` (007) — esperava o texto "guardado no lado terra" para saber que o
  trecho chegou; passa a medir o **sinal observável**: o `<a>` do "baixar o trecho" ganhando `href`.
* `tests/e2e-a-tela-de-gravacoes-como-o-dono-pediu.py` (014) — media a pausa "NA BARRA" e os rótulos no
  **cabeçalho**; passa a medir a pausa como PRIMEIRO controle da **coluna da esquerda** e os rótulos na
  **coluna da direita**, com o chapéu **só com o título**.

## GAP (assumido, não é sucesso)

* **A janela do dono.** As fases 1–4 provam a geometria na BANCADA (Chromium, janelas exatas). A rodada só
  fecha com o dono abrindo a tela de Gravações no navegador dele — é a Fase 5 do plano (P1) e está **aberta**.
* **O fixture da prova.** A prova usa um vídeo 16:9 gerado (1280×720) porque é o que prova o `object-fit:contain`
  com números redondos. Câmeras com outra proporção (a FLIR, o radar) mudam as sobras laterais — a regra
  (`.estreito` < 120 px) cobre os extremos, mas **não foi medida** com a imagem real do barco.
* **A janela estreita.** O recuo `.estreito` (a faixa translúcida sobre a base da imagem) está **declarado e
  implementado**, mas **não é medido** por nenhuma prova desta rodada.
* **O banco real do dono.** A bancada usa um banco semeado (241 blocos em volta do horário atual). A tela dele
  tem os blocos reais, os 16 pedidos em `erro` por falta de SPS/PPS (anteriores à 0.32.0) e as câmeras dele —
  nada disso foi tocado, mas nada disso foi medido nesta rodada.
* **O bordo.** O app de captura segue **congelado** até a ida presencial (build novo + pen drive). A 017 é
  **só o lado terra**.

## Riscos que NÃO se confirmaram

* **R1 — as provas antigas quebrarem:** confirmado e tratado. Três quebraram (013, 007, 014) exatamente como o
  plano previu; foram alinhadas e a regressão fechou **93/93**.
* **R2 — "afinar a fita" virar "esconder a fita":** não aconteceu. A fita perdeu 32 px de padding/margem mas
  mantém o campo, a régua minuto a minuto, o trecho marcado e o `#ldd-intervalo` inteiro — e a prova mede a
  régua presente.
* **R3 — 16:9 em janela larga nunca fica sem preto:** aceito. O alvo era ≤ 25% de cada lado; medido 16,8%/11,1%.
