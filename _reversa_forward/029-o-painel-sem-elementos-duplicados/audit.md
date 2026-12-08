# Audit: o painel do HD sem elementos duplicados

> Identificador: `029-o-painel-sem-elementos-duplicados`
> Data da medida: `2026-12-08` · Fase 1 do plano (`.hermes/plans/2026-12-07-o-painel-sem-elementos-duplicados.md`)
> Sonda: `sonda-029-duplicados.py` (API real + navegador real, Playwright/Chromium)
> Regra: **sem medida, a jornada é "NÃO MEDIDA" — nunca "OK"**.

## 1. A régua do ANTES (medida, não estimada)

Dois cenários, como nos 2 prints do dono. Cada número é a contagem no DOM RENDERIZADO do cartão da
embarcação (não no código-fonte).

### Cenário A — `bancada` (7 câmeras, cota 50 GB do admin, retrato de saúde fresco)

| Fato | ANTES | Meta | Onde (medido) |
|---|---|---|---|
| "cota de gravação" (o campo da escolha) | **1** | 1 | `.hd-campo` |
| "cota" (qualquer menção) | **4** | 1 | meta do cartão (1) + campo (1) + linha de saúde (1) + "vazio = **sem cota**" (1) |
| disco livre ("livre/livres") | **2** | 1 | meta do cartão ("livre 141.7 de 510.9 GB") + linha de saúde ("141.7 GB **livres** de 510.9 GB") |
| origem da escolha ("escolha do admin") | **2** | 1 | meta do cartão + linha de saúde |
| id CRU de câmera ("cam-device") | **9** | 0 | linha de publicação escolha (2) + a nota `fluxo …` de CADA cartão de câmera (7) |
| versão do app do bordo | **2** | 1 | nota do painel de saúde + linha de publicação |

### Cenário B — `vazia` (0 câmeras, sem retrato de saúde)

| Fato | ANTES | Meta | Onde (medido) |
|---|---|---|---|
| "sem retorno" (o estado do bordo) | **2** | 1 | selo do cabeçalho (`h2`) + nota do painel de saúde |
| mensagem de "sem câmeras" | **2** | 1 | dica do cartão "Quais câmeras gravam" + nota da lista de câmeras |

**Total: 7 fatos acima da meta** — o defeito relatado está VIVO e medido.

## 2. Achado novo (muda o escopo do RF-07)

O plano (evidência `admin.js:3386`) atribuía os ids crus **só** à linha de publicação. A medida mostra
**9**, não 2: além dos 2 da linha de publicação, a nota `fluxo <id> · qualidade de envio …`
(`admin.js:3533`) de **cada** cartão de câmera imprime o id cru — 7 câmeras, 7 ids.

**A decisão que falta:** o RF-07 vale só para a linha de publicação (onde o id substitui o RÓTULO e é
feio de ler) ou também para a nota do `fluxo` (onde o id é a identidade técnica do fluxo no mediamtx)?

- **(a) só na linha de publicação** — recomendação: o `fluxo` é a identidade técnica e some do olhar do
  dono; a duplicação relatada é a da linha de publicação.
- (b) nos dois — o id sai de todo texto visível.

Sem essa decisão, a meta do "id cru" fica ambígua (0 ou 7) e a correção não tem régua.

## 3. Decisões do plano (as 3 `[DÚVIDA]` do `requirements.md`)

Aplicando a recomendação de cada uma (o dono prefere "corrija" a opções):

| ID | Decisão | Recomendação aplicada |
|---|---|---|
| D1 | o que a imagem aponta | **(a)** a repetição DENTRO dos blocos (é o que a sonda mediu: 7 fatos acima da meta) |
| D2 | o cartão "HD do radar" perde o meta `livre`/`cota`/`origem` | **sim** — o medido fica só no painel de saúde |
| D3 | a lista de câmeras na linha de publicação | **(a)** sem lista, só o estado |

## 4. O DEPOIS (medido, a mesma régua)

Rodada a correção (`admin/admin.js`: o meta do cartão 1 sai, o cartão 2 só com câmera, o "sem retorno" vira
ação, a linha de publicação vira estado e perde os ids), a sonda devolveu **TUDO DENTRO DA META**:

| Cenário | Fato | n | meta |
|---|---|---|---|
| bancada | cota de gravacao (campo da escolha) | 1 | 1 |
| bancada | cota APLICADA (linha de saude) | 1 | 1 |
| bancada | cota no META do cartao (saiu) | 0 | 0 |
| bancada | disco livre (medido) | 1 | 1 |
| bancada | origem da escolha | 1 | 1 |
| bancada | id CRU na linha de publicacao | 0 | 0 |
| bancada | versao do app do bordo | 1 | 1 |
| vazia | sem retorno (estado do bordo) | 1 | 1 |
| vazia | sem cameras (mensagem) | 1 | 1 |

Informativo (fora da régua): **7** ids `cam-device` na nota `fluxo <id>` de cada cartão de câmera — a
identidade técnica do fluxo no mediamtx, que fica (decisão (a)).

## 5. Como a prova vira trava

As 6 checagens de contagem viraram a **seção 5** do `tests/e2e-o-painel-do-hd-e-das-cameras.py` (verde: 19
provas), e a suíte já está na regressão (`tools/regressao-0130.py`, linha 343) — a repetição não volta sem
o e2e acusar.

## 6. Histórico

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-08 | Fase 1 medida (a sonda roda verde no "antes"); achado novo no RF-07 (o id cru também na nota do `fluxo`) | reversa |
| 2026-12-08 | Fases 2–5: a correção no `admin.js` + a régua verde no "depois" + a contagem travada no e2e | reversa |

## 7. A reabertura (029/2, 08/12/2026) — "cota de gravação continua duplicada e teto de transmissão também"

Medido com a sonda (`FATOS_A` estendido às duas palavras), no **antes** e no **depois**:

| embarcação | fato | antes | depois | meta |
|---|---|---|---|---|
| bancada | a palavra `cota` no cartão | **3** | **1** | 1 |
| bancada | a palavra `teto` no cartão | **2** | **1** | 1 |
| bancada | o detalhe cru na linha de publicação (caminho + `usando no máximo … GB` + ids) | **2** | **0** | 0 |

O **vermelho** foi capturado com a sonda rodando contra o `admin.js` de hoje (`git stash` da correção):
"2 fato(s) FORA DA META — a palavra cota: 3 (meta 1); a palavra teto: 2 (meta 1)". O aviso do teto repetindo
o valor tem como prova o **print do dono** (a sonda não publica teto — 🟡 INFERRED no cenário, 🟢 no código).

**O e2e** passou de 19 para **24 provas**: a seção 5 ganhou 5 checagens (as duas palavras 1×, 0 valores no
aviso, 0 detalhe cru na publicação, a versão do app presente) — e a checagem antiga da versão, que era
**vacua** (uma regex com escape errado devolvia 0 e passava por `<= 1`), virou contagem por substring.
