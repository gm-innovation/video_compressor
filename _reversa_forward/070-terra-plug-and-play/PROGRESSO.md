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

---

## Deploy no terra da VPS — 2026-12-21 (noite, Hermes)

> Bloco reaplicado: este registro foi gravado no commit `56c0bf5` e o merge do PR #5 (`5a34c23`) nao o carregou para o arquivo; os fatos abaixo sao os medidos naquele deploy.

**Commit deployado:** `8708cc4` (merge do PR #4 na `main`). O conteudo saiu do COMMIT (`git show <sha>:<arquivo>`), nunca da arvore de trabalho.

**Arquivos trocados em `/opt/pipeline/app`** (backup datado ao lado, sufixo `.antes-070`): `admin/admin.js`, `ground/api.py`, `ground/licenca.py`, `ground/terras.py` (novo) e `tests/test-070-terra-plug-and-play.py`. sha256 no destino, identico ao do commit:

| arquivo | sha256 |
|---|---|
| admin/admin.js | 615969da12011876f1c8286ee4821be876cd2ba4a44a7497878e86ef5a934ac6 |
| ground/api.py | 4902bf1782cac4845c532c843d8d65bd0b525525b86831ac000c14d67ed813da |
| ground/licenca.py | b04e939d77d027fcdb2ee16ea56046f686862204127216ec745ca643278ed0d0 |
| ground/terras.py | 52f2b98f950f195e246f9c8ff3cf4f8b54be10e00d12b50ba0f74acc34b50d3b |
| tests/test-070-terra-plug-and-play.py | 06438bb2f33455423e28fc05c7e9c1c601aa6c6abe0dd15cd1c4eeb07ecaf47b |

Ambiente e configuracao intocados (`ground/.env.local` com mtime de 13/11); `mediamtx` nao foi tocado.

**Teste no servidor:** `python3 tests/test-070-terra-plug-and-play.py` = **30 OK, 0 FALHA, EXIT=0** (T001-T015).

**Servico:** `systemctl restart pipeline-api` em 2026-12-21 19:59:07 UTC; `is-active=active`; `GET /api/saude` = 200.

**Prova do deploy (o que o SERVIDOR serve):** `GET /admin/admin.js` = 324.597 bytes; campo antigo `vazio = o da nossa VPS` = **0**; `Lado terra (lista)` = 2 e `Lados terra (lista)` = 1. `GET /api/terras` = 401 `{"erro": "so operador/admin"}` (rota montada e guardada por sessao; rota inexistente = 404).

**Relatorio de migracao** (`terras_migracao`, id=1, em 2026-12-21T19:59:07+00:00), gravado no boot contra `/opt/pipeline/app/db/pipeline.db`: terra criado `vps-principal` ("VPS principal", tipo `vps`, endereco `http://187.127.60.250:8085`, estado `ativo`, caminho `direto`); empresas `lecsor` e `armador-demo` (`terra_url_antes` = "") -> `vps-principal`; embarcacoes `bancada`, `psv-exemplo`, `teste-psv-2` e `teste-psv-3` (`terra_url_antes` = "") -> `vps-principal`, via `empresa`. **Nenhuma embarcacao mudou de destino.**

---

## Deploy da correcao da chave curta — 2026-12-21 (noite, Hermes)

**Commit deployado:** `5a34c23` (merge do PR #5, branch `feature/070-chave-curta`), extraido do COMMIT (`git show <sha>:<arquivo>`), nunca da arvore de trabalho.

**Arquivos trocados em `/opt/pipeline/app`** (backup datado ao lado, sufixo `.antes-070b`), sha256 no destino identico ao do commit:

| arquivo | sha256 |
|---|---|
| admin/admin.js | e5183dd8ae895f6addcb471836a4eb2a13c5b5cd796bc66e7d67ea83691c13b4 |
| ground/api.py | 393d6b01dfaee9189c61661fbc79597377058bb77ddbd1bf91f477e1efeb172e |
| ground/licenca.py | 47e8e34c284482280b21129cac08b8b46b8bba476d67a2c626261450ee7af4ab |
| ground/terras.py | 6511d87e2a1070b7c615ec64fa5ff8e6fdf72c0fea6b4aa52e134bcd4e9f9fdf |
| tests/test-070-terra-plug-and-play.py | 3e8097c11af02552369314ae0ba61965dd02419e4f078e985d4457f051ff6415 |
| tests/test-licenca-de-ativacao.py | 45c51b8cfb4258cbbbbc606707dc54ee227b970e10e36887170e5407b1301f92 |
| tests/test-licenca-nao-vaza.py | 00163363ad5c0d4f0eaa1af2d3e81732aca82c9739e9388f7d82f0ce31eccce7 |

Ambiente e configuracao intocados (`ground/.env.local` com mtime de 13/11); `mediamtx` nao foi tocado; `python3 -m py_compile ground/api.py ground/licenca.py ground/terras.py` = OK antes de subir.

**Testes no servidor** (`cd /opt/pipeline/app`): `tests/test-070-terra-plug-and-play.py` = **33 OK, 0 FALHA, EXIT=0** (T001-T015 + 3 checagens novas: chave curta de 16 significativos XXXX-XXXX-XXXX-XXXX sem 0/O 1/I/L ambiguos; token longo legado `LECSOR1-` aceito extraindo a curta; ativacao/resolucao com identidade no servidor e hash sem claro). `tests/test-licenca-de-ativacao.py` = EXIT=0 ("tudo passou"). `tests/test-licenca-nao-vaza.py` = EXIT=0 ("tudo passou").

**Servico:** `systemctl restart pipeline-api` em 2026-12-21 20:23:53 UTC; `is-active=active`; `GET /api/saude` = 200 (loopback e IP publico); nenhum `Traceback`/`Error`/`Exception` no journal da subida.

**Prova da correcao no que o SERVIDOR serve:** `GET /admin/admin.js` = 324.697 bytes; linha 4638 = "Digite esta chave curta (16 caracteres) no aplicativo do PC de captura"; linha 4620 = "a chave guardada e' so hash (termina em <ultimos4>) — gere outra chave para ver uma nova".

**Conversao no boot (banco de producao `/opt/pipeline/app/db/pipeline.db`):** a tabela `licencas` ganhou `chave_hash` e `chave_ultimos4`; as 2 licencas existentes (embarcacoes `bancada` e `Bancada testes 2`) tiveram a chave em claro convertida para hash de 64 caracteres (ultimos4 `VR9U` e `UDY9`), mantendo status `ativa` e validade. Consequencia registrada: a chave em claro dessas duas licencas nao existe mais em lugar nenhum — o admin mostra so os ultimos4 e a reemissao gera uma nova.

**Pendencias honestas:** fases 5-6 (hole punching/tunel) fora deste bloco; aceite de bancada (G1/G4) e a leitura autenticada de `/api/terras` sao do Alexandre.

## Correcao 22/12/2026: chave recuperavel, a mesma no bordo e no terra

Defeito visto pelo dono: admin mostrava "a chave guardada e so hash - gere outra chave"
repetido 4x. Regra do dono: nao gerar outra; a chave do terra e a MESMA do bordo.
Hash sozinho quebrava a decisao de 19/11 (admin ve e copia a chave inteira).

- Coluna `chave_cifrada`: chave curta guardada cifrada no servidor (encrypt-then-MAC
  HMAC-SHA256, stdlib apenas; segredo em `LECSOR_SEGREDO` ou `segredo.key` 0600 ao
  lado do banco). Busca continua por hash; token longo legado continua aceito.
- API do painel decifra e devolve a MESMA chave sempre; gerar outra so no reemitir
  explicito. `chave_hash`/`chave_cifrada` nunca saem na lista.
- Migracao: licenca antiga em claro vira hash + cifrada (recuperavel). Licenca que ja
  era so hash (ex.: termina em 194S) e irrecuperavel: mensagem unica no admin pedindo
  gerar uma nova UMA vez; depois permanente.
- Admin: `mostrarRecado` deduplica recado identico (nao empilha a cada clique).
- Testes: 070 com 35 checagens verdes (mesma chave lida de volta e ativando o bordo,
  migracao, so-hash sinalizado, dedupe); licenca-de-ativacao e licenca-do-bordo verdes.

## Correcao 22/12/2026 (2): Trocar chave no bordo

Defeito visto pelo dono: depois que o bordo recebe a chave, nao havia opcao visivel
de inserir outra (so menu escondido e um "trocar" destrutivo que apagava a licenca
antes de validar a nova: chave errada ou sem rede deixava a maquina sem licenca).

- Painel do bordo (`bordo/index.html`), bloco "Licenca desta maquina": embarcação,
  chave ····-ultimos4 e botao **Trocar chave** -> `/licenca?trocar=1`.
- Tela da chave: modo troca mostra identidade atual, aviso (desconecta do terra
  atual e reativa; gravacoes ficam), Cancelar mantem tudo. "Apagar licenca" virou
  acao separada e explicita.
- `POST /api/licenca/trocar` (admin ou maquina local, auditada): valida a nova no
  diretorio/terra ANTES (`licenca.trocar_chave`); so com ok substitui, limpando
  cache de endereco/identidade do terra antigo e re-resolvendo pela nova identidade.
  Invalida/sem rede: antiga intacta, erro na tela, auditoria `licenca_troca_recusada`.
- Escrita do `licenca.json` atomica (temporario + fsync + rename) com `.bak` da
  anterior valida e fallback de leitura: fecha o defeito do arquivo zerado por
  queda de energia (21/12/2026).
- Terra: nao digita chave de embarcacao; identidade e `LECSOR_TERRA_ID` + credencial
  de anuncio no diretorio, e o admin reemite a chave da embarcacao quando precisa.
  Nada one-shot a corrigir la; a MESMA chave digitada no bordo e a que o admin mostra.
- Testes: 070 verde com troca valida/invalida, gravacoes intactas, atomica/.bak/
  fallback e UI; licenca-do-bordo e licenca-de-ativacao verdes.
