# 041 — o uso da gravação em GB e o teto que o cliente vê (requirements)

**Dono (09/12/2026, verbatim):** *"na minha área administrativa 'Empresas e configuração', preciso saber
quanto está sendo utilizado pela gravação, não apenas em porcentagem, mas também em GB"* · *"o teto da
transmissão está configurado para 15 minutos, mas na tela de transmissão do cliente está em 30 minutos"* ·
*"não tem tempo do próprio cliente, quem define o tempo é o admin, e eu selecionei 15 minutos e na
transmissão o cronômetro inicia em 30 minutos"*.

**Escala:** 🟢 CONFIRMED (medida no banco/API de verdade) · 🟡 INFERRED · 🔴 GAP.

## O que a medição mostrou (VPS `187.127.60.250`, 09/12/2026)

**Item 1 — o selo diz o disco inteiro, não a gravação.** `admin/admin.js:3067` mostrava
`'HD do radar ' + hd_radar_usado_pct + '% usado'`, que vem do `discos[0]` do retrato = **o volume `C:\`
inteiro**: `total_gb 254,0 · livre_gb 85,9 · usado_pct 66,2` (🟢 medido no retrato do bordo). A GRAVAÇÃO
tem medida própria e ela **não chegava à tela**: `bytes` = **12.456.811.677 B** (a pasta), `cota_gb` =
**50** (o que o admin escolheu) — ~23% da cota (🟢 medido no mesmo retrato).

**Item 2 — o teto tem duas fontes, e a errada decide.** O `POST /api/transmissao/iniciar` fazia
`seg = self._tempo_do_cliente(u["id"])` (= `configs_do_cliente.tempo_maximo_s` = **1800 s** — a linha
órfã) e `aplicar_teto_do_produto(seg)` (teto do produto **vazio** = não corta). O cronômetro do cliente
abria em **29:59** (🟢 `termina_em = agora + 1800 s`). O `teto_s` = **900 s** que o admin publicou para a
embarcação era aplicado **só pelo bordo** (`config_aplicada_bordo`: "teto local do bordo em 900 s") — o
lado terra **não o lia em lugar nenhum** (🟢 `grep` no caminho). Resultado: a tela do cliente dizia 30 min
e o bordo cortava com 15.

## Requisitos

- **RF-01** 🟢 — A área administrativa ("Empresas e configuração") mostra o uso da **gravação em GB** e a
  fração da **cota**, não o % do disco inteiro. Sem retrato, diz "sem medida" — nunca um número inventado.
- **RF-02** 🟢 — O `bytes` da pasta da gravação e a `cota_gb` escolhida saem no resumo de saúde do bordo
  (`_saude_resumida`) — é o insumo do RF-01 (nada de cálculo novo de disco no lado terra).
- **RF-03** 🟢 — O `teto_s` publicado pelo ADMIN para a **embarcação** é a **FONTE ÚNICA** do tempo da
  transmissão: é o MESMO valor que o bordo aplica, então a tela do cliente e o bordo passam a concordar.
- **RF-04** 🟢 — O tempo da sessão (o `POST /api/transmissao/iniciar`) e o cronômetro da tela do cliente
  (`GET /api/transmissao`) saem da **MESMA função** (`duracao_da_transmissao`) — dois caminhos não podem
  voltar a divergir.
- **RF-05** 🟢 — Nada se perde: sem teto publicado, vale o pedido do cliente (ou o cadastro antigo dele);
  o teto do **produto**, se existir, continua cortando por cima de tudo.
- **RF-06** 🟢 — A prova mede a ponta a ponta com o `ground/api.py` de verdade (servidor + banco novos) e
  o cronômetro do cliente abrindo em **15:00**, e mede a função da tela do admin no `node`.

## Fora de escopo

- O bordo (captura): ele JÁ manda o `bytes` e a `cota_gb` no retrato — nada muda nele.
- O desenho do player, o HLS e as regras de corte por batimento.
- A remoção da coluna `configs_do_cliente` (ela fica como último recurso; sai de cena do caminho).

## Rastreio SPEC ↔ CODE ↔ TESTE

| Requisito | Onde vive | Prova |
|---|---|---|
| RF-01 | `admin/admin.js` (`textoDaGravacao`/`tomDaGravacao`, `painelDeSaude`) | `tests/test-o-uso-da-gravacao-e-o-teto-do-cliente.py` (E, no `node`) |
| RF-02 | `ground/api.py` (`_saude_resumida`, campos `hd_radar_bytes`/`hd_radar_blocos`) | idem (D) |
| RF-03 | `ground/api.py` (`teto_da_embarcacao`) | idem (A, F) |
| RF-04 | `ground/api.py` (`duracao_da_transmissao`; `iniciar` e `GET /api/transmissao`) | idem (B, F) |
| RF-05 | `ground/api.py` (`tempo_do_cliente`, `aplicar_teto_do_produto`, `tempo_maximo_do_produto`) | idem (C) |
| RF-06 | — | a própria prova (F, HTTP 201 com `segundos_max=900`) |
