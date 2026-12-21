# 070 — Progresso (Muse codando, autorização de Alexandre 2026-12-21)

Baseline antes da 070: test-a-chave-carrega-o-endereco, test-o-endereco-do-terra-por-embarcacao-e-por-empresa e test-licenca-de-ativacao verdes.

Nota de gate: `.reversa/reversa-config.json` segue `allowLegacyEdits:false` com allowedPaths da 067. Não editei a config (ato exclusivo do dono); a codificação segue pela autorização explícita de Alexandre em 2026-12-21 ("Você coda a 070, Muse" + "sim"). Antes do merge, Alexandre precisa atualizar allowedPaths para os caminhos da 070.

| T | Estado | Prova |
|---|---|---|
| T001 | feito | ground/terras.py (entidade+schema idempotente, credencial com hash), boot em api.inicializar; tests/test-070-terra-plug-and-play.py |
| T002 | feito | migrar() idempotente + relatório guardado (terras_migracao), roda no boot; teste 070 |
| T003 | feito | GET/POST /api/terras, POST /api/terras/<id>/editar, terra_id em criar/editar empresa e embarcação, endereço efetivo pela lista, árvore expõe terras+terra efetivo; testes legados de endereço/chave verdes |
| T004 | feito | admin: seleção da lista em empresa/embarcação, caixa de terras com cadastro, pendente visível, texto livre removido (0 terra_url no admin.js); node --check ok |
| T005 | feito (gate G1 parcial) | teste 070 cobre schema/migração/API/árvore; relatório de migração guardado — conferência do relatório por Alexandre pendente no teste de amanhã |
| T006 | feito | token carrega empresa+embarcação+terra esperado+diretório, gerar pendente permitido; criar/reemitir/painel entregam token; chave antiga intacta |
| T007 | feito | licenca_do_terra recusa token de embarcação de outro terra (LECSOR_TERRA_ID), recusa auditada em diretorio_eventos+auditoria; teste A→B |
| T008 | feito | bordo confere identidade de quem respondeu contra a chave, recusa auditada sem adotar; chave antiga não quebra |
| T009 | feito (gate G2) | negativo A→B dos dois lados auditado; suíte licença/endereço/chave verde após ponte terra_url↔lista |
| T010 | feito | POST /api/diretorio/anunciar autenticado pela credencial do terra |
| T011 | feito | POST /api/diretorio/resolver pela chave: só o terra da embarcação ou pendente |
| T012 | feito | bordo resolve no diretório, cache do último válido, pendente explícito, recusa troca de identidade; base_do_terra usa resolução |
| T013 | feito (gate G3) | diretorio_eventos audita anúncio/resolução/recusa/pendente; fluxo pendente→anúncio→resolução provado no teste 070 |
| T014 | feito | caminho direto (porta liberada) preferencial no cadastro/anúncio/resolução; saúde/árvore/admin declaram caminho por embarcação |
| T015 | feito (gate G4) | HTTP real: pendente→anúncio com porta liberada→resolução entrega endereço direto; diretório só traduz identidade (vídeo não passa por ele por desenho; medição de banda em bancada fica para o teste do Alexandre) |

## Como Alexandre testa amanhã (2026-12-22)
1. `cd repo-070 && python3 tests/test-070-terra-plug-and-play.py` — 30 checagens T001–T015.
2. Subir terra de bancada: `LECSOR_BANCO=/tmp/terra070.db python3 ground/api.py 8085` e abrir `http://127.0.0.1:8085/admin` (login admin da bancada).
3. Empresas: conferir lista de terras (VPS principal explícita), cadastrar "Servidor do cliente B" físico sem endereço → nasce **endereço pendente**; guardar a credencial mostrada uma vez.
4. Cadastrar embarcação escolhendo esse terra na lista; gerar a chave (permitido pendente) e copiar o token.
5. Anunciar o terra: `curl -X POST localhost:8085/api/diretorio/anunciar -H 'Content-Type: application/json' -d '{"terra_id":"servidor-do-cliente-b","credencial":"<credencial>","endereco":"https://<endereco-alcancavel>:8085","porta_liberada":true}'`
6. Resolver como o bordo: `curl -X POST localhost:8085/api/diretorio/resolver -H 'Content-Type: application/json' -d '{"chave":"<chave-base>"}'` → endereço direto + caminho "direto (porta liberada)".
7. Negativo: chave da embarcação A num terra com `LECSOR_TERRA_ID` de outro terra → 403 auditado.

