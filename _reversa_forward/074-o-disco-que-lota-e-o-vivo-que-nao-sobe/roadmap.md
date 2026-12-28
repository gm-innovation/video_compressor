# 074 — roadmap (fases com prioridade dentro de cada fase)

Base: `main` = `e572a10` (0.87.3). Aceite **na máquina real** (PC de captura `DESKTOP-78DSH57`), sem "corrigido" por
deploy. Nada de código de produção antes do `aprovado` do dono (checkpoint em `actions.md` T000).

## Fase 1 — A régua é o TOTAL e o disco avisa antes de lotar (P0)

**P0** — Cota pelo total: `Σ bytes` de todas as câmeras sob a pasta escolhida contra a cota do admin; `manter_anel`
apaga pela régua total (C1, RN-01). Painel do bordo e admin mostram **total × cota** (o por-câmera vira detalhe).
**P0** — Alerta de disco por faixas (90% / 97%) nomeando o que ocupa — cota, acervo abandonado, fora da cota (C3,
RN-03). **P1** — O anel apaga no mesmo passo até o alvo caber (ritmo de escrita), nunca um bloco por chamada.
**P2** — Texto do painel explicando a régua em linguagem simples.

## Fase 2 — O acervo que fica para trás (P0)

**P0** — Toda pasta de gravação que a instalação já usou é conhecida e conferida no boot: migra (como já faz com a
pasta ≤0.34.0) **ou** registra e alerta com **tamanho + caminho** na tela do bordo e no admin, até o dono decidir
(C2, RN-02). **P1** — Expurgo só por decisão declarada (no bordo ou no admin), com registro (quem, quando, quanto).
**P2** — Histórico das pastas já usadas (o dono consegue ver de onde o acervo veio).

## Fase 3 — Freio, erro nomeado e o destino que falha (P0)

**P0** — Saída precoce do ffmpeg vira **falha declarada** com o motivo lido do erro (disco cheio, SRT recusando) e
backoff crescente entre tentativas, com contador visível (C4, RN-04). **P0** — O `tee` declara **por destino**; a
gravação local não morre por causa do relé. **P1** — Fragmento < limiar não conta como bloco no catálogo (o que
produziu 24.012 fragmentos não aparece como 24.012 blocos nas telas). **P2** — Botão/rota de "reerguer o gravador"
sem reiniciar o app.

## Fase 4 — `/api/bordo` em tempo de tela (P0)

**P0** — Uma varredura por requisição, compartilhada por `_processos_do_bordo` / `_gravacao_do_bordo` /
`_gravacoes_do_bordo` (hoje 3 `resumo()` = 12 `blocos()` com 2 câmeras) (C5, RN-05). **P0** — Uma varredura por
câmera no `resumo()` (hoje 4 `blocos()`), com o `indice()` reaproveitando a lista já lida. **P1** — Cache curto por
rodada (o painel do bordo consulta a cada segundo). **P2** — Medição no próprio painel ("esta resposta levou X s").

## Fase 5 — O IDLO: a grade só pede o que existe (P1)

**P0** — A grade do terra lê as **publicadas** da varredura do bordo e só pede câmera que existe e está publicada
(C7, RN-07). **P0** — Divergência de ID aparece **nomeada na tela do terra** antes do timer (o agente já a declara,
`agente_de_ordens.py:392-430`). **P1** — "conectando" só conta sessão com **vivo medido** no mediamtx (C8).
**P2** — Limpar do cadastro do terra as câmeras de outra máquina/identidades antigas (o dono viu a mistura).

## Fase 6 — Provas, aceite e release (P0)

**P0** — Prova **vermelha** de cada defeito (C1…C8) antes do fix e **verde** depois, com acervo grande simulado para
o C5 e disco cheio simulado para o C3/C4 (`tests/test-089-…` em diante). **P0** — Prova de que a **0.74.0** tinha o
"Sems medidas de saúde ainda" e o `main` não (evidência do git + prova do `test-088`). **P0** — Regressões da 073
(`test-083`…`test-088`) sem quebra. **P1** — Aceite na máquina real com as duas câmeras gravando, painel sem
"conferindo…" eterno, cota total conferindo com o disco e simulação de disco enchendo. **P2** — Release no GitHub só
depois do aceite, com o registro do id e dos tamanhos (nunca instalador solto).


