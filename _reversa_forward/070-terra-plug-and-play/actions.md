# 070 — Ações atômicas

Execução pelo Hermes na sessão "Compressor de Vídeo", fase a fase, OK de Alexandre por bloco, commit antes de deploy, commit sozinho depois push sozinho, JEV confere contra requirements+roadmap. Escopo aprovado não se fatia sem palavra do dono.

| ID | Ação | Fase | Feito |
|---|---|---|---|
| T001 | Modelo da entidade terra (nome, tipo, endereço opcional, estado, credencial) + migração de schema | 1 | [X] |
| T002 | Migração de dados: terra_url vira item da lista; sem endereço vira "VPS principal"; relatório do migrado | 1 | [X] |
| T003 | API: CRUD de terras e vínculo embarcação/empresa → terra da lista | 1 | [X] |
| T004 | Tela admin: seleção de terra na empresa/embarcação, pendente visível, texto livre removido | 1 | [X] |
| T005 | Testes fase 1 + gate G1 (relatório conferido por Alexandre) | 1 | [X] |
| T006 | Token/chave carrega empresa, embarcação e terra esperado; chave com endereço pendente permitida | 2 | [X] |
| T007 | Terra recusa token de embarcação não cadastrada nele; recusa auditada | 2 | [X] |
| T008 | Bordo recusa terra com identidade diferente da esperada; recusa auditada | 2 | [X] |
| T009 | Teste negativo A→B dos dois lados + gate G2 | 2 | [X] |
| T010 | Diretório na VPS: anúncio autenticado do terra com endereço alcançável | 3 | [X] |
| T011 | Diretório: resolução autenticada pelo token, só o terra da embarcação ou pendente | 3 | [X] |
| T012 | Bordo resolve antes de conectar; cache do último endereço válido; sem cache = pendente explícito | 3 | [X] |
| T013 | Auditoria de anúncio/resolução/recusa + gate G3 | 3 | [X] |
| T014 | Caminho direto com porta liberada como preferencial; saúde declara caminho em uso | 4 | [X] |
| T015 | Gate G4: direto sem tráfego de vídeo pela VPS, medido | 4 | [X] |
| T016 | Encontro temporário: diretório apresenta bordo e terra com endereços observados | 5 | [ ] |
| T017 | Hole punching simultâneo e conexão direta; reencontro em queda/troca de IP | 5 | [ ] |
| T018 | Gate G5: NATs distintos conectam direto; troca de IP reconecta sem toque | 5 | [ ] |
| T019 | Túnel reverso do terra para a VPS com detecção de direto impossível | 6 | [ ] |
| T020 | Saúde declara túnel e banda por embarcação; migração de volta ao direto quando abrir | 6 | [ ] |
| T021 | Gate G6: rede fechada simulada conecta pelo túnel e volta ao direto sozinha | 6 | [ ] |
| T022 | Aceite de bancada plug & play completo + cenário três embarcações | 7 | [ ] |
| T023 | Gate G7: aceite de Alexandre antes de produção/cliente | 7 | [ ] |
