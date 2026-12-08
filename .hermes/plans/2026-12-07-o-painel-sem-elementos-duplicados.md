**Status:** FASES 1–5 FEITAS E MEDIDAS (08/12/2026) — a correção está no `admin.js`, a régua roda verde e a
contagem virou trava no `e2e`. Falta só o seu teste na tela.

> **Fase 1 medida (a régua do "antes", `_reversa_forward/029-…/audit.md`):** a sonda
> `_reversa_forward/029-o-painel-sem-elementos-duplicados/sonda-029-duplicados.py` rodou com a API e o
> navegador de verdade e contou, no DOM renderizado, **7 fatos acima da meta** — "cota" 4× (meta 1),
> "livres" 2×, "escolha do admin" 2×, "sem retorno" 2×, "sem câmeras" 2×, versão do app 2× e id cru
> `cam-device` **9×** (meta 0).
>
> **ACHADO NOVO (mudou o escopo do RF-07):** o plano atribuía os ids crus só à linha de publicação
> (`admin.js:3386`, 2×). A medida mostrou **9**: a nota `fluxo <id> …` de CADA cartão de câmera
> (`admin.js:3533`) também imprime o id cru (7 câmeras). **Decisão tomada (recomendação (a) aprovada):**
> o RF-07 vale só na **linha de publicação** — na nota do `fluxo` o id é a identidade técnica do fluxo no
> mediamtx e fica (medido como informativo, 7×).
>
> **O depois (medido, mesma sonda):** "cada fato 1×, 0× o id cru na publicação — TUDO DENTRO DA META"
> (bancada: campo 1, meta 0, saúde 1, livres 1, origem 1, id cru 0, versão 1; vazia: sem retorno 1, sem
> câmeras 1). As 6 checagens de contagem entraram no `tests/e2e-o-painel-do-hd-e-das-cameras.py`
> (seção 5) — verde — e a suíte já está na regressão.

# O painel do HD sem elementos duplicados (admin)

> Artefato do Reversa: `_reversa_forward/029-o-painel-sem-elementos-duplicados/requirements.md`
> Data: 2026-12-07 · Rodada 0.59.0 (SEM bump e SEM release) · Repo: `lecsor-pipeline-video`

## O que o dono relatou (07/12/2026)

"elementos duplicados nos blocos" + 2 imagens do painel do admin (as embarcações `teste-emb-lecsor` e `bancada`).

## Evidência (arquivo:linha — o render é o `admin/admin.js`)

| Fato | Onde aparece (1) | Onde aparece (2) | Onde aparece (3) |
|---|---|---|---|
| cota (50 GB) | `admin.js:3288` meta do cartão | `admin.js:3335-3342` input "cota de gravação" | `admin.js:2151` (saúde) + `admin.js:3385` (linha de publicação) |
| disco livre (112,9 de 254,0 GB) | `admin.js:3287` meta | `admin.js:2149` (saúde: "disco do radar …") | |
| origem da escolha | `admin.js:3289` meta | `admin.js:2151` (saúde: "(escolha do admin)") | |
| "sem câmeras" | `admin.js:3311` (cartão 2) | `admin.js:3412` (abaixo da lista) | |
| "sem retorno" | `admin.js:3124` selo do cabeçalho | `admin.js:3052` (saúde) | |
| versão do app do bordo | `admin.js:3221` | `admin.js:3392` | `admin.js:2151` |
| ids crus das câmeras | `admin.js:3386` | — | — |

**Régua do DEPOIS (medida na prévia v4, `scratch/preview-hd-painel-v4.png` — dentro do painel):** "cota de gravação" 1× · "cota" (o aplicado) 1× · "livre" 1× · "escolha do admin" 1× · `cam-device` **0×** · "sem retorno" 0× (o bordo está saudável) · "app do PC de captura" 1×. O layout não se sobrepõe: painel 1400×289, cartão do disco 1400×129, linha de ação 1400×28, painel de saúde 1400×72.

**Medido nas 2 imagens:** o painel da `bancada` mostra a cota 3× (meta → "no máximo 50 GB" → "cota 50 GB (escolha do admin)") e o disco livre 2×; o da `teste-emb-lecsor` mostra o "sem retorno" 2× e o "sem câmeras" 2×.

## Fases

### Fase 1 — P0: a prova (a sonda) antes de mexer
- **P0** sonda `scratch/sonda-029-duplicados.py` (Playwright) que sobe o painel com o banco de prova e **conta** cada fato no DOM renderizado — a régua do "antes".
- **P1** a tabela dos números de hoje entra no `_reversa_forward/029-.../audit.md`.
- **Critério de aceite:** `python scratch/sonda-029-duplicados.py` imprime a contagem por fato.

