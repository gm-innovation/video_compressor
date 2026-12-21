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

## Correcao 21/12/2026 — chave curta digitavel (defeito visto pelo dono)
- Admin mostrava token longo LECSOR1-...; agora mostra so a chave curta de 16
  caracteres XXXX-XXXX-XXXX-XXXX, alfabeto sem O/I/L ambiguos, secrets.
- Identidade (empresa/embarcacao/terra/endereco/diretorio) resolve no
  servidor/diretorio na ativacao/resolucao, nao codificada na chave digitada.
- Servidor guarda so hash (chave_hash + ultimos4); licenca antiga em claro e'
  convertida no boot. Admin ve a chave na geracao/reemissao; depois, ultimos4.
- Token longo LECSOR1- ja emitido continua ativando/resolvendo (extrai a curta).
- Prova: test-070 (formato, ativacao curta, pendente->anuncio->direto, legado,
  errada recusada/auditada) + legados licenca ativacao/bordo/isola/nao-vaza verdes.
