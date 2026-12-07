# Requirements: o painel do HD sem elementos duplicados

> Identificador: `029-o-painel-sem-elementos-duplicados`
> Data: `2026-12-07`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O painel do HD do admin (o cartão "HD do radar", o cartão "Quais câmeras gravam" e a linha de ação)
mostra o MESMO fato mais de uma vez: a cota, o disco livre, a origem da escolha, a mensagem de "sem
câmeras", o "sem retorno" e a versão do app do bordo. Quem lê não sabe qual dos números vale. A
feature entrega **um lugar por fato** — a escolha no cartão, o resultado medido no painel de saúde, o
estado na linha de publicação — sem perder nenhuma função e sem mexer em rota nenhuma.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `admin/admin.js:3286-3295` (cartão 1) | o meta `livre` / `cota` / `origem` | 🟢 |
| `admin/admin.js:3335-3342` | o campo `cota de gravação` no MESMO cartão | 🟢 |
| `admin/admin.js:2145-2151` (painel de saúde) | `disco do radar … · cota … (escolha do admin)` | 🟢 |
| `admin/admin.js:3383-3393` | a linha `escolha publicada: … 50 GB · câmeras: cam-device-…` (ids crus) | 🟢 |
| `admin/admin.js:3309-3311` × `3411-3415` | "esta embarcação ainda não tem câmeras…" × "Nenhuma câmera nesta embarcação ainda…" | 🟢 |
| `admin/admin.js:3124-3125` × `3050-3054` | o selo "sem retorno do bordo" × o texto "…o estado é 'sem retorno'…" | 🟢 |
| `admin/admin.js:3221` × `3392` × `2151` | `avisoDeVersao` (a versão do app do bordo) impressa em 3 lugares | 🟢 |
| `_reversa_sdd/hd/` e `_reversa_sdd/medicoes-hd/` | o HD do bordo e as medições (o que o painel mostra) | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| admin (o dono) | escolher a cota e as câmeras que gravam | abre o painel da embarcação e lê o estado da gravação — hoje lê o mesmo número 3 vezes |
| operação | conferir a saúde do bordo | lê o painel de saúde; o disco/cota precisa ter uma dona só |

## 4. Regras de negócio novas ou alteradas

1. **RN-01:** cada fato tem UM lugar no painel — a mesma informação não aparece duas vezes. 🟢
2. **RN-02:** a ESCOLHA (a cota, o disco, as câmeras) mora nos cartões; o resultado MEDIDO mora no painel de saúde. 🟢
   - Origem no legado: `admin/admin.js:3286-3295` (o meta do cartão) × `admin/admin.js:2145-2151` (a saúde)
   - Tipo: alterada
3. **RN-03:** a linha de publicação diz o ESTADO ("publicada — aguardando o bordo" / "aplicada — o bordo aplicou"), não repete o conteúdo da escolha. 🟢
4. **RN-04:** a linha de publicação nunca mostra id cru de câmera — quando precisar nomear, usa o rótulo. 🟢
5. **RN-05:** a mensagem de "sem câmeras" aparece uma vez; o cartão "Quais câmeras gravam" só aparece quando há câmera para escolher. 🟢
6. **RN-06:** nada de função perdida — cada elemento que sai declara onde a função passa a viver e qual prova a cobre. 🟢

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | a cota não se repete como ESCOLHA | Must | o meta "cota" do cartão sai (0×); o campo "cota de gravação" = 1×; a cota APLICADA = 1× na linha de saúde (fato distinto, rótulo próprio) | 🟢 |
| RF-02 | o disco livre aparece 1× | Must | "livre … de … GB" aparece 1 vez | 🟢 |
| RF-03 | a origem da escolha aparece 1× | Must | "escolha do admin" aparece 1 vez | 🟢 |
| RF-04 | o "sem retorno" aparece 1× | Must | o selo e o texto não repetem o mesmo estado | 🟢 |
| RF-05 | o "sem câmeras" aparece 1× | Must | 1 mensagem quando a embarcação não tem câmera | 🟢 |
| RF-06 | a versão do app do bordo aparece 1× | Must | `avisoDeVersao` 1 vez | 🟢 |
| RF-07 | a linha de publicação sem ids crus | Should | 0 ids `cam-device-…` na tela | 🟢 |
| RF-08 | nenhum fato sai do painel | Must | tudo que a tela mostra hoje continua mostrável; só a contagem muda | 🟢 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Escopo | nenhuma rota/API muda; só o render | o painel é 100% client-side (`admin/admin.js`) | 🟢 |
| Compatibilidade | o app antigo do bordo continua funcionando | `admin/admin.js:3378-3382` (o `motivoDoAplicado`) | 🟢 |
| Prova | o teste RENDERIZA e CONTA as ocorrências | `tests/e2e-o-painel-do-hd-e-as-cameras.py` (237 l., 13 checagens) | 🟢 |

## 7. Critérios de Aceitação

```gherkin
Cenário: a cota aparece uma vez
  Dado a embarcação com cota escolhida (50 GB) e um retrato de saúde
  Quando o admin abre o painel
  Então a tela mostra a cota uma vez (o campo de escolha) e o valor medido na linha do painel de saúde

Cenário: sem câmera no cadastro
  Dado a embarcação sem câmeras
  Quando o admin abre o painel
  Então a mensagem de "sem câmeras" aparece uma vez
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01..RF-06 | Must | é o defeito relatado (o mesmo dado repetido) |
| RF-07 | Should | a linha feia (ids crus), mas não é o núcleo |
| RF-08 | Must | remover não pode perder função |

## 9. Esclarecimentos

> Nenhuma sessão de dúvidas registrada ainda. Rode `/reversa-clarify` quando houver `[DÚVIDA]` pendente.

## 10. Lacunas

- 🔴 [DÚVIDA] As duas imagens são duas embarcações (teste-emb-lecsor e bancada) com o MESMO nome: o que você aponta é a repetição DENTRO dos blocos (medida acima) ou que a mesma embarcação não deve aparecer duas vezes?
- 🔴 [DÚVIDA] O cartão "HD do radar" perde o meta `livre`/`cota`/`origem` (o medido fica só no painel de saúde)? (recomendo: sim)
- 🔴 [DÚVIDA] A lista de câmeras na linha "publicada": mostrar os NOMES ou nada? (recomendo: nada — só o estado)

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-07 | Versão inicial gerada por `/reversa-requirements` | reversa |
