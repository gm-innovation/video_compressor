# 075 — roadmap (fases e prioridade; P0 dentro de cada fase)

**Regra de início:** `requirements` → `clarify` → `plan` → `to-do` fecham **antes** da primeira linha de código;
`aprovado` do dono por frente. Escopo aprovado **não se fatia**. Uma frente de cada vez; a bancada segue gravando
na 0.95.0 e **nada aqui pode quebrar a operação dela**. Commit sozinho, push sozinho, release só validada.

**Caminhos do produto que as fases precisam liberados no `allowedPaths` (ato do dono — o config não é meu):**
`ground/ferramentas.py` (F1) · `ground/api.py` (F1, F4, F6) · `ground/agente_de_ordens.py` (F2) ·
`desktop/construir-instaladores.sh` (F3) · `bordo/index.html` (F4) · `tests/test-089-*.py` (F5) ·
`admin/admin.js`, `admin/index.html` (F6). **Hoje liberados:** só `ground/api.py`, `ground/agente_de_ordens.py` e
`admin/*` — os demais **não estão** (medido: `.reversa/reversa-config.json`, `allowLegacyEdits: false`).

---

## Fase 1 — o token do arquivo (e do env herdado) só vale para a embarcação dele (P0)

*Onde:* `ground/ferramentas.py` (`carregar_ambiente`, `:129-155`) · `ground/api.py` (provisão do boot, `:788-812`).

- **P0** — ao ler o `ambiente.json`, o `LECSOR_TOKEN_INGESTAO` **não é adotado** quando a embarcação do arquivo
  (`LECSOR_EMBARCACAO`) ≠ a embarcação da **licença desta máquina** (`licenca.embarcacao()`, `licenca.py:410-419`):
  trata-se como **ausente** (não preenche o env) e registra-se o motivo.
- **P0** — o **env herdado do pacote não vale mais**: processo já de pé com token de outra embarcação é
  descartado na mesma régua (não é só o arquivo).
- **P0** — com o token ausente/descartado, o boot **retoma o token pela chave** (`api.py:788-812` passa a cobrir
  "ausente **ou** descasado") e grava `LECSOR_EMBARCACAO` da licença junto.
- **P0 — o lado TERRA entra na mesma régua** (achado §2.2 do `requirements.md`): a máquina que **recebe** a entrega
  também descarta token de embarcação alheia e retoma o **da própria licença** pela chave. Sem isto o terra segue
  aceitando o token do pacote e recusando o do bordo — o conserto do bordo sozinho **não fecha a D15**.
- **P1** — o descarte é **auditado** (`auditar(...)`, sem valor de token) e o motivo entra no estado da tela
  (consumido pela Fase 4).
- **Sinal na tela (o que foi descartado e por quê):** *"o token em uso é da embarcação `bancada` e a licença é da
  `Bancada testes 2` — retomando o token pela chave"*.

## Fase 2 — 401 na entrega retoma o TOKEN e tenta de novo, uma vez (P0)

*Onde:* `ground/agente_de_ordens.py` (`enviar_saude`, `:1147-1207`).

- **P0** — o **401** deixa de curar só o endereço (`curar_o_endereco_do_terra`): dispara **retomar o token pela
  chave** (diretório, ou local quando esta máquina É o diretório) e **uma** nova tentativa da **MESMA** entrega.
- **P0** — a retomada **não** troca a embarcação da licença nem adota o terra de outro: só o token **daquela**
  licença.
- **P0** — sem retomada possível, o log **nomeia** o endereço **e** o motivo (como já faz com o endereço), sem
  valor de token.
- **P1** — a tentativa extra é **única** (sem laço): 401 → retoma → tenta de novo → entrega ou log.

## Fase 3 — o pacote não distribui token de embarcação, com portão no build (P0)

*Onde:* `desktop/construir-instaladores.sh` (`:31-45`, `:64`).

- **P0** — o `ambiente.json` que entra no **instalador do PC de captura** sai **sem** `LECSOR_TOKEN_INGESTAO` e
  **sem** `LECSOR_EMBARCACAO` (o pacote continua levando o lado terra/Supabase, que não é credencial de bordo); o
  token nasce na **ativação pela chave**.
- **P0** — **portão no build**: o build **falha** (rc≠0, com o motivo escrito) se o `ambiente.json` empacotado
  levar token de ingestão.
