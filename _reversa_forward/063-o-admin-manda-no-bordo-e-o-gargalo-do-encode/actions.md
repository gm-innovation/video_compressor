# 063 — Ações (o to-do)

Cada linha termina no checkbox do Reversa. As chaves fecham na ordem; nenhum `[X]` antes de a prova entrar.

| ID | Ação | Onde | Fase | Prio | Feito |
|---|---|---|---|---|---|
| T001 | Medir o teto do bordo: quantos `ffmpeg` 1280x720@30 o N5095 aguenta em `libx264` e em `h264_qsv` antes de o fps de cada fluxo cair | bordo `DESKTOP-78DSH57` | 1 | P0 | [ ] |
| T002 | Medir a combinação real do produto (1 gravador + N envios) com o `cpu_pct` por combinação | bordo | 1 | P0 | [ ] |
| T003 | Medir o `qsv` no mesmo TAMANHO (ajustando o bitrate) — o SSIM no mesmo arquivo, não no mesmo alvo | bordo | 1 | P1 | [ ] |
| T004 | Somar `fps` e `resolucao` a `CHAVES_DE_CONFIG` com a faixa do produto validada na borda (fps 1–30; 640x480/1280x720/1920x1080) | `ground/api.py:1365` | 2 | P0 | [X] |
| T005 | `aplicar_config_local` grava `fps`/`resolucao` no cadastro da câmera desta máquina e devolve a prova | `ground/api.py:1823` | 2 | P0 | [X] |
| T006 | `perfil()` passa a ler o cadastro do admin; o ambiente vira só o padrão de fábrica | `ground/gravacao_continua.py` | 2 | P0 | [X] |
| T007 | O envio ao vivo usa o `fps`/`resolucao` publicados, não o "30" fixo do pedido | `ground/api.py:6025` | 2 | P1 | [X] |
| T008 | A tela do admin: os campos de fps e de resolução por câmera + "aplicado em <máquina> em <data>" | `admin/admin.js` | 2 | P1 | [X] |
| T009 | O teste no padrão da suíte: publicar → aplicar → a prova no `config_aplicada_bordo` | `tests/` | 2 | P2 | [X] |
| T010 | O teto de streams simultâneos por bordo: acima dele, RECUSAR o envio novo com o motivo | `ground/api.py` + `ground/ingestao.py` | 3 | P0 | [ ] |
| T011 | A prioridade explícita: a gravação (HD) na frente do envio ao vivo extra | `ground/` | 3 | P0 | [ ] |
| T012 | Avisar no admin quando a recusa por carga acontecer | `admin/` | 3 | P1 | [ ] |
| T013 | `h264_qsv` no gravador, com fallback automático para `libx264` e o motivo registrado | `ground/gravacao_continua.py:1488` | 4 | P0 | [X] |
| T014 | `h264_qsv` no envio ao vivo, com o mesmo fallback | `ground/ingestao.py:189` | 4 | P0 | [X] |
| T015 | A prova antes/depois (CPU **e** SSIM) no mesmo cenário, com a imagem CRUA | bordo + `tests/` | 4 | P0 | [ ] |
| T016 | `-c:v copy` no vivo quando o perfil pedido é o mesmo que o gravador publica no relé | `ground/ingestao.py` | 4 | P1 | [ ] |
| T017 | A suíte da 063 verde **e** a suíte da 062 sem regressão | `tests/` | 5 | P0 | [ ] |
| T018 | A ida-e-volta: instalar o novo → conferir → **voltar para o 0.67.0** → conferir que o bordo grava e transmite | bordo | 5 | P0 | [ ] |
| T019 | O `audit` → `sync` da rodada | Reversa | 5 | P0 | [ ] |
| T020 | A release (bump + nota) e a instalação no bordo | `tools/publicar-releases.py` | 5 | P1 | [ ] |
