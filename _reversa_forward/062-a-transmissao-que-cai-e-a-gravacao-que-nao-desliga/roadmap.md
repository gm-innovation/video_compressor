# 062 — Roadmap

## O que a medição provou e o que cada defeito exige

| # | Defeito (o que o dono viu) | Prova | Onde muda |
|---|---|---|---|
| 1 | "informando que **não tem ninguém assistindo**" — o motivo genérico escondia a causa | `ground/api.py:898` (antes) e o caso 4 do `tests/test-062-*.py` **vermelho** | **FEITO:** `ground/api.py` (`_desejo_das_cameras`) — o motivo passa a nomear a última sessão encerrada |
| 2 | "se sair da tela > 60 s desliga **e** se bater o tempo também para" (D1) | casos 1–3 do `tests/test-062-*.py` — **já verdes** | nada a mudar: a regra já dispara e já nomeia qual das duas foi (provado) |
| 3 | "**para de transmitir**" — a câmera do gravador e o envio disputam o `dshow` | `ground/gravacao_continua.py:224-248` (`dono_da_camera`: a câmera do gravador DE PÉ tem de fazer o vivo ler o **relé**); o bordo reporta `envios_mortos` com *"a camera nao abriu: em uso por outro envio"* | **Fase 4** — a medir no PC de captura (a quebra é regressão: já funcionou, commit `bd1a8a6`) |
| 4 | o painel do admin escreve "no ar" com a tela preta | `admin/admin.js:4584-4590` (escrevia o aviso **antes** de qualquer quadro) | **FEITO:** `admin/admin.js` — o aviso só vira "no ar" no evento `playing` do vídeo; antes diz "conectando…" |

## Fases

- **Fase 1 — Medição.** FEITO o que o terra mede (o ciclo da sessão, o `motivo` real de cada encerramento,
  o `segundos_max = 900`). FALTA a medição no PC de captura (quem segura o `dshow` de cada câmera).
- **Fase 2 — Testes.** FEITO: `tests/test-062-a-transmissao-que-cai-e-a-gravacao-que-nao-desliga.py`
  (4 casos; o 1–3 já verdes, o 4 era o defeito).
- **Fase 3 — Núcleo.** FEITO: item 1 (o motivo real) e item 4 (o painel só diz "no ar" depois do 1º quadro).
- **Fase 4 — Integração.** ABERTO: o envio ler o relé da câmera do gravador (item 3) — depende do que a
  Fase 1 medir no bordo.
- **Fase 5 — Polimento.** ABERTO: os textos, a prova visual e o fecho do Reversa (`audit` → `sync`), **sem
  bump/release** até o teste do dono.

## Regressão encontrada (não é desta rodada)

`tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` **já falhava no HEAD** (conferido com
`git stash` da mudança): `"mas uma CAMERA COMUM e' RECUSADA (403) — o limite e' de tipo, nao de papel"`.
Vermelho anterior à 062; fica registrado para virar rodada própria.
