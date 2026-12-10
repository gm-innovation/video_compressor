# 047 — audit (a prova, vermelho→verde e a regressão)

## 1. A prova nova

`tests/e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo.py` — API de verdade (banco próprio) + Chromium de
verdade, **13 checagens, 0 falhas**:

- **A** o painel **muda sozinho** quando chega retrato novo (o bordo grava CPU 90 na `saude_bordo`; 65 s depois
  o painel mostra `CPU 90%` sem ninguém clicar) — o inverso exato do defeito.
- **B** o mesmo refresco **não apaga** o que o admin digitou (`input.nome-camera` = "Proa de teste (nao
  salva)" continua lá) e **não salva/esvazia** o nome sozinho (`cameras.rotulo` segue `Proa`).
- **C** o botão "ver o JSON do bordo" abre com o retrato **cru**, `json.loads(mostrado) == retrato_enviado`
  (identidade campo a campo), diz de quem é/quando chegou, tem "copiar" e fecha.
- **D** nenhum erro de JS na jornada.
- Também: a **idade do retrato** aparece (`último retrato … (há …)`) e o botão do JSON está no painel.

## 2. Vermelho → verde (a regra do Reversa)

`git stash push -- admin/admin.js fronts/admin.css` (o código antigo; o teste novo fica) e a prova de novo:

| prova | VERMELHO (código antigo) | VERDE (com a 047) |
|---|---|---|
| A (painel sozinho) | **FALHA** — "CPU 10%" ficou 10% depois de 65 s; a CPU antiga não saiu | ✅ `CPU 90%` |
| idade do retrato | **FALHA** — sem "(há …)" | ✅ |
| botão do JSON | **FALHA** — não existe | ✅ |
| B/C/D | (não alcançados na tela antiga) | ✅ |

## 3. Regressão

| prova | rodada |
|---|---|
| `e2e-admin-unificado` (o cartão e o painel moram aqui) | ✅ tudo passou |
| `e2e-grade-no-icone-e-cabecalho-limpo` (044) | ✅ 22/22 |
| `e2e-o-seletor-de-embarcacoes-do-cliente` (045) | ✅ 15/15 |
| `test-a-camera-que-o-admin-desativou-nao-volta` (046) | ✅ tudo passou |
| `test-teto-por-camera-e-sem-limite` (042) | ✅ tudo passou |
| `test-o-botao-ligar-todas-a-carteira` (043) | ✅ tudo passou |

**Zero regressão nova.**

## 4. Escala do veredito

- 🟢 **CONFIRMED** — o painel se atualiza sozinho a cada 60 s **e** não apaga o formulário (A e B, com
  vermelho antes e verde depois, no navegador de verdade).
- 🟢 **CONFIRMED** — o JSON mostrado é o cru que o bordo mandou (C, identidade campo a campo).
- 🟢 **CONFIRMED** — a regressão da §3.
- 🟡 **INFERRED** — o custo de redesenhar N painéis com a empresa cheia (a prova cobre 1 embarcação).
- 🔴 **GAP** — o retrato REAL de um bordo em operação (a prova usa um retrato sintético montado como o
  `enviar_saude` manda).

## 5. Fecho (sync)

- Commit **`cd3cb86`** no `main`. **Sem bump/release** (a regra do dono).
- Deploy terra (VPS 8085): `admin/admin.js` + `fronts/admin.css` (backups `*.antes-047`, `node --check`,
  `/api/saude`). **Sem** migração (não há mudança de banco).
- Vault + Reversa `sync`.
