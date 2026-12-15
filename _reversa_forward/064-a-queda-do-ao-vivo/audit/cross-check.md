# 064 — Cross-check (auditoria leitora)

Compara `requirements.md`, `roadmap.md` e `actions.md` da 064 com o que o código e as medições provam.
Nada dos três artefatos é alterado aqui (regra do `reversa-audit`); o que faltar vai para o `clarify.md`
ou para o `active-requirements.json`.

**Data:** 15/12/2026 · **Código no `main` local:** `7d0f389` (Fases 1–3), `6bdf621` (T009), `de5cfd3` (T010 medido).

## 1. Cobertura — item medido do requisito → ação → prova

| Item do requisito | Ação que fecha | Prova | Estado |
|---|---|---|---|
| 1. Toda sessão que caiu fecha com o MESMO motivo (`sem_sinal`) | T007, T008 | `tests/test-064-o-vivo-que-se-reabre-sozinho.py` (checks 2 e 3): a sessão cuja imagem já chega fica `pedida`; a que não publica continua sendo encerrada `sem_sinal` | **fechado** |
| 2. Quem encerra é o vigia de terra | T007 | `ground/api.py:3143` (`_fluxo_no_ar_neste_lado`) + o `continue` no bloco `sem_resp` de `_vigiar_uma_vez` (`:3161`) | **fechado** |
| 3. Os prazos do vigia | contexto (não muda) | `ground/api.py:678` (`SEGUNDOS_SEM_RESPOSTA = 30`) e `:690` (`SEGUNDOS_ENTREGA_LENTA = 90`) | **fechado** |
| 4. A ordem do RADAR entra no bordo e nunca é "atendida" | T001, T002 | `ground/agente_de_ordens.py:309` (`_no_ar_medido`, retry 2× / timeout 10) e `:438` (`_chamar_local`, retry) — teste 064, checks 5 e 6 | **fechado** |
| 5. As câmeras USB são "atendidas" | contexto (não muda) | medido em 14/12 (`ordens_do_bordo`) | **fechado** |
| 6. O bordo está VIVO | contexto (não muda) | medido em 14/12 (`tasklist` via Tailscale) | **fechado** |
| 7. O vivo do bordo está MORTO | T004, T005, T006 | `ground/agente_de_ordens.py:457` (`_reconciliar`: solta + reabre) — teste 064, checks 4 e 4b | **fechado** |
| 8. O `mediamtx` só tem as paths do GRAVADOR | T004 | a reconciliação dispara quando o `ligados.json` diz aberto e a path não existe — teste 4 | **fechado** |
| 9. O `ligados.json` não reconcilia (o bordo não reabre) | T004, T005 | o `_ligado()` (`:243`) deixa de ser a palavra final — teste 4 | **fechado** |
| 10. O último log do vivo morre em `More than 1000 frames duplicated` | T005 | a mesma reconciliação religa o vivo depois da queda | **fechado** |
| 11. As 2 câmeras que caem são as 2 que GRAVAM | contexto (não muda) | medido em 14/12 (2 `ffmpeg`, ambos gravadores) | **fechado** |

**Critérios de aceite:**

- **Aceite 1 — a queda diagnosticada na raiz:** fechado. A causa são três coisas medidas: o vivo morre (itens 7 e 10), o `ligados.json` não reconcilia (item 9) e o vigia de terra encerra por "sem resposta" (itens 1–3).
- **Aceite 2 — o ao vivo não cai sozinho:** fechado — teste 064, checks 2 e 3.
- **Aceite 3 — sem regressão:** fechado — `test-062` 7/7, `test-063` 20/20 e `test-064` 12/12 verdes (rodados 15/12/2026).

**Fases do `roadmap.md` → `actions.md`:** Fase 1 (T001–T003) ✔ · Fase 2 (T004–T006) ✔ · Fase 3 (T007–T008) ✔ ·
Fase 4 (T009 ✔, T010 `[ ]` com a medição feita, T011 `[ ]` P2) · Fase 5 (T012 ✔, T013 e T014 abertos de propósito).

## 2. Achados

| ID | Severidade | Eixo | Descrição | Onde está |
|---|---|---|---|---|
| A001 | **HIGH** | Lacuna (requisito não cobre) | A **API local do bordo está FORA** — medido em 15/12/2026: `http://127.0.0.1:8085/api/saude` responde `Unable to connect to the remote server`, e o `agente-de-ordens.log` acumula `URLError: WinError 10060/10065`. O requisito (item 3) só cobre o **timeout** dessa API; ela estar **caída** é fato novo — e sem a 8085 no ar o painel do bordo (T009) nem roda. | `actions.md` (nota de medição do T010) |
| A002 | MEDIUM | Cobertura | O T010 está `[ ]` mas a investigação **foi feita**: a medição do bordo (Radar `LIGAR` 08:23:24 → `PARAR` 08:24:59 = 95 s ≈ `SEGUNDOS_ENTREGA_LENTA`) está registrada. O checkbox só fecha quando o dono medir de novo **depois de instalar** — o código que corrige isso é o da Fase 3, que ainda não está no bordo. | `actions.md` (T010 + nota) |
| A003 | LOW | Consistência | O `roadmap.md:11` e `:28` citam `ground/agente_de_ordens.py:329` para o `_no_ar_medido`; a função é a **`:309`** (o `:329` é onde ela dorme entre as tentativas). Cosmético, mas é `arquivo:linha` errado num artefato que o dono lê. | `roadmap.md:11,28` |
| A004 | LOW | Cobertura | O `requirements.md:65` tem a Lacuna "A CAUSA de o vivo morrer" **em aberto**; as Fases 1–2 fecham o *efeito* (o vivo volta), mas a **causa raiz do `ffmpeg` morrer** (o relé / o dispositivo ocupado / o teto de envios) segue não medida. Não bloqueia o aceite 2, mas é a pergunta "por que ele morreu" ainda sem resposta medida. | `requirements.md:65-67` |

Nenhum CRITICAL.

## 3. Itens verificados que passaram

- **Cobertura:** os 11 itens medidos do `requirements` apontam para uma ação ou para "contexto (não muda)"; os 3 critérios de aceite têm prova.
- **Consistência:** os termos batem entre os três documentos (`ligados.json`, `mediamtx`, `_reconciliar`, `_fluxo_no_ar_neste_lado`, `sem_sinal`); os IDs citados (T001–T014) existem no `actions.md`.
- **Sanidade do `actions`:** nenhuma dependência aponta para ID inexistente; os 14 IDs são `T001`…`T014` zero-padded; a maior cadeia é `T003 → T004 → T006 → T012` (sem ciclo).
- **Código × artefato:** os `arquivo:linha` do `actions.md` conferem com o `main` (`_no_ar_medido`:309, `_chamar_local`:438, `_reconciliar`:457, `_fluxo_no_ar_neste_lado`:3143, `_vigiar_uma_vez`:3161).

## 4. Veredito da auditoria

O pedido do dono (a queda do ao vivo) está **fechado e provado** no código do `main` local, sem regressão.
Ficam **abertos de propósito** (declarados, não esquecidos): T013 (release + instalação — depende do `git push`,
barrado pelo gate de escopo do `jev-codegate`) e T014 (o teste do dono). O único achado que pede **decisão** é
o **A001**: a API local do bordo fora do ar não é coberta pela 064 — ou vira item dela, ou feature nova
(`/reversa-clarify` na 064, ou abrir a 065). O A003 é correção cosmética do `roadmap.md` (edição manual: este
skill não altera os artefatos).
