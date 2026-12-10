# 049 — audit (o que foi medido, com que instrumento, e o que ficou em gap)

Escala: 🟢 CONFIRMED (medido, verde) · 🟡 INFERRED (lido no código, sem medição) · 🔴 GAP (em aberto).

## A tabela

| # | checagem | instrumento | resultado |
|---|---|---|---|
| 1 | o cartão da lista mostra **só** foto + nome + saúde | `tests/e2e-o-cartao-da-embarcacao-so-foto-nome-e-saude.py` — os 3 filhos do cartão são `IMG.foto-embarcacao`, `H2`, `DIV.saude-emb` | 🟢 CONFIRMED |
| 2 | e **não** tem o formulário, a licença, o HD, as câmeras | idem — `querySelector` de `.form-edicao`, `.ficha-licenca`, `.hd-painel`, `.cartes-cameras` = ausentes | 🟢 CONFIRMED |
| 3 | o cartão ficou **compacto** | idem — `getBoundingClientRect().height` = **386 px** (era **4031 px** com foto+7 câmeras; a sonda mediu **3190 px** no código antigo com 5 câmeras) | 🟢 CONFIRMED |
| 4 | o cartão se anuncia como botão | idem — `role=button`, `tabIndex=0`, `cursor:pointer` | 🟢 CONFIRMED |
| 5 | **clicar** abre a tela da embarcação | idem — `.click()` → a barra "← voltar para Petrobras" + `cartao-embarcacao` completo | 🟢 CONFIRMED |
| 6 | a tela tem o editar, a licença, o HD e as câmeras | idem — `editar: True`, `licenca: True`, `hd: True`, `cameras: True` no cartão da tela | 🟢 CONFIRMED |
| 7 | **Enter** no cartão em foco abre a tela | idem — `focus()` + `keyboard.press("Enter")` → `.cartes-cameras` presente | 🟢 CONFIRMED |
| 8 | o "← voltar" devolve à empresa, sem o conteúdo completo | idem — 2 cartões compactos de novo, `.ficha-licenca` = 0 | 🟢 CONFIRMED |
| 9 | o clique num controle **de dentro** do painel não navega | idem — o "ver o JSON do bordo" abre o `<dialog>` e a lista fica na tela | 🟢 CONFIRMED |
| 10 | o marcador do refresco de 60 s (047) segue no compacto | idem — `.saude-emb[data-emb="emb-1"]` = 1 | 🟢 CONFIRMED |
| 11 | o painel se atualiza sozinho **e não apaga o que o admin digita** | `tests/e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo.py` (047, adaptado: agora a digitação é **na tela** da embarcação) | 🟢 CONFIRMED |
| 12 | sem erro de javascript na jornada | idem (049) — `pageerror` = 0 | 🟢 CONFIRMED |
| 13 | a 048 (foto + formulário no topo + colunas) não regrediu | `tests/e2e-os-cartoes-em-coluna-e-a-foto-da-embarcacao.py` — **26/26** | 🟢 CONFIRMED |
| 14 | a chave/varredura/câmeras continuam na embarcação | `tests/e2e-admin-unificado.py` — verde | 🟢 CONFIRMED |
| 15 | o endereço do lado terra continua no cartão da embarcação | `tests/test-a-embarcacao-e-o-endereco.py` — verde | 🟢 CONFIRMED |
| 16 | a área de saúde/desempenho não regrediu | `tests/e2e-saude-e-desempenho-na-area.py` — verde | 🟢 CONFIRMED |
| 17 | servidor/banco/bordo intactos | `git diff --stat` — só `admin/admin.js`, `fronts/admin.css` + 4 testes | 🟢 CONFIRMED |

## A prova vermelha

`git stash push -- admin/admin.js fronts/admin.css` → o teste novo contra o código do HEAD `3bf51d0`:

```
FALHA — e NAO tem a licenca (saiu para a tela)
FALHA — e NAO tem o painel do HD do radar (saiu para a tela)
FALHA — e NAO tem a grade de CAMERAS (saiu para a tela)
FALHA — o cartao e' COMPACTO (...)  [3190 px]
FALHA — o cartao TEM 3 blocos (...)  [IMG, H2, DIV.linha-form, P.nota, DIV.linha-form, DIV.linha-form,
                                        DIV.hd-painel, DIV.hd-acoes, P.nota, DIV.saude-emb,
                                        DIV.ficha-licenca, DIV.cartes-cameras]
FALHA — o cartao se anuncia como BOTAO (...)  [{'role': None, 'tab': -1, 'mao': 'auto'}]
playwright._impl._errors.TimeoutError: Page.wait_for_selector: Timeout 20000ms exceeded.
```

⇒ o defeito está **preso à prova**: no código antigo o cartão tem **12 blocos / 3190 px** e o clique **não
abre tela nenhuma**.

## Reversa anterior

O `A.embarcacaoId` — estado da tela — é **só da tela** (`admin/admin.js`): não há rota nova, nem coluna
nova, nem contrato novo com o bordo. O `painelDeSaude` (047) e o `cartaoCompletoDaEmbarcacao` (o corpo da
048/046/045) foram **movidos**, não reescritos.

## Gaps (em aberto, honestos)

- 🔴 **O teste do dono nas telas reais** — a 049 ainda não foi vista por ele (nem a 048). Próximo passo:
  subir na VPS e ele abrir `admin.lecsorinnovation.com.br` (ou `187.127.60.250:8085`), clicar numa empresa e
  clicar no cartão da embarcação.
- 🟡 **A foto com altura 120 px** no compacto: escolhida para o cartão ficar em ~386 px. Se o dono quiser a
  foto maior, é uma linha de CSS (`.cartao-embarcacao-compacto .foto-embarcacao{height:…}`).
- 🟡 **Sem foto**, o cartão mede ~144 px (medido na sonda com as `emb-2`/`emb-3`): não reserva faixa — como
  o plano decidiu.
