# 053 — roadmap

| # | passo | onde | prova |
|---|---|---|---|
| R1 | medir o que existe | código | `/iniciar` recusa o observador (403, `api.py:6568`); os botões existem desde a 043 e o `abrirObservador()` os esconde (`app.js:124`); o ▶ do quadro o observador vê e leva 403 |
| R2 | o servidor aceita o observador | `ground/api.py` | `eh_observador` + `quem='observador'` |
| R3 | e o limite de TIPO vira checagem | `ground/api.py` | `pode_o_observador_ver` no `/iniciar` (o `pode_ver_camera` sozinho não segurava: para ele é "tudo") |
| R4 | os botões ficam | `app/app.js` | `:90-92` mostra para cliente+observador; `abrirObservador()` não esconde |
| R5 | o escopo do clique = as marcadas | `app/app.js` | `embarcacoesDaConsulta()` no `ligarTodasAsCameras` |
| R6 | a tela DIZ o limite | `app/app.js` | subtítulo, chip e `title` dos botões |
| R7 | provar (tela) | `tests/e2e-ligar-todas-no-observador.py` | 13 checagens |
| R8 | provar (servidor) | `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` | 31 checagens |
| R9 | prova vermelha | `git stash` de `app.js`+`api.py` | e2e **4** falhas nomeadas · aovivo **4** falhas nomeadas |
| R10 | regressão + deploy + Reversa + vault | VPS | P0–P2 |

**P0 = R1–R9. P1 = R10 (deploy do servidor e da tela). P2 = teto por clique (só se o dono quiser).**