### Fase 2 — P0: a cota, o disco e a origem (o cartão 1)
- **P0** o cartão "HD do radar" fica com a ESCOLHA (o input) + o caminho do disco; o meta `livre`/`cota`/`origem` sai.
- **P1** o painel de saúde (`admin.js:2145-2151`) passa a ser a dona única do disco/cota/origem.
- **Critério de aceite (por FATO, não por palavra):** a cota do meta do cartão = **0** (saiu); o campo "cota de gravação" = 1×; o disco livre ("livre … de … GB") = 1×; "escolha do admin" = 1× (na linha de saúde). O valor *aplicado* da cota continua 1× na linha de saúde — é outro fato (o desejado × o que o bordo aplicou), com rótulo próprio.

### Fase 3 — P1: as mensagens repetidas
- **P0** o "sem câmeras" fala 1× (o cartão 2 só aparece quando há câmera para escolher).
- **P1** o "sem retorno" fala 1× (o selo fica; o texto de saúde vira a AÇÃO: "confira o app aberto no barco e a conexão").
- **P1** o `avisoDeVersao` fala 1× (fica no cabeçalho do bordo).
- **Critério de aceite:** 1× cada.

### Fase 4 — P1: a linha de publicação
- **P0** a linha vira ESTADO ("publicada — aguardando o bordo" / "aplicada — o bordo aplicou"), sem repetir o conteúdo da escolha.
- **P1** nenhum id cru (`cam-device-…`) na tela.
- **Critério de aceite:** 0 ids crus; 1 linha de estado.

### Fase 5 — P2: a prova e o fecho
- **P0** `tests/e2e-o-painel-do-hd-e-as-cameras.py` ganha as checagens de contagem (1× cada fato) — a prova vermelha é rodá-la com o código de hoje.
- **P1** a regressão (`tools/regressao-0130.py`) e o mockup do "depois" (`scratch/preview-hd-painel-v4.html`).
- **Critério de aceite:** o teste novo verde; a regressão com o mesmo número de vermelhos ambientais.

## Riscos e limites (declarados)
- **Não muda:** nenhuma rota, nenhuma API; o app antigo do bordo continua funcionando.
- **Continua não-medido:** o layout em telas muito estreitas (a sonda só mede ~1660 px).
- **Dívida declarada:** a rodada **028** (a resposta do bordo por máquina) foi codificada fora do `reversa-coding` — o registro retroativo entra em `_reversa_forward/028-a-resposta-e-por-maquina/`.

## Decisões (cada uma com a recomendação)
- **D1 — o que a imagem aponta:** (a) a repetição DENTRO dos blocos (o que medi) — **recomendo (a)**; (b) a mesma embarcação aparecer 2×.
- **D2 — o cartão "HD do radar" perde o meta `livre`/`cota`/`origem`** (o medido fica só no painel de saúde) — **recomendo sim**.
- **D3 — a lista de câmeras na linha de publicação:** (a) sem lista, só o estado — **recomendo (a)**; (b) com os nomes.

## Fase 6 (029/2) — a reabertura do dono (08/12/2026)

Com um print da tela do admin: *"cota de gravação continua duplicada e teto de transmissão também"*.
**Régua vermelha medida na sonda** (o código de hoje, sem a correção): a palavra `cota` **3×** e a palavra
`teto` **2×** no cartão da embarcação. O print mostra também o aviso do teto repetindo o valor
(`publicado: 15 min — aplicado (v7)`) e a linha de publicação despejando o detalhe cru do bordo
(`usando no máximo 50 GB deste disco` + os ids `cam-device-…`).

**Correção (um fato, um lugar):**
- **P0** a cota sai da linha de saúde — o campo `cota de gravação` passa a ser o único lugar dela.
- **P0** o aviso do teto diz o ESTADO, sem o valor: `publicado — aplicado (v7)` / `publicado — aguardando o bordo`.
- **P1** a palavra `teto` fica 1× no cartão (o botão vira `Publicar`) e a dica do campo não repete `cota`
  (`GB (vazio = sem limite)`).
- **P1** o detalhe cru do bordo (o caminho do disco + os ids) sai do TEXTO da linha de publicação e vai para
  o TÍTULO do aviso; o recado acionável ("atualize o app do bordo") continua visível.
- **Critério de aceite:** `cota` 1×, `teto` 1×, 0 valores repetidos no aviso, 0 ids/caminhos crus na linha
  de publicação — medido pela sonda e travado no e2e.
