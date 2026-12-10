# 045 — actions (arquivo por arquivo)

## Fase 1 — Preparação

- **T001** `_reversa_forward/045-…/{requirements,roadmap,actions}.md` + `active-requirements.json` + o
  `.hermes/plans/` apontando para o artefato. `[//]`
- **T002** Medir `app/app.js` (S.embarcacoes/S.embarcacaoId, `atualizar`, `carregarTransmissao`,
  `nomeDaEmbarcacao`, o `change` do `#embarcacao`), `ground/api.py` (`/api/cameras`, `/api/transmissao`,
  `clientes`, a chave `7803`) e `admin/admin.js` (o cartão, os dois formulários). `[//]`

## Fase 2 — Testes

- **T003** `tests/test-o-seletor-de-embarcacoes-do-cliente.py` — A1/A2/A3/A5 no navegador (Playwright):
  1 embarcação = sem controle; ≥2 = controle com todas marcadas; o observador idem. `[//]`
- **T004** `tests/test-a-uniao-das-embarcacoes-na-grade.py` — A4/A6: `/api/cameras?embarcacao=a,b` devolve a
  união; desmarcar reduz; a câmera fora do escopo não entra.
- **T005** `tests/test-o-endereco-do-terra-por-embarcacao-e-por-empresa.py` — B2/B3/B4: `endereco_do_terra`
  nas três combinações; o `POST /api/clientes/<id>/editar` grava `terra_url`; a **chave** carrega o efetivo.
- **T006** `tests/test-o-cartao-mostra-e-edita-o-endereco.py` — B1: o cartão traz o endereço efetivo + a
  origem; o "editar embarcação" salva. `[//]`

## Fase 3 — Núcleo

- **T007** `ground/api.py` — `_ids_de_embarcacao(q)`; `/api/cameras` e `/api/transmissao` aceitam a lista.
- **T008** `ground/api.py` — coluna `clientes.terra_url` (migração idempotente), `endereco_do_terra()`, o
  `POST /api/clientes` e o `/editar` aceitam `terra_url`, e a **chave** usa o efetivo (`~7803`).
- **T009** `app/index.html` — o `#embarcacao` deixa de ser `<select>` e vira o contêiner do controle.
- **T010** `app/app.js` — `S.embarcacoesSel`, `desenharSeletorDeEmbarcacoes()`, `embarcacoesDaVez()`,
  `pintarRotuloDoSeletor()`; `atualizar()`/`carregarTransmissao()` mandam a lista; o observador usa o mesmo.
- **T011** `fronts/vms.css` — o `.seletor-emb` (o botão, a lista, as caixas) sobre a `.pil`.

## Fase 4 — Integração

- **T012** `app/app.js` — o quadro nomeia a embarcação quando há **mais de uma** na tela.
- **T013** `admin/admin.js` — o cartão da embarcação mostra o endereço efetivo + a origem e o aviso do
  vínculo (D4); o formulário da **empresa** ganha o campo `terra_url`.

## Fase 5 — Polimento

- **T014** Prova vermelha (`git stash push -- <arquivos>`): as provas têm de ficar VERMELHAS no código de
  hoje; regressão das rodadas 042/043 verde; `py_compile`/`node --check`.
- **T015** Commit, push, deploy na VPS e verificação de fora; nota no vault + index; `audit.md` e (a) `sync`.

## Resumo

| Métrica | Valor |
|---|---|
| total de tarefas | 15 |
| `[//]` (sem arquivo-alvo compartilhado) | 4 (T001, T002, T003, T006) |
| maior cadeia de dependência | T002 → T007 → T008 → T010 → T012 → T014 → T015 |

## Notas de execução

O `coding` foi feito pelo próprio Hermes (agente), com os artefatos `requirements`/`roadmap`/`actions`
fechados ANTES da primeira linha de código — e a prova vermelha antes da correção (T014). Sem bump/release:
a regra do dono é não empacotar antes do teste dele.
