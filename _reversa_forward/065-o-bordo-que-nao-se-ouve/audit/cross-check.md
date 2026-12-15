# 065 — Cross-check (auditoria leitora)

Compara `requirements.md`, `roadmap.md` e `actions.md` da 065 com o que o código e as medições provam.
Nada dos três artefatos é alterado aqui (regra do `reversa-audit`); o que faltar vai para o `clarify.md` ou
para o `active-requirements.json`.

**Data:** 15/12/2026 · **Código no `main` local:** `8fb85ea` (a Fase 1 + a F4).

## 1. Cobertura — item medido → ação → prova

| Item do `requirements` | Ação que fecha | Prova | Estado |
|---|---|---|---|
| 1. A API local do bordo atende em **8765** | T001, T003 | `tests/test-065…` (chk 1 e 4): o default do agente == o default do servidor (`:8765`) | **fechado** |
| 2. O agente falava com ela em **8085** | T001 | `ground/agente_de_ordens.py:135` (`base_local()`) — a prova vermelha (`git stash`) mostra o 8085 voltando | **fechado** |
| 3. O `ambiente.json` do bordo **não** traz porta local | T002 | `…\resources\servidor\ground\ambiente.json` (5 chaves) — dispensável: o default do código já bate | **aberto (P1, dispensável)** |
| 4. Por isso a chamada local do agente **falha** | T003, T005 | `tests/test-065…` (chk 5): o `aplicar_flag` REAL manda o `iniciar` para `127.0.0.1:8765` | **fechado** |
| 5. O `mediamtx` só tem as **2 paths do gravador** | T004, T005 | `tests/test-065…` (chk 5/6): o `iniciar` e o `_reconciliar` batem na porta certa (é o que faz a path nascer) | **fechado** |
| 6. O vivo (repasse) **tenta** subir, mas não publica | T004 | idem (chk 5) — o `iniciar` que nunca chegava agora chega | **fechado** |
| 7. O bordo está VIVO e com o app no ar | contexto (não muda) | medido em 15/12/2026 (`netstat`, `Get-CimInstance`) | **fechado** |
| 8. As portas do bordo: 8554, 8765, 9997 — não há 8085 | contexto (não muda) | `netstat -ano` (bordo) | **fechado** |

**Critérios de aceite:**

- **Aceite 1 — o agente acha a API local:** fechado — `tests/test-065…` chk 1–5 (o default bate com o do
  servidor e o `aplicar_flag`/`_reconciliar` reais batem na porta certa).
- **Aceite 2 — o painel do bordo lê o estado do vivo:** fechado — a medida do T009 da 064 (`_processos_do_bordo`,
  `transmitindo`), provada nos chk 7/7b do `tests/test-064…` (verde).
- **Aceite 3 — sem regressão:** fechado — `test-062` 7/7, `test-063` 20/20 e `test-064` 12/12 (rodados 15/12/2026).

**Fases do `roadmap.md` → `actions.md`:** F1 (T001 ✔, T002 aberto P1, T003 ✔) · F2 (T004 ✔, T005 ✔) ·
F3 (T006 ✔, T007 ✔) · F4 (T008 ✔, T009 aberto P2) · F5 (T010 ✔, T011 e T012 abertos de propósito).

## 2. Achados

| ID | Severidade | Eixo | Descrição | Onde está |
|---|---|---|---|---|
| A001 | MEDIUM | Divergência `roadmap` × código | O `roadmap` decide "resolver a porta local pela **mesma função do servidor** (`minha_porta()`)", mas o código resolve por `LECSOR_PORTA_LOCAL` → `LECSOR_PORTA_API` → **8765** (constante). Motivo medido: `minha_porta()` também varre `sys.argv` e, no processo do AGENTE, o `argv` é do agente (`--espera 5` viraria porta 5). A decisão foi mantida (o default bate com o do servidor), mas a frase do `roadmap` ficou imprecisa — corrigir na redação. | `roadmap.md` (F1) × `ground/agente_de_ordens.py:135` |
| A002 | LOW | Cobertura | O T002 (o `ambiente.json` do pacote) segue aberto — hoje **dispensável** (o default do agente já é o do servidor); fica como cinto de segurança para o dia em que o `api.py` subir com outro argumento. | `actions.md` (T002) |
| A003 | LOW | Lacuna | A **causa** do `URLError 10060/10065` (uma janela de rede × a chamada local) **não foi isolada** — a F4 só rotula de qual lado veio; o T009 (P2) é condicional, e o terra foi medido `active` e alcançável. | `actions.md` (T009) |
| A004 | LOW | Escopo (declarado) | A **morte** de um vivo que já estava aberto (a lacuna da 064, "a CAUSA de o vivo morrer") continua **fora** desta rodada — o `requirements` a declara fora de escopo. | `requirements.md` (Fora de escopo) |

Nenhum CRITICAL e nenhum HIGH.

## 3. Itens verificados que passaram

- **Cobertura:** os 8 itens medidos do `requirements` apontam para uma ação ou para "contexto (não muda)"; os 3
  critérios de aceite têm prova.
- **Consistência:** os termos batem (`base_local`, `minha_porta`, `aplicar_flag`, `_reconciliar`, `mediamtx`); os
  IDs citados (T001–T012) existem no `actions.md`.
- **Sanidade do `actions`:** nenhuma dependência aponta para ID inexistente; a maior cadeia é
  `T001 → T004 → T010` (sem ciclo); 8 dos 12 checkboxes fechados, os 4 abertos são declarados.
- **Código × artefato:** os `arquivo:linha` conferem com o `main` (`base_local()`:135,
  `falha na rodada no LADO TERRA`:1008, `minha_porta()`:144 do `ferramentas.py`).
- **Prova vermelha:** com o `git stash` do `agente_de_ordens.py`, o `tests/test-065…` falha **5 pontos**
  (`base_local` volta a `http://127.0.0.1:8085`) — a prova de que o teste mede a correção, não o ambiente.

## 4. Veredito da auditoria

O pedido do dono ("resolver os 2 achados do bordo") está **fechado e provado** no código do `main` local, sem
regressão: o agente passa a achar a API local do próprio bordo (8765) e o `iniciar`/`_reconciliar` deixam de
bater numa porta morta. Ficam **abertos de propósito** (declarados): T002 (P1, dispensável), T009 (P2, condicional),
T011 (release + instalação — depende do `git push`, barrado pelo gate de escopo) e T012 (o teste do dono). O único
achado que pede **correção de texto** é o **A001** (a frase do `roadmap` sobre `minha_porta()`), que este skill
não altera.


## Adendo do auditor (15/12/2026) — a premissa da feature caiu

Medição nova no bordo (`…\desktop-logs\agente-ordens.log`): o agente registra **`API local http://127.0.0.1:8765`**
em 14/12 16:42:50 e 15/12 09:24:58 — ele **nunca** falou com 8085. O `desktop/servidor.js:241` sobe o agente com
`LECSOR_PORTA_LOCAL = portaApi || 8765` (desde a 0.6.10) e o `config.json` do bordo tem `portaApi: 8765`.

Isto **sobe o A001 para CRITICAL**: a premissa da 065 ("o agente não se ouve") era uma **inferência de código**,
não uma medição — e a medição a refuta. A correção da 065 é um no-op em campo (o default nunca é exercido); o
defeito real ("o vivo `cam-…` fora do `mediamtx`") é da 064 e continua **não instalado**. O veredito desta
auditoria (fechado e provado) fica **invalidado na premissa** — a feature volta ao `clarify`.