## Fase 7 (P0, adendo aprovado 28/12/2026) — o QuickSync que caiu por timeout de sonda
- **T7.1** `_qsv_funciona()` com retry + backoff; timeout não decide; indisponível só com erro real repetido
  nomeado no log. **T7.2** `resondar_antes_de_recusar()` no `ao_vivo` **antes** do retorno de recusa por
  teto. **T7.3** `estado_do_encode()` no `/api/bordo` + linha no painel (`data-encoder`); a recusa declara
  encoder/motivo/teto. **T7.4** prova `test-092` (vermelho na base: timeout na 1ª tentativa derruba o teto
  para 2; verde: teto volta a 6 com o QuickSync). **Aceite** na bancada com as 3 fontes + gravação.

## Fase 3 (P0) — o gravador com freio (28/12/2026)
- **T3.1** freio com backoff no laco do gravador (morreu < 30 s = subida doente). **T3.2** motivo NOMEADO
  lido do log do ffmpeg. **T3.3** `estado_do_gravador()` no `/api/bordo` + painel (`data-gravador`).
  **T3.4** `onfail=ignore` no ramo do rele' do tee (falha do SRT nao mata a gravacao local). **T3.5** prova
  `test-093` (A/B: base 0,05 s entre subidas sem estado; arvore 0,46/0,85 s com freio). FECHADA.

## Fase 4 (P0) — o `/api/bordo` em tempo de tela (28/12/2026)
- **T4.1** cache do acervo por janela (`SEGUNDOS_DE_CACHE_DO_ACERVO=5,0`) em `blocos()`/`total_gravado()`.
  **T4.2** `blocos()` com UMA leitura de diretorio (`os.scandir`, nao dois `glob`). **T4.3**
  `limpar_cache_do_acervo()` no anel. **T4.4** prova `test-094` com o acervo GRANDE (24.012 fragmentos +
  2.400 blocos): base 13,15 s/22,39 s; arvore 0,94 s/0,02 s (< 2 s). FECHADA.

## Fase 5 (P0) — a divergência de ID NOMEADA na grade do terra (28/12/2026)
- **T5.1** `agente_de_ordens.divergencias_de_id()` (nome, motivo, vencimento por TTL). **T5.2** o bordo
  publica `divergencias_de_id` no retrato. **T5.3** o terra leva ao painel (`api._saude_resumida`).
  **T5.4** a grade e o painel do admin desenham a linha NOMEADA (`data-divergencia-id`), sem sessão e sem
  timer. **T5.5** prova `test-095` (base 11 falhas; árvore 12 verdes). FECHADA.

## Fase 5, segunda metade (P0) — a grade só pede o publicado e o "conectando" com vivo medido (28/12/2026)
- **T5.6** `camera_ids` no retrato do bordo. **T5.7** `api._divergencia_de_id_do_bordo()` + recusa 409
  NOMEADA em `POST /api/transmissao/iniciar` sem criar sessão. **T5.8** a janela ao vivo só escreve
  "conectando…" com a medida do mediamtx. **T5.9** prova `test-096` (base: 201 e sessão criada; árvore:
  409 nomeado e zero sessão). FECHADA.

## Fase 6 — provas, aceite e release (28/12/2026)
- **T6.1** inventário C1…C8 vermelho/verde por prova (arquivado em
  `evidencia/28-12-fase-6-provas-aceite-e-release.md`). **T6.2** evidência do git de que a 0.74.0 tinha o
  "Sem medidas de saúde ainda" e o `main` não (`git show v0.74.0:bordo/index.html:894`). **T6.3** regressões
  da 073 registradas (084–088 verdes; 083 vermelho igual na base, dívida D-074-1). **T6.4** P1 aceite na
  bancada e **T6.5** P2 release (id + tamanhos) — **dependem do aceite do dono na máquina**; a release não
  sai antes dele.

## Fase 6 — fechamento (28/12/2026)
- **T6.4 (P1 aceite)** — release **0.88.0** publicada (id **501035701**, 4 assets com sha256 conferido) e lado
  terra da VPS em 0.88.0 com prova no arquivo SERVIDO; a bancada instala pelo GitHub e o **aceite e' do dono**.
- **T6.5 (P2 release)** — FECHADA: id, tamanhos e digests em `evidencia/28-12-release-0.88.0-e-deploy.md`.
  Deploy feito **do `main`** (`f5637ea`), depois do commit.
