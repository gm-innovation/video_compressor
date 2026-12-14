# 060 — as ações (actions)

Cada ação com a PROVA e o estado. `( )` a fazer · `(x)` feito · `(v)` verificado por ferramenta.

## Ato 1 — a medida do esquema `(v)`
- `(v)` **45 tabelas** (medido): 18 com dono direto (`saude_bordo` 44.657 linhas, `hd_pedidos` 1.066,
  `ordens_do_bordo` 932, `transmissoes` 465) + 27 sem coluna de dono (a maioria por FK); **2 sem dono nenhum**
  (`anuncios_recebidos` 9.814, `inventario_cameras` 1).
- Prova: `scratch/prova-isolamento.py` rodado na VPS → `/tmp/prova-isolamento.py`.

## Ato 2 — a medida do runtime `(v)`
- `(v)` um processo (`pipeline-api` systemd), um banco (WAL), um `mediamtx` (`all_others`), um destino de repasse, mídia plana (11 G).
- `(v)` **o banco é parametrizado**: `LECSOR_BANCO` (`ferramentas.py:26,47`).
- `(v)` **a porta/bind são parametrizados**: `sys.argv` + `LECSOR_BIND` (`api.py:8674`).
- `(v)` **a mídia é parametrizada**: `LECSOR_GRAVACOES_DIR` (`gravacao.py:39`), `LECSOR_HD_DIR` (`gravacao_continua.py:720`).
- `(v)` **o que NÃO é parametrizado**: portas WebRTC/HLS/API do mediamtx (`api.py:153`), o destino do repasse
  (`repasse.py:118`), e o roteamento (um `host:8085`).

## Ato 3 — o veredito `(v)`
- `(v)` **É possível isolar por cliente** — instância própria (banco/porta/mídia) sobe **sem mudar código**.
- `(v)` falta: vídeo (mediamtx+destino), dono nas 2 tabelas, roteamento por cliente.
- Prova: este `requirements.md` + `roadmap.md`, com `arquivo:linha` em cada fato.

## Ato 4 — o Reversa aberto `(v)`
- `(v)` `requirements.md`, `roadmap.md`, `clarify.md` criados em `_reversa_forward/060-isolamento-por-cliente/`.
- `( )` registrar `060` no `.reversa/active-requirements.json` — **só com o "aprovado"**.

## Ato 5 — a decisão do dono `( )`
- `( )` **[DUVIDA 1]** isolar por cliente ou por embarcação?
- `( )` o **"aprovado"** para virar as Fases 1-4 em código.