- **P0** — `desktop/ambiente.json` continua **fora do git** e o do repo **não muda de papel** (é entrada de
  build); o que muda é o que o **pacote** leva.
- **P1** — o mesmo portão vale para os pacotes do terra (que já removem o arquivo, `:47`/`:52`).

## Fase 4 — as telas nomeiam o descasamento (P1)

*Onde:* `ground/api.py` (painel da tela do bordo, `:10139`) · `bordo/index.html` · `/terra/dados` (D13).

- **P1** — `/api/bordo` passa a publicar `token.embarcacao`, `token.descasa` (embarcação do token ≠ a da licença) e
  `token.motivo`, com o texto em linguagem simples; hoje só há `token.presente` (booleano).
- **P1** — com token de outra embarcação a tela **nomeia** o descasamento; sem token nenhum o texto continua o de
  hoje — **nada de 401 mudo**.
- **P1** — `/terra/dados` leva o mesmo aviso quando o lado terra for o que recusa.

## Fase 5 — prova vermelha → verde (P0)

*Onde:* `tests/test-089-o-token-de-ingestao-segue-a-embarcacao.py` (NOVO).

- **P0** — **vermelho** na árvore do **HEAD (0.95.0)**: instalação migrada com `ambiente.json` de **outra**
  embarcação + licença `7UBN` ⇒ **401** e front `nunca_visto`. Prova por **cópia do repo** (`git worktree` da base),
  raiz derivada do próprio arquivo.
- **P0** — **verde** na corrigida: token da embarcação da licença ⇒ **200**, sinal gravado, front **BORDO
  CONECTADO**.
- **P0** — caminho **401 → retoma → entrega** ponta a ponta (servidor de prova que recusa **uma vez**).
- **P0** — **portão do build** provado nos dois lados: pacote com token ⇒ build **para**; sem token ⇒ passa.
- **P0** — regressão da área `test-080..090` com os **mesmos vermelhos** do HEAD (comparados por **NOME**, não por
  contagem).

## Fase 6 — rotação do token da bancada (P0 no aceite; P1 na forma)

*Onde:* `ground/api.py` (rota do diretório) · `admin/admin.js`/`admin/index.html` (botão) — **forma a confirmar**
(`Dúvida 1`).

- **P0** — o token que o instalador distribuiu **deixa de valer** depois do portão da Fase 3: quem baixou o
  instalador levou essa credencial.
- **P0** — a rotação é **medida**, não presumida: token antigo ⇒ **401**; token novo (retomado pela chave nos dois
  lados) ⇒ **200**.
- **P1** — a rotação é operação do diretório, com auditoria (`auditar`) e **sem valor de token** em log/chat.

---

## §10 — Critério de pronto

- [ ] `tests/test-089` **vermelho** no HEAD e **verde** na corrigida, no **mesmo arquivo**.
- [ ] Entrega **200** e front **BORDO CONECTADO** com a licença `7UBN` e o token da embarcação da licença.
- [ ] Caminho **401 → retoma o token → entrega** provado ponta a ponta.
- [ ] Pacote do PC de captura **sem** token e **sem** embarcação; **portão do build** barrando o contrário.
- [ ] Telas **nomeando** o descasamento.
- [ ] **Rotação** do token da bancada executada e medida (antigo ⇒ 401).
- [ ] Regressão da área `test-080..090` sem vermelho novo.
- [ ] **Aceite na tela do Servidor 2** com as duas câmeras gravando — **ou** bloqueio medido declarado (Servidor 2
      `http 000` em 29/12/2026) e a rodada **PARADA no gate**, sem declarar fechado.
- [ ] **0** valor de token em chat, log, memória ou artefato do Reversa.

## Ordem de execução (uma frente de cada vez)

1. **D15 (esta rodada, 075)** — Fases 1→6.
2. **D-074-4** (`robocopy /MOVE`: colisão mesmo nome/tamanho com destino mais novo ⇒ perda silenciosa) e **D-074-5**
   (`ERRO 32` na reserva por `Rename` com arquivo travado).
3. **D-074-1..3** (19 vermelhos pré-existentes diagnosticados um a um; prova instável do stand-by; acervo contínuo
   no bordo).

O dono pode **inverter** a ordem no checkpoint.