Pendências honestas: fases 5–6 (hole punching/túnel) fora deste bloco; conferência do relatório de migração (G1) e aceite de bancada são do Alexandre; allowedPaths do gate Reversa precisa ser atualizado por ele antes do merge; sem push (sem credencial) — commits locais na branch.

---

## Deploy no terra da VPS — 2026-12-21 (noite, Hermes)

**Commit deployado:** `8708cc4` (merge do PR #4 na `main`). O conteudo saiu do COMMIT (`git show <sha>:<arquivo>`), nunca da arvore de trabalho.

**Arquivos trocados em `/opt/pipeline/app`** (backup datado ao lado, sufixo `.antes-070`): `admin/admin.js`, `ground/api.py`, `ground/licenca.py`, `ground/terras.py` (novo) e `tests/test-070-terra-plug-and-play.py`. sha256 no destino, identico ao do commit:

| arquivo | sha256 |
|---|---|
| admin/admin.js | 615969da12011876f1c8286ee4821be876cd2ba4a44a7497878e86ef5a934ac6 |
| ground/api.py | 4902bf1782cac4845c532c843d8d65bd0b525525b86831ac000c14d67ed813da |
| ground/licenca.py | b04e939d77d027fcdb2ee16ea56046f686862204127216ec745ca643278ed0d0 |
| ground/terras.py | 52f2b98f950f195e246f9c8ff3cf4f8b54be10e00d12b50ba0f74acc34b50d3b |
| tests/test-070-terra-plug-and-play.py | 06438bb2f33455423e28fc05c7e9c1c601aa6c6abe0dd15cd1c4eeb07ecaf47b |

Ambiente e configuracao intocados (`ground/.env.local` segue com mtime de 13/11); `mediamtx` nao foi tocado.

**Teste no servidor** (`cd /opt/pipeline/app && python3 tests/test-070-terra-plug-and-play.py`): **30 checagens OK, 0 FALHA, EXIT=0** (T001-T015: schema/migracao/API/arvore/identidade/diretorio/caminho direto/HTTP).

**Servico:** `systemctl restart pipeline-api` em 2026-12-21 19:59:07 UTC; `is-active=active`; `GET /api/saude` = 200.

**Prova do deploy (o que o SERVIDOR serve):**
- `GET /admin/admin.js` = 324.597 bytes; campo antigo `vazio = o da nossa VPS` = **0**; `Lado terra (lista)` = 2; `Lados terra (lista)` = 1.
- `GET /api/terras` = 401 `{"erro": "so operador/admin"}` (rota montada e guardada por sessao; rota inexistente devolve 404). A leitura autenticada fica para o login do Alexandre.

**Relatorio de migracao** (`terras_migracao`, id=1, em 2026-12-21T19:59:07+00:00), gravado no boot contra o banco de producao `/opt/pipeline/app/db/pipeline.db`:
- terra criado: `vps-principal` ("VPS principal", tipo `vps`, endereco `http://187.127.60.250:8085`, estado `ativo`, caminho `direto`);
- empresas: `lecsor` e `armador-demo` (`terra_url_antes` = "") -> `vps-principal`;
- embarcacoes: `bancada`, `psv-exemplo`, `teste-psv-2` e `teste-psv-3` (`terra_url_antes` = "") -> `vps-principal`, via `empresa`;
- **nenhuma embarcacao mudou de destino**: as quatro ja apontavam para a instalacao (endereco vazio = nossa VPS) e agora apontam para ela de forma explicita.

**Pendencias honestas:** fases 5-6 (hole punching/tunel) fora deste bloco; aceite de bancada (G1/G4) e a leitura autenticada de `/api/terras` sao do Alexandre; `allowedPaths` do gate Reversa segue como estava.
