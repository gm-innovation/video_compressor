# 043 — o botão "Ligar todas as câmeras" na tela "Transmissões ao vivo" (requirements)

**Dono (09/12/2026, verbatim):** *"preciso de um botão no app do cliente 'Transmissões ao vivo' para ligar
todas as câmeras de uma vez, para não precisar ligar cada uma individualmente"* · corrigindo o escopo:
*"cara, você sabe que tem um cliente que só acessa as câmeras de uma embarcação, outro de várias
embarcações de uma empresa, de todas as embarcações de uma empresa e de todas as embarcações de todas as
empresas, nesse caso, apenas do radar de óleo e câmera flir se tiver"* · *"aprovado"*.

**Escala:** 🟢 CONFIRMED (medida no código/banco de verdade) · 🟡 INFERRED · 🔴 GAP.

## O que a medição mostrou (working tree, 09/12/2026)

| # | O que | Medido | Onde | Escala |
|---|---|---|---|---|
| 1 | A tela "Transmissões ao vivo" é a `visualizar`; o cabeçalho dela é o `#controles` | Automático / 2×2 / 3×3 / 4×4 / Análises / Destacar / Tela cheia | `app/index.html:61-70`; `app/app.js:2574` | 🟢 |
| 2 | O pedido de transmissão é **por câmera** | `pedirTransmissao(c.id)` → `POST /api/transmissao/iniciar {camera_id}` | `app/app.js:2710,2963` | 🟢 |
| 3 | O servidor **já** aceita um pedido por câmera, e o pedido repetido não abre a 2ª sessão | responde `{ok, ja_aberta: true}` e não enfileira ordem | `ground/api.py:6309-6313` | 🟢 |
| 4 | `GET /api/cameras` **SEM o parâmetro `embarcacao`** devolve **todas as câmeras do escopo do cliente** | filtra por `pode_ver_camera` e, no observador, por `pode_o_observador_ver` | `ground/api.py:4968-4980` | 🟢 |
| 5 | Os **4 escopos** do cliente | `uma_embarcacao_da_empresa` · `algumas_embarcacoes_da_empresa` · `todas_as_embarcacoes_da_empresa` · `todas_as_empresas` (observador) | `escopo_do_cliente`, `ground/api.py:617-635` | 🟢 |
| 6 | O **observador** (tipo 4) vê **tudo** (`PAPEIS_VE_TUDO`) e o `/api/cameras` o peneira em radar/FLIR | `pode_o_observador_ver` = tipo `radar` \| `flir` | `ground/api.py:168,500-505,4979` | 🟢 |
| 7 | Mas o observador **não inicia** transmissão | `POST /iniciar` → `403` (papel ≠ cliente e ≠ operação) — e há prova que **fixa** isso | `ground/api.py:6275`; `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py:222-224` | 🟢 |
| 8 | A sessão vive pelo **batimento de 60 s**, e a tela só batia ponto na **embarcação do seletor** | `S.minhas` vinha de `GET /api/transmissao?embarcacao=<seletor>` | `app/app.js:2844-2851,3008-3014` | 🟢 |

## O pedido, decomposto

1. **Uma ação de grupo no cliente** — um clique liga todas as câmeras que ele pode ver. Um segundo botão
   ("Desligar todas") encerra **as minhas** sessões (Decisão B).
2. **O botão cobre o ESCOPO INTEIRO do cliente**, não só a embarcação do seletor (Decisão A). Quem decide o
   que ele alcança é o **servidor** (`GET /api/cameras` sem filtro) — o tipo do cliente não muda o código.
3. **A ação fica no cabeçalho** (`#controles`), ao lado do seletor de embarcação (Decisão C).
4. **Cada sessão aberta entra na regra do batimento de 60 s** (Decisão D) — e o batimento tem de cobrir a
   **carteira inteira**, senão as sessões das outras embarcações morrem sozinhas. Daí a rota nova
   `GET /api/transmissao/minhas`.
5. **O observador (tipo 4) não ganha o botão**: ele é de **leitura** (o servidor devolve 403 no `/iniciar`, e
   o teste da 0.23.0 fixa isso). A menção do dono ao tipo 4 entra pela **peneira do servidor** — o botão, no
   cliente, lista exatamente o escopo dele.

## Critérios de aceite (o que a prova tem de mostrar)

- **A** `GET /api/transmissao/minhas` existe, pede login (401) e devolve **as minhas sessões de toda a
  carteira** (as 3 câmeras de 2 embarcações do teste).
- **B** o botão existe no cabeçalho e **um clique** abre as N câmeras **em série**, gerando **N ordens** de
  `iniciar` (uma por câmera).
- **C** clicar de novo **não** abre sessão repetida (o servidor responde `ja_aberta`).
- **D** o "Desligar todas" encerra **as minhas N** de uma vez, e **não toca** nas de outro cliente.
- **E** o observador continua **recusado** (403) no `/iniciar`.

## Fora de escopo (não muda)

O pedido por câmera, o teto (por câmera, vazio = sem limite), o batimento, o corte por sessão, a gravação, a
ordem no bordo (uma por câmera) e as permissões do observador.
