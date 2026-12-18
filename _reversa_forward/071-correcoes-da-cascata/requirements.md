# 071 — o plano de correções da cascata da "Linha do tempo"

> Aberta em 18/12/2026 a pedido do dono: *"chame o reversa e crie o plano de correções"*.
> **Método:** `reversa` — esta rodada é CORREÇÃO; cada item abaixo tem o defeito **medido** e o aceite
> antes do código. O que já andou fora do pipeline fica declarado, com o commit.

## 1. Os defeitos medidos (a correção é deles, não de suposição)

| # | Defeito (medido) | Prova / medição | Estado |
|---|---|---|---|
| C1 | Ao escolher a **empresa** no topo, a fita não aparecia para o **observador**: o handler do `#hd-empresa` só acendia a via do cliente (`S.embarcacoesSel`); o observador escolhe na árvore (`S.embarcacaoDoHd`), que ficava vazia | prints do observador 18/12/2026; corrigido em `d831917` (a empresa de uma embarcação acende as duas vias) e deployado no VPS (`app.js` 231.034 B) | **fechado, prova pendente** |
| C2 | A prova **014** exige o seletor de câmera **à vista com UMA câmera** — regra de 02/12/2026 **superada** pela de 18/12/2026 ("uma câmera: não precisa abrir mais nenhum seletor") | `tests/e2e-a-tela-de-gravacoes-como-o-dono-pediu.py` (checagens 1 e 2); **não rodei** — expectativa velha no arquivo | aberto |
| C3 | A espera da agulha não diz o que esperar: a tela fica em *"pedindo o trecho ao computador de captura…"* sem limite nem tempo (**"demora muito o retorno, na verdade eu nem sei se está realmente funcionando"**) | últimos 4 `hd_pedidos` do VPS: `enviado` com `criado_em → pronto_em` de **3 s, 6 s, 8 s e 11 s**; `saude_bordo` da bancada a cada ~61 s | aberto |
| C4 | O bordo da **bancada** não acha câmera: `[api] varredura do bordo nao cadastrou nada: o ffmpeg nao encontrou camera nesta maquina` repetindo no log do VPS | `/var/log/pipeline-api.log` (VPS, 18/12/2026) | aberto (é do bordo) |
| C5 | **Processo:** o código da 070 saiu **antes** de o forward existir (o plano foi escrito à mão em `.hermes/plans/`) | declarado em `_reversa_forward/070-.../requirements.md` ("Registro de execução FORA DE ORDEM") | aberto (regra do dono) |
| C6 | **Gate do Jev:** julga no escuro com `origin/main..HEAD` vazio e não grava o que cada amostra apontou | registrados como D1/D2 em `%LOCALAPPDATA%/hermes/plugins/jev-codegate/PLANO.md` (medido: `matches_request` 0,21–0,50; 5 bloqueios seguidos) | aberto (não urgente, é do plugin) |

## 2. Pedido (verbatim, o que fecha C1–C3)

- *"a fita só aparece se selecionar a embarcação na lateral, deveria aparecer já quando selecionada a empresa no topo, já que a empresa tem apenas uma embarcação e a embarcação apenas uma câmera"*
- *"posicionei a agulha na fita, e demora muito o retorno, na verdade eu nem sei se está realmente funcionando"*
- *"se houver apenas uma embarcação, e uma única câmera, não precisa abrir mais nenhum seletor, mas se houver mais de uma embarcação e mais de uma câmera, precisa abrir o seletor pra elas"*
- *"nada é feito sem passar pelo reversa primeiro, independente se saiu de mim, o plano de implementação do que eu pedi tem que passar pelo reversa"*

## 3. Aceite (o que a correção tem de provar, sem olho)

1. **C1** — com a empresa escolhida no topo e UMA embarcação/UMA câmera, a fita já desenha **no papel observador** (hoje a prova só cobre o cliente: `tests/e2e-a-cascata-da-linha-do-tempo.py`).
2. **C2** — a prova 014 passa com a regra de 18/12 (câmera única **não** mostra seletor), e a regra velha fica declarada no arquivo como superada.
3. **C3** — a tela diz o que está acontecendo e **quanto** espera: tempo estimado/limite no "pedindo o trecho…", e o desfecho (chegou / falhou / passou do limite) visível — medido contra um `hd_pedidos` real do VPS.
4. **C4** — o registro do defeito do bordo com a linha do log; o aceite é da bancada, não da tela.
5. **C5/C6** — ficam registrados e não voltam a acontecer (regra: forward antes do código; commit e push em chamadas separadas).

## 4. Fora de escopo

- Mudar o servidor da cascata (nenhuma rota nova).
- Bump/release: só com a palavra do dono.
- O gate do Jev: registrado como defeito dele (D1/D2), sem urgência e sem mexer agora.
