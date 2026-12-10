# 047 — roadmap

## 1. Objetivo

O painel "Saúde e desempenho" de cada embarcação lê o último retrato **sozinho, a cada 60 s**, e o **JSON
cru** que o bordo mandou fica visível na própria embarcação — sem repintar a tela (que é de formulário).

## 2. Contrato (interfaces)

- `painelDeSaude(emb, cfg)` devolve o nó `.saude-emb` com `data-emb = emb.id` (o alvo do refresco).
- `atualizarPainelDeSaude()`: se `A.tela === 'empresas'` e ninguém está digitando, lê `/api/empresas` e troca
  **só** os nós `.saude-emb[data-emb]` por `painelDeSaude(embFresco, cfg)`.
- `abrirJsonDoBordo(emb)`: lê `/api/saude-do-bordo?embarcacao_id=<id>` e mostra `atual.retrato` num `<dialog>`
  `pre` cru + "copiar"; sem retrato, diz o motivo.
- Timer: `setInterval(atualizarPainelDeSaude, 60000)` (o ritmo do `intervalo_da_saude` do bordo).

## 3. Decisões

- **D1** — 60 s, casado com o envio do bordo.
- **D2** — o refresco troca **só o painel** (nunca o cartão): os campos do cartão estão ali.
- **D3** — o botão do JSON fica no painel de cada embarcação.
- **D4** — mostra o **último** retrato (o mesmo que o painel mostra).
- **D5** — o auto-refresh de 15 s das outras telas fica **intocado** (mexer nele é risco sem pedido).

## 4. Fases

- **F1 (P0)** — `admin/admin.js`: `data-emb` no painel; `atualizarPainelDeSaude()`; o timer de 60 s.
- **F1 (P1)** — a **idade do retrato** por extenso ("há 12 min"), para separar "bordo mudo" de "tela parada".
- **F2 (P0)** — o botão "ver o JSON do bordo" + o `<dialog>` com o retrato cru e "copiar"; motivo explícito
  quando não há retrato.
- **F3 (P0)** — prova `tests/e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo.py` (vermelho→verde), regressão,
  deploy terra, Reversa `sync`, vault.

## 5. Riscos

| Risco | Mitigação |
|---|---|
| O refresco apagar o que o admin digita | troca **só** o `.saude-emb`; guarda `digitandoNaTela()`; a prova (B) mede isso |
| Empilhar `<dialog>` a cada clique | `close` → `dlg.remove()` |
| O painel parecer "ao vivo" com dado velho | a idade por extenso ao lado de "último retrato" |
| Várias embarcações na tela | o laço troca o painel de cada `data-emb` presente; quem não está na tela é ignorado |

## 6. Critério de pronto

- [x] o painel muda sozinho quando chega retrato novo (timer real de 60 s).
- [x] o refresco não apaga/grava o que o admin digitou.
- [x] o botão do JSON mostra o retrato cru idêntico ao gravado.
- [x] vermelho antes do verde.
- [x] regressão 042–046 verde.
