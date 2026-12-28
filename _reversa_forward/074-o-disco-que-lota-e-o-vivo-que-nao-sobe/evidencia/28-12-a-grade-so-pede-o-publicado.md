# 074 F5, segunda metade — a grade só pede o que o bordo publica, e "conectando" só com vivo medido

## Medido / decidido (28/12/2026)
- Dono: *"a grade do terra lê as **publicadas** da varredura do bordo e só pede câmera que existe e está
  publicada"* e *"'conectando' só conta sessão com **vivo medido** no mediamtx"*.
- Caso real: às **09:47** o RADAR não ligou — "ligar a câmera estourou timeout na API local". O terra pedia
  ao bordo uma câmera que o bordo **não tem** (grade pedia `cam-01`/`cam-02`; o bordo publica `…37f`,
  `…253`, `f69`).

## Conserto (074/F5, segunda metade)
- **Bordo**: `saude_do_bordo._banco_resumo()` passa a levar `camera_ids` — os ids das câmeras ATIVAS da
  máquina (id de cadastro, sem segredo). É a base medida que o terra usa para decidir.
- **Terra**: `api._divergencia_de_id_do_bordo()` cruza o retrato (`banco.camera_ids` + `varredura.publicadas`
  + `individual[].camera_id`) com a câmera pedida; `POST /api/transmissao/iniciar` **recusa com 409
  NOMEADO** (diz a câmera pedida e o que o bordo publica) e **não cria sessão nenhuma** — nada sai para o
  bordo. Sem retrato nenhum não há base: o pedido segue (não se inventa divergência).
- **Frente**: `admin/admin.js` — o `ligar(medido)` da janela ao vivo só escreve **"conectando…"** com a
  medida do mediamtx (`c.no_ar`, caminho pronto com trilhas); sem a medida a janela diz "sem vivo medido no
  mediamtx ainda". O tique de 4 s só chama `ligar(true)` quando a medida chegou.

## Prova A/B (test-096, contra a ROTA de verdade com servidor de pé)
| verificação | base `829634e` | árvore |
|---|---|---|
| o retrato leva os ids das câmeras ativas | **sem `camera_ids`** | `['bordo-37f']` |
| pedir câmera que o bordo não publica | **HTTP 201 e sessão criada** (o defeito real) | **HTTP 409** nomeado |
| sessão criada para a câmera inexistente | **1** | **0** |
| câmera publicada segue | 201 | 201 |
| sem retrato nenhum (não inventa) | 200 | 201 |
| "conectando…" exige a medida | **sem medida** | `ligar(medido)` |
- Regressões sem quebra: `test-090`, `test-091`, `test-092`, `test-093`, `test-095`, `test-088`,
  `test-063` — verdes.

## Pendente de máquina
Aceite na bancada (próxima release validada instalada pelo GitHub): pedir na grade uma câmera que o bordo
não tem → **recusa nomeada, sem sessão e sem timeout**; e "conectando…" só com vivo medido.
