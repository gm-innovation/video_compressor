# 037 — audit (SPEC ↔ CODE ↔ TEST)

**Rodada:** 0.66.0 · **Prova:** `tests/test-o-nome-da-camera-e-a-agulha.py` (tela real: Chromium + API local + SQLite, 2 câmeras com `camera_rotulo` e 241 blocos cada).

## 1. Matriz SPEC ↔ CODE ↔ TEST

| Requisito | Onde (CODE) | Prova (TEST) | Escala |
|-----------|-------------|--------------|--------|
| RF-01 — a opção mostra o NOME do catálogo; o VALOR continua o tipo | `app/app.js` — `nomeDoCatalogo()` + `preencherSeletorDeCamera` | A: `a opcao da camera mostra o ROTULO do catalogo (li: 'USB Video (1)')` + `o VALOR da opcao continua o TIPO` | 🟢 CONFIRMED |
| RF-02 — o mesmo nome da lista (uma fonte só) | `app/app.js` — `nomeDoCatalogo` lê `resumo.camera_rotulo` (a fonte do `rotuloDe`) | A: `e o mesmo para o radar (li: 'Radar de oleo')` | 🟢 CONFIRMED |
| RN-02 — a tela nunca mostra o id do dispositivo | (o `textContent` deixa de cair no `\|\| k`) | A: `nenhuma opcao mostra o id do dispositivo` | 🟢 CONFIRMED |
| RF-03 / RN-03 — a agulha da fita MEDIDA (B1 e B2) | `app/app.js` — `agulhaDoVideo` / `S.agulhaDoUsuario` (021) | B1/B2 (abaixo) | 🟢 CONFIRMED |

## 2. A prova VERMELHA (o código de 0.65.0, sem a 037)

`git stash push -- app/app.js` (só o `app.js` de antes da 037) → `rc=1`, **2 FALHAS**:

```
FALHA a opcao da camera mostra o ROTULO do catalogo (li: 'usb-video-1')
FALHA e o mesmo para o radar (li: 'Radar de óleo')
```

O seletor lia o **TIPO** (`NOMES_DE_TIPO[k] || k`): `usb-video-1` cru (era o id do dispositivo no bordo real)
e o `Radar de óleo` do mapa, não o `camera_rotulo` do catálogo. Com o fix: `rc=0`, **TUDO VERDE**. De volta ao
fix: `rc=0`. Saídas: `scratch/037-{verde,vermelho,verde2}.txt`.

## 3. A MEDIÇÃO DA AGULHA (o que era "não medido")

Regra dura do repo: **sem medida, a jornada é "NÃO MEDIDA" — nunca "OK"**. A agulha foi medida na tela real,
com o trecho aberto e o `<video>` tocando:

```
MEDICAO DA AGULHA: {"B1_desvio_max_s": 0, "B1_curso_s": 0, "B2_video_s": 4.662, "B2_agulha_s": 3.727}
```

- **B1 — a agulha do usuário (o que o dono chamou de "instável"):** um clique na fita põe a agulha na mão do
  usuário (`S.agulhaDoUsuario=true`, medido) e a tira do bloco do filme (540,0 → 552,0 min, medido); em 20
  amostras (4 s) o **desvio máximo foi 0,000 s** — o filme **não** a puxa de volta.
- **B2 — a agulha do filme (o desenho):** com o `<video>` tocando (avançou **4,662 s**), a agulha avançou
  **3,727 s** — acompanha o vídeo. (Só se mede quando o `<video>` realmente toca; sem tocar, a medida sai
  "NÃO MEDIDA".)

**Ressalva honesta:** a medida é a do NAVEGADOR da prova (Chromium headless). O dono ainda não mediu na tela
dele — a 025/035 pararam no login do cliente, e o assistente não digita senha nem a pede em chat.

## 4. Deploy e publicação

- VPS `187.127.60.250:8085` — `app/app.js` em `/opt/pipeline/app/app/` (md5 conferido, `/app/` 200).
- Bump 0.65.0 → 0.66.0 (`tools/_tmp_037_bump.py`); release v0.66.0 (`publicar-releases.sh`).

## 5. Limites (o que a prova NÃO cobre)

- O id `cam-device-pnp-…` **no catálogo** do bordo (a origem, em `ground/varredura_do_bordo.py`) não muda: o
  app passou a **preferir** o `camera_rotulo`. Se o bordo publicar só o id (sem `camera_rotulo`), o seletor
  volta a mostrar o tipo — o conserto de fonte é do lado do bordo, noutra rodada.
- A agulha medida é a do navegador da prova, não a do dono.
