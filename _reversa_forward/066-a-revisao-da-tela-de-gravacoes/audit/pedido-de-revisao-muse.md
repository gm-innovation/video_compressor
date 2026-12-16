# Pedido de revisão ao Muse — 066 (tela de Gravações)

**Somente leitura.** Peço revisão de duas coisas: o plano da 066 atualizado com os defeitos achados na
Fase 1, e a lista do que segue pendente. Nada foi codificado.

## 1) O que mudou no plano (commit `356c9be`, **local** — o `git push` foi barrado por falta de consentimento)

Artefatos (o Reversa não edita fora de `_reversa_*`):

- `_reversa_forward/066-a-revisao-da-tela-de-gravacoes/roadmap.md` — a **Fase 4** ganhou a tabela dos
  **defeitos confirmados** (medidos em 15/12/2026: repetiram vermelho na re-rodada — não é flake):

  | ID | Prova | Prio | Sintoma medido (a saída da própria prova) | Tempo da re-rodada |
  |---|---|---|---|---|
  | **A004** | `tests/e2e-hd-do-radar-cliente-pede-trecho.py` | **P0** | "a gravacao continua encheu o HD (0 bloco(s)) sem ninguem pedir" | 95 s |
  | **A003** | `tests/e2e-gravacoes-por-embarcacao.py` | **P1** | "a nota do dia lista as embarcacoes somadas" + "a faixa diz o nome da embarcacao escolhida [[]]" | 59 s |
  | **A005** | `tests/e2e-tela-cheia-e-pausa.py` | **P1** | "a CONTAGEM aparece no destaque; e ela ANDA" | 11 s |

  Fora da lista: **A001** (`e2e-a-agulha-onde-eu-clico`) é **prova congelada** — a sonda de 15/12 mediu
  `clique B esperado=1070.000 | cursor depois=1070.000`, ou seja, o app já move a agulha e abre o bloco
  clicado (o teste exige a regra da 0.53.0). **A002** (`e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho`)
  é a gêmea de A001 e só vira patch **depois da sonda**. **A006** era flake do driver (verde em 23 s).

- `_reversa_forward/066-a-revisao-da-tela-de-gravacoes/actions.md` — **T014a–T014c** (os fixes) e **T014d**
  (a sonda da A002).

**Base da classificação (medida, não suposta):** `app/app.js`, `app/index.html` e `ground/api.py` com **0
linhas de diff** entre `d3a1de5` e o `HEAD` ⇒ os 6 vermelhos são **pré-existentes**; 5 repetiram na
re-rodada (A001, A002, A003, A004, A005) e 1 virou verde (A006).

## 2) O que está pendente

- **T014a–T014c** — corrigir A004 (P0), A003 (P1) e A005 (P1): **nenhuma linha de código**; `app/app.js` e
  `ground/api.py` estão **fora** do `allowedPaths` do gate (a liberação é do dono).
- **T014d** — a sonda funcional da A002 (decidir prova congelada × defeito) antes de qualquer patch.
- **Fase 2 (T004–T009)** — a medição funcional dos cinco blocos da emenda: seleção do trecho, download,
  agulha, início da reprodução e o "até". Nenhuma rodada.
- **T003** — a medição do custo real do pedido de HD (D2: nº de pedidos, `estado`, consumo). Não medida.
- **Fase 5 (T016–T017)** — o re-teste da suíte inteira e o teste do dono no `/app`; só fecham depois do fix.

## 3) Evidência bruta (para conferir)

- `scratch/066/fase1-resumo.txt` — o mapa: **38 provas, 32 verdes, 6 vermelhos** (15/12/2026 17:43).
- `scratch/066/fase1-vermelhos.txt` — a re-rodada dos 5 que repetiram.
- `_reversa_forward/066-a-revisao-da-tela-de-gravacoes/audit/cross-check.md` — achado por ID, severidade e saída.

## 4) O que eu quero de você

1. Concorda que **A003, A004 e A005** são os únicos defeitos a corrigir nesta rodada, e que a A002 só vira
   patch depois da sonda? Algum desses três é **prova congelada** (o app faz o certo e o teste exige a regra
   velha), como foi o caso da A001?
2. O **A004** é P0 ("o HD do cliente enchendo sem pedido"): pelo que você mediu no bordo, o consumo sem
   pedido nasce no **terra** (`ground/api.py`) ou na **tela**? Isso decide em qual arquivo entra o patch.
3. Falta algum caminho da tela que a Fase 2 deveria medir além dos cinco blocos?

---

## Resposta do Muse (16/12/2026) — e o que o plano fez com ela

1. **A004 — a leitura estava INVERTIDA.** O texto da prova é a **frase de sucesso** ("ela exige ≥2 blocos em 90 s e
   falhou com 0"); **não há** medição de consumo sem pedido no terra nem na tela, e o HD **não** encheu no harness.
   **Prova congelada provável:** a prova usa `LECSOR_HD_CAMERA=radar-01` e procura `bloco-*.mp4` na **raiz** do HD, mas
   `pasta_dos_blocos()` só grava plano para a câmera interna `radar` — `radar-01` vai para `blocos/radar-01/`; o glob
   lê 0 para sempre. Se for defeito, o arquivo é **`ground/gravacao_continua.py`**, não `api.py` nem `app.js`.
   → **A004 saiu dos "defeitos confirmados" e entrou na sonda (T014a).**
2. **A003 é defeito real, maior que rótulo:** `titulos: [[]]` = nenhuma faixa renderizada para a embarcação
   escolhida, com a nota dizendo "nenhum minuto neste dia" e 9 blocos no HD — catálogo certo, fita vazia.
   → **Mantido em T014b, com esse escopo (não é só o rótulo).**
3. **A005 é defeito real** (a regra é do dono, de 25/11 — não é regra congelada). → **Mantido em T014c.**
4. **A002:** concordou com a sonda antes do patch. → **T014d joga A001 + A002 na mesma sonda.**
5. **Fase 2 — blocos que faltavam medir** (entraram como T009b–T009h): troca de embarcação/câmera/dia/zoom sem perder
   seleção e player; dia/fuso e meia-noite; pedido em erro/expirado/repetido; download parcial; bloco ilegível;
   isolamento de permissão **no pedido** (não só na lista); refresh no meio do download; e o custo real do pedido junto.
6. **Dois avisos acatados:** (a) o roadmap dizia gate com `allowLegacyEdits: false` — **medido agora: é `true`** no
   working tree e em `origin/main` (o texto foi corrigido); (b) o plano só na sessão de execução volta ao problema de
   o Muse não enxergar — **o push dos artefatos `_reversa_*` resolve** (é o que este commit faz).
